"""Blender side of gt_showcase.py: builds the studio and the three cars once, then renders every frame of the reel.

Usage: blender -b --factory-startup --python gt_showcase_blender.py -- job.json
The job: {"out", "res", "cars": [{"key", "texture", "parts": {part: {"pivot", "boxes"}}}], "frames": [{"cam", "target",
"lens", "cars": {key: {"pos", "heading", "roll", "steer", "visible"}}}]}. Blocks, Z up; a car faces +Y at heading 0.
"""
import json
import math
import sys

import bpy
from mathutils import Euler, Vector

job = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

FACE_UV = {"north": (0, -1, 1, -1), "south": (0, 1, 1, -1), "east": (2, -1, 1, -1), "west": (2, 1, 1, -1),
           "up": (0, 1, 2, 1), "down": (0, 1, 2, -1)}
QUADS = {"west": (0, 1, 3, 2), "east": (4, 6, 7, 5), "down": (0, 4, 5, 1), "up": (2, 3, 7, 6),
         "north": (0, 2, 6, 4), "south": (1, 5, 7, 3)}


def to_blender(p):
    return Vector((p[0] / 16, -p[2] / 16, p[1] / 16))


def atlas_material(name, image, emissive, glass=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Closest"
    sh = nodes.new("ShaderNodeBsdfPrincipled")
    if emissive:
        sh.inputs["Base Color"].default_value = (0, 0, 0, 1)
        sh.inputs["Specular"].default_value = 0.0
        mat.node_tree.links.new(tex.outputs["Color"], sh.inputs["Emission"])
        sh.inputs["Emission Strength"].default_value = 1.6
    else:
        sh.inputs["Roughness"].default_value = 0.55
        sh.inputs["Specular"].default_value = 0.35
        mat.node_tree.links.new(tex.outputs["Color"], sh.inputs["Base Color"])
    mat.node_tree.links.new(tex.outputs["Alpha"], sh.inputs["Alpha"])
    mat.node_tree.links.new(sh.outputs[0], out.inputs["Surface"])
    if glass:                             # the windscreen: smooth see-through (hashed alpha sparkled)
        mat.blend_method = "BLEND"
        mat.shadow_method = "NONE"
        mat.show_transparent_back = False
    else:
        mat.blend_method = "CLIP"
        mat.shadow_method = "CLIP"
    mat.use_backface_culling = False      # (culled, the wheels' diagonal rim bars drew black)
    return mat


def part_mesh(name, boxes, pivot, mats, size):
    verts, faces, fmats, uvs = [], [], [], []
    pv = to_blender(pivot)
    for b in boxes:
        start = len(verts)
        verts += [to_blender(p) - pv for p in b["corners"]]
        lo, hi = b["from"], b["to"]
        local = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        for fname, idx in QUADS.items():
            uv = b["uv"].get(fname)
            if uv is None:
                continue
            faces.append(tuple(start + i for i in idx))
            fmats.append(2 if b.get("glass") else (1 if b["glow"] else 0))
            u0, v0, u1, v1 = uv
            au, su, av, sv = FACE_UV[fname]
            face_uv = []
            for i in idx:
                p = local[i]
                du = (p[au] - lo[au]) / max(1e-9, hi[au] - lo[au])
                dv = (p[av] - lo[av]) / max(1e-9, hi[av] - lo[av])
                du = du if su > 0 else 1 - du
                dv = dv if sv > 0 else 1 - dv
                face_uv.append(((u0 + du * (u1 - u0)) / size[0], 1 - (v0 + dv * (v1 - v0)) / size[1]))
            uvs.append(face_uv)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for m in mats:
        mesh.materials.append(m)
    layer = mesh.uv_layers.new(name="UVMap")
    for poly, mi, fuv in zip(mesh.polygons, fmats, uvs):
        poly.material_index = mi
        for li, uv in zip(poly.loop_indices, fuv):
            layer.data[li].uv = uv
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    scene.collection.objects.link(e)
    e.parent = parent
    e.location = loc
    return e


# ---- the cars ------------------------------------------------------------------------------------------------------
CARS = {}
for car in job["cars"]:
    img = bpy.data.images.load(car["texture"])
    img.colorspace_settings.name = "sRGB"
    size = img.size[:]
    mats = (atlas_material(car["key"] + " paint", img, False), atlas_material(car["key"] + " glow", img, True),
            atlas_material(car["key"] + " glass", img, False, glass=True))
    root = empty(car["key"])
    objs = {"root": root}
    for part, spec in car["parts"].items():
        pivot = spec["pivot"]
        if part.startswith("wheel_f"):
            knuckle = empty(f"{car['key']} steer {part}", root, to_blender(pivot))
            spin = empty(f"{car['key']} spin {part}", knuckle)
        elif part.startswith("wheel_r"):
            knuckle = None
            spin = empty(f"{car['key']} spin {part}", root, to_blender(pivot))
        else:
            knuckle, spin = None, empty(f"{car['key']} {part}", root, to_blender(pivot))
        obj = part_mesh(f"{car['key']} {part} mesh", spec["boxes"], pivot, mats, size)
        obj.parent = spin
        objs[part] = (knuckle, spin)
    CARS[car["key"]] = objs

# ---- the studio: the showcase's dark stage, its floor and its pools of light ----------------------------------------
floor_mat = bpy.data.materials.new("studio floor")
floor_mat.use_nodes = True
bsdf = floor_mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (.16, .15, .18, 1)
bsdf.inputs["Roughness"].default_value = .55
bsdf.inputs["Specular"].default_value = .45
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -.015))
bpy.context.object.data.materials.append(floor_mat)
world = bpy.data.worlds.new("dim studio")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (.10, .09, .13, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = .55


def light(kind, name, loc, power, size=6, target=(0, 0, 0), color=(1, 1, 1), spot=None):
    data = bpy.data.lights.new(name, kind)
    data.energy = power
    data.color = color
    if kind == "AREA":
        data.shape = "DISK"
        data.size = size
    if kind == "SPOT":
        data.spot_size = math.radians(spot or 60)
        data.spot_blend = 0.6
        data.shadow_soft_size = size
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


for spec in job["lights"]:
    light(**spec)

cam_data = bpy.data.cameras.new("camera")
cam = bpy.data.objects.new("camera", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.clip_start = 0.05
cam_data.clip_end = 500
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.use_gtao = True
scene.eevee.gtao_distance = 2.5
scene.eevee.use_bloom = True
scene.eevee.bloom_intensity = 0.05
scene.eevee.bloom_threshold = 1.0
scene.eevee.use_soft_shadows = True
scene.eevee.use_ssr = True
scene.eevee.taa_render_samples = job.get("samples", 24)
scene.render.resolution_x, scene.render.resolution_y = job["res"]
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"

only = job.get("only")
for i, fr in enumerate(job["frames"]):
    if only is not None and i not in only:
        continue
    for key, st in fr["cars"].items():
        objs = CARS[key]
        root = objs["root"]
        root.hide_render = not st.get("visible", True)
        for o in root.children_recursive:
            o.hide_render = not st.get("visible", True)
        root.location = Vector(st["pos"])
        root.rotation_euler = Euler((math.radians(st.get("pitch", 0)), math.radians(st.get("bank", 0)),
                                     math.radians(st["heading"])), "ZXY")
        for part, pair in objs.items():
            if part == "root" or not part.startswith("wheel_"):
                continue
            knuckle, spin = pair
            spin.rotation_euler = Euler((st["roll"], 0, 0))
            if knuckle is not None:
                knuckle.rotation_euler = Euler((0, 0, math.radians(st.get("steer", 0))))
    cam.location = Vector(fr["cam"])
    cam.rotation_euler = (Vector(fr["target"]) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = fr.get("lens", 35)
    scene.render.filepath = f"{job['out']}/f{i:04d}.png"
    bpy.ops.render.render(write_still=True)
print("SHOWCASE_RENDER_DONE")
