# Tómbola navideña — modelo para web (GLB). Ejecutar:
# blender -b -P blender/tombola.py
import bpy, math, os
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tombola.gltf")

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

def mat(name, color, metal=0.0, rough=0.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m

BRASS = mat("Laton", (0.95, 0.68, 0.30), 1.0, 0.22)
BRASS_D = mat("LatonOscuro", (0.62, 0.40, 0.16), 1.0, 0.35)
RED = mat("LacaRoja", (0.55, 0.02, 0.04), 0.0, 0.18)
WOOD = mat("Nogal", (0.16, 0.07, 0.03), 0.0, 0.45)
CREAM = mat("Marfil", (0.92, 0.86, 0.74), 0.0, 0.3)

def assign(o, m):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def rod(a, b, r, m, verts=10, name="rod"):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.name = name
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return assign(o, m)

def torus(loc, R, r, m, rot=(0, math.pi / 2, 0), name="ring"):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=64, minor_segments=10,
                                     location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    return assign(o, m)

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object; o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o

C = Vector((0, 0, 1.6))   # centro del tambor (eje X)
R, L, N = 1.0, 1.4, 12     # radio, largo, varillas

# ---------- Tambor (gira) ----------
parts = []
for i in range(N):
    a = 2 * math.pi * i / N
    y, z = R * math.cos(a), R * math.sin(a)
    parts.append(rod((-L / 2, y, z), (L / 2, y, z), 0.022, BRASS))
for s in (-1, 1):
    parts.append(torus((s * L / 2, 0, 0), R, 0.045, BRASS))
    parts.append(torus((s * L / 2, 0, 0), R * 0.55, 0.025, BRASS))
    for k in range(8):  # rayos
        a = 2 * math.pi * k / 8 + math.pi / 8
        parts.append(rod((s * L / 2, 0, 0), (s * L / 2, R * math.cos(a), R * math.sin(a)), 0.018, BRASS))
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.13, depth=0.06, location=(s * (L / 2 + 0.02), 0, 0),
                                        rotation=(0, math.pi / 2, 0))
    parts.append(assign(bpy.context.object, BRASS_D))
# aros medios decorativos
for x in (-L / 6, L / 6):
    parts.append(torus((x, 0, 0), R, 0.02, BRASS_D))
drum = join(parts, "Drum")
drum.location = C

# manivela (gira con el tambor)
crank = join([
    rod((L / 2 + 0.05, 0, 0), (L / 2 + 0.55, 0, 0), 0.035, BRASS_D),
    rod((L / 2 + 0.5, 0, 0), (L / 2 + 0.5, 0, -0.45), 0.03, BRASS),
    rod((L / 2 + 0.5, 0, -0.45), (L / 2 + 0.78, 0, -0.45), 0.028, BRASS),
], "Crank")
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.06, depth=0.26, location=(L / 2 + 0.72, 0, -0.45),
                                    rotation=(0, math.pi / 2, 0))
knob = assign(bpy.context.object, WOOD)
crank = join([crank, knob], "Crank")
crank.location = C

# ---------- Soporte (fijo) ----------
stand = []
for s in (-1, 1):
    x = s * (L / 2 + 0.16)
    hub = Vector((x, 0, C.z))
    stand.append(rod((x, -0.75, 0.22), hub, 0.05, RED, 12))
    stand.append(rod((x, 0.75, 0.22), hub, 0.05, RED, 12))
    stand.append(rod((x, -0.5, 0.75), (x, 0.5, 0.75), 0.035, BRASS))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.1, location=hub)
    stand.append(assign(bpy.context.object, BRASS))
stand.append(rod((-(L / 2 + 0.2), 0, C.z), ((L / 2 + 0.2), 0, C.z), 0.03, BRASS_D))  # eje
# base
bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0.11))
b = bpy.context.object; b.scale = (1.25, 1.0, 0.11)
bpy.ops.object.transform_apply(scale=True)
bev = b.modifiers.new("bev", 'BEVEL'); bev.width = 0.06; bev.segments = 4
bpy.context.view_layer.objects.active = b; bpy.ops.object.modifier_apply(modifier="bev")
stand.append(assign(b, WOOD))
bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0.235))
t = bpy.context.object; t.scale = (1.15, 0.9, 0.018)
bpy.ops.object.transform_apply(scale=True)
stand.append(assign(t, RED))
# filete dorado
for y in (-0.9, 0.9):
    stand.append(rod((-1.15, y, 0.24), (1.15, y, 0.24), 0.014, BRASS))
# rampa + charola de salida (frente, -Y)
bpy.ops.mesh.primitive_cube_add(location=(0, -0.95, 0.42))
r = bpy.context.object; r.scale = (0.2, 0.42, 0.012); r.rotation_euler = (math.radians(-28), 0, 0)
bpy.ops.object.transform_apply(rotation=True, scale=True)
stand.append(assign(r, BRASS_D))
for x in (-0.2, 0.2):
    stand.append(rod((x, -0.58, 0.64), (x, -1.32, 0.25), 0.016, BRASS))
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.24, depth=0.06, location=(0, -1.4, 0.26))
stand.append(assign(bpy.context.object, BRASS_D))
stand.append(torus((0, -1.4, 0.29), 0.24, 0.022, BRASS, rot=(0, 0, 0)))
join(stand, "Stand")

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLTF_SEPARATE', export_apply=True, export_yup=True)
print("OK ->", OUT)

# vista previa
cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d); scn.collection.objects.link(cam)
cam.location = (2.6, -4.6, 2.6); cam.rotation_euler = (math.radians(72), 0, math.radians(30))
scn.camera = cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); scn.collection.objects.link(sun)
sun.rotation_euler = (0.7, 0.3, 0.5); sun.data.energy = 4
w = bpy.data.worlds.new("w"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.12, 0.08, 1)
scn.render.engine = 'BLENDER_EEVEE'
scn.render.resolution_x, scn.render.resolution_y = 900, 700
scn.render.filepath = os.path.join(os.path.dirname(OUT), "blender", "preview.png")
bpy.ops.render.render(write_still=True)
