<p align="center"><img src="assets/hero.ko.png" alt="회색 세상, 고른 곳만 네온. 심어 둔 컷 8개 중 8개를 찾았어요(실측)." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.12_tested-338ced?style=flat-square" alt="Python 3.12 tested">
  <img src="https://img.shields.io/badge/tests-51_passing-00a888?style=flat-square" alt="51 tests passing">
  <img src="https://img.shields.io/badge/measured-8%2F8_cuts_found-ff4fa3?style=flat-square" alt="8 of 8 cuts found">
</p>

<h1 align="center">✨ 배경은 흑백, 고른 색은 네온,<br>자막 글자 때문에 자막이 깨지지 않아요.</h1>

<h3 align="center">고른 색만 남겨 빛나게 하고, 컷마다 확대·번쩍임을 넣고, 빛나는 자막을 굽는 작은 명령줄 도구예요.<br>합성 영상으로 한 PC에서 CPU만 써서 잰 값이에요.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>🎯 8 / 8</h2><b>심어 둔 컷을 모두 찾고 오탐 0</b><br><sub>H.264 영상 4개, 360p~1080p</sub></td>
<td align="center" width="33%"><h2>🛡️ 19 / 19</h2><b>못된 자막 문자열이 글자 그대로 나와요</b><br><sub>.ass 파일 검사와 libass 렌더 둘 다</sub></td>
<td align="center" width="33%"><h2>🐢 1.25 fps</h2><b>1920x1080 전체 처리 속도(솔직히 느려요)</b><br><sub>프레임 하나 보정에 약 0.73초, CPU만</sub></td>
</tr></table>

<p align="center"><a href="#-설치">🚀 설치</a> · <a href="#-결과">📊 결과</a> · <a href="#%EF%B8%8F-동작-방식">⚙️ 동작 방식</a> · <a href="#%EF%B8%8F-한계">⚠️ 한계</a> · <a href="README.md">🇺🇸 English</a></p>

<p align="center"><img src="assets/results.ko.png" alt="같은 합성 프레임에 --keep을 여섯 가지로 준 모습" width="100%"></p>

<p align="center"><img src="assets/demo.gif" alt="왼쪽 원본, 오른쪽 글로우 편집과 자막. 샷 3개, 컷 2번." width="88%"></p>

## 전후 비교

<p align="center"><img src="assets/before-after.ko.png" alt="Before and after" width="100%"></p>

왼쪽은 합성 영상의 한 프레임 원본이에요. 오른쪽은 같은 프레임을 `glow_edit.glow.grade(frame, ["red", "blue"])`에 통과시킨 결과로, 배경은 회색이고 빨강·파랑만 네온에 번짐과 윤곽 빛이 붙어요. `python analysis/before_after.py`로 만들었어요.

## 🤔 왜 만들었나요

"회색 세상에 색만 빛나는" 편집은 숏폼에서 많이 보이는데, 손으로 하면 샷마다 마스크 키프레임과 블러 겹치기를 해야 해요. `glow-edit`은 numpy, OpenCV, ffmpeg만으로 이 룩 전체를 명령줄에서 만들어요. 자주 깨지는 부분도 넣었어요. 자막은 ASS 파일로 만들어 굽는데, 글자 속 따옴표·콜론·역슬래시·`{`가 자막 위치, 크기, 줄 수를 바꾸지 못하게 이스케이프해요.

| 명령 | 하는 일 |
|---|---|
| 🎨 `glow` | 배경은 흑백, 고른 색은 네온 쪽으로 당겨 남기고 3겹 번짐·윤곽선 빛, 컷마다 확대와 흰 번쩍임 |
| 💬 `quote` | JSON 파일의 짧은 대사를 빛나는 붓글씨 느낌으로 굽기(색 6가지, 등장 때 살짝 커지는 효과 선택) |
| 🧪 `demo-clip` | 움직이는 도형과 컷 2개가 든 합성 영상을 만들어서, 영상 없이도 시험해 볼 수 있어요 |

## 🚀 설치

<p align="center"><img src="assets/terminal.gif" alt="demo-clip, glow, quote, pytest 실제 출력" width="88%"></p>

```sh
git clone https://github.com/Cray5TP/glow-edit
cd glow-edit
pip install -e .          # numpy + opencv-python-headless, ffmpeg·ffprobe는 PATH에 있어야 해요

glow-edit demo-clip demo.mp4                                   # 내 영상을 써도 돼요
glow-edit glow demo.mp4 glow.mp4 --keep red,blue --dur 6
glow-edit quote glow.mp4 final.mp4 --quotes examples/quotes.json --font /path/to/BrushFont.ttf
```

설치 없이 `python -m glow_edit ...`로도 똑같이 돼요. `--keep`에 쓸 색은 `red pink purple blue cyan green yellow orange`예요. `--pull 0`은 원래 색조를 유지하고(음식·피부색), `--fps60`은 60fps 보간(느려요), `--size 1920x1080`은 가운데를 잘라 맞춰요.

**글꼴.** 글꼴은 넣지 않았어요. `--font`에 `.ttf`/`.otf` 경로를 주면 임시 폴더로 복사하고 파일에서 글꼴 이름을 읽어요. 안 주면 시스템 글꼴 "Arial"을 찾아요. 데모 그림은 East Sea Dokdo(SIL OFL, 따로 내려받음)로 만들었어요. [CREDITS.md](CREDITS.md)를 보세요.

대사 파일 형식(`examples/quotes.json`): `start`/`end`는 초, `x`/`y`는 화면 비율, `tone`은 `gold red cyan pink mint violet` 중 하나, `size` 배율과 `pop`은 선택이에요.

## 📊 결과

모든 수치는 2026-12-14에 Windows PC 한 대(AMD64 Family 25 Model 97, 32스레드, Python 3.12.8, OpenCV 5.1.0, numpy 2.4.6, ffmpeg N-118175)에서 쟀어요. 영상은 전부 코드로 그렸고 실제 영상은 없어요. `python analysis/bench.py`로 다시 재현하고 [analysis/results.json](analysis/results.json)에 저장돼요.

<table align="center">
<tr>
<td align="center" width="50%"><img src="assets/fig1-stage-time.ko.png" alt="1080p 프레임 한 장의 단계별 시간"><br><sub><b>그림 1</b> 1080p 한 프레임: 전체 보정 중앙값 731 ms(번짐 없이 450 ms), 컷 검사는 0.9 ms예요.</sub></td>
<td align="center" width="50%"><img src="assets/fig2-cut-detection.ko.png" alt="프레임 간 차이와 심어 둔 컷"><br><sub><b>그림 2</b> 심은 컷 점수는 0.46과 0.51, 컷이 아닌 곳의 최대는 0.013이에요(기준 0.22).</sub></td>
</tr>
<tr>
<td align="center"><img src="assets/fig3-bloom-profile.ko.png" alt="거리별 번짐 밝기"><br><sub><b>그림 3</b> 번짐은 상자 가장자리에서 48단계, 80 px에서 1단계, 100 px 밖은 0이에요.</sub></td>
<td align="center"><img src="assets/fig4-escaping.ko.png" alt="이스케이프 시험"><br><sub><b>그림 4</b> 못된 문자열 19개 x 검사 2가지(파일 구조, libass 렌더) = 38 / 38 통과예요.</sub></td>
</tr>
</table>

- **속도.** 1920x1080 전체(ffmpeg 읽기, 보정, 확대·번쩍임, x264 쓰기): 72프레임을 3번 돌려 1.12, 1.30, 1.25 fps, 중앙값 **1.25 fps**예요. 측정 때 PC에서 다른 작업이 돌고 있어서 한 프레임 최대가 1.7초까지 나왔어요.
- **컷.** 합성 영상 4개(샷 길이 0.5·1·2·3초, 360p~1080p, H.264 왕복): 심은 8개를 모두 정확한 프레임에서 찾고 오탐은 0이에요.
- **이스케이프.** `{\an7\pos(5,5)}`, `C:\new\table`, `\N`, 끼워 넣은 `Dialogue:` 줄, 제어 문자, 필터 특수 문자가 들어 있어요.
- **시험.** `python -m pytest -q`는 인터넷 없이 51개를 돌려요. 색 마스크는 목표 색만 고르는지, 번짐은 고른 색 근처만 밝히는지, 합성 컷 검출, 못된 문자열 19개 x 2가 들어 있어요.

## ⚙️ 동작 방식

1. **색 마스크.** 색 이름마다 색상 범위를 두고, 채도 0.30·밝기 0.22 미만은 남기지 않아서 회색 벽이나 그늘이 얼룩지지 않아요. 마스크 가장자리는 부드럽게 해요.
2. **네온으로 밀기.** 남긴 픽셀은 색조를 네온 쪽으로 55% 당기고 채도 x1.55, 밝기 x1.12를 줘요. 나머지는 대비를 올리고 20% 어둡게, 아주 살짝 차가운 회색으로 만들어요.
3. **3겹 번짐.** 남긴 색을 sigma 5, 16, 42로 번지게 해서 스크린 합성하니 밝은 곳이 타지 않아요. 넓은 번짐은 4분의 1 크기에서 계산해요. 색 근처의 윤곽선(Canny)만 그 색으로 빛나요.
4. **컷.** 프레임마다 64x36 흑백 썸네일을 만들고, 평균 절대 차이가 0.22를 넘으면 새 샷으로 봐요. 컷에는 10% 확대가 0.28초에 걸쳐 가라앉고 흰 번쩍임이 들어가요. 샷 안에서는 3초에 6%씩 천천히 다가가요.
5. **자막.** 대사마다 ASS 레이어 3개(바깥 번짐, 단단한 색 테두리와 밀린 그림자, 흰 글자)를 써요. 글자는 이스케이프하고(`{` `}`는 역슬래시, 역슬래시 뒤에는 폭 없는 공백, 줄바꿈은 `\N`, 제어 문자는 삭제) ffmpeg 필터 문자열에는 파일 이름만 들어가요.

## ⚠️ 한계

- **느려요.** 32스레드 CPU에서 1080p 약 1.25 fps예요. 시간 대부분은 블러가 아니라 float 이미지에 대한 numpy 연산이에요. 1080p 10초 영상은 약 3분 걸려요. 360p는 약 5 fps였어요. 더 최적화하거나 GPU를 써 보지는 않았어요.
- 컷 검출은 밝기 차가 큰 합성 하드컷으로만 시험했어요. 디졸브나 번쩍임이 있는 실제 영상, 조명이 비슷한 두 샷 사이의 컷은 `CUT_DIFF`를 바꿔야 할 수 있어요. 실제 영상은 시험하지 않았어요.
- 이스케이프는 libass 한 빌드(ffmpeg N-118175)에서만 확인했어요. `\{`, `\}`, 폭 없는 공백을 쓰는데 다른 ASS 렌더러는 다르게 읽을 수 있어요.
- `--fps60`(ffmpeg `minterpolate`)은 그대로 넘기기만 하고 측정하거나 결과를 보지 않았어요.
- 색상 범위는 고정이라 이름 사이 색(청록, 자홍)은 반만 남을 수 있어요.
- Python 3.12에서만 시험했어요(패키지는 3.9 이상이라고 적었지만 거기서 돌려 보지 않았어요).
- 소리는 그대로 옮기는데(glow는 AAC로 다시 인코딩) 합성 톤으로만 시험했어요.

## ⭐ 도움이 됐다면

별을 눌러 주면 다른 사람이 찾기 쉬워요. 짧은 영상과 실행한 명령을 함께 적은 이슈를 환영해요.

## 📄 라이선스

MIT예요. [LICENSE](LICENSE)를 보세요. 글꼴과 영상은 들어 있지 않아요. [CREDITS.md](CREDITS.md)를 보세요.
