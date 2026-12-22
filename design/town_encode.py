"""python town_encode.py <folder with the renders> <site/static/img> <folder for the coloured close-ups>
Page pictures from the town renders. cut-*: one project lifted out of the coloured town with the mask render."""
import sys, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageFilter
src, out, later = sys.argv[1:4]; jobs = []; css = []
os.makedirs(later, exist_ok=True)
rgb = lambda n: Image.open(f'{src}/{n}.png').convert('RGB')
for f, ws in (('wide', (2560, 1440)), ('tall', (1290, 800))):
    for m in ('white', 'color'):
        im = rgb(f'{f}_{m}'); jobs += [(im, None, w, f'{out}/{f}-{m}-{w}.webp') for w in ws]
    W, H = im.size
    for name, ch in zip(('whistles', 'cameras', 'dome'), rgb(f'{f}_mask').split()):
        ch = ch.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(.6))       # closes hairlines between parts
        l, t, r, b = ch.point(lambda v: 255*(v > 8)).getbbox(); l, t, r, b = max(l-4, 0), max(t-4, 0), min(r+4, W), min(b+4, H)
        c = im.convert('RGBA'); c.putalpha(ch); c = c.crop((l, t, r, b))
        jobs += [(c, None, round((r-l)*w/ws[0]), f'{out}/{f}-cut-{name}-{w}.webp') for w in ws]
        css.append(f'{f}: .cut-{name}{{left:{l/W*100:.3f}%;top:{t/H*100:.3f}%;width:{(r-l)/W*100:.3f}%;height:{(b-t)/H*100:.3f}%}}')
for f in ('whistle', 'cams', 'dome'):
    jobs += [(rgb(f'{f}_white'), None, w, f'{out}/{f}-white-{w}.webp') for w in (1600, 900)]
    jobs += [(rgb(f'{f}_color'), None, w, f'{later}/{f}-color-{w}.webp') for w in (1600, 900)]
def go(j):
    im, _, w, p = j; im.resize((w, round(im.height*w/im.width)), Image.LANCZOS).save(p, quality=80, method=6); return f'{os.path.basename(p)} {os.path.getsize(p)//1024} KB'
with ThreadPoolExecutor(8) as ex: print(*ex.map(go, jobs), sep='\n')
print(*css, sep='\n')
