import os
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

FONT_CANDIDATES = [os.environ.get("GLOW_EDIT_TEST_FONT", ""), "C:/Windows/Fonts/arial.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"]


@pytest.fixture(scope="session")
def font():
    for c in FONT_CANDIDATES:
        if c and Path(c).is_file():
            return Path(c)
    pytest.skip("no .ttf found; set GLOW_EDIT_TEST_FONT")


needs_ffmpeg = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not on PATH")
