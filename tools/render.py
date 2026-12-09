"""Render projects/<name>/project.json → output/<name>.mp4 with FFmpeg.

Usage:
    python tools/render.py <project> [--preview] [--out file.mp4]

Each clip is first rendered to a normalised segment (cached by content hash, so re-rendering after a
small edit only redoes the clips that changed); segments are then joined with transitions, and text,
music and global colour/fades are applied in a final pass.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import textwrap
import time
from pathlib import Path

from aive import CACHE, OUTPUT
from aive import model as M
from aive.ffmpeg import FFmpegError, ffmpeg_version, probe, run
from aive.fonts import resolve_font


def even(x: float) -> int:
    return max(2, int(round(x / 2)) * 2)


def fnum(x: float) -> str:
    return f"{x:.4f}".rstrip("0").rstrip(".") if x else "0"


def color(c: str) -> str:
    c = str(c).strip()
    if c.startswith("#"):
        alpha = ""
        if "@" in c:
            c, alpha = c.split("@", 1)
            alpha = "@" + alpha
        return "0x" + c[1:] + alpha
    return c


def atempo_chain(speed: float) -> list[str]:
    out = []
    while speed > 2.0:
        out.append("atempo=2.0")
        speed /= 2.0
    while speed < 0.5:
        out.append("atempo=0.5")
        speed /= 0.5
    if abs(speed - 1.0) > 1e-6:
        out.append(f"atempo={speed:.6f}")
    return out


def eq_filter(c: dict | None) -> str | None:
    if not c:
        return None
    b, ct, s, g = (float(c.get(k, d)) for k, d in
                   (("brightness", 0), ("contrast", 1), ("saturation", 1), ("gamma", 1)))
    if (b, ct, s, g) == (0, 1, 1, 1):
        return None
    return f"eq=brightness={b}:contrast={ct}:saturation={s}:gamma={g}"


# ------------------------------------------------------------------ segments

def render_segment(row: dict, W: int, H: int, fps: float, bg: str, preview: bool, work: Path) -> Path:
    c = row["clip"]
    src = M.resolve_media(c["source"])
    st = src.stat()
    nframes = M.frames(M.clip_duration(c), fps)
    dur = nframes / fps
    key_data = {k: c.get(k) for k in ("source", "in", "out", "speed", "volume", "fit", "zoom", "anchor", "color")}
    key_data.update(W=W, H=H, fps=fps, bg=bg, preview=preview, mtime=st.st_mtime, size=st.st_size, v=3)
    key = hashlib.sha1(json.dumps(key_data, sort_keys=True).encode()).hexdigest()[:16]
    out = work / f"seg_{key}.mkv"
    if out.exists():
        return out

    info = probe(src)
    speed = float(c.get("speed", 1.0))
    volume = float(c.get("volume", 1.0))
    src_len = float(c["out"]) - float(c["in"])
    args = ["-ss", fnum(float(c["in"])), "-t", fnum(src_len), "-i", str(src)]
    use_src_audio = info.has_audio and volume > 0
    if not use_src_audio:
        args += ["-f", "lavfi", "-t", fnum(dur), "-i", "anullsrc=r=48000:cl=stereo"]

    pre = f"setpts=(PTS-STARTPTS)/{speed}" if speed != 1 else "setpts=PTS-STARTPTS"
    fit = c.get("fit", "cover")
    if fit == "cover":
        z = max(1.0, float(c.get("zoom", 1.0)))
        sw, sh = even(W * z), even(H * z)
        x, y = "(iw-ow)/2", "(ih-oh)/2"
        anchor = c.get("anchor", "center")
        if anchor == "top":
            y = "0"
        elif anchor == "bottom":
            y = "ih-oh"
        elif anchor == "left":
            x = "0"
        elif anchor == "right":
            x = "iw-ow"
        vgraph = (f"[0:v]{pre},scale={sw}:{sh}:force_original_aspect_ratio=increase,"
                  f"crop={W}:{H}:{x}:{y}[vf]")
    elif fit == "contain":
        vgraph = (f"[0:v]{pre},scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                  f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={color(bg)}[vf]")
    else:  # blur
        r = max(4, min(W, H) // 40)
        vgraph = (f"[0:v]{pre},split[a][b];"
                  f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur={r}:2[bgv];"
                  f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2[fgv];"
                  f"[bgv][fgv]overlay=(W-w)/2:(H-h)/2[vf]")
    post = ["setsar=1", f"fps={fps}"]
    if (e := eq_filter(c.get("color"))):
        post.append(e)
    post += ["format=yuv420p", "tpad=stop_mode=clone:stop_duration=2"]
    vgraph += f";[vf]{','.join(post)}[v]"

    if use_src_audio:
        af = ["asetpts=PTS-STARTPTS", *atempo_chain(speed)]
        if volume != 1:
            af.append(f"volume={volume}")
        af += ["aresample=48000", "aformat=channel_layouts=stereo", "apad"]
        agraph = f"[0:a]{','.join(af)}[a]"
    else:
        agraph = "[1:a]anull[a]"

    args += ["-filter_complex", f"{vgraph};{agraph}", "-map", "[v]", "-map", "[a]",
             "-frames:v", str(nframes), "-t", fnum(dur),
             "-c:v", "libx264", "-preset", "ultrafast" if preview else "veryfast",
             "-crf", "26" if preview else "16", "-pix_fmt", "yuv420p",
             "-c:a", "pcm_s16le", str(out)]
    tmp = out.with_suffix(".part.mkv")
    args[-1] = str(tmp)
    run(args)
    tmp.replace(out)
    return out


# ------------------------------------------------------------------ text

def wrap_lines(text: str, max_chars: int) -> list[str]:
    lines = []
    for para in str(text).split("\n"):
        lines += textwrap.wrap(para, max_chars) if max_chars and len(para) > max_chars else [para]
    return [ln for ln in lines if ln.strip()] or [""]


def push_expr(proj: dict, H: int, total: float) -> str:
    """FFmpeg expression (pixels, variable t) for how far the main track is pushed down."""
    parts = []
    for S, E, p, ad in M.push_windows(proj, total):
        e = f"clip(min((t-{fnum(S)})/{fnum(ad)},({fnum(E)}-t)/{fnum(ad)}),0,1)"
        parts.append(f"{p * H:.1f}*(1-pow(1-{e},2))")
    return "+".join(parts)


def text_filters(proj: dict, scale: float, W: int, H: int, work: Path, push: str = "") -> list[str]:
    out, fonts = [], {}
    for j, t in enumerate(proj["text"]):
        style = {**M.DEFAULT_STYLE, **proj["styles"].get(t.get("style", "caption"), {}), **(t.get("override") or {})}
        font = resolve_font(style["font"], bool(style["bold"]))
        if font not in fonts:
            local = work / f"font_{len(fonts)}{Path(font).suffix.lower()}"
            shutil.copyfile(font, local)
            fonts[font] = local.name
        size = max(8, int(round(float(style["size"]) * scale)))
        txt = str(t["text"]).upper() if style.get("uppercase") else str(t["text"])
        lines = wrap_lines(txt, int(style.get("max_chars_per_line") or 0))
        line_h = size * 1.25
        block_h = line_h * len(lines)
        pos, margin = style.get("position", "bottom"), float(style.get("margin", 0.15))
        base = H * margin if pos == "top" else (H - block_h) / 2 if pos == "center" else H - H * margin - block_h
        a, b = float(t["start"]), float(t["end"])
        enable = f"enable='between(t,{fnum(a)},{fnum(b)})'"
        alpha = ""
        if style.get("animation") == "fade":
            fd = min(0.25, (b - a) / 3)
            alpha = (f":alpha='if(lt(t,{fnum(a + fd)}),(t-{fnum(a)})/{fnum(fd)},"
                     f"if(gt(t,{fnum(b - fd)}),({fnum(b)}-t)/{fnum(fd)},1))'")
        ride = ""
        if pos != "top" and push:  # bottom/center text rides down with the pushed main track
            room = max(0.0, H * 0.95 - (base + block_h))
            ride = f"+min({room:.1f},{push})"
        for i, line in enumerate(lines):
            tf = work / f"text_{j}_{i}.txt"
            tf.write_text(line, encoding="utf-8")
            f = (f"drawtext=fontfile={fonts[font]}:textfile={tf.name}:expansion=none:fontsize={size}"
                 f":fontcolor={color(style['color'])}:x=(w-text_w)/2:y='{base + i * line_h:.1f}{ride}'")
            bw = float(style.get("border_width", 0)) * scale
            if bw > 0:
                f += f":borderw={bw:.1f}:bordercolor={color(style['border_color'])}"
            if style.get("box"):
                f += f":box=1:boxcolor={color(style['box_color'])}:boxborderw={int(float(style['box_padding']) * scale)}"
            out.append(f + ":" + enable + alpha)
    return out


# ------------------------------------------------------------------ overlays

SLIDE = {"slide-up": (0, 0.06), "slide-down": (0, -0.06), "slide-left": (0.08, 0), "slide-right": (-0.08, 0)}


def source_size(src: str) -> tuple[int, int]:
    p = M.resolve_media(src)
    if p.suffix.lower() in M.IMAGE_EXT:
        from PIL import Image

        with Image.open(p) as im:
            return im.size
    info = probe(p)
    return info.width, info.height


def overlay_layers(o: dict, W: int, H: int, scale: float) -> list[dict]:
    """One overlay item → drawable layers: optional border box (behind) + the content."""
    bw = even(float(o["w"]) * W)
    if o.get("h") is not None:
        bh = even(float(o["h"]) * H)
    else:
        sw, sh = source_size(o["source"])
        bh = even(bw * sh / max(1, sw))
    r = int(round(float(o.get("radius") or 0) * scale))
    src = str(o["source"])
    kind = "color" if src.startswith("color:") else \
        "image" if Path(src).suffix.lower() in M.IMAGE_EXT else "video"
    layers = []
    b = o.get("border")
    if b and float(b.get("width") or 0) > 0:
        t = max(1, int(round(float(b["width"]) * scale)))
        layers.append({"kind": "color", "color": b.get("color", "white"), "w": bw + 2 * t, "h": bh + 2 * t,
                       "r": r + t if r else 0})
    layers.append({"kind": kind, "color": src[6:] if kind == "color" else None, "w": bw, "h": bh, "r": r})
    return layers


def rounded_mask(work: Path, w: int, h: int, r: int) -> str:
    name = f"mask_{w}x{h}_r{r}.png"
    if not (work / name).exists():
        from PIL import Image, ImageDraw

        im = Image.new("L", (w * 4, h * 4), 0)  # supersample for smooth corners
        ImageDraw.Draw(im).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], radius=r * 4, fill=255)
        im.resize((w, h), Image.LANCZOS).save(work / name)
    return name


def build_overlay(o: dict, L: dict, cv: str, n_in: int, inputs: list, graph: list,
                  W: int, H: int, fps: float, total: float, work: Path) -> tuple[int, str]:
    """Append inputs + filters drawing one overlay layer on top of `cv`. Returns (next input index, label)."""
    S = float(o["start"])
    E = min(float(o["end"]), total)
    dur = E - S
    if dur <= 0.01:
        return n_in, cv
    n = n_in
    w, h = L["w"], L["h"]
    if L["kind"] == "color":
        inputs += ["-f", "lavfi", "-i", f"color=c={color(L['color'])}:s={w}x{h}:r={fps}:d={fnum(dur)}"]
        chain = ["setpts=PTS-STARTPTS", "format=rgba"]
    else:
        src = str(M.resolve_media(o["source"]))
        if L["kind"] == "image":
            inputs += ["-loop", "1", "-framerate", fnum(fps), "-t", fnum(dur), "-i", src]
            chain = ["setpts=PTS-STARTPTS"]
        else:
            speed = float(o.get("speed") or 1)
            inputs += ["-ss", fnum(float(o.get("in") or 0)), "-t", fnum(dur * speed + 0.5), "-i", src]
            chain = [f"setpts=(PTS-STARTPTS)/{speed}", f"fps={fps}",
                     f"tpad=stop_mode=clone:stop_duration={fnum(dur)}"]
        if o.get("h") is None:
            chain.append(f"scale={w}:{h}")
        elif o.get("fit") == "contain":
            chain += [f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2", "format=rgba",
                      f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black@0"]
        else:
            chain.append(f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}")
        chain += ["setsar=1", "format=rgba"]
    lab = f"[ol{n}]"
    graph.append(f"[{n}:v]{','.join(chain)}{lab}")
    n_in += 1
    if L["r"] > 0:
        inputs += ["-loop", "1", "-framerate", fnum(fps), "-t", fnum(dur), "-i", rounded_mask(work, w, h, L["r"])]
        graph.append(f"[{n_in}:v]format=gray[olm{n}];{lab}[olm{n}]alphamerge[olr{n}]")
        lab = f"[olr{n}]"
        n_in += 1

    post = []
    op = float(o.get("opacity", 1))
    if op < 1:
        post.append(f"colorchannelmixer=aa={op}")
    rot = float(o.get("rotate") or 0)
    if rot:
        a = f"{rot}*PI/180"
        post.append(f"rotate={a}:c=none:ow=rotw({a}):oh=roth({a})")
    anim = o.get("animation", "none")
    ad = min(float(o.get("anim_duration") or 0.3), dur / 3)
    if anim == "fade":
        post += [f"fade=t=in:st=0:d={fnum(ad)}:alpha=1", f"fade=t=out:st={fnum(dur - ad)}:d={fnum(ad)}:alpha=1"]
    post.append(f"setpts=PTS+{fnum(S)}/TB")
    graph.append(f"{lab}{','.join(post)}[olf{n}]")

    xe, ye = f"{float(o['x']) * W:.1f}-w/2", f"{float(o['y']) * H:.1f}-h/2"
    if anim in SLIDE:
        dx, dy = SLIDE[anim]
        e = f"clip(min((t-{fnum(S)})/{fnum(ad)},({fnum(E)}-t)/{fnum(ad)}),0,1)"
        rest = f"pow(1-{e},2)"
        if dx:
            xe += f"+{dx * W:.1f}*{rest}"
        if dy and float(o.get("push") or 0) > 0:  # enter from the frame edge, in step with the push
            ye += f"{'-' if dy < 0 else '+'}({float(o['y']) * H:.1f}+h/2)*{rest}" if dy < 0 else                 f"+({(1 - float(o['y'])) * H:.1f}+h/2)*{rest}"
        elif dy:
            ye += f"+{dy * H:.1f}*{rest}"
    graph.append(f"{cv}[olf{n}]overlay=x='{xe}':y='{ye}':eof_action=pass"
                 f":enable='between(t,{fnum(S)},{fnum(E)})'[vov{n}]")
    return n_in, f"[vov{n}]"


# ------------------------------------------------------------------ main render

def render(project: str, preview: bool = False, out: str | None = None, log=print) -> Path:
    path = M.project_path(project)
    proj = M.normalize(M.load(path))
    errors, warnings = M.validate(proj)
    for w in warnings:
        log(f"  cảnh báo: {w}")
    if errors:
        raise M.TimelineError("Timeline lỗi:\n  - " + "\n  - ".join(errors))
    if not proj["video"]:
        raise M.TimelineError("Timeline chưa có clip nào")

    s = proj["settings"]
    scale = 0.5 if preview else 1.0
    W, H, fps = even(s["width"] * scale), even(s["height"] * scale), float(s["fps"])
    name = proj.get("name") or path.parent.name
    work = CACHE / "render" / path.parent.name / ("preview" if preview else "full")
    work.mkdir(parents=True, exist_ok=True)
    rows, total = M.layout(proj)

    t0 = time.time()
    segs = []
    for i, r in enumerate(rows, 1):
        log(f"  [{i}/{len(rows)}] clip {r['clip']['id']} ({r['dur']:.2f}s)")
        segs.append(render_segment(r, W, H, fps, s.get("background", "black"), preview, work))
    used = {p.name for p in segs}
    for old in work.glob("seg_*.mkv"):
        if old.name not in used:
            old.unlink(missing_ok=True)

    # ---- join segments: groups of hard cuts are concatenated, groups are chained with xfade
    groups: list[dict] = []
    for i, r in enumerate(rows):
        tr = r["clip"].get("transition")
        if i == 0 or not tr:
            if not groups:
                groups.append({"idx": [i], "tr": None})
            elif tr is None:
                groups[-1]["idx"].append(i)
            else:
                groups.append({"idx": [i], "tr": tr})
        else:
            groups.append({"idx": [i], "tr": tr})

    # normalise timebases: concat outputs AVTB, so give every input AVTB too (xfade requires a match)
    graph: list[str] = [f"[{i}:v]settb=AVTB,setpts=PTS-STARTPTS[sv{i}]" for i in range(len(segs))]
    labels = []
    for g, grp in enumerate(groups):
        idx = grp["idx"]
        dur = sum(rows[i]["dur"] for i in idx)
        if len(idx) == 1:
            labels.append((f"[sv{idx[0]}]", f"[{idx[0]}:a]", dur))
        else:
            ins = "".join(f"[sv{i}][{i}:a]" for i in idx)
            graph.append(f"{ins}concat=n={len(idx)}:v=1:a=1[gv{g}][ga{g}]")
            labels.append((f"[gv{g}]", f"[ga{g}]", dur))
    cv, ca, cdur = labels[0]
    for g in range(1, len(groups)):
        tv, ta, tdur = labels[g]
        first = groups[g]["idx"][0]
        d = rows[first]["overlap"]
        graph.append(f"{cv}{tv}xfade=transition={groups[g]['tr']['type']}:duration={fnum(d)}"
                     f":offset={fnum(cdur - d)}[xv{g}]")
        graph.append(f"{ca}{ta}acrossfade=d={fnum(d)}[xa{g}]")
        cv, ca, cdur = f"[xv{g}]", f"[xa{g}]", cdur + tdur - d

    # ---- colour grade of the main track (overlays are drawn on top, ungraded)
    vpre = []
    if (e := eq_filter(s.get("color"))):
        vpre.append(e)
    lut = (s.get("color") or {}).get("lut")
    if lut:
        lut_src = M.resolve_media(lut)
        shutil.copyfile(lut_src, work / f"lut{lut_src.suffix.lower()}")
        vpre.append(f"lut3d=file=lut{lut_src.suffix.lower()}")
    if vpre:
        graph.append(f"{cv}{','.join(vpre)}[vgrade]")
        cv = "[vgrade]"

    # ---- audio: main + music/sfx
    inputs = [arg for p in segs for arg in ("-i", str(p))]
    mix = [ca]
    for j, a in enumerate(proj["audio"]):
        k = len(segs) + j
        src = M.resolve_media(a["source"])
        if a.get("loop"):
            inputs += ["-stream_loop", "-1"]
        inputs += ["-i", str(src)]
        start = float(a["start"])
        end = float(a["end"]) if a.get("end") is not None else total
        length = max(0.05, min(end, total) - start)
        if not a.get("loop"):
            length = min(length, max(0.05, probe(src).duration - float(a.get("in", 0))))
        af = [f"atrim=start={fnum(float(a.get('in', 0)))}:duration={fnum(length)}", "asetpts=PTS-STARTPTS",
              "aresample=48000", "aformat=channel_layouts=stereo", f"volume={float(a.get('volume', 1))}"]
        if float(a.get("fade_in") or 0) > 0:
            af.append(f"afade=t=in:st=0:d={fnum(float(a['fade_in']))}")
        if float(a.get("fade_out") or 0) > 0:
            fo = float(a["fade_out"])
            af.append(f"afade=t=out:st={fnum(max(0, length - fo))}:d={fnum(fo)}")
        ms = int(round(start * 1000))
        if ms > 0:
            af.append(f"adelay=delays={ms}:all=1")
        graph.append(f"[{k}:a]{','.join(af)}[m{j}]")
        mix.append(f"[m{j}]")
    apost = []
    if len(mix) > 1:
        graph.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0[amx]")
        ca = "[amx]"
    if float(s.get("fade_in") or 0) > 0:
        apost.append(f"afade=t=in:st=0:d={fnum(float(s['fade_in']))}")
    if float(s.get("fade_out") or 0) > 0:
        fo = float(s["fade_out"])
        apost.append(f"afade=t=out:st={fnum(max(0, total - fo))}:d={fnum(fo)}")
    graph.append(f"{ca}{','.join(apost) or 'anull'}[aout]")

    # ---- push: shift the main track down while a pushing overlay (e.g. top illustration) is on screen
    push = push_expr(proj, H, total)
    if push:
        inputs += ["-f", "lavfi", "-i", f"color=c={color(s.get('background', 'black'))}:s={W}x{H}:r={fps}:d={fnum(total)}"]
        graph.append(f"[{len(segs) + len(proj['audio'])}:v]setpts=PTS-STARTPTS[pbg];"
                     f"[pbg]{cv}overlay=x=0:y='{push}':eval=frame:shortest=1[vpush]")
        cv = "[vpush]"

    # ---- overlays (images / videos / colour boxes), in list order = layer order
    n_in = len(segs) + len(proj["audio"]) + (1 if push else 0)
    for o in proj["overlay"]:
        for layer in overlay_layers(o, W, H, scale):
            n_in, cv = build_overlay(o, layer, cv, n_in, inputs, graph, W, H, fps, total, work)

    # ---- video post: fades, text
    vpost = []
    if float(s.get("fade_in") or 0) > 0:
        vpost.append(f"fade=t=in:st=0:d={fnum(float(s['fade_in']))}")
    if float(s.get("fade_out") or 0) > 0:
        fo = float(s["fade_out"])
        vpost.append(f"fade=t=out:st={fnum(max(0, total - fo))}:d={fnum(fo)}")
    vpost += text_filters(proj, scale, W, H, work, push)
    vpost.append("format=yuv420p")
    graph.append(f"{cv}{','.join(vpost)}[vout]")

    graph_file = work / "graph.txt"
    graph_file.write_text(";\n".join(graph), encoding="utf-8")
    gflag = ["-/filter_complex", graph_file.name] if ffmpeg_version() >= (7, 0) else \
        ["-filter_complex_script", graph_file.name]

    OUTPUT.mkdir(parents=True, exist_ok=True)
    out_path = Path(out) if out else OUTPUT / (f"{name}_preview.mp4" if preview else f"{name}.mp4")
    out_path = out_path.resolve()
    tmp = out_path.with_name(out_path.stem + ".part.mp4")
    log(f"  ghép {len(segs)} clip, {len(proj['overlay'])} overlay, {len(proj['text'])} text, {len(proj['audio'])} audio → {out_path.name}")
    run(inputs + gflag + [
        "-map", "[vout]", "-map", "[aout]", "-t", fnum(total),
        "-c:v", "libx264", "-preset", "ultrafast" if preview else "medium",
        "-crf", "28" if preview else "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(tmp)], cwd=work)
    tmp.replace(out_path)
    log(f"Xong: {out_path}  ({total:.2f}s, {W}x{H}, {time.time() - t0:.1f}s render)")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Render project.json thành video")
    ap.add_argument("project", help="tên project (projects/<tên>) hoặc đường dẫn project.json")
    ap.add_argument("--preview", action="store_true", help="render nhanh, độ phân giải 50%%")
    ap.add_argument("--out", help="đường dẫn file output (.mp4)")
    a = ap.parse_args()
    try:
        render(a.project, a.preview, a.out)
    except (M.TimelineError, FFmpegError, FileNotFoundError) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
