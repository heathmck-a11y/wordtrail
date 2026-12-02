"""Prepare small 'spot' pictures: trim the paper margin, drop thin frame lines, make the paper white."""
import json, os
import numpy as np
import cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CROPS = {}
cp = os.path.join(ROOT, "pictures", "crops.json")
if os.path.exists(cp):
    CROPS = json.load(open(cp))

# Full-bleed pictures that should get the soft edge fade instead of background trimming.
FADE_ONLY = {'ch04/spot-2.png'}


def prep_spot(path, key, long_side=900):
    im = Image.open(path).convert("RGB")
    if key in CROPS:
        im = im.crop(tuple(CROPS[key]))
    a = np.array(im).astype(np.int32)
    h, w, _ = a.shape
    corners = np.concatenate([a[:8, :8].reshape(-1, 3), a[-8:, -8:].reshape(-1, 3), a[:8, -8:].reshape(-1, 3), a[-8:, :8].reshape(-1, 3)])
    paper = np.median(corners, axis=0)
    blur = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 2.5)
    dist = np.abs(blur - paper).sum(axis=2)
    mask = (dist > 30).astype(np.uint8) * 255
    k = max(5, (min(h, w) // 90) | 1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask)
    if n > 1:
        big = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
        mask = (lab == big).astype(np.uint8) * 255
    # fill holes
    ff = mask.copy(); m2 = np.zeros((h + 2, w + 2), np.uint8); cv2.floodFill(ff, m2, (0, 0), 255)
    mask = mask | cv2.bitwise_not(ff)
    if (mask > 0).mean() > 0.9 or key in FADE_ONLY:
        # Full-bleed picture with no paper margin: fade the edges softly into the white page.
        f = max(12, int(min(h, w) * 0.07))
        yy = np.minimum(np.arange(h), np.arange(h)[::-1])[:, None]
        xx = np.minimum(np.arange(w), np.arange(w)[::-1])[None, :]
        d = np.minimum(yy, xx).astype(np.float32)
        al = np.clip(d / f, 0, 1); al = al * al * (3 - 2 * al)
        out = (a * al[..., None] + 255 * (1 - al[..., None])).clip(0, 255).astype(np.uint8)
        img = Image.fromarray(out)
        s = long_side / max(img.size)
        return img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS) if s < 1 else img
    ys, xs = np.where(mask > 0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    soft = cv2.GaussianBlur(mask, (0, 0), 1.2).astype(np.float32)[..., None] / 255.0
    out = (a * soft + 255 * (1 - soft)).clip(0, 255).astype(np.uint8)[y0:y1, x0:x1]
    img = Image.fromarray(out)
    s = long_side / max(img.size)
    if s < 1:
        img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    return img
