# Cáliz de fuego navideño — modelo para web. Ejecutar desde tombola-navidad/:
#   blender -b -P blender/caliz.py
# Sale caliz.json (glTF con el binario en base64, porque los hosts estáticos/artifacts no siempre sirven .glb)
import bpy, bmesh, math, os, json, base64, random
from mathutils import Vector, noise

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLTF = os.path.join(ROOT, "caliz.gltf")
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

def mat(name, color, metal=0.0, rough=0.5, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = 1.0
    return m

WOOD  = mat("MaderaVieja", (0.10, 0.055, 0.03), 0.0, 0.72)
WOODL = mat("MaderaTallada", (0.20, 0.11, 0.05), 0.0, 0.6)
GOLD  = mat("Oro", (1.0, 0.72, 0.36), 1.0, 0.28)
STONE = mat("Piedra", (0.16, 0.17, 0.21), 0.0, 0.88)
STONEL= mat("PiedraClara", (0.24, 0.25, 0.30), 0.0, 0.8)
RUBY  = mat("Rubi", (0.55, 0.01, 0.03), 0.2, 0.08)
EMER  = mat("Esmeralda", (0.02, 0.32, 0.12), 0.2, 0.08)
PINE  = mat("Pino", (0.02, 0.12, 0.06), 0.0, 0.7)
HOLLY = mat("Acebo", (0.01, 0.16, 0.06), 0.0, 0.25)
BERRY = mat("Baya", (0.6, 0.01, 0.02), 0.0, 0.2)
RIBBON= mat("Liston", (0.5, 0.02, 0.04), 0.0, 0.35)

def finish(o, m, smooth=True):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    return o

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object; o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o

def lathe(name, prof, seg, m, rough=0.0, smooth=False):
    """Revoluciona un perfil (r, z). rough = tallado irregular (fracción del radio)."""
    bm = bmesh.new(); rings = []
    for j, (r, z) in enumerate(prof):
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            k = 1 + rough * noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, z * 3.1))) if r > 0 else 1
            ring.append(bm.verts.new((r * k * math.cos(a), r * k * math.sin(a), z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(seg):
            a, b = rings[j][i], rings[j][(i + 1) % seg]
            c, d = rings[j + 1][(i + 1) % seg], rings[j + 1][i]
            try: bm.faces.new((a, b, c, d))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scn.collection.objects.link(o)
    return finish(o, m, smooth)

def torus(z, R, r, m, segs=48):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=segs, minor_segments=8, location=(0, 0, z))
    return finish(bpy.context.object, m)

# ---------- Pedestal de piedra (octagonal, escalonado) ----------
P = []
P.append(lathe("p1", [(0, 0), (1.32, 0), (1.32, 0.16), (1.18, 0.16), (1.18, 0.26), (0, 0.26)], 8, STONE))
P.append(lathe("p2", [(0, 0.26), (0.92, 0.26), (0.86, 0.34), (0.82, 0.78), (0.88, 0.84), (0, 0.84)], 8, STONEL, rough=0.02))
P.append(lathe("p3", [(0, 0.84), (1.06, 0.84), (1.08, 0.92), (1.02, 0.98), (0, 0.98)], 8, STONE))
for z in (0.885,):
    o = lathe("filete", [(1.085, z - 0.012), (1.095, z), (1.085, z + 0.012)], 8, GOLD); P.append(o)
plinth = join(P, "Plinth")
TOP = 0.98

# ---------- Cáliz de madera tallada (rústico, facetado) ----------
S = 0.82  # escala del perfil
prof = [(0, 0), (0.62, 0), (0.66, 0.06), (0.60, 0.14), (0.46, 0.22), (0.32, 0.34), (0.24, 0.52),
        (0.22, 0.66), (0.30, 0.76), (0.33, 0.84), (0.27, 0.94), (0.21, 1.04), (0.22, 1.14),
        (0.36, 1.26), (0.56, 1.40), (0.71, 1.60), (0.79, 1.84), (0.82, 2.06), (0.84, 2.14),
        (0.76, 2.16), (0.72, 2.00), (0.64, 1.80), (0.46, 1.62), (0, 1.58)]
prof = [(r * S, TOP + z * S) for r, z in prof]
cup = lathe("Cup", prof, 14, WOOD, rough=0.06)
# vetas talladas: costillas verticales en la copa
G = [cup]
for i in range(14):
    a = 2 * math.pi * (i + 0.5) / 14
    pts = []
    for z in [1.30, 1.45, 1.62, 1.82, 2.02]:
        r = next(rr for (rr, zz) in zip([p[0] for p in prof], [p[1] for p in prof]) if zz >= TOP + z * S) if False else None
    # costilla = cilindro delgado curvado (aprox. con 4 tramos)
    seg = []
    prev = None
    for z in [1.28, 1.44, 1.64, 1.86, 2.06]:
        # radio exterior en z por interpolación del perfil exterior
        out = [(r, zz) for (r, zz) in prof[:19]]
        zz = TOP + z * S
        for k in range(len(out) - 1):
            if out[k][1] <= zz <= out[k + 1][1]:
                t = (zz - out[k][1]) / max(1e-6, out[k + 1][1] - out[k][1]); rr = out[k][0] + (out[k + 1][0] - out[k][0]) * t; break
        p = Vector((rr * math.cos(a), rr * math.sin(a), zz))
        if prev is not None:
            d = p - prev
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.022, depth=d.length, location=(p + prev) / 2)
            o = bpy.context.object; o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
            G.append(finish(o, WOODL))
        prev = p
# aros de oro: borde, base de copa y nudo del tallo
G.append(torus(TOP + 2.15 * S, 0.80 * S, 0.035, GOLD, 56))
G.append(torus(TOP + 1.27 * S, 0.37 * S, 0.03, GOLD))
G.append(torus(TOP + 0.80 * S, 0.33 * S, 0.028, GOLD))
G.append(torus(TOP + 0.03 * S, 0.64 * S, 0.026, GOLD, 56))
# gemas: rubíes y esmeraldas con engaste de oro
for i in range(8):
    a = 2 * math.pi * i / 8
    z = TOP + 1.72 * S; r = 0.75 * S + 0.02
    loc = Vector((r * math.cos(a), r * math.sin(a), z))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.065, location=loc)
    g = bpy.context.object; g.scale = (0.75, 0.75, 1.05); g.rotation_euler = (0, math.pi / 2 - 0.25, a)
    G.append(finish(g, RUBY if i % 2 == 0 else EMER, smooth=False))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.014, major_segments=16, minor_segments=6,
                                     location=loc, rotation=(0, math.pi / 2 - 0.25, a))
    G.append(finish(bpy.context.object, GOLD))
goblet = join(G, "Goblet")

# ---------- Corona de pino y acebo alrededor del pie ----------
W = []
RW, ZW = 0.86, TOP + 0.07
for i in range(110):
    a = 2 * math.pi * i / 110 + random.uniform(-0.03, 0.03)
    rr = RW + random.uniform(-0.1, 0.1); z = ZW + random.uniform(-0.02, 0.09)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.035, depth=0.26, location=(rr * math.cos(a), rr * math.sin(a), z))
    o = bpy.context.object
    o.rotation_euler = (random.uniform(1.2, 1.9), random.uniform(-0.5, 0.5), a + random.uniform(-1.2, 1.2))
    W.append(finish(o, PINE, smooth=False))
for i in range(9):  # racimos de acebo
    a = 2 * math.pi * i / 9 + 0.2
    c = Vector((RW * math.cos(a), RW * math.sin(a), ZW + 0.1))
    for s in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c + Vector((0, 0, 0.01)))
        lf = bpy.context.object; lf.scale = (0.2, 0.08, 0.012)
        lf.rotation_euler = (0.25 * s, 0.15, a + math.pi / 2 + s * 0.7)
        bev = lf.modifiers.new("b", 'BEVEL'); bev.width = 0.03; bev.segments = 2
        bpy.context.view_layer.objects.active = lf; bpy.ops.object.modifier_apply(modifier="b")
        W.append(finish(lf, HOLLY))
    for k in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.04,
                                             location=c + Vector((0.04 * math.cos(k * 2.1), 0.04 * math.sin(k * 2.1), 0.05)))
        W.append(finish(bpy.context.object, BERRY))
# moño rojo al frente (lado -Y en Blender = frente en three)
for s in (-1, 1):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.1, minor_radius=0.03, major_segments=20, minor_segments=8,
                                     location=(s * 0.1, -RW - 0.05, ZW + 0.12), rotation=(math.pi / 2, 0.5 * s, 0))
    o = bpy.context.object; o.scale = (1.3, 1, 0.7); W.append(finish(o, RIBBON))
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.05, location=(0, -RW - 0.06, ZW + 0.12))
W.append(finish(bpy.context.object, RIBBON))
join(W, "Wreath")

RIM = TOP + 2.15 * S
print("RIM_Z", round(RIM, 4), "RIM_R", round(0.76 * S, 4))

# ---------- exportar y empaquetar en JSON ----------
bpy.ops.export_scene.gltf(filepath=GLTF, export_format='GLTF_SEPARATE', export_apply=True, export_yup=True)
j = json.load(open(GLTF, encoding="utf-8"))
binp = os.path.join(ROOT, j["buffers"][0]["uri"])
j["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(open(binp, "rb").read()).decode()
json.dump(j, open(os.path.join(ROOT, "caliz.json"), "w", encoding="utf-8"), separators=(",", ":"))
os.remove(GLTF); os.remove(binp)
print("OK -> caliz.json")

# ---------- vista previa ----------
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scn.collection.objects.link(cam)
cam.location = (0, -6.4, 2.6); cam.rotation_euler = (math.radians(83), 0, 0); scn.camera = cam
for loc, e, c in [((3, -3, 5), 600, (1, .85, .7)), ((-3, 2, 3), 300, (.4, .6, 1)), ((0, 0, RIM + 0.3), 150, (.4, .8, 1))]:
    L = bpy.data.objects.new("l", bpy.data.lights.new("l", 'POINT')); L.location = loc; L.data.energy = e; L.data.color = c
    scn.collection.objects.link(L)
w = bpy.data.worlds.new("w"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.01, 0.015, 0.04, 1)
scn.render.engine = 'BLENDER_EEVEE'
scn.render.resolution_x, scn.render.resolution_y = 800, 900
scn.render.filepath = os.path.join(ROOT, "blender", "caliz-preview.png")
bpy.ops.render.render(write_still=True)
