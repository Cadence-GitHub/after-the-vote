"""Turn the four step renders (transparent PNG) into page pictures: indigo shadows, soft right edge, tight crop.
python steps_encode.py <folder with stepN_color.png> <output folder>"""
import sys
import numpy as np
from PIL import Image
src, out = sys.argv[1:3]
for i in range(1, 5):
    a = np.asarray(Image.open(f'{src}/step{i}_color.png').convert('RGBA')).astype(float)
    shadow = (a[..., :3].max(2) < 26) & (a[..., 3] < 252)          # the shadow catcher is pure black
    a[shadow, :3] = (42, 49, 112); a[shadow, 3] *= .62
    a[..., 3] *= np.clip((a.shape[1] - np.arange(a.shape[1])) / 130, 0, 1)
    solid = np.argwhere(a[..., 3] > 165); (t, l), (b, r) = solid.min(0), solid.max(0)
    w = max((r - l) * 1.08, (b - t) * 1.16 * 1.7); h = w / 1.7
    im = Image.fromarray(a.round().astype('uint8')); c = Image.new('RGBA', (round(w), round(h)), (42, 49, 112, 0))
    c.paste(im, (round(w / 2 - (l + r) / 2), round(h / 2 - (t + b) / 2)))
    c.resize((900, 530), Image.LANCZOS).save(f'{out}/step{i}.webp', quality=80, method=6)
# the helper robot for "Take part" keeps its own proportions
im = Image.open(f'{src}/helper.png').convert('RGBA'); a = np.asarray(im).astype(float)
shadow = (a[..., :3].max(2) < 26) & (a[..., 3] < 252); a[shadow, 3] *= .5
a[..., 3] *= np.clip((a.shape[1] - np.arange(a.shape[1])) / 90, 0, 1)
solid = np.argwhere(a[..., 3] > 165); (t, l), (b, r) = solid.min(0), solid.max(0); pad = 14
im = Image.fromarray(a.round().astype('uint8')).crop((max(l-pad, 0), max(t-pad, 0), min(r+pad*3, a.shape[1]), min(b+pad*2, a.shape[0])))
im = im.resize((640, round(im.height*640/im.width)), Image.LANCZOS); im.save(f'{out}/helper.webp', quality=82, method=6); print('helper', im.size)
