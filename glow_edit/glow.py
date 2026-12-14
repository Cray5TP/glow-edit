"""Glow edit: the background goes black-and-white, the colours you pick stay and get pushed toward neon.

Picked colours get a saturation boost, a small hue pull toward a neon target, a triple bloom (screen blend)
and a glowing outline. On every detected cut the frame gets a short zoom punch plus a white flash.
"""
from __future__ import annotations

import subprocess
import sys

import cv2
import numpy as np

# colour name -> (hue ranges in degrees, neon hue to pull toward). OpenCV hue is 0-180, so we double it.
HUES = {
    "red": ([(335, 360), (0, 22)], 328),      # red -> hot pink
    "pink": ([(290, 335)], 318),
    "purple": ([(250, 290)], 272),
    "blue": ([(195, 250)], 205),              # blue -> sky neon
    "cyan": ([(160, 195)], 182),
    "green": ([(80, 160)], 150),
    "yellow": ([(40, 80)], 52),
    "orange": ([(22, 40)], 28),
}
SAT_MIN, VAL_MIN = 0.30, 0.22     # paler/darker pixels are never kept, so grey walls and shadows do not turn blotchy
PULL = 0.55                       # hue pull toward the neon target (0 = original hue, 1 = one flat hue)
GLOW = ((5, 0.70), (16, 0.65), (42, 0.50))   # (blur sigma, strength): close halo, mid halo, wide haze
EDGE_GAIN = 0.9                   # strength of the glowing outline
CUT_DIFF = 0.22                   # mean abs difference of 64x36 grey thumbnails above which we call it a cut (0-1)
PUNCH, PUNCH_SEC, FLASH = 0.10, 0.28, 0.35   # zoom punch 10% settling over 0.28 s, white flash strength
DRIFT = 0.06                      # slow zoom inside a shot (6% over 3 s)
BG_DIM = 0.80                     # brightness of the grey background (1 = unchanged); bright backgrounds hide the bloom


def probe(path: str) -> tuple[int, int, float]:
    """Width, height, fps of the first video stream (ffprobe)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.strip().split(",")
    num, den = out[2].split("/")
    return int(out[0]), int(out[1]), float(num) / float(den)


def keep_mask(hsv: np.ndarray, keep: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Soft mask (0-1) of pixels to keep, and a per-pixel map of the hue to pull toward."""
    h = hsv[..., 0].astype(np.float32) * 2
    s, v = hsv[..., 1] / 255.0, hsv[..., 2] / 255.0
    mask = np.zeros(h.shape, np.float32)
    target = h.copy()
    for name in keep:
        ranges, neon = HUES[name]
        hit = np.zeros(h.shape, bool)
        for lo, hi in ranges:
            hit |= (h >= lo) & (h < hi)
        mask[hit] = 1.0
        target[hit] = neon
    mask *= np.clip((s - SAT_MIN) / 0.15, 0, 1) * np.clip((v - VAL_MIN) / 0.15, 0, 1)
    return cv2.GaussianBlur(mask, (0, 0), 2.2), target


def _blur(img: np.ndarray, sigma: float) -> np.ndarray:
    """Wide blurs run on a 4x smaller copy: about 5x faster at 1080p with no visible difference."""
    if sigma < 8:
        return cv2.GaussianBlur(img, (0, 0), sigma)
    h, w = img.shape[:2]
    small = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(small, (0, 0), sigma / 4), (w, h), interpolation=cv2.INTER_LINEAR)


def grade(frame: np.ndarray, keep: list[str], pull: float = PULL, glow: bool = True) -> np.ndarray:
    """One frame: grey background + neon colours + bloom + outline glow. BGR uint8 in and out.
    pull=0 keeps the original hues (use it when colour accuracy matters, e.g. food). glow=False skips bloom and outline."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask, target = keep_mask(hsv, keep)
    h = hsv[..., 0].astype(np.float32) * 2
    d = ((target - h + 180) % 360) - 180              # shortest signed hue distance
    neon = hsv.astype(np.float32)
    neon[..., 0] = ((h + d * pull) % 360) / 2
    neon[..., 1] = np.clip(neon[..., 1] * 1.55 + 25, 0, 255)
    neon[..., 2] = np.clip(neon[..., 2] * 1.12 + 8, 0, 255)
    color = cv2.cvtColor(neon.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32) / 255
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    g = np.clip((g - 0.5) * 1.15 + 0.5, 0, 1) ** 1.25 * BG_DIM   # more contrast, darker: neon floats above it
    gray = np.dstack([g * 1.04, g * 0.99, g * 0.97])  # very slightly cool (BGR)
    m = mask[..., None]
    out = gray * (1 - m) + color * m
    if glow:
        lit = color * m
        for sigma, gain in GLOW:                      # screen blend: bright areas do not clip
            out = 1 - (1 - out) * (1 - np.clip(_blur(lit, sigma) * gain, 0, 1))
        near = _blur(mask, 14)                        # outlines glow only near kept colours
        edges = cv2.Canny((g * 255).astype(np.uint8), 60, 150).astype(np.float32) / 255
        edges = cv2.GaussianBlur(edges, (0, 0), 1.3)[..., None] * np.clip(near * 2.2, 0, 1)[..., None]
        tint = _blur(lit, 16)
        tint /= tint.max(axis=2, keepdims=True) + 1e-4
        out = 1 - (1 - out) * (1 - np.clip(edges * tint * EDGE_GAIN, 0, 1))
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


def zoom(frame: np.ndarray, z: float) -> np.ndarray:
    """Centre crop by factor z, scaled back to the original size."""
    if z <= 1.0005:
        return frame
    h, w = frame.shape[:2]
    cw, ch = int(w / z), int(h / z)
    x, y = (w - cw) // 2, (h - ch) // 2
    return cv2.resize(frame[y:y + ch, x:x + cw], (w, h), interpolation=cv2.INTER_LINEAR)


def thumb(frame: np.ndarray) -> np.ndarray:
    """64x36 grey thumbnail (0-1) used for cut detection."""
    return cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (64, 36)).astype(np.float32) / 255


def is_cut(prev: np.ndarray, cur: np.ndarray) -> bool:
    return float(np.abs(cur - prev).mean()) > CUT_DIFF


def find_cuts(frames) -> list[int]:
    """Indices of frames that start a new shot."""
    cuts, prev = [], None
    for i, f in enumerate(frames):
        t = thumb(f)
        if prev is not None and is_cut(prev, t):
            cuts.append(i)
        prev = t
    return cuts


def run(src: str, dst: str, start: float, dur: float, keep: list[str], fps60: bool = False,
        size: str | None = None, pull: float = PULL) -> int:
    """Grade src (a time range) into dst. Audio is copied from the source. Returns the frame count."""
    w, h, fps = probe(src)
    if size:
        w, h = (int(x) for x in size.split("x"))
    scale = ["-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"] if size else []
    read = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", src, *scale,
                             "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    post = ["-vf", "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"] if fps60 else []
    write = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                              "-r", f"{fps:.5f}", "-i", "-", "-ss", str(start), "-t", str(dur), "-i", src,
                              "-map", "0:v", "-map", "1:a?", *post, "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                              "-c:a", "aac", "-b:a", "192k", "-shortest", dst], stdin=subprocess.PIPE)
    assert read.stdout and write.stdin
    prev, since, n = None, 1e9, 0
    while True:
        raw = read.stdout.read(w * h * 3)
        if len(raw) < w * h * 3:
            break
        frame = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
        t = thumb(frame)
        if prev is not None and is_cut(prev, t):
            since = 0.0
        prev = t
        out = grade(frame, keep, pull)
        k = max(0.0, 1 - since / PUNCH_SEC) ** 2 if since < PUNCH_SEC else 0.0
        out = zoom(out, 1 + PUNCH * k + DRIFT * min(since if since < 1e8 else n / fps, 3.0) / 3.0)
        if k > 0:
            out = cv2.addWeighted(out, 1.0, np.full_like(out, 255), FLASH * k, 0)
        write.stdin.write(out.tobytes())
        since += 1 / fps
        n += 1
    write.stdin.close()
    write.wait()
    read.wait()
    if write.returncode:
        sys.exit(f"ffmpeg write failed ({write.returncode})")
    return n
