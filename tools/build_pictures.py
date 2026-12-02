#!/usr/bin/env python3
"""Embed pictures/chNN/cover.(png|jpg) into index.html as BOOK_IMG (up to 1400 px wide JPEG)."""
import base64, glob, io, json, os, re, sys
import numpy as np
import cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spots import prep_spot

MAXW = 1400

def clean(im):
    """Trim the cream paper margin and paint out the small generator sparkle in the lower right corner."""
    a = np.array(im.convert("RGB")).astype(int)
    h, w, _ = a.shape
    paper = np.median(np.concatenate([a[:6, :6].reshape(-1, 3), a[-6:, -6:].reshape(-1, 3), a[:6, -6:].reshape(-1, 3), a[-6:, :6].reshape(-1, 3)]), axis=0)
    diff = np.abs(a - paper).sum(axis=2) > 60
    ys, xs = np.where(diff)
    # Ignore thin outlines at the very edge: use rows and columns with real content.
    rows = np.where(diff.mean(axis=1) > 0.5)[0]; cols = np.where(diff.mean(axis=0) > 0.5)[0]
    if len(rows) and len(cols):
        a = a[rows[0] + 12: rows[-1] - 12, cols[0] + 12: cols[-1] - 12]
    h, w, _ = a.shape
    # Sparkle: light, low-saturation pixels in the lower right corner box.
    y0, x0 = int(h * 0.80), int(w * 0.88)
    box = a[y0:, x0:]
    mx, mn = box.max(axis=2), box.min(axis=2)
    bright = box.mean(axis=2)
    mask = ((mx - mn) < 38) & (bright > 150) & (bright < 232)
    m = np.zeros((h, w), np.uint8); m[y0:, x0:] = mask.astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((5, 5), np.uint8), iterations=2)
    out = cv2.inpaint(a.astype(np.uint8), m, 6, cv2.INPAINT_TELEA) if m.any() else a.astype(np.uint8)
    return Image.fromarray(out)

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
path = os.path.join(root, "index.html")
html = open(path, encoding="utf-8").read()
m = re.search(r"const BOOK_IMG = (\{.*?\});", html, re.S)
imgs = json.loads(m.group(1)) if m else {}
changed = []
om = re.search(r"const BOOK_OPEN = (\{.*?\});", html, re.S)
opens = {}
try:
    OPEN_CROPS = json.load(open(os.path.join(root, "pictures", "crops.json")))
except Exception:
    OPEN_CROPS = {}
for n in range(1, 19):
    found = [f for ext in ("png", "jpg", "jpeg") for f in glob.glob(os.path.join(root, "pictures", f"ch{n:02d}", f"cover.{ext}"))]
    if not found:
        continue
    im = clean(Image.open(found[0]).convert("RGB"))
    if im.width > MAXW:
        im = im.resize((MAXW, round(im.height * MAXW / im.width)), Image.LANCZOS)
    if os.environ.get("PREVIEW"): im.save(f"/tmp/cover_{n:02d}.png")
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=86, optimize=True)
    imgs[str(n)] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    changed.append(n)
    # Optional tighter crop for the booklet chapter opener, as fractions of the cleaned cover: crops.json "chNN/opener": [x0, y0, x1, y1]
    oc = OPEN_CROPS.get(f"ch{n:02d}/opener")
    if oc:
        W, H = im.size
        cr = im.crop((round(oc[0] * W), round(oc[1] * H), round(oc[2] * W), round(oc[3] * H)))
        b2 = io.BytesIO(); cr.save(b2, "JPEG", quality=86, optimize=True)
        opens[str(n)] = "data:image/jpeg;base64," + base64.b64encode(b2.getvalue()).decode()
new = "const BOOK_IMG = " + json.dumps(imgs) + ";"
html = html[:m.start()] + new + html[m.end():] if m else html

# Small pictures for the booklet pages: pictures/chNN/spot-1, spot-2, spot-3
spots = {}
for n in range(1, 19):
    row = []
    for i in (1, 2, 3):
        found = [f for ext in ("png", "jpg", "jpeg") for f in glob.glob(os.path.join(root, "pictures", f"ch{n:02d}", f"spot-{i}.{ext}"))]
        if not found:
            row.append("")
            continue
        im = prep_spot(found[0], f"ch{n:02d}/{os.path.basename(found[0])}")
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=80, optimize=True)
        row.append("data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode())
    if any(row):
        spots[str(n)] = row
sm = re.search(r"const BOOK_SPOT = (\{.*?\});", html, re.S)
newspots = "const BOOK_SPOT = " + json.dumps(spots) + ";"
if sm:
    html = html[:sm.start()] + newspots + html[sm.end():]
else:
    m2 = re.search(r"const BOOK_IMG = \{.*?\};", html, re.S)
    html = html[:m2.end()] + "\n" + newspots + html[m2.end():]
newopen = "const BOOK_OPEN = " + json.dumps(opens) + ";"
om = re.search(r"const BOOK_OPEN = (\{.*?\});", html, re.S)
if om:
    html = html[:om.start()] + newopen + html[om.end():]
else:
    m3 = re.search(r"const BOOK_SPOT = \{.*?\};", html, re.S)
    html = html[:m3.end()] + "\n" + newopen + html[m3.end():]
# One extra small picture: the steaming bun at the bottom of Chapter 1's second text page
bun = ""
bf = os.path.join(root, "pictures", "ch01", "bun.png")
if os.path.exists(bf):
    bim = prep_spot(bf, "ch01/bun.png", long_side=500)
    bb = io.BytesIO(); bim.save(bb, "JPEG", quality=82, optimize=True)
    bun = "data:image/jpeg;base64," + base64.b64encode(bb.getvalue()).decode()
newbun = "const BOOK_BUN = " + json.dumps(bun) + ";"
bm = re.search(r"const BOOK_BUN = .*?;\n", html)
if bm:
    html = html[:bm.start()] + newbun + "\n" + html[bm.end():]
else:
    m4 = re.search(r"const BOOK_OPEN = \{.*?\};", html, re.S)
    html = html[:m4.end()] + "\n" + newbun + html[m4.end():]
print("spot pictures for chapters:", sorted(spots, key=int))
open(path, "w", encoding="utf-8").write(html)
print("updated chapters:", changed or "none")
