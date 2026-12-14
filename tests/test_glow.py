import cv2
import numpy as np

from glow_edit import glow


def _hsv_strip():
    """One 40x40 patch per hue, a grey patch and a pale-blue patch."""
    cols = {"red": (30, 30, 230), "orange": (20, 140, 240), "yellow": (30, 230, 230), "green": (40, 200, 40),
            "cyan": (220, 220, 30), "blue": (230, 60, 20), "purple": (200, 40, 150), "grey": (128, 128, 128),
            "pale_blue": (240, 225, 215)}
    img = np.zeros((40, 40 * len(cols), 3), np.uint8)
    for i, c in enumerate(cols.values()):
        img[:, i * 40:(i + 1) * 40] = c
    return img, list(cols)


def test_keep_mask_selects_only_target_hue():
    img, names = _hsv_strip()
    mask, _ = glow.keep_mask(cv2.cvtColor(img, cv2.COLOR_BGR2HSV), ["blue"])
    centre = {n: float(mask[20, i * 40 + 20]) for i, n in enumerate(names)}
    assert centre["blue"] > 0.95
    assert all(v < 0.05 for n, v in centre.items() if n != "blue"), centre   # incl. grey and pale blue (low saturation)


def test_keep_mask_two_colours_and_red_wraps_hue_zero():
    img, names = _hsv_strip()
    mask, _ = glow.keep_mask(cv2.cvtColor(img, cv2.COLOR_BGR2HSV), ["red", "green"])
    centre = {n: float(mask[20, i * 40 + 20]) for i, n in enumerate(names)}
    assert centre["red"] > 0.95 and centre["green"] > 0.95
    assert all(v < 0.05 for n, v in centre.items() if n not in ("red", "green")), centre


def test_bloom_brightens_only_near_kept_colour():
    f = np.full((360, 640, 3), 90, np.uint8)
    f[150:210, 60:120] = (230, 60, 20)                       # blue box, far left
    lum = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    with_glow, no_glow = lum(glow.grade(f, ["blue"])), lum(glow.grade(f, ["blue"], glow=False))
    diff = with_glow - no_glow
    near = diff[170:190, 122:132].mean()                     # 2-12 px right of the box
    far = diff[:, 400:].mean()                               # 280+ px away
    assert near > 15, near
    assert abs(far) < 1.0, far
    # nothing kept -> grade does not depend on glow at all
    assert np.array_equal(glow.grade(f, []), glow.grade(f, [], glow=False))


def test_background_goes_grey_and_kept_colour_stays_saturated():
    f = np.full((90, 160, 3), 128, np.uint8)
    f[20:70, 20:70] = (230, 60, 20)
    f[20:70, 90:140] = (140, 128, 120)
    out = glow.grade(f, ["blue"]).astype(int)
    assert out[45, 45, 0] - out[45, 45, 2] > 80
    assert abs(out[45, 115, 0] - out[45, 115, 2]) < 25


def test_zoom_keeps_size_and_crops_centre():
    f = np.zeros((100, 200, 3), np.uint8)
    f[:, :20] = 255                                           # white strip at the left edge
    z = glow.zoom(f, 2.0)
    assert z.shape == f.shape and z[:, :5].max() == 0
    assert glow.zoom(f, 1.0) is f
