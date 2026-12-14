from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from . import __version__, glow, quote, synth


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="glow-edit", description=__doc__ or "Neon glow edit and glowing captions with numpy, OpenCV and ffmpeg.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("glow", help="grey background, neon colours, bloom, zoom+flash on cuts")
    g.add_argument("src")
    g.add_argument("dst")
    g.add_argument("--start", type=float, default=0.0, help="seconds to skip")
    g.add_argument("--dur", type=float, default=8.0, help="seconds to process")
    g.add_argument("--keep", default="blue,red", help="colours to keep: " + ",".join(glow.HUES))
    g.add_argument("--pull", type=float, default=glow.PULL, help="hue pull toward neon, 0 = keep original hues")
    g.add_argument("--fps60", action="store_true", help="interpolate to 60 fps (slow)")
    g.add_argument("--size", help="e.g. 1920x1080 (centre crop to fit)")

    q = sub.add_parser("quote", help="burn glowing captions from a JSON file")
    q.add_argument("src")
    q.add_argument("dst")
    q.add_argument("--quotes", help="JSON file, see examples/quotes.json")
    q.add_argument("--demo", action="store_true", help="use six built-in sample captions instead of --quotes")
    q.add_argument("--font", help="path to a .ttf/.otf (not bundled); default is the system font 'Arial'")

    d = sub.add_parser("demo-clip", help="write a synthetic test clip (moving shapes, 2 planted cuts)")
    d.add_argument("dst")
    d.add_argument("--size", default="1280x720")
    d.add_argument("--fps", type=int, default=24)
    d.add_argument("--shot-seconds", type=float, default=2.0)

    a = p.parse_args(argv)
    if a.cmd == "glow":
        bad = [k for k in a.keep.split(",") if k not in glow.HUES]
        if bad:
            sys.exit(f"unknown colour: {bad}. available: {', '.join(glow.HUES)}")
        t = time.time()
        n = glow.run(a.src, a.dst, a.start, a.dur, a.keep.split(","), a.fps60, a.size, a.pull)
        s = time.time() - t
        print(f"{n} frames -> {a.dst} ({n / s:.1f} fps)")
    elif a.cmd == "quote":
        if bool(a.quotes) == a.demo:
            sys.exit("pass exactly one of --quotes FILE or --demo")
        quotes = quote.demo_quotes() if a.demo else json.loads(Path(a.quotes).read_text(encoding="utf-8-sig"))
        quote.burn(Path(a.src), quotes, Path(a.dst), Path(a.font) if a.font else None)
        print(f"{len(quotes)} captions -> {a.dst}")
    else:
        w, h = (int(x) for x in a.size.split("x"))
        n = synth.write_clip(a.dst, w, h, a.fps, a.shot_seconds)
        print(f"{n} frames -> {a.dst}; cuts at frames {synth.cut_indices(a.fps, a.shot_seconds)}")
    return 0
