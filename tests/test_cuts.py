import pytest

from conftest import needs_ffmpeg
from glow_edit import glow, synth


def test_find_cuts_on_synthetic_frames():
    fps = 24
    got = glow.find_cuts(synth.frames(320, 180, fps, 1.0))
    assert got == synth.cut_indices(fps, 1.0)


def test_no_false_cut_on_fast_motion():
    import numpy as np
    base = [np.full((180, 320, 3), 60, np.uint8) for _ in range(10)]
    for i, f in enumerate(base):
        f[:, i * 30:i * 30 + 60] = 230                         # a bright bar sweeping across the frame
    assert glow.find_cuts(base) == []


@needs_ffmpeg
def test_find_cuts_after_h264_roundtrip(tmp_path):
    import subprocess
    import numpy as np
    clip = tmp_path / "c.mp4"
    synth.write_clip(str(clip), 640, 360, 24, 1.0)
    w, h = 640, 360
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(clip), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    assert glow.find_cuts(frames) == synth.cut_indices(24, 1.0)


@needs_ffmpeg
def test_glow_cli_end_to_end(tmp_path):
    from glow_edit.cli import main
    clip, out = tmp_path / "c.mp4", tmp_path / "o.mp4"
    synth.write_clip(str(clip), 320, 180, 24, 0.5)
    assert main(["glow", str(clip), str(out), "--dur", "1.5", "--keep", "red,blue"]) == 0
    assert glow.probe(str(out))[:2] == (320, 180)
