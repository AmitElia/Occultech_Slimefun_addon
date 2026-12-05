"""Render a cuboid .bbmodel's actual per-face UVs and PNG atlas in Blender 3.6.

Usage: blender -b --factory-startup --python blender_texture_render.py -- job.json
"""
import json
import math
import sys

import bpy
from mathutils import Vector

job = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


FACE_UV = {
    "north": (0, -1, 1, -1), "south": (0, 1, 1, -1),
    "east": (2, -1, 1, -1), "west": (2, 1, 1, -1),
    "up": (0, 1, 2, 1), "down": (0, 1, 2, -1),
}


def to_blender(point):
    return Vector((point[0] / 16, -point[2] / 16, point[1] / 16))


QUADS = {
    "west": (0, 1, 3, 2), "east": (4, 6, 7, 5),
    "down": (0, 4, 5, 1), "up": (2, 3, 7, 6),
    "north": (0, 2, 6, 4), "south": (1, 5, 7, 3),
}

image = bpy.data.images.load(job["texture"], check_existing=True)
image.colorspace_settings.name = "sRGB"


def texture_material(name, emissive):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Closest"
    if emissive:
        # full-bright: emission only, and cut-out texels (flame cards) stay see-through like the matte material's
        shader = nodes.new("ShaderNodeBsdfPrincipled")
        shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
        shader.inputs["Specular"].default_value = 0.0
        mat.node_tree.links.new(tex.outputs["Color"], shader.inputs["Emission"])
        shader.inputs["Emission Strength"].default_value = 1.2
        mat.node_tree.links.new(tex.outputs["Alpha"], shader.inputs["Alpha"])
        mat.blend_method = "CLIP"
        mat.shadow_method = "CLIP"
    else:
        shader = nodes.new("ShaderNodeBsdfPrincipled")
        shader.inputs["Roughness"].default_value = 0.96
        shader.inputs["Metallic"].default_value = 0.05
        mat.node_tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
        mat.node_tree.links.new(tex.outputs["Alpha"], shader.inputs["Alpha"])   # hair cards: cut-out texels
        mat.blend_method = "CLIP"
        mat.shadow_method = "CLIP"
    mat.node_tree.links.new(shader.outputs[0], output.inputs["Surface"])
    if job.get("translucent"):        # half-clear texels drawn see-through (averaged over the render samples)
        mat.blend_method = "HASHED"
        mat.shadow_method = "HASHED"
    mat.use_backface_culling = True   # like Minecraft: a face shows from its front only (cards have one per side)
    return mat


normal_mat = texture_material("Volley atlas - matte", False)
glow_mat = texture_material("Volley atlas - emissive", True)
verts, faces, face_mats, uv_faces = [], [], [], []
for cube in job["boxes"]:
    start = len(verts)
    verts += [to_blender(p) for p in cube["corners"]]
    lo, hi = cube["from"], cube["to"]
    local = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    for face_name, indices in QUADS.items():
        faces.append(tuple(start + i for i in indices))
        face_mats.append(1 if cube["glow"] else 0)
        u0, v0, u1, v1 = cube["uv"][face_name]["uv"]
        # Minecraft's face orientation (bosskit.bbmodel.FACE_UV), so the preview matches the game
        axis_u, sign_u, axis_v, sign_v = FACE_UV[face_name]
        this_uv = []
        for idx in indices:
            p = local[idx]
            du = (p[axis_u] - lo[axis_u]) / max(1e-9, hi[axis_u] - lo[axis_u])
            dv = (p[axis_v] - lo[axis_v]) / max(1e-9, hi[axis_v] - lo[axis_v])
            du = du if sign_u > 0 else 1 - du
            dv = dv if sign_v > 0 else 1 - dv
            this_uv.append(((u0 + du * (u1 - u0)) / image.size[0], 1 - (v0 + dv * (v1 - v0)) / image.size[1]))
        uv_faces.append(this_uv)

mesh = bpy.data.meshes.new("volley-textured-cuboids")
mesh.from_pydata(verts, [], faces)
mesh.update()
obj = bpy.data.objects.new("Volley - textured model geometry", mesh)
scene.collection.objects.link(obj)
mesh.materials.append(normal_mat)
mesh.materials.append(glow_mat)
uv_layer = mesh.uv_layers.new(name="UVMap")
for polygon, mat_idx, uv_coords in zip(mesh.polygons, face_mats, uv_faces):
    polygon.material_index = mat_idx
    for loop_idx, uv in zip(polygon.loop_indices, uv_coords):
        uv_layer.data[loop_idx].uv = uv

# optional effect sprites (smoke puffs, embers, lava bombs): plain boxes in model coordinates, each with a colour, an
# alpha (see-through smoke) and an emit flag (glowing embers), drawn in a mesh of their own
_fx_mats = {}


def fx_material(color, alpha, emit):
    key = (tuple(round(c, 3) for c in color), round(alpha, 2), bool(emit))
    if key in _fx_mats:
        return _fx_mats[key]
    mat = bpy.data.materials.new("fx %d" % len(_fx_mats))
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if emit:
        bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
        bsdf.inputs["Emission"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = 2.2
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1)
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Specular"].default_value = 0.0
    bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1:
        mat.blend_method = "BLEND"
        mat.shadow_method = "NONE"
        mat.show_transparent_back = False
    _fx_mats[key] = mat
    return mat


if job.get("fx"):
    fverts, ffaces, fmats, mats_list = [], [], [], []
    for sprite in job["fx"]:
        start = len(fverts)
        fverts += [to_blender(p) for p in sprite["corners"]]
        m = fx_material(sprite["color"], sprite.get("alpha", 1.0), sprite.get("emit", False))
        if m not in mats_list:
            mats_list.append(m)
        for indices in QUADS.values():
            ffaces.append(tuple(start + i for i in indices))
            fmats.append(mats_list.index(m))
    fmesh = bpy.data.meshes.new("fx sprites")
    fmesh.from_pydata(fverts, [], ffaces)
    fmesh.update()
    fobj = bpy.data.objects.new("fx sprites", fmesh)
    scene.collection.objects.link(fobj)
    for m in mats_list:
        fmesh.materials.append(m)
    for polygon, mi in zip(fmesh.polygons, fmats):
        polygon.material_index = mi
    bpy.context.view_layer.objects.active = fobj
    fobj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    fobj.select_set(False)
    scene.eevee.use_bloom = True
    scene.eevee.bloom_intensity = 0.06
    scene.eevee.bloom_threshold = 1.2


def plain_material(name, color, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = .92
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


ground_mat = plain_material("dark stone floor", (.16, .15, .18))
player_mat = plain_material("player scale - blue", (.22, .39, .62))
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.015))
ground = bpy.context.object
ground.name = "floor"
ground.data.materials.append(ground_mat)

# Simple 1.8-block figure for scale in the hero view.
player_bits = [((-4, 0, -2), (0, 12, 2)), ((0, 0, -2), (4, 12, 2)),
               ((-4, 12, -2), (4, 24, 2)), ((-8, 12, -2), (-4, 24, 2)),
               ((4, 12, -2), (8, 24, 2)), ((-4, 24, -4), (4, 32, 4))]
players = []
PLAYER_AT = job.get("player_at", (3.4, 1.2))   # where the scale figure stands, in blocks
for lower, upper in player_bits:
    center = [(lower[i] + upper[i]) / 2 * 1.8 / 32 for i in range(3)]
    size = [(upper[i] - lower[i]) * 1.8 / 32 for i in range(3)]
    bpy.ops.mesh.primitive_cube_add(size=1, location=(PLAYER_AT[0] + center[0], PLAYER_AT[1] - center[2], center[1]))
    player = bpy.context.object
    player.name = "scale-player"
    player.dimensions = (size[0], size[2], size[1])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    player.data.materials.append(player_mat)
    players.append(player)

world = bpy.data.worlds.new("dim studio")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (.10, .09, .13, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = .7
if job.get("transparent"):          # no floor, a clear background (composited onto a sky later)
    scene.render.film_transparent = True
    ground.hide_render = True


def area_light(name, location, power, size):
    data = bpy.data.lights.new(name, "AREA")
    light = bpy.data.objects.new(name, data)
    scene.collection.objects.link(light)
    light.location = location
    data.energy = power
    data.shape = "DISK"
    data.size = size
    light.rotation_euler = (Vector((0, 0, 2.0)) - light.location).to_track_quat("-Z", "Y").to_euler()


area_light("warm front key", (-5, 6, 8), 1050, 7)
area_light("cool rim", (5, -5, 7), 650, 6)
area_light("front fill", (4, 8, 4), 480, 7)

if job.get("look") == "studio":
    # the review studio's dim set, lit for a showcase: the three lights are placed round the shot's own camera and
    # scaled to the subject (the fixed lights above sit inside a big boss). A warm key high on the camera's left, a
    # soft fill beside the camera, a cool rim from behind; the key's pool on the dark floor frames the bird
    for light in [o for o in scene.collection.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(light)
    v0 = job["views"][0]
    target = Vector(v0["target"])
    toward = Vector(v0["location"]) - target
    toward.z = 0
    toward.normalize()
    side = Vector((-toward.y, toward.x, 0))          # the camera's left
    k = job.get("light_scale", 1.0)

    def studio_light(name, offset, power, size, color):
        data = bpy.data.lights.new(name, "AREA")
        light = bpy.data.objects.new(name, data)
        scene.collection.objects.link(light)
        light.location = target + offset * k
        data.energy = power * k * k
        data.shape = "DISK"
        data.size = size * k
        data.color = color
        light.rotation_euler = (target - light.location).to_track_quat("-Z", "Y").to_euler()

    studio_light("warm key", toward * 7 + side * 6 + Vector((0, 0, 9)), job.get("key", 2600), 6, (1.0, .92, .80))
    studio_light("fill", toward * 9 - side * 3 + Vector((0, 0, 2)), job.get("fill", 700), 9, (.92, .94, 1.0))
    studio_light("cool rim", -toward * 7 - side * 3 + Vector((0, 0, 8)), job.get("rim", 2200), 5, (.70, .82, 1.0))
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = job.get("ambient", 0.65)

if job.get("look") == "showcase":
    # the showcase look: a bright afternoon instead of the dim review studio. A warm sun from the front left throws
    # soft shadows, the sky fills the shadow side, a cool rim picks out the silhouette from behind; a pale floor
    # bounces light back up under the bodies
    for light in [o for o in scene.collection.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(light)
    # the camera sees a blue sky; everything else is lit by a soft, nearly neutral one (a blue fill turns white
    # feathers blue)
    nodes, links = world.node_tree.nodes, world.node_tree.links
    fill = nodes["Background"]
    fill.inputs["Color"].default_value = tuple(job.get("fill", (.80, .84, .92))) + (1,)
    fill.inputs["Strength"].default_value = job.get("fill_strength", 0.55)
    sky = nodes.new("ShaderNodeBackground")
    sky.inputs["Color"].default_value = tuple(job.get("sky", (.22, .42, .80))) + (1,)
    sky.inputs["Strength"].default_value = 1.0
    path = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    links.new(fill.outputs["Background"], mix.inputs[1])
    links.new(sky.outputs["Background"], mix.inputs[2])
    links.new(mix.outputs["Shader"], nodes["World Output"].inputs["Surface"])
    ground.scale = (40, 40, 1)
    floor_bsdf = ground_mat.node_tree.nodes.get("Principled BSDF")
    floor_bsdf.inputs["Base Color"].default_value = tuple(job.get("floor", (.10, .21, .055))) + (1,)
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = job.get("sun", 3.6)
    sun_data.color = (1.0, .93, .82)
    sun_data.angle = math.radians(7)
    sun_data.shadow_cascade_max_distance = 80
    sun = bpy.data.objects.new("sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector(job.get("sun_from", (-0.55, 0.75, 0.9))).to_track_quat("Z", "Y").to_euler()
    area_light("cool rim", (6, -9, 9), job.get("rim", 2600), 10)
    bpy.data.lights["cool rim"].color = (.75, .85, 1.0)
    scene.eevee.use_soft_shadows = True
    scene.eevee.shadow_cube_size = "2048"
    scene.eevee.shadow_cascade_size = "4096"
    scene.eevee.use_ssr = False

camera_data = bpy.data.cameras.new("camera")
camera_data.clip_end = 10000
camera = bpy.data.objects.new("camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.use_gtao = True
scene.eevee.gtao_distance = 3
scene.eevee.gtao_factor = 1.1
scene.eevee.taa_render_samples = 96
scene.render.resolution_x = 1200
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"
scene.view_settings.exposure = 0
if job.get("look") == "showcase":
    scene.view_settings.exposure = job.get("exposure", 0.0)
scene.view_settings.gamma = 1
scene.camera.data.type = "ORTHO"


def render(name, location, target, scale, show_player, res=(1200, 900), lens=None):
    scene.render.resolution_x, scene.render.resolution_y = res
    camera.location = location
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    if lens:                                        # a perspective hero shot
        camera_data.type = "PERSP"
        camera_data.lens = lens
    else:
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = scale
    for player in players:
        player.hide_render = not show_player
    scene.render.filepath = f"{job['out']}/{name}.png"
    bpy.ops.render.render(write_still=True)


# a job may name its own views: {"name", "location", "target", "scale", "player"} in Blender coordinates (blocks, Z up)
for v in job.get("views", [
        {"name": "textured_hero", "location": (6.5, 8.5, 6.8), "target": (0, .3, 2.0), "scale": 8.5, "player": True},
        {"name": "textured_front", "location": (0, 10, 3.4), "target": (0, 0, 2.15), "scale": 7.5, "player": False},
        {"name": "textured_player_eye", "location": (-3.4, 7.2, 1.62), "target": (0, 0, 2.25), "scale": 7.5,
         "player": False}]):
    render(v["name"], v["location"], v["target"], v["scale"], v["player"], tuple(v.get("res", (1200, 900))), v.get("lens"))
print("TEXTURED_RENDER_DONE")
