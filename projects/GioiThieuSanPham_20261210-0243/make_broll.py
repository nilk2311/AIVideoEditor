"""Ghép B-roll minh họa 'R&D + sản phẩm' (1080x730) từ các cảnh ngắn trong rawtest01 → Assets/."""
import subprocess
import sys

sys.path.insert(0, r"E:\Claude\AIVideoEditor\tools")
from aive.ffmpeg import ffmpeg_bin  # noqa: E402

SRC = r"E:\Claude\AIVideoEditor\RawVideos\rawtest01.mp4"
OUT = r"E:\Claude\AIVideoEditor\Assets\broll_rd_laem.mp4"
W, H, FPS = 1080, 730, 30
mi = f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1"
# A: bàn thí nghiệm 37.15-37.95 (0.8s) chậm 0.4 → 2.0s, cắt bỏ mép trái (người dẫn sắp bước vào)
a = (f"[0:v]trim=37.15:37.95,setpts=(PTS-STARTPTS)/0.4,crop=660:446:60:640,scale={W}:{H},{mi},"
     f"trim=0:2.0,setpts=PTS-STARTPTS[a]")
# B: chai dầu gội + dầu xả 57.2-57.85 (0.65s) chậm 0.4 → 1.6s, lia dần xuống nhãn
b = (f"[0:v]trim=57.2:57.85,setpts=(PTS-STARTPTS)/0.4,crop=720:487:0:'560+40*t/1.6',scale={W}:{H},{mi},"
     f"trim=0:1.6,setpts=PTS-STARTPTS[b]")
# C: ảnh tĩnh sản phẩm (57.6) zoom chậm 2.4s
c = (f"[0:v]trim=57.3:57.35,setpts=PTS-STARTPTS,crop=720:487:0:600,scale={W * 2}:{H * 2},"
     f"zoompan=z='1+0.0018*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(2.4 * FPS)}:s={W}x{H}:fps={FPS},"
     f"trim=0:2.4,setpts=PTS-STARTPTS[c]")
graph = f"{a};{b};{c};[a][b][c]concat=n=3:v=1:a=0,format=yuv420p[v]"
cmd = [ffmpeg_bin(), "-y", "-v", "error", "-i", SRC, "-filter_complex", graph, "-map", "[v]", "-r", str(FPS),
       "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-an", OUT]
subprocess.run(cmd, check=True)
print(OUT)
