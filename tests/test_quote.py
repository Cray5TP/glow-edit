import re
import subprocess

import cv2
import numpy as np
import pytest

from conftest import needs_ffmpeg
from glow_edit import quote
from hostile import HOSTILE


def _dialogue_texts(ass):
    return [ln.split(",,0,0,0,,", 1)[1] for ln in ass.splitlines() if ln.startswith("Dialogue:")]


@pytest.mark.parametrize("text,lines", HOSTILE)
def test_ass_is_structurally_safe(text, lines):
    ass = quote.build_ass([{"start": 0, "end": 1, "text": text}], 640, 360)
    rows = [ln for ln in ass.splitlines() if ln.startswith("Dialogue:")]
    assert len(rows) == 3, "text must not be able to add event lines"
    for body in _dialogue_texts(ass):
        assert "\r" not in body
        user = body.split("}", 1)[1]                       # after our own override block
        assert "{" not in re.sub(r"\\\{", "", user) and "}" not in re.sub(r"\\\}", "", user)
        stripped = user.replace("\\\u200b", "").replace("\\{", "").replace("\\}", "")
        assert stripped.count("\\") == lines - 1 and stripped.count("\\N") == lines - 1   # only our own line breaks
        assert not re.search(r"[\x00-\x08\x0b-\x1f\x7f]", user)
    # [Events] section still ends with only Dialogue rows
    assert all(ln.startswith("Dialogue:") for ln in ass.split("[Events]\n", 1)[1].splitlines()[1:])


def test_bad_input_is_rejected():
    for bad in ({"start": 2, "end": 1, "text": "a"}, {"start": 0, "end": 1, "text": "a", "tone": "neon"}):
        with pytest.raises(ValueError):
            quote.quote_lines(bad, 1080, 1920)


def test_line_format_and_colour_order():
    lines = quote.quote_lines({"start": 61.5, "end": 63, "text": "a\nb", "tone": "cyan", "x": 0.25, "y": 0.75}, 1920, 1080)
    assert len(lines) == 3 and all(",0:01:01.50,0:01:03.00,quote," in ln for ln in lines)
    assert "\\pos(480,810)" in lines[0] and "\\fs70" in lines[0] and lines[2].endswith("a\\Nb")
    assert quote._ass_color("#22C8F0") == "&HF0C822&" and "\\3c&HF0C822&" in lines[1]
    assert "\\t(0,90" in quote.quote_lines({"start": 0, "end": 1, "text": "a", "pop": True}, 1080, 1920)[0]


def _render_ink(font, text, tmp_path, size=2.5):
    """Burn one caption on a black 640x360 frame and return the ink bounding box (x0, x1, y0, y1)."""
    src, out = tmp_path / "b.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=640x360:d=1:r=10",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(src)], check=True)
    quote.burn(src, [{"start": 0, "end": 1, "text": text, "size": size, "tone": "gold"}], out, font)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    g = np.frombuffer(raw, np.uint8).reshape(360, 640)
    ys, xs = np.where(g > 90)
    return (xs.min(), xs.max(), ys.min(), ys.max()) if len(xs) else None


@needs_ffmpeg
@pytest.mark.parametrize("text,lines", HOSTILE)
def test_hostile_text_renders_literally(font, tmp_path, text, lines):
    ref = _render_ink(font, "Hg", tmp_path)
    box = _render_ink(font, text, tmp_path)
    assert box is not None, "caption disappeared"
    ref_h = ref[3] - ref[2]
    h = box[3] - box[2]
    # text cannot move the caption (an injected \pos would) and cannot change the line count
    assert abs((box[0] + box[1]) / 2 - 320) < 45 or box[1] - box[0] > 500
    assert abs((box[2] + box[3]) / 2 - 180) < 45, box
    assert (h < 1.7 * ref_h) if lines == 1 else (h > 1.6 * ref_h), (h, ref_h)


@needs_ffmpeg
def test_font_family_and_burn_with_font(font, tmp_path):
    assert quote.font_family(font)
    assert _render_ink(font, "ok", tmp_path) is not None


@needs_ffmpeg
def test_quote_cli_end_to_end(font, tmp_path):
    import json
    from glow_edit import synth
    from glow_edit.cli import main
    clip, out, q = tmp_path / "c.mp4", tmp_path / "o.mp4", tmp_path / "q.json"
    synth.write_clip(str(clip), 320, 180, 24, 0.5)
    q.write_text(json.dumps([{"start": 0.1, "end": 1.0, "text": "{\\an7}hi: \"x\"", "tone": "mint"}]), encoding="utf-8")
    assert main(["quote", str(clip), str(out), "--quotes", str(q), "--font", str(font)]) == 0
    assert out.stat().st_size > 1000
