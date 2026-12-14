"""Glowing brush-style quote captions, burned in through a generated ASS file.

The caption text never goes into the ffmpeg filter string: it is escaped into a temporary .ass file and ffmpeg
only gets the relative file name. quotes.json is a list of
  {"start": 1.0, "end": 2.7, "text": "I promise.", "x": 0.5, "y": 0.5, "tone": "gold", "size": 1.0, "pop": false}
start/end in seconds, x/y as screen fractions (centre of the text), tone from TONES, size multiplier,
pop = start 15% bigger and settle back.
"""
from __future__ import annotations

import re
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

DEFAULT_FONT = "Arial"   # used when no --font is given: whatever the system font lookup finds under this name
BASE_SIZE = 0.065        # font size = short side of the frame x this (about 70 px at 1080 wide)
CORE = "#FFFDF4"         # text colour: white with a touch of warm yellow
# tone -> (glow/outline colour, hard outline width, glow outline width); widths are px at font size 70
TONES = {
    "gold": ("#E8B41C", 5.0, 10.0),
    "red": ("#E8202A", 2.0, 7.0),      # thin outline, wide glow
    "cyan": ("#22C8F0", 4.0, 10.0),
    "pink": ("#FF4FA3", 4.0, 10.0),
    "mint": ("#35D79A", 4.0, 10.0),
    "violet": ("#9A6BFF", 4.0, 10.0),
}
POP_MS = 90  # pop: 115% -> 100% over this time


def escape_ass(text: str) -> str:
    """Make arbitrary text safe inside an ASS dialogue line.
    Braces would open override blocks and a backslash can start \\N, \\h and friends, so: braces get a backslash,
    a backslash gets a zero-width space after it, line breaks become \\N and other control characters are dropped.
    (Checked against libass: the text renders literally and cannot move, restyle or split the caption.)"""
    out = []
    for ch in text.replace("\r\n", "\n").replace("\r", "\n"):
        if ch == "\\":
            out.append("\\\u200b")
        elif ch in "{}":
            out.append("\\" + ch)
        elif ch == "\n":
            out.append("\\N")
        elif ch == "\t":
            out.append(" ")
        elif ord(ch) < 32 or ord(ch) == 127:
            continue
        else:
            out.append(ch)
    return "".join(out)


def font_family(path: Path) -> str:
    """Family name from a TTF/OTF 'name' table (no dependencies); falls back to the file stem."""
    try:
        data = path.read_bytes()
        count = struct.unpack(">H", data[4:6])[0]
        for i in range(count):
            tag, _, off, _ = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
            if tag != b"name":
                continue
            _, n, str_off = struct.unpack(">HHH", data[off:off + 6])
            found = {}
            for j in range(n):
                plat, _, _, name_id, length, o = struct.unpack(">HHHHHH", data[off + 6 + 12 * j:off + 18 + 12 * j])
                raw = data[off + str_off + o:off + str_off + o + length]
                found.setdefault(name_id, raw.decode("utf-16-be" if plat in (0, 3) else "latin-1", "ignore"))
            return found.get(16) or found.get(1) or path.stem
    except (OSError, struct.error):
        pass
    return path.stem


def _ass_color(hex_color: str) -> str:
    value = hex_color.lstrip("#")
    return f"&H{value[4:6]}{value[2:4]}{value[0:2]}&"   # ASS is BGR


def _clock(seconds: float) -> str:
    cs = round(seconds * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def quote_lines(quote: dict, width: int, height: int) -> list[str]:
    """One quote -> three ASS lines: outer glow, hard coloured outline + offset shadow, white core."""
    tone = quote.get("tone", "gold")
    if tone not in TONES:
        raise ValueError(f"unknown tone {tone!r}, pick one of: {', '.join(TONES)}")
    start, end = float(quote["start"]), float(quote["end"])
    if end <= start:
        raise ValueError(f"end is not after start: {quote}")
    color, solid, glow = TONES[tone]
    size = round(min(width, height) * BASE_SIZE * float(quote.get("size", 1.0)))
    k = size / 70
    edge, core = _ass_color(color), _ass_color(CORE)
    x, y = round(width * float(quote.get("x", 0.5))), round(height * float(quote.get("y", 0.5)))
    pop = f"\\fscx115\\fscy115\\t(0,{POP_MS},\\fscx100\\fscy100)" if quote.get("pop") else ""
    pos = f"\\an5\\pos({x},{y})\\fs{size}\\fax-0.10{pop}"
    text = escape_ass(str(quote["text"]))
    layers = [
        f"{{{pos}\\1a&HFF&\\3c{edge}\\3a&H30&\\bord{glow * k:.1f}\\blur{9 * k:.1f}\\shad0}}{text}",
        f"{{{pos}\\1c{edge}\\3c{edge}\\bord{solid * k:.1f}\\blur{1.2 * k:.1f}\\4c{edge}\\4a&H00&\\xshad{3 * k:.1f}\\yshad{4 * k:.1f}}}{text}",
        f"{{{pos}\\1c{core}\\3c{core}\\bord{1.1 * k:.1f}\\blur0.4\\shad0}}{text}",
    ]
    return [f"Dialogue: {index},{_clock(start)},{_clock(end)},quote,,0,0,0,,{line}" for index, line in enumerate(layers)]


def build_ass(quotes: list[dict], width: int, height: int, font_name: str = DEFAULT_FONT) -> str:
    font_name = re.sub(r"[,\r\n]", " ", font_name)   # the style line is comma separated
    head = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {width}", f"PlayResY: {height}", "WrapStyle: 2",
            "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding",
            f"Style: quote,{font_name},70,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,20,20,0,1",
            "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    events = [line for quote in quotes for line in quote_lines(quote, width, height)]
    return "\n".join(head + events) + "\n"


def video_size(source: Path) -> tuple[int, int]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "csv=p=0", str(source)], check=True, capture_output=True, text=True).stdout
    width, height = (int(value) for value in out.strip().split(",")[:2])
    return width, height


def burn(source: Path, quotes: list[dict], output: Path, font: Path | None = None) -> None:
    """Burn quotes into source and write output. Audio is copied as is."""
    width, height = video_size(source)
    with tempfile.TemporaryDirectory() as tmp:   # the ass filter cannot take Windows absolute paths, so run inside a work dir
        work = Path(tmp)
        vf = "ass=quote.ass"
        if font:
            (work / "fonts").mkdir()
            shutil.copy(font, work / "fonts" / font.name)
            vf += ":fontsdir=fonts"
        (work / "quote.ass").write_text(build_ass(quotes, width, height, font_family(font) if font else DEFAULT_FONT),
                                        encoding="utf-8-sig")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source.resolve()), "-vf", vf,
                        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", str(output.resolve())],
                       check=True, cwd=work)


def demo_quotes() -> list[dict]:
    """Six sample captions, one per tone, so you can see the look. The wording is placeholder text."""
    lines = [("I promise.", "gold", 0.50, 0.50), ("This is my answer", "red", 0.50, 0.42), ("I will come back", "cyan", 0.36, 0.56),
             ("Don't forget", "pink", 0.64, 0.46), ("Let's go together", "mint", 0.50, 0.58), ("Until the end", "violet", 0.50, 0.48)]
    return [{"start": 0.4 + i * 1.5, "end": 1.6 + i * 1.5, "text": text, "tone": tone, "x": x, "y": y, "pop": i % 2 == 1}
            for i, (text, tone, x, y) in enumerate(lines)]
