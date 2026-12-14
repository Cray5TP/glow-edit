"""Synthetic test clip drawn in code (moving coloured shapes on three backgrounds). No real footage involved.

Cuts are planted where the background changes: the frame indices are returned so tests can compare.
"""
from __future__ import annotations

import subprocess

import cv2
import numpy as np

# (top colour, bottom colour) BGR per shot: dark / bright / dark again, so every cut is a big brightness jump
SHOTS = [((40, 38, 36), (70, 60, 52)), ((200, 205, 215), (150, 160, 175)), ((60, 40, 50), (30, 20, 25))]


def background(w: int, h: int, top, bottom) -> np.ndarray:
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    col = np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t
    return np.repeat(col, w, axis=1).astype(np.uint8)


def frames(w: int = 1280, h: int = 720, fps: int = 24, seconds_per_shot: float = 2.0):
    """Yield BGR frames; returns nothing else. Planted cut frame indices: cut_indices()."""
    per = int(seconds_per_shot * fps)
    for s, (top, bottom) in enumerate(SHOTS):
        base = background(w, h, top, bottom)
        for i in range(per):
            f = base.copy()
            p = i / per
            cv2.rectangle(f, (int(w * 0.05), int(h * 0.78)), (int(w * 0.95), int(h * 0.82)), (120, 120, 120), -1)  # grey floor
            cv2.circle(f, (int(w * (0.15 + 0.7 * p)), int(h * (0.35 + 0.15 * np.sin(p * 9)))), h // 7, (40, 40, 235), -1)   # red
            cv2.rectangle(f, (int(w * (0.80 - 0.6 * p)), int(h * 0.50)), (int(w * (0.80 - 0.6 * p)) + w // 7, int(h * 0.50) + h // 5),
                          (235, 90, 20), -1)                                                                           # blue
            cv2.circle(f, (int(w * (0.3 + 0.3 * p)), int(h * 0.68)), h // 12, (60, 200, 60), -1)                      # green
            cv2.circle(f, (int(w * 0.5), int(h * 0.22)), h // 10, (110, 110, 110), -1)                                 # grey ball
            yield f


def cut_indices(fps: int = 24, seconds_per_shot: float = 2.0) -> list[int]:
    per = int(seconds_per_shot * fps)
    return [per * k for k in range(1, len(SHOTS))]


def write_clip(path: str, w: int = 1280, h: int = 720, fps: int = 24, seconds_per_shot: float = 2.0) -> int:
    """Encode the synthetic clip to path (H.264, with a quiet 220 Hz tone so audio copy paths are exercised). Returns frame count."""
    dur = seconds_per_shot * len(SHOTS)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps),
                          "-i", "-", "-f", "lavfi", "-i", f"sine=frequency=220:sample_rate=44100:duration={dur}",
                          "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-shortest", path],
                         stdin=subprocess.PIPE)
    n = 0
    for f in frames(w, h, fps, seconds_per_shot):
        p.stdin.write(f.tobytes())
        n += 1
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")
    return n
