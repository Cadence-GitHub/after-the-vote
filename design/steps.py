"""Four small paper scenes for "How it works" and the helper robot for "Take part" (frame: helper), built from the same card, colours and light as town.py.
blender -b --factory-startup -P steps.py -- color <step1|step2|step3|step4> <out.png> [scale%] [samples]"""
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'town.py'), encoding='utf-8').read()
part = lambda a, b: src[src.index(a) if a else 0:src.index(b)]
exec(part(None, 'RAIL = resample')); height = lambda x, y: 0
exec(part('# ---------- small street furniture', '# ---------- Stouffville GO station'))

def sheet(x, y, z, rot=0, w=2.2, h=2.9, lines=9, mat='mark', head='sign', seed=1, t=.035):
    g = Group(x, y, z, rot); g.box(0,0,0,w,h,t,mat,.012); rnd = random.Random(seed)
    if head: g.box(-w*.14,h*.38,t,w*.56,h*.05,.012,head,0)
    for i in range(lines):
        ww = w*.78*(rnd.uniform(.45,.7) if i % 4 == 3 else 1); g.box(-w*.39+ww/2,h*(.26-i*.075),t,ww,h*.022,.01,'inset',0)
    return g
def slip(x, y, z=0, rot=0, w=1.5, h=.8, col='sign', k=1):
    g = Group(x, y, z, rot, k); g.box(0,0,0,w,h,.05,'mark',.015); g.box(-w*.4,0,.05,w*.06,h*.72,.012,col,0)
    for i in range(3): g.box(.06-(.1 if i == 2 else 0),h*(.24-i*.24),.05,w*(.62 if i < 2 else .42),h*.08,.01,'inset',0)
    return g
def tick(g, x, y, z, s, mat, flat=True):
    P = [(-.5,.02),(-.18,-.32),(.5,.42)]
    for a, b in zip(P, P[1:]):
        if flat: quadstrip(g, (x+a[0]*s,y+a[1]*s,z), (x+b[0]*s,y+b[1]*s,z), .05, .17*s, mat)
        else: quadstrip(g, (x+a[0]*s,y,z+a[1]*s), (x+b[0]*s,y,z+b[1]*s), .17*s, .06, mat)
def ball(g, x, y, z, r, mat): g.poly([(x+r*a, y+r*b, z+r*c) for a, b, c in ICO3[0]], ICO3[1], mat, bevel=0, smooth=True)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1); _o = bpy.context.object
ICO3 = [tuple(v.co) for v in _o.data.vertices], [tuple(f.vertices) for f in _o.data.polygons]; bpy.data.objects.remove(_o)
def ring(g, x, y, z, r, t, mat, n=40, upright=False):
    vs = []; m = 10
    for i in range(n):
        a = 2*math.pi*i/n
        for j in range(m):
            b = 2*math.pi*j/m; rr = r+t*math.cos(b); u, v, w_ = rr*math.cos(a), rr*math.sin(a), t*math.sin(b)
            vs.append((x+u, y+w_, z+v) if upright else (x+u, y+v, z+w_))
    g.poly(vs, [(i*m+j, i*m+(j+1)%m, ((i+1)%n)*m+(j+1)%m, ((i+1)%n)*m+j) for i in range(n) for j in range(m)], mat, bevel=0, smooth=True)
def robot(x, y, rot, col, k=1):
    g = Group(x, y, 0, rot, k)
    g.box(0,0,.12,.86,.6,.72,col,.07); g.box(0,-.31,.3,.42,.04,.3,'mark',.01)
    g.box(0,0,.92,1.16,.78,.8,'mark',.12); g.box(0,-.37,1.06,.9,.06,.48,'dark',.05)
    for s in (-.2,.2): g.disc(s,-.39,1.31,.095,.03,'water'); g.box(s*3.05,0,1.18,.09,.3,.3,col,.03); g.box(s*1.1,-.02,0,.26,.44,.14,'dark',.04); quadstrip(g, (s*2.35,-.1,.7), (s*1.9,-.62,.42), .15, .15, col)
    g.cyl(0,0,1.72,.03,.24,'dark',8); ball(g, 0,0,2.02,.1,col); return g
def person(x, y, rot, col, skin, hair, k=1):
    g = Group(x, y, 0, rot, k); g.cyl(0,0,0,.46,1.25,col,28,r2=.24,smooth=True); ball(g, 0,0,1.55,.36,skin); ball(g, 0,.085,1.625,.355,hair); return g
random.seed(4); focus = (0,0,.4)
if frame == 'step1':
    for i in range(6): sheet(-2.1+random.uniform(-.08,.08), .55+random.uniform(-.08,.08), i*.045, .16+random.uniform(-.09,.09), seed=i)
    g = Group(-3.1, -1.75, 0, .22); g.box(0,0,0,1.9,1.25,.1,'sign',.03); g.box(0,0,.1,1.62,.97,.02,'dark',0); g.poly([(-.2,-.26,.15),(.34,0,.15),(-.2,.26,.15)], [(0,1,2)], 'mark', bevel=0)
    for i, (x, y, a) in enumerate(((1.35,1.55,.05),(2.05,.35,-.10),(1.5,-.95,.09),(3.35,1.15,-.16),(3.6,-.55,.12))): slip(x, y, .01, a, 1.55, .86, ('sign','roofc','field','gold','roofb')[i])
    g = Group(-.15, -.35, .34, .55, 1.0)
    for s in (-1, 1):
        g.poly([(-.1,s*.02,0),(2.15,s*.34,0),(2.0,s*.40,0),(-.1,s*.2,0),(-.1,s*.02,.05),(2.15,s*.34,.05),(2.0,s*.40,.05),(-.1,s*.2,.05)], [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)], 'steel', bevel=.008)
        quadstrip(g, (.05,s*.1,.03), (-.75,-s*.32,.03), .09, .16, 'red'); ring(g, -1.12,-s*.46,.04,.36,.085,'red')
    g.cyl(0,0,0,.09,.12,'gold',16)
elif frame == 'step2':
    for i, c in enumerate(('sign','roofb','roofc')):
        x = (i-1)*2.35; robot(x, .5, (1-i)*.10, c, 1.0)
        g = Group(x, 0, 0); g.box(0,-.85,0,1.9,1.05,.34,'paper',.03); slip(x, -.85, .35, (.05,-.04,.06)[i], 1.4, .76, 'gold')
    for x in (-3.5,-1.175,1.175,3.5): Group(x, 0, 0).box(0,-.05,0,.07,2.6,2.05,'paper',.02)
    Group(0,0,0).box(0,1.25,0,7.07,.07,2.05,'paper',.02)
elif frame == 'step3':
    for i, c in enumerate(('sign','roofb','roofc')):
        g = slip(-2.3+i*.12, 1.35-i*1.3, .02, (.09,-.05,.07)[i], 2.2, 1.05, c); tick(g, .78, 0, .1, .42, 'field2' if 'field2' in PAL else 'gogreen2')
        quadstrip(Group(0,0,0), (-1.05+i*.12, 1.35-i*1.3, .03), (.55, .05+(1-i)*.35, .03), .03, .07, 'sign')
    g = Group(1.95, .05, 0, -.05); g.box(0,0,0,2.7,2.1,.12,'mark',.03); g.box(0,.82,.12,2.4,.12,.012,'sign',0)
    for i in range(3): g.box(-.35,.5-i*.2,.12,1.6 if i < 2 else 1.1,.06,.01,'inset',0)
    g.cyl(.35,-.35,.12,.62,.08,'gogreen2',40); tick(g, .35, -.35, .24, .72, 'mark')
    h = Group(3.75, 1.3, 0, .3, 1.0); h.cyl(0,0,0,.56,.22,'gogreen2',32); h.cyl(0,0,.22,.5,.16,'trunk',32,r2=.2); h.cyl(0,0,.38,.17,.7,'trunk',24,r2=.2); ball(h, 0,0,1.28,.33,'trunk')
elif frame == 'step4':
    P = resample(catmull([(-5.4,1.9),(-3,1.1),(0,1.0),(2.6,.55),(5.4,-.6)]), .1)
    strip(P, -.62, .62, 0, .1, 'ballast'); strip(P, -.44, .44, .1, .05, 'ballast')
    for i in range(2, len(P)-2, 3): d = P[i+1]-P[i-1]; Group(P[i].x, P[i].y, 0, math.atan2(d.y, d.x)).box(0,0,.15,.08,.66,.03,'tie',0)
    for o_ in (-.22,.22): strip(P, o_-.03, o_+.03, .17, .07, 'steelrail')
    for x, m in ((-3,'sign'),(-.3,'sign'),(2.6,'gogreen2')):
        q = min(P, key=lambda p: abs(p.x-x)); g = Group(q.x, q.y, .1); g.cyl(0,0,0,.52,.2,'mark',36); g.cyl(0,0,.2,.36,.05,m,36)
        if m != 'sign': tick(g, 0, 0, .29, .44, 'mark')
        g.cyl(0,.62,-.1,.035,1.5,'mark',8); g.box(0,.6,1.0,1.15,.05,.55,'mark',.02); g.box(-.12,.565,1.32,.7,.02,.07,'dark',0); g.box(-.2,.565,1.16,.52,.02,.06,'inset',0)
    slip(.35, -1.35, .01, .05, 2.3, 1.15, 'gold'); person(-1.55, -.95, .3, 'roofb', 'wallb', 'trunk', 1.05); person(2.65, -1.35, -.25, 'roofc', 'trunk', 'dark', 1.0)
    g = Group(.55, -1.45, .5, .5); ring(g, 0,0,0,.52,.07,'dark'); quadstrip(g, (.55,0,0), (1.45,0,-.02), .12, .14, 'red'); g.cyl(0,0,-.01,.5,.02,'lens' if 'lens' in PAL else 'vellum',36)
elif frame == 'helper':
    from mathutils import Matrix
    c = 'roofc'; g = Group(0, 0, 0, -.12); n0 = len(S.collection.objects)
    g.box(0,0,.12,.86,.6,.72,c,.07); g.box(0,-.31,.3,.42,.04,.3,'mark',.01); plate_ = [(.021*16*math.sin(t)**3*.4, .021*.4*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))) for t in [math.pi*2*i/40 for i in range(40)]]
    n = len(plate_); g.poly([(a, y_, .46+b) for y_ in (-.335, -.355) for a, b in plate_], [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)], 'heart', bevel=0)
    for s_ in (-.22,.22): g.box(s_,-.04,0,.28,.46,.15,'dark',.05)
    # one arm waves, the other offers a page it has read
    quadstrip(g, (.42,0,.7), (.80,-.08,1.02), .16, .16, c); quadstrip(g, (.78,-.08,.98), (.98,-.12,1.50), .15, .15, c); ball(g, 1.0,-.12,1.56,.13,'mark')
    quadstrip(g, (-.42,0,.7), (-.72,-.42,.52), .16, .16, c); ball(g, -.74,-.48,.52,.12,'mark')
    h0 = len(S.collection.objects)
    g.box(0,0,.92,1.16,.78,.8,'mark',.12); g.box(0,-.37,1.06,.9,.06,.5,'dark',.05)
    for s_ in (-.2,.2): g.disc(s_,-.39,1.35,.105,.03,'water'); g.disc(s_+.035,-.425,1.39,.034,.012,'mark'); g.box(s_*3.05,0,1.18,.09,.3,.3,c,.03)
    for s_ in (-.31,.31): g.disc(s_,-.392,1.2,.05,.02,'flower')
    for i in range(8):                                                  # a small smile
        a0, a1 = math.pi*(1.2+.6*i/8), math.pi*(1.2+.6*(i+1)/8); quadstrip(g, (.13*math.cos(a0),-.41,1.29+.13*math.sin(a0)), (.13*math.cos(a1),-.41,1.29+.13*math.sin(a1)), .03, .028, 'water')
    g.cyl(0,0,1.72,.03,.24,'dark',8); ball(g, 0,0,2.02,.1,'gold')
    piv = Matrix.Translation((0,0,.95)); tilt = piv @ Matrix.Rotation(math.radians(9), 4, 'Y') @ piv.inverted()
    bpy.context.view_layer.update()
    for o_ in S.collection.objects[h0:]: o_.matrix_world = tilt @ o_.matrix_world
    p0 = len(S.collection.objects); q_ = Group(0,0,0,0); q_.box(0,0,0,.86,1.1,.04,'mark',.012); q_.box(-.12,.36,.04,.5,.09,.012,'sign',0)
    for i in range(4): q_.box(-.02 if i < 3 else -.12,.18-i*.15,.04,.66 if i < 3 else .46,.045,.01,'inset',0)
    q_.cyl(.26,-.36,.04,.13,.03,'gogreen2',28); tick(q_, .26,-.36,.075,.17,'mark')
    pose = Matrix.Translation((-1.0,-.62,.72)) @ Matrix.Rotation(math.radians(-10), 4, 'Z') @ Matrix.Rotation(math.radians(66), 4, 'X')
    for o_ in S.collection.objects[p0:]: o_.matrix_world = pose @ o_.matrix_world
    for i in range(4): sheet(1.34+(i%2)*.05, .1-(i%3)*.04, i*.045, .2+(-1)**i*.07, .95, 1.2, 6, seed=i)
exec(part('# ---------- light, camera', 'focus, fst = (6, 0, 1), .3'))
loc, look = Vector((0, -11.5, 8.6)), Vector((.05, -.05, .55)); cd.lens = 47 if frame != 'step2' else 48; res = (1200, 900); fst = .9
if frame == 'helper': loc, look = Vector((.35, -8.2, 2.9)), Vector((.2, 0, 1.0)); cd.lens = 78; res = (1120, 860)
su.energy = 2.9; S.render.film_transparent = True
bpy.ops.mesh.primitive_plane_add(size=60); pl = bpy.context.object; pl.is_shadow_catcher = True; pl.data.materials.append(M('paper'))
tail = src[src.index('co.location = loc'):]; i, j = tail.index('pts = PTS'), tail.index("print('BUILD'")
exec(tail[:i]+"S.render.image_settings.color_mode = 'RGBA'\n"+tail[j:])
