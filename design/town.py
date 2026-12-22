"""Paper-model town for the What Happened After the Vote website.
blender -b --factory-startup -P town.py -- <white|color|mask> <wide|tall|whistle|cams|dome> <out.png> [scale%] [samples]
An illustration of Whitchurch-Stouffville, looking west-northwest from downtown Stouffville.
Places keep their real order and direction (OpenStreetMap, 2026-12); distances are compressed.
mask = flat picture of the three clickable projects: red station and train, green camera, blue dome.
Solid card = standing today. Tracing paper = not standing (dome proposed, cameras taken down)."""
import bpy, sys, math, random, json
from mathutils import Vector, noise
from bpy_extras.object_utils import world_to_camera_view

mode, frame, out = sys.argv[sys.argv.index('--')+1:][:3]
rest = sys.argv[sys.argv.index('--')+4:]
pct = int(rest[0]) if rest else 50
samples = int(rest[1]) if len(rest) > 1 else 64
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COLOR = mode != 'white'

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]

MIST = '#e2dff2'
# key: (white-model colour, checked colour)
PAL = {
 'ground': ('#f1eff8', '#dfeadb'), 'hill1': ('#efedf7', '#c9e0cc'), 'hill2': ('#edebf6', '#b4d4bf'),
 'paper': ('#f7f5fb', '#fbf7f0'), 'wallb': ('#f6f4fb', '#f3c9a8'), 'wallc': ('#f6f4fb', '#eab095'),
 'walld': ('#f6f4fb', '#cfe0f5'), 'inset': ('#bdb7dc', '#5a659f'), 'roofa': ('#f3f1f9', '#6d75b8'),
 'roofb': ('#f3f1f9', '#a58bdc'), 'roofc': ('#f3f1f9', '#e39a7c'), 'roofd': ('#f3f1f9', '#7aa7da'),
 'tree': ('#f0eef8', '#83b996'), 'tree2': ('#f3f1fa', '#a9cd9d'), 'trunk': ('#e4e0f0', '#a3785a'),
 'road': ('#e0dcee', '#b9b7cf'), 'mark': ('#fbfaff', '#fdfbf4'), 'bed': ('#f8f7fc', '#f8f7fc'),
 'rail': ('#ffffff', '#ffffff'), 'field': ('#e9e6f4', '#7dbb86'), 'dome': ('#faf9fd', '#f4f8ff'),
 'rib': ('#dcd7ec', '#8fb7ea'), 'gold': ('#f4f2fa', '#f4b63f'), 'red': ('#d9d4ea', '#d9534f'),
 'train': ('#fbfaff', '#ffffff'), 'trainb': ('#d3cee8', '#3f4893'), 'dark': ('#b9b3d8', '#2f3566'),
 'water': ('#bcc6f2', '#84ceeb'), 'crop': ('#eae7f4', '#e6d79a'), 'crop2': ('#efedf7', '#a9cf9a'), 'brick': ('#f4f2fa', '#dc8f74'),
 'vellum': ('#7f9bf0', '#6f8ff0'), 'vline': ('#5a78e0', '#4a68d8'),
 'stroof': ('#e9e6f3','#968b94'), 'siding': ('#f6f4fb','#e0d5bd'), 'brick2': ('#f2f0f9','#cf9f83'), 'mansard': ('#dbd7ea','#5a6488'),
 'gogreen': ('#dcd9ec','#7fbf3f'), 'gogreen2': ('#d3cfe7','#4f8f5a'), 'flower': ('#e9e6f4','#ea7f93'), 'sign': ('#cfcae5','#4566bf'), 'steel': ('#efedf7','#cfd5df'),
 'car1': ('#f3f1fa','#f4f3f0'), 'car2': ('#ebe8f5','#7f93c4'), 'car3': ('#e4e0f1','#c9625a'), 'car4': ('#efedf7','#a9afba'),
 'diamond': ('#f3f1f9', '#d9a878'),
 'ballast': ('#d9d6e4', '#55535c'), 'tie': ('#faf9fd', '#b8aea2'), 'steelrail': ('#ffffff', '#e9ebef'),
 'gogreen3': ('#d3cfe7', '#1f9d5f'), 'sill': ('#c4bfd9', '#4d5058'), 'glass': ('#b9b3d8', '#23283c'), 'black': ('#c4bfd9', '#2c2d33'),
 'lampred': ('#d9d4ea', '#e2262b'), 'canada': ('#d9d4ea', '#e0252b'), 'heart': ('#d3cde7', '#e5202e'),
 'lg1': ('#e0dcee','#c91b76'), 'lg2': ('#e6e2f1','#f16923'), 'lg3': ('#ebe8f5','#fbaf19'), 'lg4': ('#dcd8ec','#00a3b7'), 'lg5': ('#cfcae5','#0167ad'), 'lg6': ('#e3dff0','#7bc948'),
}
# in the opening picture the white town keeps nothing blue, so only the chosen project stands out
if frame in ('wide', 'tall'): PAL['vellum'] = ('#d6d1ea', PAL['vellum'][1]); PAL['vline'] = ('#bdb6db', PAL['vline'][1])
PAL['water'] = ('#d9d5ea', PAL['water'][1])
mats = {}
def mist_wrap(nt, shader):
    n = nt.nodes; l = nt.links
    cam = n.new('ShaderNodeCameraData'); mr = n.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHERSTEP'
    mr.inputs['From Min'].default_value = MIST0; mr.inputs['From Max'].default_value = MIST1
    l.new(cam.outputs['View Distance'], mr.inputs['Value'])
    lp = n.new('ShaderNodeLightPath'); mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    l.new(mr.outputs[0], mul.inputs[0]); l.new(lp.outputs['Is Camera Ray'], mul.inputs[1])
    em = n.new('ShaderNodeEmission'); em.inputs[0].default_value = lin(MIST)
    mix = n.new('ShaderNodeMixShader'); l.new(mul.outputs[0], mix.inputs[0])
    l.new(shader, mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2])
    o = n.new('ShaderNodeOutputMaterial'); l.new(mix.outputs[0], o.inputs['Surface'])

def M(key):
    if key in mats: return mats[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = .85
    b.inputs['Specular IOR Level'].default_value = .2
    if key == 'line':
        uv = nt.nodes.new('ShaderNodeAttribute'); uv.attribute_name = 't'
        r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position = 0; e[0].color = lin('#4a74e6'); e[1].position = .75; e[1].color = lin('#8050d2')
        nt.links.new(uv.outputs['Fac'], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = lin(PAL[key][COLOR])
    tc = nt.nodes.new('ShaderNodeNewGeometry')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 26 if key == 'ballast' else 9; nz.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Position'], nz.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .75 if key == 'ballast' else .16; bp.inputs['Distance'].default_value = .05
    nt.links.new(nz.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    sh = b.outputs[0]
    if key == 'vellum':
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = lin('#e9edff'); mx = nt.nodes.new('ShaderNodeMixShader')
        mx.inputs[0].default_value = .5; nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(sh, mx.inputs[2]); sh = mx.outputs[0]
    mist_wrap(nt, sh); mats[key] = m; return m

MIST0, MIST1 = {'wide': (74, 136), 'tall': (76, 146), 'whistle': (34, 72), 'cams': (32, 70), 'dome': (40, 82)}.get(frame, (900, 1000))

def mesh(vs, fs, mat, loc=(0,0,0), rot=0, bevel=.025, smooth=False):
    me = bpy.data.meshes.new('m'); me.from_pydata(vs, [], fs); me.update()
    o = bpy.data.objects.new('o', me); S.collection.objects.link(o)
    o.location = loc; o.rotation_euler[2] = rot; me.materials.append(M(mat))
    if smooth: me.shade_smooth()
    if bevel:
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'
    return o

def tag(n, i):                       # objects made since n belong to clickable project i
    for o in S.collection.objects[n:]: o.pass_index = i
count = lambda: len(S.collection.objects)

class Group:
    """Local frame: places parts at a position, rotation and scale."""
    def __init__(s, x, y, z=0, rot=0, k=1): s.x, s.y, s.z, s.r, s.k = x, y, z, rot, k
    def pt(s, x, y, z):
        c, n = math.cos(s.r), math.sin(s.r); k = s.k
        return (s.x+k*(x*c-y*n), s.y+k*(x*n+y*c), s.z+k*z)
    def poly(s, vs, fs, mat, **kw): return mesh([s.pt(*v) for v in vs], fs, mat, **kw)
    def box(s, x, y, z, w, d, h, mat, bevel=.025):
        a, b = w/2, d/2
        return s.poly([(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z),(x-a,y-b,z+h),(x+a,y-b,z+h),(x+a,y+b,z+h),(x-a,y+b,z+h)],
            [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], mat, bevel=bevel)
    def cyl(s, x, y, z, r, h, mat, n=20, r2=None, bevel=0, smooth=False):
        r2 = r if r2 is None else r2; vs = []
        for rr, zz in ((r, z), (max(r2, .001), z+h)):
            vs += [(x+rr*math.cos(2*math.pi*i/n), y+rr*math.sin(2*math.pi*i/n), zz) for i in range(n)]
        fs = [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2*n))]
        return s.poly(vs, fs, mat, bevel=bevel, smooth=smooth)
    def disc(s, x, y, z, r, d, mat, n=28):   # upright disc facing -y
        vs = [(x+r*math.cos(2*math.pi*i/n), y+dy, z+r*math.sin(2*math.pi*i/n)) for dy in (0, -d) for i in range(n)]
        fs = [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2*n))]
        return s.poly(vs, fs, mat, bevel=0)
    def gable(s, x, y, z, w, d, h, mat, over=.14, t=.09):  # ridge along x
        a, b = w/2+over, d/2+over; dz = h*over/(d/2)
        for sg in (-1, 1):
            vs = [(x-a,y+sg*b,z-dz),(x+a,y+sg*b,z-dz),(x+a,y,z+h),(x-a,y,z+h)]
            vs += [(p,q,r+t) for p,q,r in vs]
            f = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
            s.poly(vs, f if sg < 0 else [g[::-1] for g in f], mat, bevel=.015)
        a = w/2
        s.poly([(x-a,y-d/2,z),(x-a,y+d/2,z),(x-a,y,z+h),(x+a,y-d/2,z),(x+a,y+d/2,z),(x+a,y,z+h)],
               [(0,2,1),(3,4,5),(0,1,4,3),(0,3,5,2),(1,2,5,4)], s.wall, bevel=0)
    wall = 'paper'

# ---------- paths
def catmull(ps, n=40):
    P = [Vector(p) for p in ps]; P = [2*P[0]-P[1]] + P + [2*P[-1]-P[-2]]; o = []
    for i in range(1, len(P)-2):
        a, b, c, d = P[i-1:i+3]
        for k in range(n):
            t = k/n; o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o+[P[-2]]
def resample(ps, step):
    o = [ps[0]]; acc = 0
    for a, b in zip(ps, ps[1:]):
        L = (b-a).length; d = step-acc
        while d <= L: o.append(a+(b-a)*(d/L)); d += step
        acc = (acc+L) % step
    return o
def strip(ps, off0, off1, z, h, mat, t0=0, t1=1, bevel=.012):
    vs = []; n = len(ps)
    for i, p in enumerate(ps):
        t = (ps[min(i+1, n-1)]-ps[max(i-1, 0)]).normalized(); nn = Vector((-t.y, t.x))
        for o_, zz in ((off0, z), (off1, z), (off1, z+h), (off0, z+h)):
            q = p.xy+nn*o_; vs.append((q.x, q.y, zz))
    fs = [tuple(4*i+k for k in (3,2,1,0)) for i in (0,)] + [tuple(4*(n-1)+k for k in (0,1,2,3))]
    for i in range(n-1):
        for k in range(4): fs.append((4*i+k, 4*i+(k+1)%4, 4*i+4+(k+1)%4, 4*i+4+k))
    o = mesh(vs, fs, mat, bevel=0)
    if mat == 'line':
        a = o.data.attributes.new('t', 'FLOAT', 'POINT')
        for i in range(n):
            for k in range(4): a.data[4*i+k].value = t0+(t1-t0)*i/(n-1)
    return o
import numpy as np, time
T0 = time.time(); _arr = {}
def near(ps, x, y):
    a = _arr.get(id(ps))
    if a is None: a = _arr[id(ps)] = np.array([(p.x, p.y) for p in ps]); _keepalive.append(ps)
    return float(np.sqrt(((a-(x, y))**2).sum(1).min()))
_keepalive = []
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1); _o = bpy.context.object
ICO = [tuple(v.co) for v in _o.data.vertices], [tuple(f.vertices) for f in _o.data.polygons]; bpy.data.objects.remove(_o)

# x = right (north-north-east), y = away (west-north-west); origin = Main Street level crossing
RAIL = resample(catmull([(-58,-31),(-42,-22.5),(-27,-14.5),(-13,-7),(0,0),(11,5.0),(20,6.2),(30,5.6),(44,4.6),(62,4)]), .25)
MAIN = resample(catmull([(34,-33),(24,-23),(13.5,-13),(6.2,-6),(0,0),(-6.5,6.6),(-14,14),(-24,23),(-38,34),(-56,46)]), .3)
NINTH = resample(catmull([(-46,3),(-32,9),(-21,12.6),(-13,13.2),(-4,14),(6,15),(16,17),(27,20),(36,22.3),(43,27.5),(50,37)]), .3)
HWY48 = resample(catmull([(-52,14),(-36,20),(-22,21.2),(-10,24),(2,29),(11,33.4),(17,38),(22,47),(26,60)]), .3)
AURORA = resample(catmull([(0,44),(9,40.5),(17,39.6),(26,38.4),(38,37.5),(56,38)]), .3)
BLOOM = resample(catmull([(-30,40),(-14,32),(-4,26.4),(7,20.8),(12.5,18.6),(16.8,17.2)]), .3)
EDWARD = resample(catmull([(-5.6,5.7),(-1.6,8.0),(4,10.0),(11,12.0),(18,13.2)]), .3)
ROADS = (MAIN, NINTH, HWY48, AURORA, BLOOM)
CROSS = (0, 0)
def at(path, x, y):
    i = min(range(1, len(path)-1), key=lambda i: (path[i].xy-Vector((x, y))).length)
    d = path[i+1]-path[i-1]; return path[i], math.atan2(d.y, d.x), i

# ---------- terrain: the moraine rises to the north-west
def blob(cx, cy, rx, ry, seed, z, h, mat, grow=1.0, amp=.34):
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = h/2-.02; cu.bevel_depth = .02; cu.resolution_u = 1
    sp = cu.splines.new('POLY'); n = 200; sp.points.add(n-1); sp.use_cyclic_u = True
    for i in range(n):
        a = 2*math.pi*i/n
        r = grow*(1+amp*noise.noise(Vector((math.cos(a)*1.1+seed, math.sin(a)*1.1, seed*3+z*.12))))
        sp.points[i].co = (cx+rx*r*math.cos(a), cy+ry*r*math.sin(a), 0, 1)
    o = bpy.data.objects.new('blob', cu); S.collection.objects.link(o); o.location.z = z+h/2; cu.materials.append(M(mat))
Group(0,0).box(0, 60, -.4, 320, 260, .4, 'ground', bevel=0)
def hill(cx, cy, rx, ry, seed, levels, h=.5, z0=0):
    for i in range(levels): blob(cx, cy+i*.3, rx, ry, seed, z0+i*h, h, 'hill1' if i % 2 else 'hill2', 1-(i/levels)**1.3*.92)
# plateau carrying Ballantrae; its front steps down towards the lake
PZ = 2.8; STEPS = 7
def plateau(i): return (27, 46, 32-i*.8, 19.6-i*.5, 21.5)
for i in range(STEPS):
    cx, cy, rx, ry, sd = plateau(i); blob(cx, cy, rx, ry, sd, i*PZ/STEPS, PZ/STEPS, 'hill1' if i % 2 else 'hill2', 1, .12)
def height(x, y):
    z = 0
    for i in range(STEPS):
        cx, cy, rx, ry, sd = plateau(i); a = math.atan2((y-cy)/ry, (x-cx)/rx)
        r = 1+.12*noise.noise(Vector((math.cos(a)*1.1+sd, math.sin(a)*1.1, sd*3+i*PZ/STEPS*.12)))
        if ((x-cx)/rx)**2+((y-cy)/ry)**2 < r*r: z = (i+1)*PZ/STEPS
    return z
def drape(ps, w=10):
    h = [height(p.x, p.y) for p in ps]; n = len(h)
    d = [max(h[max(0, i-w):i+w+1]) for i in range(n)]
    return [sum(d[max(0, i-w):i+w+1])/len(d[max(0, i-w):i+w+1]) for i in range(n)]
hill(50, 64, 26, 12, 3.1, 11, .62, PZ-.6); hill(8, 70, 26, 10, 5.4, 9, .62, 1); hill(-32, 62, 26, 11, 7.7, 9, .6); hill(-66, 52, 24, 14, 2.2, 10, .6)
hill(26, 88, 40, 12, 9.4, 14, .8, 1); hill(-14, 90, 36, 12, 1.9, 12, .8); hill(66, 46, 16, 12, 6.3, 9, .55, 1)
for i in range(3): blob(-19, -23, 13, 6, 12.1, i*.2, .2, 'hill1', 1-i*.2)
# Musselman's Lake: water inside a raised card shore
LAKE = (28.6, 25.2)
blob(*LAKE, 7.4, 3.5, 33.1, 0, .30, 'hill2'); blob(*LAKE, 6.6, 2.95, 33.1, .26, .08, 'water')

# ---------- roads and railway
def road(ps, hw, walk=False):
    zs = drape(ps); vs = []; n = len(ps)
    for i, p in enumerate(ps):
        t = (ps[min(i+1, n-1)]-ps[max(i-1, 0)]).normalized(); nn = Vector((-t.y, t.x))
        for o_, zz in ((-hw, 0), (hw, 0), (hw, zs[i]+.07), (-hw, zs[i]+.07)): q = p.xy+nn*o_; vs.append((q.x, q.y, zz))
    fs = []
    for i in range(n-1):
        for k in range(4): fs.append((4*i+k, 4*i+(k+1)%4, 4*i+4+(k+1)%4, 4*i+4+k))
    mesh(vs, fs, 'road', bevel=0)
    for i in range(0, n-4, 7):
        if zs[i] == zs[i+3] and near(RAIL, *ps[i].xy) > 1.8: strip(ps[i:i+4], -.05, .05, zs[i]+.07, .012, 'mark')
road(BLOOM, .5); road(EDWARD, .55); road(NINTH, .72); road(HWY48, .85); road(AURORA, .7); road(MAIN, .95)
im = at(MAIN, -17, 17)[2]
strip(MAIN[:im], -1.45, -1.0, 0, .11, 'paper'); strip(MAIN[:im], 1.0, 1.45, 0, .11, 'paper')
strip(RAIL, -1.0, 1.0, 0, .11, 'ballast'); strip(RAIL, -.74, .74, .11, .08, 'ballast')
for i in range(2, len(RAIL)-2, 2):
    p = RAIL[i]; d = RAIL[i+1]-RAIL[i-1]; Group(p.x, p.y, 0, math.atan2(d.y, d.x)).box(0, 0, .19, .12, 1.06, .035, 'tie', bevel=0)
for o_ in (-.36, .36): strip(RAIL, o_-.045, o_+.045, .22, .09, 'steelrail')

# ---------- houses, trees
def house(x, y, rot, k=1, wall=None, roof=None):
    g = Group(x, y, 0, rot, k); g.wall = wall or random.choice(['paper','paper','wallb','wallc','walld'])
    roof = roof or random.choice(['stroof','stroof','mansard','mansard','roofc','roofc','roofa','roofd','roofd','roofb'])
    w, d, h = random.uniform(1.7, 2.3), random.uniform(1.35, 1.6), random.uniform(1.0, 1.5)
    g.box(0, 0, 0, w, d, h, g.wall); g.gable(0, 0, h, w, d, random.uniform(.7, .95), roof)
    if random.random() < .6: g.box(w*.27, d*.16, h+.3, .2, .2, .85, g.wall)
    if random.random() < .5:   # front wing
        g2 = Group(*g.pt(-w*.22, -d*.55, 0), rot+math.pi/2, k); g2.wall = g.wall
        g2.box(0, 0, 0, .8, .85, h*.92, g.wall); g2.gable(0, 0, h*.92, .8, .85, .5, roof, over=.1)
        g.box(w*.25, -d/2-.01, 0, .28, .05, .62, 'inset', 0)
    else:
        g.box(0, -d/2-.01, 0, .28, .05, .62, 'inset', 0)
        for sx in (-.32, .32): g.box(w*sx, -d/2-.01, .42, .3, .04, .36, 'inset', 0)
    for sx in (-1, 1): g.box(sx*(w/2+.005), 0, .42, .04, .32, .38, 'inset', 0)
def tree(x, y, k=1, z=0):
    g = Group(x, y, z, random.random()*6, k); g.cyl(0, 0, 0, .06, .5, 'trunk', 6)
    m = random.choice(['tree', 'tree2'])
    if random.random() < .5:
        for i, (r, zz, h) in enumerate(((.55,.35,.95),(.44,.85,.85),(.3,1.3,.8))): g.cyl(0, 0, zz, r, h, m, 9, r2=0)
    else:
        g.poly([(.62*a, .62*b, 1.0+.69*c) for a, b, c in ICO[0]], ICO[1], m, bevel=0)

taken = []; keep = []   # keep: ellipses that stay clear
def free(x, y, r):
    if near(RAIL, x, y) < r+1.2 or near(MAIN, x, y) < r+1.6: return False
    if any(near(p, x, y) < r+.95 for p in (NINTH, HWY48, AURORA, BLOOM, EDWARD)): return False
    if any(((x-a)/(rx+r))**2+((y-b)/(ry+r))**2 < 1 for a, b, rx, ry in keep): return False
    return all((x-a)**2+(y-b)**2 > (r+c)**2 for a, b, c in taken)
keep.append((*LAKE, 7.6, 3.7))

# ---------- small street furniture
def lamp(x, y, banner=True, rot=0):
    g = Group(x, y, height(x, y), rot); g.cyl(0,0,0,.045,2.1,'dark',8); g.cyl(0,0,2.1,.13,.24,'mark',10,r2=.09)
    if banner: g.box(.24,0,1.25,.36,.03,.62,'red',0)
def auto(x, y, rot, m=None, k=1.0):
    g = Group(x, y, .07, rot, k); m = m or random.choice(['car1','car2','car3','car4'])
    g.box(0,0,.12,1.15,.52,.26,m,.05)
    vs = [(-.42,-.24,.38),(.34,-.24,.38),(.34,.24,.38),(-.42,.24,.38),(-.3,-.19,.62),(.14,-.19,.62),(.14,.19,.62),(-.3,.19,.62)]
    g.poly(vs, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], 'inset', bevel=.03)
    for sx in (-.36,.36): g.box(sx,0,0,.24,.56,.22,'dark',.03)
def txt(g, s, x, y, z, size, mat, ang=0):           # lettering facing the local -y side
    cu = bpy.data.curves.new('t','FONT'); cu.body = s; cu.size = size*g.k; cu.extrude = .012; cu.align_x = 'CENTER'; cu.materials.append(M(mat))
    o = bpy.data.objects.new('t', cu); S.collection.objects.link(o); o.location = g.pt(x, y, z); o.rotation_euler = (math.pi/2, 0, g.r+ang)
def halfmoon(g, x, y, z, r, mat='inset', d=.03, axis='x'):
    a = [math.pi*i/14 for i in range(15)]; P = [(r*math.cos(q), r*.92*math.sin(q)) for q in a]; n = len(P)
    vs = [(x+u, y-e, z+v) if axis == 'x' else (x-e, y-u, z+v) for e in (0, d) for u, v in P]
    g.poly(vs, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(k, n+k, n+(k+1)%n, (k+1)%n) for k in range(n)], mat, bevel=0)
def quadstrip(g, a, b, w, t, mat):                  # flat bar between two points
    a, b = Vector(a), Vector(b); d = (b-a).normalized(); up = Vector((0,0,1)) if abs(d.z) < .95 else Vector((1,0,0)); s = d.cross(up).normalized()*t/2; u = s.cross(d).normalized()*w/2
    vs = [tuple(p+q) for p in (a, b) for q in (s+u, s-u, -s-u, -s+u)]
    g.poly(vs, [(0,1,2,3),(7,6,5,4)]+[(k,4+k,4+(k+1)%4,(k+1)%4) for k in range(4)], mat, bevel=0)

# ---------- Stouffville GO station, after photographs: north-east corner of Main Street and the tracks
def ontrack(x, off): p, a, i = at(RAIL, x, next(q.y for q in RAIL if q.x >= x)); return p.x+math.sin(a)*off, p.y-math.cos(a)*off, a   # off > 0: near side
N0 = count(); sx, sy, sa = ontrack(9.3, 4.15); g = Group(sx, sy, 0, sa, 1.12); STATION = g; keep.append((sx-.4, sy-.3, 5.4, 4.1)); g.wall = 'siding'
g.box(-.2,0,0,8.6,5.3,.14,'paper'); g.box(0,.05,.14,5.7,2.9,.62,'brick'); g.box(0,.05,.76,5.6,2.8,.85,'siding')
EV, RG, ZE, ZR = 2.3, 3.8, 1.55, 3.3; sl = (ZR-ZE)/EV
g.box(0,0,ZE-.11,2*RG,2*EV,.12,'mark',0)
rz = lambda y: ZE+(EV-abs(y))*sl; yg = 1.45; zg = rz(yg); xg = -2.55
for q in (-1, 1): g.poly([(-RG,q*EV,ZE),(RG,q*EV,ZE),(1.75,0,ZR),(xg,0,ZR),(xg,q*yg,zg)], [(0,1,2,3,4) if q < 0 else (4,3,2,1,0)], 'stroof', bevel=0)
g.poly([(-RG,EV,ZE),(-RG,-EV,ZE),(xg,-yg,zg),(xg,yg,zg)], [(0,1,2,3)], 'stroof', bevel=0); g.poly([(RG,-EV,ZE),(RG,EV,ZE),(1.75,0,ZR)], [(0,1,2)], 'stroof', bevel=0)
g.poly([(xg-.02,yg,zg),(xg-.02,-yg,zg),(xg-.02,0,ZR)], [(0,1,2)], 'siding', bevel=0); halfmoon(g, xg-.03, 0, zg+.2, .42, axis='y')
for q in (-1, 1): quadstrip(g, (xg-.1,q*(yg+.1),zg-.02), (xg-.1,0,ZR+.07), .14, .16, 'mark')
def dormer(xc, q, hw=1.12, ya=1.86):
    zb = rz(ya); zt = zb+1.02; yb = EV-(zt-ZE)/sl
    g.poly([(xc-hw,q*ya,zb),(xc+hw,q*ya,zb),(xc,q*ya,zt)], [(0,1,2)], 'siding', bevel=0)
    for s in (-1, 1): g.poly([(xc+s*(hw+.14),q*(ya+.16),zb-.08),(xc,q*(ya+.16),zt+.05),(xc,q*yb,zt+.05)], [(0,1,2)], 'stroof', bevel=0); quadstrip(g, (xc+s*(hw+.12),q*(ya+.17),zb-.06), (xc,q*(ya+.17),zt+.05), .13, .06, 'mark')
    if q < 0: halfmoon(g, xc, -ya-.01, zb+.2, .4)
dormer(-.1, -1); dormer(-.1, 1)
for i in range(6): g.cyl(-3.55+i*1.42,-2.12,.14,.055,1.32,'mark',10)
for y_ in (-.75,.75,2.1): g.cyl(-3.6,y_,.14,.055,1.32,'mark',10)
for x_ in (-2.2,-1.35,1.5,2.35): g.box(x_,-1.38,.72,.5,.05,.66,'inset',0)
for x_ in (-.42,.42): g.box(x_,-1.42,.14,.46,.06,1.15,'gogreen2',0)
for y_ in (-.8,0,.8): g.box(-2.84,y_,.72,.05,.46,.66,'inset',0)
g.box(1.9,-2.34,1.3,1.75,.05,.27,'mark',0); txt(g, 'STOUFFVILLE', 1.9, -2.38, 1.37, .2, 'dark')
g.box(-2.6,-2.34,1.3,.95,.05,.27,'gogreen2',0)
# flag, garden and town sign on the corner
fx, fy = 4.75, -1.05; keep.append((5.0, -2.05, 1.9, 1.5))
for _ in range(34): random.random(); random.random(); random.choice('abcd')      # keeps the rest of the town where it was
G2 = random.Random(5)
def bedroom(x, y, m=0):                             # inside the corner between sidewalk, tracks and station
    c, n = math.cos(-sa), math.sin(-sa); u, v = ((x-sx)*c-(y-sy)*n)/1.12, ((x-sx)*n+(y-sy)*c)/1.12
    return near(MAIN, x, y) > 1.62+m and near(RAIL, x, y) > 1.3+m and not (abs(u+.2) < 4.42+m and abs(v) < 2.77+m) and (x-GATE[0])**2+(y-GATE[1])**2 > (.62+m)**2
ta = at(RAIL, 0, 0)[1]; GATE = None
def gatepost(sg):                                   # beside the road, clear of the track bed
    ra = at(MAIN, 0, 0)[1]+(0 if sg < 0 else math.pi); dr = Vector((math.cos(ra), math.sin(ra))); nr = Vector((-dr.y, dr.x)); nt = Vector((-math.sin(ta), math.cos(ta)))
    k = (1.72*math.copysign(1, dr.dot(nt))-1.6*nr.dot(nt))/dr.dot(nt); return -dr*k-nr*1.6, nr
GATE = tuple(gatepost(-1)[0])
edge = []
for i in range(120):
    a = 2*math.pi*i/120; q = .2
    while q < 2.5 and bedroom(fx+(q+.03)*math.cos(a), fy+(q+.03)*math.sin(a)): q += .03
    edge.append(q)
edge = [sum(edge[(i+k) % 120] for k in range(-3, 4))/7 for i in range(120)]; edge = [min(e, edge[(i+60) % 120]*9) for i, e in enumerate(edge)]
f = Group(fx, fy, 0, 0)
def slab(k, z, h, mat):
    vs = [(k*e*math.cos(math.pi*i/60), k*e*math.sin(math.pi*i/60), zz) for zz in (z, z+h) for i, e in enumerate(edge)]
    f.poly(vs, [tuple(range(120))[::-1], tuple(range(120, 240))]+[(i, (i+1) % 120, 120+(i+1) % 120, 120+i) for i in range(120)], mat, bevel=0)
slab(.97, 0, .15, 'paper'); slab(.88, .15, .05, 'field')
for _ in range(46):
    i = G2.randrange(120); q = edge[i]*.8*G2.random()**.5; x_, y_ = q*math.cos(math.pi*i/60), q*math.sin(math.pi*i/60)
    if not (abs(x_-.05) < 1.0 and .1 < y_ < .75): f.cyl(x_, y_, .2, .13, .2, G2.choice(['flower','flower','tree2','gold']), 7, r2=.07)
# the town sign: "love Stouffville"
f = Group(fx+.3, fy+.3, .12, -.06, 1.18)
for x_ in (-.98, .98): f.box(x_,0,0,.12,.12,2.35,'sign'); f.cyl(x_,0,2.35,.09,.09,'sign',12,r2=.03)
f.box(0,0,.62,1.86,.09,1.62,'sign'); f.box(0,-.055,1.1,1.72,.03,1.07,'mark',0); f.box(0,-.055,.86,1.72,.03,.17,'mark',0); f.box(0,-.055,.66,1.72,.03,.15,'mark',0)
def plate(pts, x, z, k, mat, d=.035): n = len(pts); f.poly([(x+a*k, y_, z+b*k) for y_ in (-.07, -.07-d) for a, b in pts], [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)], mat, bevel=0)
HEART = [(.0625*16*math.sin(t)**3*.5, .0625*.5*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))) for t in [math.pi*2*i/48 for i in range(48)]]
plate(HEART, -.45, 1.66, .74, 'heart', .06)
for i, q in enumerate((((40.5,21),(78,21),(72,59),(38,35.5)), ((84,21),(115,21),(115,31.5),(78.3,57.5)), ((37.2,42),(71,65),(67.6,86.5),(33.8,63)), ((115,39),(115,69.5),(71.2,102.3),(77,65)), ((32.6,69.5),(66.6,94.5),(62,124),(24,124)), ((115,77),(115,124),(67.8,124),(70,110)))):
    plate([(a-69.5, 72.5-b) for a, b in q], .37, 1.635, .0086, 'lg%d' % (i+1))
g.cyl(-3.9,-2.3,0,.045,4.1,'mark',10); g.cyl(-3.9,-2.3,4.1,.08,.08,'gold',12,r2=.03)
# the Canadian flag: proportions 1:2, official eleven-point leaf
FX, FZ, FW = -3.9+.06, 3.1, 1.8; g.box(FX+FW/2,-2.3,FZ,FW,.03,FW/2,'mark',0)
for x_ in (FX+FW/8, FX+FW*7/8): g.box(x_,-2.3,FZ-.002,FW/4,.04,FW/2+.004,'canada',0)
LEAF = [(-90,2030),(-45,1167),(-156,1069),(-1015,1220),(-899,900),(-919,827),(-1860,65),(-1648,-34),(-1614,-113),(-1800,-685),(-1258,-570),(-1185,-608),(-1080,-855),(-657,-401),(-546,-458),(-750,-1510),(-423,-1321),(-332,-1348),(0,-2000)]
LEAF = LEAF+[(-a, b) for a, b in LEAF[-2::-1]]
n = len(LEAF)
for side, d in ((-1, (-.017, -.032)), (1, (.032, .017))):
    g.poly([(FX+FW/2+a*FW/9600, -2.3+e, FZ+FW/4-b*FW/9600) for e in d for a, b in LEAF], [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)], 'canada', bevel=0)
tag(N0, 1)
# platform, shelters, car park
i0, i1 = at(RAIL, 13.4, 5.6)[2], at(RAIL, 34, 5.4)[2]
strip(RAIL[at(RAIL, 5.4, 2.6)[2]:i1], -2.05, -1.12, 0, .3, 'paper'); strip(RAIL[at(RAIL, 5.4, 2.6)[2]:i1], -1.27, -1.14, .3, .02, 'gold')
strip(RAIL[i0:i1], -5.6, -2.05, 0, .05, 'road'); keep.append((23, 2.2, 11.5, 2.6))
for x_ in (15.6, 20.6, 25.6):
    a, b, c = ontrack(x_, 1.72); h = Group(a, b, .3, c); h.box(0,-.1,0,1.5,.05,.85,'inset',0); h.box(0,0,.85,1.7,.6,.07,'gogreen2')
for x_ in (14.4, 18.2, 23, 28): a, b, c = ontrack(x_, 2.02); h = Group(a, b, 0, c); h.cyl(0,0,0,.05,3.3,'mark',8); h.box(0,.25,3.3,.1,.6,.06,'mark',0)
for j in range(17):
    for off in (2.75, 4.85):
        if random.random() < .72: a, b, c = ontrack(14.2+j*.92, off); auto(a, b, c+math.pi/2+random.uniform(-.03,.03), k=.92)

# ---------- GO train at the platform, nose to the crossing
LC, CK, GAP = 5.4, 1.2, .40                          # car length and scale, gap between cars
def onarc(d): i = max(0, min(len(RAIL)-2, int(d/.25))); return RAIL[i].lerp(RAIL[i+1], d/.25-i)
def lerp(T, z):
    for (a, p), (b, q) in zip(T, T[1:]):
        if z <= b: t = max(0, (z-a)/(b-a)); return p+(q-p)*t
    return T[-1][1]
WZ = [(.18,.62),(.42,.74),(1.2,.74),(1.78,.65),(1.92,.46)]           # half width by height
def car(d, first=False):                                             # d: distance of the car's middle along the track
    a_, b_ = onarc(d-.36*LC*CK), onarc(d+.36*LC*CK); g = Group((a_.x+b_.x)/2, (a_.y+b_.y)/2, .3, math.atan2(a_.y-b_.y, a_.x-b_.x), CK)
    x1 = LC/2; xs = x1-1.0 if first else x1
    def taper(x): return max(0, min(1, ((x1-.05*LC if x < 0 or not first else 9)*-1+abs(x)+.17*LC)/(.17*LC)))     # 1 at the low ends, 0 in the tall middle
    def zt(x, z):                                                    # roof comes down and floor comes up towards the ends
        t = taper(x); return 1.2+(z-1.2)*(1-.46*t) if z > 1.2 else .8-(.8-z)*(1-.42*t) if z < .8 else z
    Q = lambda x, z, s, e=0: (x, s*(lerp(WZ, z)+e), zt(x, z)+(e*.3 if z > 1.2 else 0))
    X = sorted({-x1, -x1+.05*LC, -x1+.22*LC, xs}|(set() if first else {x1-.05*LC, x1-.22*LC}))
    ring_ = [(-1,z) for z in (.18,.42,.8,1.2,1.78,1.92)]+[(1,z) for z in (1.92,1.78,1.2,.8,.42,.18)]; n = len(ring_)
    g.poly([Q(x, z, s) for x in X for s, z in ring_], [tuple(range(n)), tuple(range(len(X)*n-1, (len(X)-1)*n-1, -1))]+[(i*n+k, i*n+n+k, i*n+n+(k+1) % n, i*n+(k+1) % n) for i in range(len(X)-1) for k in range(n)], 'train', bevel=.025 if not first else 0)
    def patch(x0, x1_, lo, hi, mat, e=.012):                         # a panel that hugs both sides; lo and hi may be curves along x
        lo_, hi_ = (q if callable(q) else (lambda x, q=q: q) for q in (lo, hi)); xx = sorted({x0, x1_}|{x for x in X if x0 < x < x1_}|{x0+(x1_-x0)*i/24 for i in range(25) if callable(lo) or callable(hi)})
        for s in (-1, 1):
            zz = [0, 1/3, 2/3, 1]; vs = [Q(x, lo_(x)+(hi_(x)-lo_(x))*t, s, e) for x in xx for t in zz]
            g.poly(vs, [(i*4+k, i*4+4+k, i*4+5+k, i*4+k+1)[::-s] for i in range(len(xx)-1) for k in range(3)], mat, bevel=0)
    win = lambda x, w, lo, hi: patch(x-w/2, x+w/2, lo, hi, 'dark', .024)
    ease = lambda t: (lambda q: q*q*(3-2*q))(max(0, min(1, t)))
    end = x1-.16
    if first:                                                        # cab car: the green sweeps down and away from the white nose
        patch(-end, xs-.02, lambda x: 1.22+.54*ease((x-(xs-2.0))/1.95), 1.76, 'gogreen3'); patch(-end, xs-.1, .43, lambda x: .43+.40*(1-ease((x-(xs-1.9))/1.8)), 'gogreen')
    else: patch(-end, end, 1.22, 1.76, 'gogreen3'); patch(-end, end, .36, .80, 'gogreen3')      # two bands with white between
    for k in range(9):
        x = (-.30+.075*k)*LC
        if not first or x < xs-1.0: win(x, .29, 1.36, 1.62)
    for x in (.345, .395, .445):
        for s in ((-1,) if first else (-1, 1)): win(s*x*LC, .19, .90, 1.10)
    for k in range(5): win((-.11+.055*k)*LC, .22, .54, .72)
    for x in (-.205, .205):
        patch(x*LC-.19, x*LC+.19, .30, .98, 'steel', .018)
        for dx in (-.085, .085): win(x*LC+dx, .10, .48, .86)
    for x in (-.35, .35):                                            # wheels
        g.box(x*LC,0,-.02,1.0,.84,.34,'black',.02)
        for dx in (-.29, .29):
            for y_ in (-.42, .47): g.disc(x*LC+dx, y_, .06, .17, .05, 'sill', 18)
    for s in ((-1,) if first else (-1, 1)): g.box(s*(x1+.07),0,.42,.16,.74,.98,'black',.02)    # gangway in the gap
    if first:
        # rounded cab: upright below, windshield raked back into the roof, corners tapering in plan
        FXZ = [(.18,.20),(.42,.27),(.86,.28),(.98,.24),(1.24,.06),(1.5,-.17),(1.72,-.40),(1.84,-.56),(1.92,-.74)]
        def P(z, t, e=0):                    # t = -1..1 round the nose from side to side
            w, f_ = lerp(WZ, z), x1+lerp(FXZ, z); a = abs(t)*math.pi/2; k = .62
            return (xs+(f_-xs)*math.cos(a)**k+e, (w+e*.7)*math.copysign(math.sin(a)**.72, t), z+e*.35)
        def skin(zs, ts, mat, e=0):
            m_ = len(ts); g.poly([P(z, t, e) for z in zs for t in ts], [(i*m_+j, i*m_+j+1, (i+1)*m_+j+1, (i+1)*m_+j) for i in range(len(zs)-1) for j in range(m_-1)], mat, bevel=0, smooth=True)
        T_ = [-1+i/16 for i in range(33)]
        skin([.18,.26,.34,.42,.55,.7,.86,.92,.98,1.05,1.12,1.18,1.24,1.32,1.4,1.5,1.6,1.68,1.74,1.78,1.82,1.87,1.92], T_, 'train')
        g.poly([P(1.92, t) for t in T_], [tuple(range(33))], 'train', bevel=0); g.poly([P(.18, t) for t in T_], [tuple(range(33))[::-1]], 'black', bevel=0)
        zz = [1.0+.7*i/10 for i in range(11)]; nb = 15                              # black windshield, narrower at the top
        hw = lambda z: .70-.12*(z-1)/.7-(.05 if z < 1.03 or z > 1.67 else 0)
        g.poly([P(z, hw(z)*(-1+2*j/(nb-1)), .02) for z in zz for j in range(nb)], [(i*nb+j, i*nb+j+1, (i+1)*nb+j+1, (i+1)*nb+j) for i in range(10) for j in range(nb-1)], 'glass', bevel=0, smooth=True)
        for s in (-1, 1): g.poly([P(1.02+.42*i/6, s*(.98-(.17-.11*i/6)*(1-j/6)), .025) for i in range(7) for j in range(7)], [(i*7+j, i*7+j+1, (i+1)*7+j+1, (i+1)*7+j) for i in range(6) for j in range(6)], 'glass', bevel=0)
        def lampx(t, z, r_, mat, e=.03): c_ = P(z, t); g.poly([(c_[0]+e_, c_[1]+r_*math.cos(q), c_[2]+r_*math.sin(q)) for e_ in (-.06, e) for q in [math.pi*i/10 for i in range(20)]], [tuple(range(20))[::-1], tuple(range(20, 40))]+[(i, (i+1) % 20, 20+(i+1) % 20, 20+i) for i in range(20)], mat, bevel=0)
        for s in (-1, 1):
            lampx(s*.055, .82, .078, 'black'); lampx(s*.055, .82, .05, 'mark', .045)      # headlights in the middle
            lampx(s*.36, .74, .08, 'black'); lampx(s*.36, .74, .052, 'mark', .045); lampx(s*.50, .80, .075, 'black'); lampx(s*.50, .80, .05, 'lampred', .05)
        g.box(x1+.06,0,.02,.3,.5,.2,'black',.02)
        g.poly([(x1+.05,-.62,.14),(x1+.05,.62,.14),(x1+.42,.62,-.16),(x1+.42,-.62,-.16),(x1-.1,-.62,.14),(x1-.1,.62,.14),(x1-.1,.62,-.16),(x1-.1,-.62,-.16)], [(0,1,2,3),(4,7,6,5),(0,3,7,4),(1,5,6,2),(0,4,5,1),(3,2,6,7)], 'black', bevel=.01)
        hk, hm = (1.5, 'vellum') if frame == 'whistle' else (1, 'gold')          # the roof horns: the reason for the whole story; blue and larger in their own picture
        for s in (-.36,-.18,0,.18,.36):
            zz = 2.04+.07*(hk-1); a0, b0 = .035*hk, .10*(1+(hk-1)*.7); xa, xb = x1-1.0-.2*(hk-1), x1-.62+.16*(hk-1); y_ = s*(1+(hk-1)*.34); T2 = [k*math.pi/8 for k in range(16)]
            g.poly([(x, y_+q*math.cos(t), zz+q*math.sin(t)) for x, q in ((xa, a0), (xb, b0)) for t in T2], [tuple(range(16))[::-1], tuple(range(16, 32))]+[(k, (k+1) % 16, 16+(k+1) % 16, 16+k) for k in range(16)], hm, bevel=0)
            if hk > 1:                                                             # solid blue rims, as on the camera and the dome
                for x, q in ((xa, a0), (xb, b0)): g.poly([(x+e, y_+f*q*math.cos(t), zz+f*q*math.sin(t)) for e in (-.02, .02) for f in (.86, 1.08) for t in T2], [c for k in range(16) for n in ((k+1) % 16,) for c in ((k, n, 16+n, 16+k), (32+k, 48+k, 48+n, 32+n), (16+k, 16+n, 48+n, 48+k), (k, 32+k, 32+n, n))], 'vline', bevel=0)
        g.box(x1-.9,0,1.9,.1,.9,.12,'steel',0)
    return g
NT = count(); D0 = at(RAIL, 2.55, 1.1)[2]*.25-2.7+LC*CK/2; TRAIN = [car(D0+j*(LC*CK+GAP), j == 0) for j in range(4)][0]; tag(NT, 1)

# ---------- Mansion House: long brick building with a mansard roof, across the tracks
g = Group(1.15, 5.55, 0, .50, 1.05); keep.append((1.15, 5.55, 3.9, 2.9)); W2, D2, H2 = 6.6, 2.7, 2.25
g.box(0,0,0,W2,D2,H2,'brick2'); g.box(0,0,H2,W2+.2,D2+.2,.1,'mansard',0)
a, b, c, d = W2/2+.08, D2/2+.08, W2/2-.22, D2/2-.22
g.poly([(-a,-b,H2+.1),(a,-b,H2+.1),(a,b,H2+.1),(-a,b,H2+.1),(-c,-d,H2+1.0),(c,-d,H2+1.0),(c,d,H2+1.0),(-c,d,H2+1.0)], [(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], 'mansard', bevel=.02)
for i in range(7):
    x_ = -2.76+i*.92
    g.box(x_,-D2/2+.02,H2+.28,.44,.42,.56,'mansard',.01); g.box(x_,-D2/2-.2,H2+.36,.3,.04,.4,'mark',0)
    for dx in (-.15,.15): g.box(x_+dx,-D2/2-.01,1.38,.2,.05,.56,'inset',0); g.box(x_+dx,-D2/2-.01,.32,.2,.05,.62,'inset',0)
for y_ in (-.8,0,.8):
    g.box(-W2/2-.01,y_,1.38,.05,.24,.56,'inset',0); g.box(-W2/2-.01,y_,.3,.05,.4,.7,'inset',0); g.box(-W2/2+.02,y_,H2+.3,.42,.4,.5,'mansard',.01); g.box(-W2/2-.2,y_,H2+.38,.04,.28,.36,'mark',0)
g.box(1.6,.7,H2+1.0,.34,.34,.5,'brick2'); g.box(-1.9,.7,H2+1.0,.34,.34,.5,'brick2')
for j in range(6): a, b, c = ontrack(2.6+j*.95, -2.35); auto(a, b, c+math.pi/2, k=.85)
# hardware store and lumber yard behind it
g = Group(9.4, 8.35, 0, .42); keep.append((9.6, 8.4, 3.6, 2.2)); g.box(0,0,0,4.6,2.5,1.4,'paper'); g.box(0,-1.27,.72,4.62,.04,.3,'red',0); g.box(-.2,-1.3,.0,1.5,.2,1.85,'red'); g.box(-.2,-1.42,.1,.9,.04,.6,'inset',0); g.box(3.4,.2,0,2.2,2.0,1.1,'paper')

# ---------- south-west corner: small white garage and a broad dark-roofed house
g = Group(-3.7, .75, 0, -.78); keep.append((-3.7,.75,1.2,1.2)); g.wall = 'paper'; g.box(0,0,0,1.7,1.3,.95,'paper'); g.box(0,0,.95,1.8,1.4,.08,'stroof'); g.box(.2,-.66,.2,.6,.04,.5,'inset',0)
g = Group(-6.5, 1.75, 0, -.78, 1.15); keep.append((-6.5,1.75,2.2,2.2)); g.wall = 'wallb'; g.box(0,0,0,2.7,2.2,1.2,'wallb'); g.gable(0,0,1.2,2.7,2.2,1.25,'mansard'); g.box(-.6,-1.11,.35,.4,.04,.45,'inset',0); g.box(.6,-1.11,.35,.4,.04,.45,'inset',0)

# ---------- south-east corner: low brick shops with a coloured fascia, then two dark-roofed houses
g = Group(.55, -5.15, 0, -.785); keep.append((.55,-5.15,3.0,3.0)); g.box(0,0,0,4.9,2.5,.95,'brick'); g.box(-1.25,0,.95,2.5,2.62,.42,'mansard',.01); g.box(1.25,0,.95,2.5,2.62,.42,'red',.01)
g.poly([(-2.3,-1.15,1.37),(2.3,-1.15,1.37),(2.3,1.15,1.37),(-2.3,1.15,1.37),(-1.3,0,2.1),(1.3,0,2.1)], [(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)], 'stroof', bevel=0)
for x_ in (-1.8,-.9,.0,.9,1.8): g.box(x_,-1.26,.3,.56,.04,.46,'inset',0)
for y_ in (-.6,.5): g.box(-2.46,y_,.3,.04,.7,.48,'inset',0)
for x_, y_ in ((3.7,-8.6),(5.75,-10.7)):
    g = Group(x_, y_, 0, .785, 1.1); taken.append((x_, y_, 1.5)); g.wall = 'brick'; g.box(0,0,0,2.2,1.6,1.35,'brick'); g.gable(0,0,1.35,2.2,1.6,.95,'mansard'); g.box(-.5,-.81,.35,.34,.04,.48,'inset',0); g.box(.5,-.81,.35,.34,.04,.48,'inset',0)

# ---------- clock tower and 19 on the Park, south of Main Street (after photographs)
g = Group(8.15, -14.0, 0, -.12, 1.12); TOWER = (g.x, g.y); keep.append((g.x, g.y, 1.4, 1.4))
g.box(0,0,0,1.75,1.75,.22,'paper'); g.box(0,0,.22,1.2,1.2,6.0,'brick'); g.box(0,0,6.22,1.34,1.34,.12,'brick'); g.box(0,0,6.34,1.24,1.24,.18,'paper')
for q in range(4):
    h = Group(g.x, g.y, 0, g.r+q*math.pi/2, g.k)
    for sx_ in (-.3, 0, .3): h.box(sx_,-.605,5.28,.17,.04,.66,'inset',0)
    h.disc(0,-.60,4.5,.46,.06,'mark'); h.disc(0,-.66,4.5,.05,.03,'dark')
    h.box(0,-.68,4.5,.05,.02,.34,'dark',0); h.box(.11,-.68,4.48,.24,.02,.05,'dark',0)
    h.box(0,-.605,1.2,.26,.04,.7,'inset',0); h.box(0,-.605,2.7,.26,.04,.7,'inset',0)
g = Group(1.0, -19.2, 0, -.06, 1.05); keep.append((1.0, -19.0, 3.8, 3.4)); w, dd = 5.6, 5.0
g.box(0,0,0,w,dd,2.5,'brick'); 
for sg in (-1, 1):                                     # main roof, ridge running back
    vs = [(sg*(w/2+.16),-dd/2+.2,2.42),(sg*(w/2+.16),dd/2+.15,2.42),(0,dd/2+.15,4.9),(0,-dd/2+.2,4.9)]; vs += [(a,b,c+.12) for a,b,c in vs]
    f_ = [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]; g.poly(vs, f_ if sg > 0 else [q[::-1] for q in f_], 'roofa', bevel=.015)
prof = [(-w/2-.1,0),(w/2+.1,0),(w/2+.1,2.7),(1.05,4.25),(1.05,4.6),(.5,4.75),(.5,5.4),(0,5.55),(-.5,5.4),(-.5,4.75),(-1.05,4.6),(-1.05,4.25),(-w/2-.1,2.7)]
n = len(prof); vs = [(a,-dd/2-.12,b) for a,b in prof]+[(a,-dd/2+.22,b) for a,b in prof]
g.poly(vs, [tuple(range(n)), tuple(range(2*n-1,n-1,-1))]+[(k,n+k,n+(k+1)%n,(k+1)%n) for k in range(n)], 'brick', bevel=.02)
arch = [(-.62,1.9),(.62,1.9),(.62,2.75)]+[(.62*math.cos(a),2.75+.55*math.sin(a)) for a in (.4,.8,1.2,1.57,1.94,2.34,2.74)]+[(-.62,2.75)]
n = len(arch); vs = [(a,-dd/2-.16,b) for a,b in arch]+[(a,-dd/2-.1,b) for a,b in arch]
g.poly(vs, [tuple(range(n))]+[(k,n+k,n+(k+1)%n,(k+1)%n) for k in range(n)], 'inset', bevel=0)
g.box(0,-dd/2-.45,1.5,2.7,.9,.16,'mark'); g.box(0,-dd/2-.3,0,2.3,.5,1.3,'inset',0); g.box(-2.05,-dd/2-.13,.25,.9,.05,1.0,'inset',0); g.box(2.05,-dd/2-.13,.25,.45,.05,1.0,'inset',0)
for sx in (-1, 1):
    for yy in (-1.4,-.2,1.0): g.box(sx*(w/2+.01),yy,.8,.05,.5,1.0,'inset',0)



# ---------- north side of Main Street past the station
g = Group(11.6, -6.6, 0, -.785); keep.append((11.6,-6.6,2.6,2.6)); g.wall = 'paper'
g.box(0,0,0,4.0,2.3,2.0,'paper'); g.gable(0,0,2.0,4.0,2.3,1.3,'trunk'); 
for x_ in (-1.4,-.5,.5,1.4): g.box(x_,-1.16,1.2,.34,.04,.48,'inset',0)
g.box(0,-1.17,.1,3.4,.04,.62,'inset',0); g.box(0,-1.3,.8,3.8,.3,.08,'red',.01)
g = Group(17.6, -3.6, 0, .35, 1.05); keep.append((17.6,-3.6,2.6,2.0)); g.wall = 'brick'; g.box(0,0,0,3.8,2.1,2.0,'brick'); g.gable(0,0,2.0,3.8,2.1,1.0,'stroof')
for x_ in (-1.35,-.45,.45,1.35): g.box(x_,-1.06,1.15,.4,.04,.5,'inset',0); g.box(x_,-1.06,.2,.5,.04,.55,'inset',0)
g = Group(25.6, -2.6, 0, .02, 1.0); keep.append((25.6,-2.6,3.9,2.0)); g.box(0,0,0,6.2,2.5,3.9,'brick'); g.box(0,0,3.9,6.4,2.7,.14,'paper'); g.box(1,.2,4.04,1.4,.9,.45,'paper')
for f_ in range(5):
    for i in range(8): g.box(-2.72+i*.777,-1.26,.22+f_*.75,.42,.04,.44,'inset' if i not in (2,5) else 'mark',0)


# ---------- shops along Main Street
def shop(x, y, rot, w, h, wall, trim):
    g = Group(x, y, 0, rot); d = 2.2
    g.box(0, 0, 0, w, d, h, wall); g.box(0, -.04, h, w+.12, d+.12, .12, trim); g.box(0, -d/2+.02, h+.12, w*.5, .14, .24, wall)
    n = max(2, round(w/.62)); floors = 1 if h < 2.1 else 2
    for f in range(floors):
        for i in range(n):
            g.box((i-(n-1)/2)*w/n*.92, d/2+.01, .55+f*.95, .26, .05, .44, 'inset', 0)
            xx = (i-(n-1)/2)*w/n*.92; zz = 1.18+f*.8
            g.box(xx, -d/2-.01, zz, .26, .05, .44, 'inset', 0); g.box(xx, -d/2-.03, zz-.06, .36, .1, .05, trim, 0)
    for sx in (-1, 1): g.box(sx*(w/2+.005), 0, 1.2, .04, .3, .44, 'inset', 0)
    g.box(0, -d/2-.01, .12, w*.84, .05, .62, 'inset', 0)
    vs = [(-w*.46,-d/2,1.0),(w*.46,-d/2,1.0),(w*.46,-d/2-.42,.8),(-w*.46,-d/2-.42,.8)]
    g.poly(vs+[(a,b,c-.035) for a,b,c in vs], [(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7)], trim, bevel=0)

s_ = 0
for side, x0, x1 in ((1, 28, 13.6), (1, -6.6, -15), (-1, 24, 11.6), (-1, -8.2, -15)):   # +1 = north side
    i, end = at(MAIN, x0, -x0)[2], at(MAIN, x1, -x1)[2]; pos = i*.3; sd = -side
    while pos < end*.3:
        w = random.choice([1.7, 2.0, 2.3]); j = min(int((pos+w/2)/.3), len(MAIN)-2); p = MAIN[j]; t = (MAIN[j+1]-MAIN[j-1]).normalized()
        nn = Vector((-t.y, t.x))*side*-1; c = p.xy+nn*2.75; pos += w+.05
        if near(RAIL, *c) < 2.7 or near(NINTH, *c) < 2.1 or any(((c.x-a)/(rx+1))**2+((c.y-b)/(ry+1))**2 < 1 for a, b, rx, ry in keep): pos += .1; continue
        s_ += 1; hgt = random.choice([1.95, 2.5, 2.75]) if c.y > -9 else random.choice([1.7, 1.95])
        shop(c.x, c.y, math.atan2(-nn.y, -nn.x)+math.pi/2, w, hgt, ['brick','paper','walld','wallb'][s_ % 4], ['roofa','roofb','roofd','roofc'][(s_*3) % 4]); taken.append((c.x, c.y, 1.25))
# church on the west side
g = Group(-13.5, 3.2, 0, .3, 1.1); taken.append((-13.5, 3.2, 2.9)); g.wall = 'paper'
g.box(0,0,0,3.4,1.9,1.7,'paper'); g.gable(0,0,1.7,3.4,1.9,1.3,'roofd'); g.box(-2.0,0,0,1.05,1.05,3.1,'paper'); g.cyl(-2.0,0,3.1,.8,2.6,'roofd',4,r2=0)
for i in range(4): g.box(-.95+i*.75,-.96,.5,.26,.05,.8,'inset',0)
g.box(-2.0,-.53,0,.36,.05,.7,'inset',0); g.box(-2.0,-.53,2.0,.26,.05,.6,'inset',0)

# ---------- 1. speed camera on Ninth Line (tracing paper, larger than life) and a school
CAM = (6.6, 13.3); g = Group(*CAM, 0, -.12, 1.55); keep.append((6.6, 12.8, 2.2, 1.0))
def speedcam(g):
    g.box(0,0,0,1.3,1.1,.12,'paper'); g.cyl(0,0,.12,.13,2.2,'vellum',20,smooth=True); g.box(0,0,2.3,1.1,.8,1.2,'vellum',.05)
    def frame_box(g, x, y, z, w, d, h, t=.045):
        for sx in (-1, 1):
            for sy in (-1, 1): g.box(x+sx*w/2, y+sy*d/2, z, t, t, h, 'vline', 0)
            for zz in (z, z+h-t): g.box(x+sx*w/2, y, zz, t, d, t, 'vline', 0); g.box(x, y+sx*d/2, zz, w, t, t, 'vline', 0)
    frame_box(g, 0, 0, 2.3, 1.12, .82, 1.2)
    g.disc(-.16,-.42,2.98,.29,.05,'vline'); g.disc(-.16,-.47,2.98,.2,.05,'mark'); g.disc(-.16,-.52,2.98,.11,.04,'vline'); g.box(.32,-.42,2.8,.2,.04,.36,'vline',0)
NC = count()
if frame != 'whistle': speedcam(g); tag(NC, 2)
g = Group(22.6, 14.6, 0, .28, 1.05); keep.append((22.6, 14.3, 3.6, 2.0)); 
g.box(0,0,0,5.6,2.0,1.15,'wallb'); g.box(0,0,1.15,5.75,2.15,.12,'roofd'); g.box(-1.0,-.35,0,1.5,2.0,1.75,'brick'); g.box(-1.0,-.35,1.75,1.62,2.12,.12,'roofa'); g.box(-1.0,-1.36,0,.6,.05,.8,'inset',0)
for i in range(4): g.box(.35+i*.68,-1.01,.35,.46,.05,.5,'inset',0)
g.box(-2.35,-1.01,.35,.46,.05,.5,'inset',0); g.box(-3.3,-1.2,0,.06,.06,2.6,'mark',0); g.box(-2.95,-1.2,2.1,.66,.03,.42,'red',0)

# ---------- 2. Main Street level crossing
ra, ta = at(MAIN, 0, 0)[1], at(RAIL, 0, 0)[1]
Group(0, 0, 0, ta).box(0,0,.12,2.9,1.9,.115,'road',0)
for o_ in (-.36, .36): Group(0, 0, 0, ta).box(0,o_,.2,2.9,.09,.065,'steelrail',0)
NX = count()
for sg in (-1, 1):
    q, nr = gatepost(sg); ga = ta if math.cos(ta-math.atan2(nr.y, nr.x)) > 0 else ta+math.pi        # gate arm exactly parallel to the track
    g = Group(q.x, q.y, 0, ga, 1.25); f = Group(q.x, q.y, 0, ta, 1.25)      # the sign's face is parallel to it too
    g.box(0,0,0,.5,.5,.16,'paper'); f.cyl(0,0,.16,.07,2.75,'steel',14); g.box(0,0,.75,.34,.4,.4,'steel')
    for L, W_, y0, y1, m in ((.80,.165,-.09,-.13,'canada'),(.735,.10,-.13,-.15,'mark')):              # white crossbuck with a red outline
        for r_ in (.7, -.7):
            cs, sn = math.cos(r_), math.sin(r_); e = .002*(r_ > 0)
            vs = [(u*cs-v*sn, yy-e, 2.62+u*sn+v*cs) for yy in (y0, y1) for u, v in [(-L,-W_),(L,-W_),(L,W_),(-L,W_)]]
            f.poly(vs, [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)], m, bevel=0)
    f.box(0,-.08,1.76,.95,.06,.09,'mark',0)
    for sx in (-.36, .36): f.disc(sx,-.09,1.8,.2,.05,'black'); f.disc(sx,-.14,1.8,.13,.03,'lampred')
    for i in range(7): g.box(.32+i*.36,0,.9,.36,.09,.15,'canada' if i % 2 else 'mark',0)
tag(NX, 1)
# ---------- 3. proposed dome at Ballantrae Park (tracing paper), east of Highway 48
ND = count(); X, Y = DOME = (27.0, 33.2); DZ = height(X, Y); keep.append((X, Y-1.2, 6.9, 4.9))
g = Group(X, Y, DZ, .06, 1.02); A, B, C = 5.0, 3.0, 2.25; nu, nv = 96, 24
Group(X, Y, 0, .06).box(0, 0, DZ-.4, 11.0, 6.3, .47, 'paper')
def dp(u, v, k=1.0):
    e = .5; f = lambda q: math.copysign(abs(q)**e, q); cv = math.cos(v)**.7
    return (k*A*f(math.cos(u))*cv, k*B*f(math.sin(u))*cv, k*C*math.sin(v))
vs = [dp(2*math.pi*i/nu, math.pi/2*j/nv*.999) for j in range(nv+1) for i in range(nu)]
g.poly(vs, [(j*nu+i, j*nu+(i+1)%nu, (j+1)*nu+(i+1)%nu, (j+1)*nu+i) for j in range(nv) for i in range(nu)], 'vellum', bevel=0, smooth=True)
def rib(pts, r=.05):
    cu = bpy.data.curves.new('r','CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; sp = cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for q, p_ in zip(sp.points, pts): q.co = (*g.pt(*p_), 1)
    o = bpy.data.objects.new('rib', cu); S.collection.objects.link(o); cu.materials.append(M('vline'))
def surf(x, y):
    r = lambda k: dp(math.atan2(math.copysign(abs(y/B)**(1/.5), y), math.copysign(abs(x/A)**(1/.5), x)), k)
    lo, hi = 0, math.pi/2*.999
    for _ in range(26):
        m = (lo+hi)/2; q = r(m)
        if q[0]**2+q[1]**2 > x*x+y*y: lo = m
        else: hi = m
    return r(lo)
inside = lambda x, y: abs(x/A)**4+abs(y/B)**4 < .985
for sg in (-1, 1):
    for q in range(-7, 8):
        pts_ = [(q*1.05+sg*t*.1, t*.1) for t in range(-30, 31)]; pts_ = [p_ for p_ in pts_ if inside(*p_)]
        if len(pts_) > 3: rib([surf(a+1e-4, b+1e-4) for a, b in pts_], .028)
g.box(-.3,-B-.35,0,8.6,.95,.95,'vellum',.02); g.box(-.3,-B-.38,.95,8.8,1.1,.08,'vline',.01)
for i in range(20): g.box(-4.5+i*.443,-B-.84,.02,.07,.05,.93,'vline',0)
rib([(*dp(2*math.pi*i/nu, 0)[:2], .07) for i in range(nu+1)], .06)
tag(ND, 3)
if frame in ('whistle', 'cams'):                 # each project picture shows only its own subject in blue
    for o_ in list(S.collection.objects)[ND:]: bpy.data.objects.remove(o_)
# existing community centre and playing field beside it
cx, cy = 37.6, 32.6; z = height(cx, cy); g = Group(cx, cy, z, .05, 1.2); keep.append((cx, cy-.4, 3.8, 3.0)); g.wall = 'wallb'
g.box(-.6,1.2,0,3.4,1.7,1.0,'wallb'); g.gable(-.6,1.2,1.0,3.4,1.7,.7,'roofd'); g.box(0,-1.2,0,5.4,2.5,.07,'field')
for a_ in ((0,-2.35,5,.07),(0,-.05,5,.07),(-2.5,-1.2,.07,2.3),(2.5,-1.2,.07,2.3),(0,-1.2,.07,2.3)): g.box(a_[0],a_[1],.07,a_[2],a_[3],.02,'mark',0)

# ---------- fill: Stouffville streets, Ballantrae village, hamlets, farmland, woods
def scatter(n, x0, x1, y0, y1, k, gap=1.35, rots=(0,.2,-.3,math.pi/2), test=None):
    for _ in range(n*14):
        x, y = random.uniform(x0, x1), random.uniform(y0, y1)
        if n and free(x, y, gap*k) and (test is None or test(x, y)) and height(x-1, y-1) == height(x+1, y+1):
            z = height(x, y); before = len(S.collection.objects); house(x, y, random.choice(rots), k); taken.append((x, y, 1.4*k)); n -= 1
            if z:
                for o in S.collection.objects[before:]: o.location.z += z
scatter(38, -30, 0, 2, 20, 1.0, test=lambda x, y: x+y < 15)
scatter(18, -26, 3, -19, -3, 1.0, test=lambda x, y: y < x*.52-2.5 and x+y > -40)
scatter(4, 11, 19, 9, 16, .95); scatter(6, 30, 40, -5, 2, 1.0); scatter(9, 20, 36, 8.5, 16, 1.0); scatter(5, 14, 24, -13, -6, 1.0)
scatter(17, 6, 22, 33, 44, 1.15, 1.2); scatter(5, 2, 12, 18, 24, .95); scatter(6, 20, 37, 20, 23, .9)
# farms
for fx, fy, fr in ((-24, 27.5, .3), (-3, 36, -.2), (41, 15, .2)):
    if not free(fx, fy, 2): continue
    g = Group(fx, fy, height(fx, fy), fr, 1.2); g.wall = 'wallc'; taken.append((fx, fy, 3.4))
    g.box(0,0,0,3.2,2.0,1.5,'wallc'); g.gable(0,0,1.5,3.2,2.0,1.2,'roofa'); g.cyl(2.3,.3,0,.55,2.9,'paper',24); g.cyl(2.3,.3,2.9,.58,.45,'roofd',24,r2=.1); g.box(0,-1.01,0,.9,.05,1.0,'inset',0)
def fieldpatch(x, y, w, d, r, m):       # ploughed field: corrugated card
    if not free(x, y, max(w, d)*.42): return
    g = Group(x, y, 0, r); n = int(d/.42)
    for i in range(n): g.box(0, (i-(n-1)/2)*.42, 0, w, .27, .12, m, .02)
    keep.append((x, y, w*.6, d*.6))
for a_ in ((-15,28.5,7,4.5,.35,'crop'),(-31,31,8,5,.3,'crop2'),(3,24,5,3.4,.5,'crop'),(14,21.5,5.5,3.5,.62,'crop2'),(35.5,15,6,4,.1,'crop'),(43,22,7,5,.2,'crop2'),(-7,33,6,4,.45,'crop2'),(45,11,7,4,0,'crop'),(-40,8,8,5,.4,'crop2'),(22,17,3.5,2.6,.6,'crop')): fieldpatch(*a_)
for _ in range(2600):
    x, y = random.uniform(-52, 56), random.uniform(-24, 52); w = noise.noise(Vector((x*.12, y*.12, 3)))
    if y < -9 and x > 0 and x+y > -9 and near(MAIN, x, y) < 4.5: continue
    lim = .02 if y < 16 else -.12
    if x < -4 and y > 25-.12*x*0: lim = .16
    if w > lim and free(x, y, .5): tree(x, y, random.uniform(.8, 1.4)*(1.1 if y > 20 else 1), height(x, y)); taken.append((x, y, .52))
for i in range(at(MAIN, 27, -26)[2], at(MAIN, -15, 15)[2], 15):
    p = MAIN[i]; t = (MAIN[i+1]-MAIN[i-1]).normalized()
    for sd in (-1, 1):
        x, y = p.x-t.y*sd*1.24, p.y+t.x*sd*1.24
        if near(RAIL, x, y) > 1.9 and abs(p.x) > 3.2 and not (sd > 0 and 2 < p.x < 9.5) and not (sd < 0 and p.x < 6.5 and p.x > 0) and not (frame == 'whistle' and sd < 0 and p.x > 0): lamp(x, y, True, -.1)
for x, sd in ((3.6,1),(8.6,-1),(11.4,1),(15.5,-1),(-4.6,-1),(-7.6,1),(-10.5,-1),(19,1)):
    p, a, i = at(MAIN, x, -x); auto(p.x-math.sin(a)*.46*sd, p.y+math.cos(a)*.46*sd, a+(math.pi if sd > 0 else 0))
for x, y in ((14.6,-1.8),(15.3,-5.6),(20.6,-1.6),(21.2,-4.2),(20.2,-6.2),(22.3,-6.4),(13.8,-4.0),(-1.5,-3.1),(-2.6,-4.4),(-5.0,-1.2),(7.2,7.9),(12.9,9.4),(-1.2,-7.4),(1.7,-8.9)): tree(x, y, 1.0)
PTS = {'camera': (CAM[0], CAM[1], 5.6), 'crossing': (TRAIN.x-.3, TRAIN.y, 2.75), 'dome': (X, Y, DZ+C+.2), 'camera_c': (CAM[0], CAM[1], 2.6), 'crossing_c': (3.5, .5, 1.4),
       'dome_c': (X, Y, DZ+1.2), 'lake': (*LAKE, .4), 'ballantrae': (13, 38, PZ+2.2), 'tower': (*TOWER, 7.5), 'stouffville': (-8, 9, 3)}

# ---------- light, camera
su = bpy.data.lights.new('sun', 'SUN'); su.energy = 3.05; su.angle = math.radians(4); su.color = (1, .95, .88)
so = bpy.data.objects.new('sun', su); S.collection.objects.link(so); so.rotation_euler = (math.radians(52), 0, math.radians(-58))
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; nt = W.node_tree; nt.nodes.clear()
lp = nt.nodes.new('ShaderNodeLightPath'); b1 = nt.nodes.new('ShaderNodeBackground'); b2 = nt.nodes.new('ShaderNodeBackground')
b1.inputs[0].default_value = lin('#cfd0f1'); b1.inputs[1].default_value = .40; b2.inputs[0].default_value = lin(MIST)
mx = nt.nodes.new('ShaderNodeMixShader'); ou = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(b1.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], ou.inputs[0])
cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); S.collection.objects.link(co); S.camera = co
focus, fst = (6, 0, 1), .3
if frame == 'wide': loc, look, cd.lens = Vector((9, -53, 29.5)), Vector((6.6, 6.0, 3.0)), 45; cd.shift_y = .062; res = (2560, 1440)
elif frame == 'tall': loc, look, cd.lens = Vector((13, -66, 41)), Vector((13.6, 6, 3.6)), 52; cd.shift_y = .12; res = (1290, 1660)
elif frame == 'whistle': loc, look, cd.lens = Vector((-3.2, -17.5, 9.6)), Vector((6.0, 1.6, 1.5)), 35; res = (1600, 1100); focus = (4, 1, 1.5); fst = .5
elif frame == 'cams': loc, look, cd.lens = Vector((1.5, -5.5, 12.5)), Vector((8.2, 14.2, 2.6)), 38; res = (1600, 1100); focus = (*CAM, 3); fst = .5
elif frame == 'dome': loc, look, cd.lens = Vector((18.5, 3, 18)), Vector((27.6, 33, PZ+.6)), 43; res = (1600, 1100); focus = (*DOME, PZ+1); fst = .5
co.location = loc; co.rotation_euler = (look-loc).to_track_quat('-Z', 'Y').to_euler()
cd.dof.use_dof = True; cd.dof.focus_distance = (Vector(focus)-loc).length; cd.dof.aperture_fstop = fst
S.render.resolution_x, S.render.resolution_y = res; S.render.resolution_percentage = pct
S.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
S.cycles.device = 'GPU'; S.cycles.samples = samples; S.cycles.use_denoising = True; S.cycles.max_bounces = 6
S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'
S.render.image_settings.file_format = 'PNG'; S.render.filepath = out
bpy.context.view_layer.update()
pts = PTS
json.dump({k: [round(q.x*100, 2), round((1-q.y)*100, 2)] for k, q in ((k, world_to_camera_view(S, co, Vector(v))) for k, v in pts.items())}, open(out.replace('.png', '.json'), 'w'))
if mode == 'mask':
    m = bpy.data.materials.new('mask'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); oi = nt.nodes.new('ShaderNodeObjectInfo'); em = nt.nodes.new('ShaderNodeEmission'); cb = nt.nodes.new('ShaderNodeCombineColor')
    for i in range(3):
        c = nt.nodes.new('ShaderNodeMath'); c.operation = 'COMPARE'; c.inputs[1].default_value = i+1; c.inputs[2].default_value = .1; nt.links.new(oi.outputs['Object Index'], c.inputs[0]); nt.links.new(c.outputs[0], cb.inputs[i])
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(cb.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], o_.inputs[0])
    S.view_layers[0].material_override = m; b2.inputs[0].default_value = (0,0,0,1); S.cycles.use_denoising = False; S.view_settings.view_transform = 'Raw'
print('BUILD', round(time.time()-T0, 1), 's', len(S.collection.objects)); bpy.ops.render.render(write_still=True); print('TOTAL', round(time.time()-T0, 1))
