"""Measures glow-edit on this machine and writes analysis/results.json.   python analysis/bench.py"""
from __future__ import annotations

import json
import os
import platform
import re
import statistics as st
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from glow_edit import glow, synth  # noqa: E402

W, H, FPS = 1920, 1080, 24


def med_ms(fn, n=15, warm=3):
    for _ in range(warm):
        fn()
    ts = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t) * 1000)
    return round(st.median(ts), 1), round(min(ts), 1), round(max(ts), 1)


def decode(path, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def main():
    res = {"machine": {"cpu": os.environ.get("PROCESSOR_IDENTIFIER", platform.processor()), "threads": os.cpu_count(),
                       "os": platform.platform(), "python": platform.python_version(), "opencv": cv2.__version__,
                       "numpy": np.__version__, "date": time.strftime("%Y-%m-%d")}}
    tmp = tempfile.mkdtemp()
    clip = os.path.join(tmp, "c1080.mp4")
    synth.write_clip(clip, W, H, FPS, 1.0)            # 3 shots x 1 s = 72 frames, 2 planted cuts
    frame = next(iter(synth.frames(W, H, FPS, 1.0)))

    # 1) per-stage time on one 1080p frame
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    stages = {"thumbnail (cut check)": med_ms(lambda: glow.thumb(frame)),
              "keep mask": med_ms(lambda: glow.keep_mask(hsv, ["red", "blue"])),
              "grade without bloom": med_ms(lambda: glow.grade(frame, ["red", "blue"], glow=False)),
              "grade full (bloom + outline)": med_ms(lambda: glow.grade(frame, ["red", "blue"])),
              "zoom punch": med_ms(lambda: glow.zoom(frame, 1.08))}
    res["stage_ms_1080p"] = {k: {"median": v[0], "min": v[1], "max": v[2]} for k, v in stages.items()}

    # 2) end to end fps at 1080p: ffmpeg decode -> grade -> zoom/flash -> x264 encode
    fps_runs = []
    for i in range(3):
        out = os.path.join(tmp, f"o{i}.mp4")
        t = time.perf_counter()
        n = glow.run(clip, out, 0, 10, ["red", "blue"])
        fps_runs.append(round(n / (time.perf_counter() - t), 2))
    res["e2e_1080p"] = {"frames": n, "fps_runs": fps_runs, "fps_median": st.median(fps_runs)}

    # 3) cut detection, planted vs found, on real H.264 decodes (3 resolutions of shot length)
    cuts = []
    for sec, (w, h) in [(0.5, (1280, 720)), (1.0, (1920, 1080)), (2.0, (1280, 720)), (3.0, (640, 360))]:
        p = os.path.join(tmp, f"s{sec}.mp4")
        synth.write_clip(p, w, h, FPS, sec)
        found = glow.find_cuts(decode(p, w, h))
        planted = synth.cut_indices(FPS, sec)
        cuts.append({"shot_seconds": sec, "size": f"{w}x{h}", "planted": planted, "found": found,
                     "missed": len(set(planted) - set(found)), "false": len(set(found) - set(planted))})
    res["cuts"] = cuts
    res["cuts_total"] = {"planted": sum(len(c["planted"]) for c in cuts), "found_correct": sum(len(c["planted"]) - c["missed"] for c in cuts),
                         "false_positives": sum(c["false"] for c in cuts)}
    fr = decode(clip, W, H)
    th = [glow.thumb(f) for f in fr]
    res["diff_trace_1080p"] = {"threshold": glow.CUT_DIFF, "planted": synth.cut_indices(FPS, 1.0),
                               "scores": [round(float(np.abs(th[i] - th[i - 1]).mean()), 4) for i in range(1, len(th))]}

    # 4) bloom profile: luminance added by the bloom vs distance from a kept-colour box (grey scene, blue box)
    f = np.full((H, W, 3), 90, np.uint8)
    f[480:600, 200:360] = (230, 60, 20)
    lum = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    d = lum(glow.grade(f, ["blue"])) - lum(glow.grade(f, ["blue"], glow=False))
    dist = list(range(0, 400, 20))
    res["bloom_profile"] = {"distance_px": dist, "gain_levels": [round(float(d[520:560, 360 + x + 1].mean()), 2) for x in dist],
                            "far_gain_max_abs": round(float(np.abs(d[:, 1000:]).max()), 3)}

    # 5) ASS escaping cases: structural checks and real libass renders
    for label, pat in [("structural", "test_ass_is_structurally_safe"), ("rendered", "test_hostile_text_renders_literally")]:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-k", pat, str(ROOT / "tests")], capture_output=True, text=True,
                           cwd=ROOT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        m = re.search(r"(\d+) passed", r.stdout)
        k = re.search(r"(\d+) failed", r.stdout)
        sk = re.search(r"(\d+) skipped", r.stdout)
        res.setdefault("escaping", {})[label] = {"passed": int(m.group(1)) if m else 0, "failed": int(k.group(1)) if k else 0,
                                                 "skipped": int(sk.group(1)) if sk else 0}
    (ROOT / "analysis" / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("diff_trace_1080p", "bloom_profile")}, indent=1))


if __name__ == "__main__":
    main()
