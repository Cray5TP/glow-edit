"""Builds the demo images and the demo GIF from the synthetic clip. Needs a font path for the captions:
   python make_frames.py --font /path/to/BrushFont.ttf   (the demo used East Sea Dokdo, SIL OFL, downloaded, not committed)"""
import argparse, pathlib, subprocess, sys, tempfile
import cv2, numpy as np

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent.parent))
from glow_edit import glow, quote, synth  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--font", required=True); a = ap.parse_args()
W, H = 1280, 720
f = list(synth.frames(W, H, 24, 2.0))[40]                      # a frame in shot 1
split = f.copy(); g = glow.grade(f, ["red", "blue"])
split[:, W // 2:] = g[:, W // 2:]; cv2.line(split, (W // 2, 0), (W // 2, H), (255, 255, 255), 2)
cv2.imwrite(str(HERE / "split.png"), split)
cv2.imwrite(str(HERE / "look_orig.png"), f)
for name, keep in [("red", ["red"]), ("blue", ["blue"]), ("redblue", ["red", "blue"]), ("green", ["green"]), ("all", ["red", "blue", "green"])]:
    cv2.imwrite(str(HERE / f"look_{name}.png"), glow.grade(f, keep))

# demo GIF: original | glow + captions, 3 shots (2 planted cuts)
tmp = pathlib.Path(tempfile.mkdtemp())
src, g1, g2, out = tmp / "s.mp4", tmp / "g.mp4", tmp / "q.mp4", HERE.parent / "demo.gif"
synth.write_clip(str(src), W, H, 24, 2.0)
glow.run(str(src), str(g1), 0, 6, ["red", "blue"])
quotes = [{"start": 0.5, "end": 1.9, "text": "I promise.", "tone": "gold", "pop": True},
          {"start": 2.3, "end": 3.9, "text": "This is my answer", "tone": "red", "y": 0.42},
          {"start": 4.3, "end": 5.8, "text": "Two\nlines work too", "tone": "cyan", "x": 0.4, "y": 0.6}]
quote.burn(g1, quotes, g2, pathlib.Path(a.font))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-i", str(g2), "-filter_complex",
                "[0:v]scale=480:270,fps=15[a];[1:v]scale=480:270,fps=15[b];[a][b]hstack,split[x][y];[x]palettegen=max_colors=160:stats_mode=diff[p];[y][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle",
                "-t", "6", "-loop", "0", str(out)], check=True)
print("wrote", out, out.stat().st_size // 1024, "KB")
