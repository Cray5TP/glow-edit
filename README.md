<p align="center"><img src="assets/hero.png" alt="Grey world, neon where you say. 8 of 8 planted cuts found, measured." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.12_tested-338ced?style=flat-square" alt="Python 3.12 tested">
  <img src="https://img.shields.io/badge/tests-51_passing-00a888?style=flat-square" alt="51 tests passing">
  <img src="https://img.shields.io/badge/measured-8%2F8_cuts_found-ff4fa3?style=flat-square" alt="8 of 8 cuts found">
</p>

<h1 align="center">✨ Grey background, neon colours,<br>captions that can't be broken by their own text.</h1>

<h3 align="center">One small CLI: keep the colours you pick and bloom them, punch in on every detected cut, then burn glowing captions.<br>Measured on synthetic clips, CPU only, on one PC.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>🎯 8 / 8</h2><b>planted cuts found, 0 false alarms</b><br><sub>4 H.264 clips, 360p to 1080p</sub></td>
<td align="center" width="33%"><h2>🛡️ 19 / 19</h2><b>hostile caption strings stay plain text</b><br><sub>checked in the .ass file and rendered through libass</sub></td>
<td align="center" width="33%"><h2>🐢 1.25 fps</h2><b>end to end at 1920x1080 (honest)</b><br><sub>≈0.73 s per graded frame, CPU only</sub></td>
</tr></table>

<p align="center"><a href="#-install">🚀 Install</a> · <a href="#-results">📊 Results</a> · <a href="#%EF%B8%8F-how-it-works">⚙️ How it works</a> · <a href="#%EF%B8%8F-limits">⚠️ Limits</a> · <a href="README.ko.md">🇰🇷 한국어</a></p>

<p align="center"><img src="assets/results.png" alt="The same synthetic frame with six --keep settings" width="100%"></p>

<p align="center"><img src="assets/demo.gif" alt="Left: original synthetic clip. Right: glow edit with captions. Three shots, two cuts." width="88%"></p>

## 🌱 New here?

A popular look in short videos: the whole picture turns black-and-white except one or two colours, which glow like neon signs. Doing it by hand means masking and blurring every shot. glow-edit does the whole look from the command line: it keeps the colours you name, lights them up, adds a punch-in zoom with a white flash at every cut, and burns glowing captions on top. It also makes sure that odd characters in a caption (quotes, backslashes, braces) can never scramble the text on screen. It suits short-video creators who want the look without editing software. The headline **8 / 8** means we hid eight scene changes in test clips and the tool found all eight without a false alarm. **1.25 fps** is honest speed: one second of video takes about 20 seconds to process.

## Before → After

<p align="center"><img src="assets/before-after.png" alt="Before and after" width="100%"></p>

Left: one frame of the synthetic clip, unedited. Right: the same frame through `glow_edit.glow.grade(frame, ["red", "blue"])`, with a grey world, neon red and blue, bloom and outline glow. Made with `python analysis/before_after.py`.

## 🤔 Why

The "grey world with glowing colour" edit is popular in short-form video, and doing it by hand means keyframing masks and stacking blur layers on every shot. `glow-edit` does the whole look from the command line, with plain numpy, OpenCV and ffmpeg. It also ships the part that usually breaks: captions go through a generated ASS file, and the text is escaped so a quote, a colon, a backslash or a `{` in your caption cannot change the position, the size or the number of lines.

| Command | What it does |
|---|---|
| 🎨 `glow` | background to black-and-white, picked colours kept and pushed toward neon, 3-layer bloom, outline glow, zoom punch + white flash on each cut |
| 💬 `quote` | burns short glowing brush-style captions from a JSON file (6 tones, optional pop-in) |
| 🧪 `demo-clip` | writes a synthetic clip (moving shapes, 2 planted cuts) so you can try everything without footage |

## 🚀 Install

<p align="center"><img src="assets/terminal.gif" alt="demo-clip, glow, quote and pytest with real output" width="88%"></p>

```sh
git clone https://github.com/Cray5TP/glow-edit
cd glow-edit
pip install -e .          # numpy + opencv-python-headless; ffmpeg and ffprobe must be on PATH

glow-edit demo-clip demo.mp4                                   # or use your own video
glow-edit glow demo.mp4 glow.mp4 --keep red,blue --dur 6
glow-edit quote glow.mp4 final.mp4 --quotes examples/quotes.json --font /path/to/BrushFont.ttf
```

`python -m glow_edit ...` works the same without installing. Colours for `--keep`: `red pink purple blue cyan green yellow orange`. `--pull 0` keeps the original hues (food and skin tones), `--fps60` interpolates to 60 fps (slow), `--size 1920x1080` centre-crops.

**Fonts.** No font is bundled. Pass any `.ttf`/`.otf` with `--font`; the file is copied into a temporary folder and its family name is read from the file. Without `--font` the style asks for the system font "Arial". The demo images used East Sea Dokdo (SIL OFL, downloaded separately), see [CREDITS.md](CREDITS.md).

Caption file format (`examples/quotes.json`): `start`/`end` in seconds, `x`/`y` as screen fractions, `tone` one of `gold red cyan pink mint violet`, optional `size` multiplier and `pop`.

## 📊 Results

All numbers were measured on 2026-12-14 on one Windows PC (AMD64 Family 25 Model 97, 32 threads, Python 3.12.8, OpenCV 5.1.0, numpy 2.4.6, ffmpeg N-118175). Clips are drawn in code, no real footage. `python analysis/bench.py` reproduces everything and writes [analysis/results.json](analysis/results.json).

<table align="center">
<tr>
<td align="center" width="50%"><img src="assets/fig1-stage-time.png" alt="Time per stage for one 1080p frame"><br><sub><b>Fig. 1</b> One 1080p frame: full grade 731 ms median (450 ms without bloom), the cut check costs 0.9 ms.</sub></td>
<td align="center" width="50%"><img src="assets/fig2-cut-detection.png" alt="Frame-to-frame difference with planted cuts"><br><sub><b>Fig. 2</b> Planted cuts score 0.46 and 0.51, the largest non-cut score is 0.013 (threshold 0.22).</sub></td>
</tr>
<tr>
<td align="center"><img src="assets/fig3-bloom-profile.png" alt="Bloom luminance gain by distance"><br><sub><b>Fig. 3</b> Bloom adds 48 levels at the box edge, 1 level at 80 px and 0 beyond 100 px.</sub></td>
<td align="center"><img src="assets/fig4-escaping.png" alt="Escaping tests"><br><sub><b>Fig. 4</b> 19 hostile strings x 2 checks (file structure, libass render) = 38 / 38 passed.</sub></td>
</tr>
</table>

- **Speed.** End to end (ffmpeg decode, grade, zoom/flash, x264 encode) at 1920x1080: 1.12, 1.30 and 1.25 fps in three runs of 72 frames, median **1.25 fps**. The PC was not idle (other jobs running), the single-frame maximum was 1.7 s.
- **Cuts.** Four synthetic clips (shots of 0.5, 1, 2 and 3 s at 360p to 1080p, H.264 round trip): 8 planted, 8 found at the exact frame, 0 false alarms.
- **Escaping.** Strings include `{\an7\pos(5,5)}`, `C:\new\table`, `\N`, an injected `Dialogue:` line, control characters and filter metacharacters.
- **Tests.** `python -m pytest -q` runs 51 offline tests: colour keep mask selects only the target hue, bloom brightens only near kept colours, cut detection on synthetic cuts, 19 hostile strings x 2.

**What good vs. bad looks like:** for cut detection you want found = planted (8 of 8) and false alarms = 0; the gap between the planted cuts' scores (0.46 and 0.51) and the biggest non-cut score (0.013) is wide, which is why the 0.22 threshold is safe here. For speed, higher fps is better; 1.25 fps is slow, fine for short clips but not for long videos. For the caption safety check, 38 of 38 passed is the goal; any failure would mean a caption could break.

## ⚙️ How it works

1. **Keep mask.** Hue ranges per colour name, with minimum saturation (0.30) and brightness (0.22) so grey walls and shadows never turn blotchy. The mask edge is softened.
2. **Neon push.** Kept pixels: hue pulled 55% toward a neon target, saturation x1.55, value x1.12. Everything else: contrast up, 20% darker, slightly cool grey.
3. **Triple bloom.** Three blurs (sigma 5, 16, 42) of the kept colour are screen-blended over the frame, so bright areas never clip. Wide blurs run on a 4x smaller copy. Canny outlines glow only near kept colours.
4. **Cuts.** Each frame becomes a 64x36 grey thumbnail; a mean absolute difference above 0.22 starts a new shot. A cut gets a 10% zoom that settles over 0.28 s plus a white flash; inside a shot the picture drifts in 6% over 3 s.
5. **Captions.** Three ASS layers per caption (outer glow, hard coloured outline with a pushed shadow, white core). The caption text is escaped (`{` `}` get a backslash, a backslash gets a zero-width space, line breaks become `\N`, control characters are dropped) and only the file name reaches the ffmpeg filter string.

## ⚠️ Limits

- **It is slow.** About 1.25 fps at 1080p on a 32-thread CPU; most of the time is numpy arithmetic on float images, not the blurs. A 10 s 1080p clip takes about 3 minutes. 360p ran at about 5 fps. I did not optimise it further or try a GPU.
- Cut detection was tested on synthetic hard cuts with a large brightness jump. Real footage with dissolves, flashes or cuts between two similarly lit shots will need a different `CUT_DIFF`; I did not test real footage.
- The escaping was verified with one libass build (ffmpeg N-118175). It uses `\{`, `\}` and a zero-width space, which other ASS renderers may treat differently.
- `--fps60` (ffmpeg `minterpolate`) is passed through but I did not benchmark or look at it.
- Hue ranges are fixed; a colour between two names (teal, magenta) may be only half kept.
- Tested only on Python 3.12 (the package says 3.9+ but I did not run it there).
- Audio is copied (glow re-encodes it to AAC); I only tested a synthetic tone.

## 📖 Words used here

- **CLI**: a tool you use by typing commands in a terminal.
- **Neon / bloom / glow**: bright, lit-up colours; bloom is the soft halo of light around bright areas, built here from three blurs of different sizes.
- **Keep mask / hue / saturation / value**: the mask marks which pixels have the colour you chose. Hue is the colour itself (red, blue...), saturation is how vivid it is, value is how bright.
- **Screen blend**: a way of mixing light on top of a picture that brightens without ever clipping to pure white too harshly.
- **Blur / sigma**: softening a picture; sigma says how wide the blur is.
- **Canny outline**: a standard method for finding the edges of shapes in a picture.
- **Cut / shot / punch-in**: a cut is where one shot changes to another; a punch-in is a quick zoom at the cut.
- **Cut detection / threshold / mean absolute difference**: spotting cuts by shrinking each frame to a tiny grey picture and measuring how much it changed from the last one; if it changed by more than the threshold (0.22), it counts as a cut.
- **Planted cuts / false alarm**: cuts we added to test clips on purpose, and a "cut" reported where there was none.
- **Frame / fps**: a frame is one still picture in a video; fps is frames per second.
- **1080p / 360p**: video height in pixels. 1080p is sharp; 360p is small and rough.
- **H.264 / x264 / AAC / mp4**: the common way pictures (H.264, x264) and sound (AAC) are squeezed into a video file.
- **ffmpeg / ffprobe / PATH**: free programs for editing and inspecting video and sound; PATH is the list of places the computer looks for programs.
- **Median**: the middle result of repeated runs.
- **ASS / libass**: a subtitle file format that allows styling and positions, and the library that draws it.
- **Escaping / hostile strings**: changing special characters so they show as plain text; hostile strings are test captions full of such special characters on purpose.
- **Zero-width space**: an invisible character used to stop a backslash from acting as a command.
- **Font / `.ttf` / `.otf`**: a typeface and its file types.
- **`minterpolate` / `--fps60`**: ffmpeg's method of creating in-between frames to make 60 fps video; slow.
- **numpy / OpenCV**: Python libraries for fast number arrays and image work.
- **CPU / GPU**: the main processor and the graphics card; this tool uses only the CPU.
- **Offline tests / pytest**: automatic checks that need no internet.
- **Synthetic clip**: a test video drawn by code, not filmed.

## ⭐ If this helped

A star helps others find it. Issues with a short clip and the command you ran are welcome.

## 📄 License

MIT, see [LICENSE](LICENSE). No fonts or footage are included, see [CREDITS.md](CREDITS.md).
