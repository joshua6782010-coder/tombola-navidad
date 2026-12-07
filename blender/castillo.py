# Castillo mágico navideño (diseño propio) para el fondo del Cáliz de Fuego. Ejecutar desde tombola-navidad/:
#   blender -b -P blender/castillo.py
# Sale castillo.json (glTF con binario base64). El frente mira a -Y en Blender (= hacia la cámara en three.js).
import bpy, bmesh, math, os, json, base64, random
from mathutils import Vector, noise

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLTF = os.path.join(ROOT, "castillo.gltf")
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

def mat(name, color, rough=0.85, emit=None, strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = strength
    return m

STONE = mat("Piedra", (0.20, 0.21, 0.26))
STONE2 = mat("PiedraOscura", (0.13, 0.14, 0.18))
SLATE = mat("Pizarra", (0.07, 0.09, 0.14), 0.6)
SNOW = mat("Nieve", (0.85, 0.9, 1.0), 0.9)
ROCK = mat("Roca", (0.09, 0.09, 0.11), 0.95)
WIN = mat("Ventana", (1.0, 0.7, 0.3), 0.5, (1.0, 0.62, 0.22), 1.0)
LR = mat("LuzRoja", (1, 0.1, 0.1), 0.5, (1.0, 0.12, 0.1), 1.0)
LG = mat("LuzVerde", (0.1, 1, 0.3), 0.5, (0.15, 1.0, 0.35), 1.0)
LY = mat("LuzOro", (1, 0.8, 0.3), 0.5, (1.0, 0.78, 0.3), 1.0)
PINE = mat("Pino", (0.02, 0.1, 0.05), 0.8)

parts = {}  # material -> lista de objetos (se unen por material para pocas llamadas de dibujo)
def put(o, m):
    o.data.materials.clear(); o.data.materials.append(m); parts.setdefault(m.name, []).append(o); return o

def box(c, s, m, rz=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.scale = s; o.rotation_euler = (0, 0, rz)
    return put(o, m)

def cyl(c, r, h, m, v=14):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=(c[0], c[1], c[2] + h / 2)); return put(bpy.context.object, m)

def cone(c, r, h, m, v=14, r2=0):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=h, location=(c[0], c[1], c[2] + h / 2)); return put(bpy.context.object, m)

def window(x, y, z, w=0.32, h=0.55, rz=0):
    # ventana arqueada vista desde -Y: caja delgada + medio cilindro arriba
    box((x, y, z), (w, 0.08, h), WIN, rz)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=w / 2, depth=0.08, location=(x, y, z + h / 2), rotation=(math.pi / 2, 0, rz))
    put(bpy.context.object, WIN)

def crenels(x0, x1, y, z, depth=0.5):
    n = max(2, int(abs(x1 - x0) / 0.55))
    for i in range(n):
        if i % 2 == 0:
            x = x0 + (x1 - x0) * (i + 0.5) / n
            box((x, y, z + 0.18), (abs(x1 - x0) / n, depth, 0.36), STONE)

def tower(x, y, r, h, roof, base=0, wins=3, flag=False):
    cyl((x, y, base), r, h, STONE)
    cyl((x, y, base + h), r * 1.14, 0.35, STONE2)              # cornisa
    for k in range(10):                                          # almenas
        a = 2 * math.pi * k / 10
        box((x + math.cos(a) * r * 1.08, y + math.sin(a) * r * 1.08, base + h + 0.5), (0.3, 0.3, 0.32), STONE, a)
    cone((x, y, base + h + 0.3), r * 1.05, roof, SLATE)
    cone((x, y, base + h + 0.3 + roof * 0.55), r * 1.05 * 0.47, roof * 0.47, SNOW)   # nieve en la punta
    cone((x, y, base + h + 0.3), r * 1.1, roof * 0.12, SNOW, r2=r * 0.95)            # nieve en el alero
    for i in range(wins):
        z = base + h * (0.3 + 0.55 * i / max(1, wins - 1)) if wins > 1 else base + h * 0.6
        window(x + random.uniform(-0.2, 0.2) * r, y - r * 0.98, z)
    if flag:
        box((x, y, base + h + roof + 0.9), (0.05, 0.05, 1.4), STONE2)

def hall(x, y, w, d, h, roof, base=0, rows=2):
    box((x, y, base + h / 2), (w, d, h), STONE)
    # tejado a dos aguas (prisma) + nieve en la cumbrera
    for m, s, dz in ((SLATE, 1.0, 0), (SNOW, 0.42, roof * 0.58)):
        bm = bmesh.new(); hw, hd = w / 2 + 0.15, d / 2 * s + 0.15 * s
        zb = base + h + dz; zt = base + h + roof
        vs = [bm.verts.new(v) for v in [(-hw, -hd, zb), (hw, -hd, zb), (hw, hd, zb), (-hw, hd, zb), (-hw, 0, zt), (hw, 0, zt)]]
        for f in [(0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]: bm.faces.new([vs[i] for i in f])
        me = bpy.data.meshes.new("roof"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("roof", me); scn.collection.objects.link(o); o.location = (x, y, 0); put(o, m)
    n = max(2, int(w / 1.1))
    for row in range(rows):
        for i in range(n):
            window(x - w / 2 + (i + 0.5) * w / n, y - d / 2 - 0.02, base + h * (0.32 + 0.4 * row), 0.36, 0.8 if row == 0 else 0.6)

def lights(pts, z):
    for i, (x, y) in enumerate(pts):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.17, location=(x, y, z))
        put(bpy.context.object, (LR, LG, LY)[i % 3])

# ---------- Peñasco ----------
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=(0, 1, -4.2))
cliff = bpy.context.object; cliff.scale = (19, 9, 4.6)
bpy.ops.object.transform_apply(scale=True)
for v in cliff.data.vertices:
    p = v.co; n = noise.noise(p * 0.22) * 2.2 + noise.noise(p * 0.7) * 0.6
    p += p.normalized() * n
    if p.z > -0.1: p.z = -0.1 + (p.z + 0.1) * 0.08     # cima casi plana
put(cliff, ROCK)
box((0, 1, 0.0), (24.5, 8.5, 0.2), SNOW)                   # nieve en la meseta
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=(19.5, 1.5, -3.5))
c2 = bpy.context.object; c2.scale = (3.2, 3.2, 4.2); bpy.ops.object.transform_apply(scale=True)
for v in c2.data.vertices: v.co += v.co.normalized() * noise.noise(v.co * 0.6) * 0.8
put(c2, ROCK)

# ---------- Castillo ----------
hall(0.5, 1.2, 9.5, 3.6, 5.2, 3.4, rows=2)          # gran comedor
hall(-7.8, 1.6, 4.2, 3.2, 4.2, 2.4)
hall(8.2, 0.6, 4.4, 3.0, 6.4, 2.6)
hall(-1.2, -2.4, 3.2, 1.8, 3.4, 1.8, rows=1)          # portón
tower(-4.6, 0.3, 1.6, 11.0, 5.2, wins=4, flag=True)  # torre del homenaje
tower(5.9, 2.4, 1.2, 14.5, 5.8, wins=5, flag=True)   # torre más alta
tower(-2.0, 3.6, 1.0, 12.5, 5.0, wins=4)
tower(-9.5, -1.2, 1.0, 7.0, 3.6)
tower(-12.2, 2.0, 0.95, 9.2, 4.2, wins=3)
tower(10.6, -1.4, 1.1, 8.2, 4.0)
tower(3.1, -2.6, 0.75, 6.2, 3.0, wins=2)
tower(12.8, 3.0, 0.8, 6.2, 3.2, wins=2)
tower(1.4, 4.2, 0.7, 9.6, 3.6, wins=3)
tower(19.5, 1.5, 0.9, 5.5, 3.2, base=0.0, wins=2)    # torre aislada en el peñasco
# murallas del frente con almenas
for x0, x1 in ((-12.2, -9.5), (-9.5, -2.8), (0.4, 3.1), (3.1, 10.6)):
    y = -2.0 if x1 < 0 else -2.6
    box(((x0 + x1) / 2, y, 1.4), (abs(x1 - x0), 0.6, 2.8), STONE2)
    crenels(x0, x1, y, 2.8)
    lights([(x0 + (x1 - x0) * k / 10, y - 0.35) for k in range(11)], 2.6)
# puente cubierto hacia la torre aislada
box((16.2, 1.5, 3.4), (6.0, 1.0, 1.2), STONE)
box((16.2, 1.5, 4.3), (6.2, 1.3, 0.25), SLATE)
box((16.2, 1.5, 4.5), (6.2, 0.6, 0.12), SNOW)
for x in (14.0, 16.2, 18.2):
    box((x, 1.5, 0.5), (0.6, 0.8, 5.6), STONE2)
for x in (13.8, 14.9, 16.0, 17.1, 18.2): window(x, 0.98, 3.4, 0.26, 0.4)
# luces en la cornisa del comedor y árbol navideño gigante en el patio
lights([(0.5 - 4.6 + 9.2 * k / 16, 1.2 - 1.95) for k in range(17)], 5.3)
for i, (r, z) in enumerate([(1.6, 0), (1.25, 1.4), (0.9, 2.6), (0.55, 3.6)]):
    cone((-1.2, -4.6, 0.1 + z), r, 2.0, PINE, v=10)
cone((-1.2, -4.6, 5.5), 0.22, 0.5, LY, v=5)
for k in range(26):
    a = k * 2.4; z = 0.4 + k * 0.17; r = 1.5 - z * 0.3
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.14, location=(-1.2 + math.cos(a) * r, -4.6 + math.sin(a) * r, z + 0.1))
    put(bpy.context.object, (LR, LY, LG)[k % 3])

# ---------- unir por material y exportar ----------
for name, objs in parts.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); o = bpy.context.object; o.name = "C_" + name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for p in o.data.polygons: p.use_smooth = name in ("Piedra", "PiedraOscura") and False
bpy.ops.export_scene.gltf(filepath=GLTF, export_format='GLTF_SEPARATE', export_apply=True, export_yup=True)
j = json.load(open(GLTF, encoding="utf-8"))
binp = os.path.join(ROOT, j["buffers"][0]["uri"])
j["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(open(binp, "rb").read()).decode()
json.dump(j, open(os.path.join(ROOT, "castillo.json"), "w", encoding="utf-8"), separators=(",", ":"))
os.remove(GLTF); os.remove(binp)
print("OK -> castillo.json")

# ---------- vista previa ----------
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scn.collection.objects.link(cam)
cam.location = (0, -42, 6); cam.rotation_euler = (math.radians(86), 0, 0); cam.data.lens = 40; scn.camera = cam
sun = bpy.data.objects.new("moon", bpy.data.lights.new("moon", 'SUN')); scn.collection.objects.link(sun)
sun.rotation_euler = (0.9, -0.5, 0.3); sun.data.energy = 1.2; sun.data.color = (0.6, 0.7, 1)
w = bpy.data.worlds.new("w"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.01, 0.015, 0.045, 1)
scn.render.engine = 'BLENDER_EEVEE'
scn.render.resolution_x, scn.render.resolution_y = 1200, 650
scn.render.filepath = os.path.join(ROOT, "blender", "castillo-preview.png")
bpy.ops.render.render(write_still=True)
