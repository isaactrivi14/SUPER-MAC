# SPDX-License-Identifier: GPL-3.0-or-later
#
# Áurea v1: procedural 3D scenes for LUCIUS (wallpapers, halo logo, app icons),
# rendered with Blender Cycles. Everything is built from code: no external
# models, textures or images.
#
# Runs with the bpy module (Blender as a Python module: bpy 5.3.1 from PyPI,
# on Python 3.13) or inside Blender itself:
#
#   python tools/aurea3d.py ASSET OUTPUT.png [--width W --height H --samples N]
#   blender --background --python tools/aurea3d.py -- ASSET OUTPUT.png [...]
#
# ASSET: cielo-alba, cielo-dia, cielo-ocaso, cielo-noche, aureola, icon-<name> (see ICONS), or logo (the icon
# of LUCIUS, from the drawing of lucius_logo.py).
# The renders in design/aurea/v1/ are 1024 x 1024 for the icons (--samples 256 for the first
# thirteen, 128 for the rest) and 3840 x 2160 for the wallpapers (--samples 192: between 7 minutes,
# the noon and the sunset, and 20, the night, on 4 CPU cores).
import argparse
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))  # Blender does not add it
import lucius_logo  # noqa: E402

# ---------------------------------------------------------------- utilities


def hex_rgb(value, alpha=1.0):
    """'#RRGGBB' (sRGB) -> linear RGBA tuple for Blender."""
    value = value.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(value[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, alpha)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 24
    scene.cycles.transmission_bounces = 20
    scene.cycles.glossy_bounces = 10
    scene.cycles.transparent_max_bounces = 16
    scene.cycles.caustics_reflective = False
    scene.cycles.blur_glossy = 0.8
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "16"
    scene.view_settings.view_transform = "AgX"
    return scene


def set_look(scene, *names):
    for name in names:
        try:
            scene.view_settings.look = name
            return
        except TypeError:
            continue


def node_tree(idblock):
    try:
        idblock.use_nodes = True
    except AttributeError:
        pass
    return idblock.node_tree


def principled(name, **inputs):
    mat = bpy.data.materials.new(name)
    tree = node_tree(mat)
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    for key, value in inputs.items():
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = value
        else:
            print(f"note: Principled BSDF has no input {key!r}", file=sys.stderr)
    return mat, tree, bsdf


def glass(name, tint="#FFFFFF", roughness=0.02, ior=1.47, dispersion=0.0, film=0.0):
    mat, _, _ = principled(
        name,
        **{
            "Base Color": hex_rgb(tint),
            "Roughness": roughness,
            "IOR": ior,
            "Transmission Weight": 1.0,
            "Transmission Dispersion Scale": 1.0 if dispersion else 0.0,
            "Transmission Dispersion Abbe Number": max(10.0, 60.0 * (1.0 - dispersion)),
            "Thin Film Thickness": film,
            "Thin Film IOR": 1.33,
        },
    )
    return mat


def emissive(name, color, strength):
    mat, tree, bsdf = principled(name, **{"Base Color": hex_rgb(color),
                                          "Emission Color": hex_rgb(color),
                                          "Emission Strength": strength})
    return mat


def gradient_material(name, top, bottom, roughness=0.32, coat=1.0, metallic=0.0, axis="Y",
                      span=(-0.5, 0.5)):
    """Base colour fading from bottom to top along an object axis, with a clear coat."""
    mat, tree, bsdf = principled(name, **{"Roughness": roughness, "Coat Weight": coat,
                                          "Coat Roughness": 0.06, "Metallic": metallic})
    nodes, links = tree.nodes, tree.links
    coords = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    rng = nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = span[0]
    rng.inputs["From Max"].default_value = span[1]
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = hex_rgb(bottom)
    ramp.color_ramp.elements[1].color = hex_rgb(top)
    links.new(coords.outputs["Object"], sep.inputs["Vector"])
    links.new(sep.outputs[axis], rng.inputs["Value"])
    links.new(rng.outputs["Result"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def porcelain(name, color="#FFFFFF", roughness=0.3):
    mat, _, _ = principled(name, **{"Base Color": hex_rgb(color), "Roughness": roughness,
                                    "Coat Weight": 1.0, "Coat Roughness": 0.08,
                                    "Subsurface Weight": 0.12, "Subsurface Scale": 0.02})
    return mat


def backdrop(scene, stops, glow=None, stars=0.0, distance=7.0, size=(40, 26)):
    """A large emissive plane behind the scene with a diagonal gradient (and an
    optional soft glow and stars): the colour field the glass refracts."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, distance, 0),
                                     rotation=(math.radians(90), 0, 0))
    plane = bpy.context.object
    plane.name = "Fondo"
    plane.scale = (size[0], size[1], 1)
    mat = bpy.data.materials.new("Fondo")
    tree = node_tree(mat)
    nodes, links = tree.nodes, tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    links.new(emit.outputs["Emission"], out.inputs["Surface"])
    coords = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["Object"], sep.inputs["Vector"])
    # Diagonal coordinate: 0 at bottom-left, 1 at top-right.
    diag = nodes.new("ShaderNodeMath")
    diag.operation = "MULTIPLY_ADD"
    diag.inputs[1].default_value = 0.62
    links.new(sep.outputs["X"], diag.inputs[0])
    links.new(sep.outputs["Y"], diag.inputs[2])
    rng = nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = -0.42
    rng.inputs["From Max"].default_value = 0.42
    links.new(diag.outputs["Value"], rng.inputs["Value"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    elements = ramp.color_ramp.elements
    for _ in range(len(stops) - 2):
        elements.new(0.5)
    for element, (pos, color) in zip(elements, stops):
        element.position = pos
        element.color = hex_rgb(color)
    links.new(rng.outputs["Result"], ramp.inputs["Fac"])
    color = ramp.outputs["Color"]
    if glow:
        (gx, gy), gcolor, gradius, gpower = glow
        vec = nodes.new("ShaderNodeVectorMath")
        vec.operation = "DISTANCE"
        vec.inputs[1].default_value = (gx, gy, 0.0)
        links.new(coords.outputs["Object"], vec.inputs[0])
        fall = nodes.new("ShaderNodeMapRange")
        fall.inputs["From Min"].default_value = gradius
        fall.inputs["From Max"].default_value = 0.0
        links.new(vec.outputs["Value"], fall.inputs["Value"])
        pw = nodes.new("ShaderNodeMath")
        pw.operation = "POWER"
        pw.inputs[1].default_value = gpower
        links.new(fall.outputs["Result"], pw.inputs[0])
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "SCREEN"
        mix.inputs["B"].default_value = hex_rgb(gcolor)
        links.new(pw.outputs["Value"], mix.inputs["Factor"])
        links.new(color, mix.inputs["A"])
        color = mix.outputs["Result"]
    if stars:
        vor = nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 260.0
        vor.inputs["Randomness"].default_value = 1.0
        links.new(coords.outputs["Object"], vor.inputs["Vector"])
        pick = nodes.new("ShaderNodeMapRange")
        pick.inputs["From Min"].default_value = 0.06
        pick.inputs["From Max"].default_value = 0.0
        links.new(vor.outputs["Distance"], pick.inputs["Value"])
        sep2 = nodes.new("ShaderNodeSeparateColor")
        links.new(vor.outputs["Color"], sep2.inputs["Color"])
        keep = nodes.new("ShaderNodeMath")
        keep.operation = "GREATER_THAN"
        keep.inputs[1].default_value = 0.9
        links.new(sep2.outputs["Red"], keep.inputs[0])
        both = nodes.new("ShaderNodeMath")
        both.operation = "MULTIPLY"
        links.new(pick.outputs["Result"], both.inputs[0])
        links.new(keep.outputs["Value"], both.inputs[1])
        amt = nodes.new("ShaderNodeMath")
        amt.operation = "MULTIPLY"
        amt.inputs[1].default_value = stars
        links.new(both.outputs["Value"], amt.inputs[0])
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "ADD"
        mix.inputs["B"].default_value = hex_rgb("#E4ECFF")
        links.new(amt.outputs["Value"], mix.inputs["Factor"])
        links.new(color, mix.inputs["A"])
        color = mix.outputs["Result"]
    links.new(color, emit.inputs["Color"])
    emit.inputs["Strength"].default_value = 1.0
    plane.data.materials.append(mat)
    return plane


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def torus(name, major, minor, location=(0, 0, 0), rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=192, minor_segments=48,
                                     location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    bpy.ops.object.shade_smooth()
    return obj


def sphere(name, radius, location=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=96, ring_count=48,
                                         location=location)
    obj = bpy.context.object
    obj.name = name
    bpy.ops.object.shade_smooth()
    return obj


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def camera(scene, location, target, lens=50, ortho_scale=None, dof=None):
    data = bpy.data.cameras.new("Camera")
    if ortho_scale:
        data.type = "ORTHO"
        data.ortho_scale = ortho_scale
    data.lens = lens
    cam = bpy.data.objects.new("Camera", data)
    scene.collection.objects.link(cam)
    cam.location = location
    look_at(cam, target)
    if dof:
        data.dof.use_dof = True
        data.dof.focus_distance = dof[0]
        data.dof.aperture_fstop = dof[1]
    scene.camera = cam
    return cam


def area_light(scene, name, location, target, size, energy, color="#FFFFFF"):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "DISK"
    data.size = size
    data.energy = energy
    data.color = hex_rgb(color)[:3]
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    look_at(obj, target)
    return obj


def sun_light(scene, name, direction, strength, color="#FFFFFF", angle=1.5):
    data = bpy.data.lights.new(name, "SUN")
    data.energy = strength
    data.angle = math.radians(angle)
    data.color = hex_rgb(color)[:3]
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    return obj


# --------------------------------------------------------------- the skies


def sky_world(scene, stops, sun_dir, sun_color, sun_power, clouds=0.0, stars=0.0,
              strength=1.0):
    """World: vertical gradient by view direction, a soft sun glow, optional
    procedural cloud bands and stars."""
    world = bpy.data.worlds.new("Cielo")
    scene.world = world
    tree = node_tree(world)
    nodes, links = tree.nodes, tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    links.new(bg.outputs["Background"], out.inputs["Surface"])

    coords = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["Generated"], sep.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    elements = ramp.color_ramp.elements
    for _ in range(len(stops) - 2):
        elements.new(0.5)
    for element, (pos, color) in zip(elements, stops):
        element.position = pos
        element.color = hex_rgb(color)
    # Z of the view direction from -0.2 (below horizon) to 0.8 (high sky).
    rng = nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = -0.2
    rng.inputs["From Max"].default_value = 0.8
    links.new(sep.outputs["Z"], rng.inputs["Value"])
    links.new(rng.outputs["Result"], ramp.inputs["Fac"])
    color = ramp.outputs["Color"]

    # Sun glow: (max(0, dot(dir, sun)))^p, tinted, added to the sky.
    dot = nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = Vector(sun_dir).normalized()
    links.new(coords.outputs["Generated"], dot.inputs[0])
    clamp = nodes.new("ShaderNodeMath")
    clamp.operation = "MAXIMUM"
    clamp.inputs[1].default_value = 0.0
    links.new(dot.outputs["Value"], clamp.inputs[0])
    power = nodes.new("ShaderNodeMath")
    power.operation = "POWER"
    power.inputs[1].default_value = sun_power
    links.new(clamp.outputs["Value"], power.inputs[0])
    glow = nodes.new("ShaderNodeMix")
    glow.data_type = "RGBA"
    glow.blend_type = "ADD"
    glow.inputs["B"].default_value = hex_rgb(sun_color)
    links.new(power.outputs["Value"], glow.inputs["Factor"])
    links.new(color, glow.inputs["A"])
    color = glow.outputs["Result"]

    if clouds:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 2.2
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.55
        scale = nodes.new("ShaderNodeMapping")
        scale.inputs["Scale"].default_value = (1.0, 1.0, 5.0)
        links.new(coords.outputs["Generated"], scale.inputs["Vector"])
        links.new(scale.outputs["Vector"], noise.inputs["Vector"])
        band = nodes.new("ShaderNodeMapRange")
        band.inputs["From Min"].default_value = 0.48
        band.inputs["From Max"].default_value = 0.78
        links.new(noise.outputs["Fac"], band.inputs["Value"])
        # Clouds only near the horizon: fade with height.
        fade = nodes.new("ShaderNodeMapRange")
        fade.inputs["From Min"].default_value = 0.45
        fade.inputs["From Max"].default_value = -0.05
        links.new(sep.outputs["Z"], fade.inputs["Value"])
        mul = nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        links.new(band.outputs["Result"], mul.inputs[0])
        links.new(fade.outputs["Result"], mul.inputs[1])
        amount = nodes.new("ShaderNodeMath")
        amount.operation = "MULTIPLY"
        amount.inputs[1].default_value = clouds
        links.new(mul.outputs["Value"], amount.inputs[0])
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "SCREEN"
        mix.inputs["B"].default_value = hex_rgb("#FFF4EC")
        links.new(amount.outputs["Value"], mix.inputs["Factor"])
        links.new(color, mix.inputs["A"])
        color = mix.outputs["Result"]

    if stars:
        vor = nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 420.0
        links.new(coords.outputs["Generated"], vor.inputs["Vector"])
        pick = nodes.new("ShaderNodeMapRange")
        pick.inputs["From Min"].default_value = 0.035
        pick.inputs["From Max"].default_value = 0.0
        links.new(vor.outputs["Distance"], pick.inputs["Value"])
        # Thin out: keep only cells whose random colour is bright.
        sep2 = nodes.new("ShaderNodeSeparateColor")
        links.new(vor.outputs["Color"], sep2.inputs["Color"])
        thresh = nodes.new("ShaderNodeMath")
        thresh.operation = "GREATER_THAN"
        thresh.inputs[1].default_value = 0.82
        links.new(sep2.outputs["Red"], thresh.inputs[0])
        both = nodes.new("ShaderNodeMath")
        both.operation = "MULTIPLY"
        links.new(pick.outputs["Result"], both.inputs[0])
        links.new(thresh.outputs["Value"], both.inputs[1])
        high = nodes.new("ShaderNodeMapRange")  # fewer stars near the horizon
        high.inputs["From Min"].default_value = 0.0
        high.inputs["From Max"].default_value = 0.5
        links.new(sep.outputs["Z"], high.inputs["Value"])
        both2 = nodes.new("ShaderNodeMath")
        both2.operation = "MULTIPLY"
        links.new(both.outputs["Value"], both2.inputs[0])
        links.new(high.outputs["Result"], both2.inputs[1])
        amt = nodes.new("ShaderNodeMath")
        amt.operation = "MULTIPLY"
        amt.inputs[1].default_value = stars
        links.new(both2.outputs["Value"], amt.inputs[0])
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "ADD"
        mix.inputs["B"].default_value = hex_rgb("#DCE6FF")
        links.new(amt.outputs["Value"], mix.inputs["Factor"])
        links.new(color, mix.inputs["A"])
        color = mix.outputs["Result"]

    links.new(color, bg.inputs["Color"])
    return world


def halo(name, location, rotation, major, minor, glass_mat, light_mat=None, light_minor=None):
    ring = assign(torus(name, major, minor, location, rotation), glass_mat)
    if light_mat:
        core = torus(name + "-luz", major, light_minor or minor * 0.16, location, rotation)
        assign(core, light_mat)
        core.visible_shadow = False
    return ring


# The four skies: the same light at four moments. In `rings`, how each halo is turned (degrees).
CIELOS = {
    "alba": dict(
        stops=[(0.0, "#FFB08A"), (0.28, "#FF9FB8"), (0.55, "#D6A9F2"), (0.78, "#9CC4FF"), (1.0, "#7FB6FF")],
        glow=((0.05, 0.02), "#FFF4E2", 0.24, 1.6), stars=0.0,
        sky=[(0.0, "#FFD2C0"), (0.5, "#F4D7F2"), (1.0, "#BFD9FF")], sun="#FFE9D2", strength=0.9,
        tint="#FFFFFF", film=320.0, core=("#FFE0B0", 3.0), key=(1300, "#FFFFFF"), back=(1200, "#FFC3D6"),
        rings=(((0.85, 0.0, 0.2), (70, -8, -22)), ((0.8, 1.2, 0.5), (52, 32, 18)))),
    "dia": dict(
        stops=[(0.0, "#C9F0FF"), (0.28, "#92D3FF"), (0.55, "#62AFFF"), (0.8, "#4590F7"), (1.0, "#3172E6")],
        glow=((0.06, 0.05), "#FFFFFF", 0.26, 1.5), stars=0.0,
        sky=[(0.0, "#F4FBFF"), (0.5, "#CDE8FF"), (1.0, "#8FC0FF")], sun="#FFFFFF", strength=1.0,
        tint="#FFFFFF", film=300.0, core=("#FFF3D0", 3.2), key=(1500, "#FFFFFF"), back=(1100, "#CFE4FF"),
        rings=(((0.85, 0.0, 0.22), (60, 12, 22)), ((0.8, 1.2, 0.5), (52, -32, 32)))),
    "ocaso": dict(
        stops=[(0.0, "#1E1550"), (0.3, "#6A2A86"), (0.55, "#C9446F"), (0.8, "#F07A4E"), (1.0, "#F9B66A")],
        glow=((0.05, -0.02), "#FFC27A", 0.24, 2.0), stars=0.0,
        sky=[(0.0, "#3A1E55"), (0.5, "#B0507E"), (1.0, "#F2A071")], sun="#FFB070", strength=0.75,
        tint="#FFF4EC", film=340.0, core=("#FFC57E", 4.2), key=(1300, "#FFD9B8"), back=(1500, "#FF8FA0"),
        rings=(((0.85, 0.0, 0.2), (76, 8, -12)), ((0.8, 1.2, 0.5), (58, -32, 24)))),
    "noche": dict(
        stops=[(0.0, "#07071A"), (0.35, "#17123F"), (0.62, "#2C1F6E"), (0.85, "#1A1D5C"), (1.0, "#0B1033")],
        glow=((0.05, 0.02), "#FF9A5C", 0.2, 2.4), stars=2.2,
        sky=[(0.0, "#0A0A20"), (0.5, "#1C1747"), (1.0, "#0D1030")], sun="#3A2E8A", strength=0.7,
        tint="#F1EEFF", film=360.0, core=("#FFCB8E", 5.0), key=(1400, "#8FA2FF"), back=(1600, "#B58BFF"),
        rings=(((0.85, 0.0, 0.2), (70, -8, -22)), ((0.8, 1.2, 0.5), (52, 32, 18)))),
}


def build_cielo(scene, moment):
    look = CIELOS[moment]
    backdrop(scene, stops=look["stops"], glow=look["glow"], stars=look["stars"])
    sky_world(scene, stops=look["sky"], sun_dir=(0.3, 1.0, 0.2), sun_color=look["sun"], sun_power=4.0, strength=look["strength"])
    ring = glass("Cristal", tint=look["tint"], roughness=0.02, dispersion=0.0, film=look["film"])
    core = emissive("Luz", *look["core"])
    area_light(scene, "Llave", (-4.5, -3.5, 4.5), (0.8, 0, 0.2), 3.5, *look["key"])
    area_light(scene, "Contraluz", (4.0, 3.0, 2.5), (0.8, 0, 0.2), 3.0, *look["back"])
    # No dispersion in the skies: Cycles picks a random wavelength for each sample, and at 4K
    # that leaves coloured noise in the reflections. The thin film gives the iridescence.
    # The hero halo, thick glass with a faint warm core, right of centre.
    (place, turn), (place_thin, turn_thin) = look["rings"]
    halo("Aureola", place, tuple(map(math.radians, turn)), 1.25, 0.2, ring, core, 0.035)
    # A second, thinner halo crossing it in depth: its centre line stays at least 0.36 away from
    # the other one, more than their two radii (0.25), so that the glass of both never meets.
    thin = glass("Cristal fino", tint="#FFFFFF", roughness=0.03, dispersion=0.0, film=280.0)
    halo("Anillo", place_thin, tuple(map(math.radians, turn_thin)), 1.65, 0.05, thin)
    camera(scene, (0.0, -6.2, 0.45), (0.35, 0.0, 0.2), lens=42, dof=(6.25, 4.0))
    scene.view_settings.view_transform = "Khronos PBR Neutral"


def build_aureola(scene):
    scene.render.film_transparent = True
    sky_world(scene, stops=[(0.0, "#F7D9C4"), (0.5, "#E7C9E6"), (1.0, "#BFD3F5")],
              sun_dir=(-0.6, 1.0, 0.3), sun_color="#FFE1B8", sun_power=8.0, strength=1.2)
    mat = glass("Cristal aureola", tint="#FFFFFF", roughness=0.015, dispersion=0.6, film=320.0)
    light = emissive("Luz aureola", "#FFD49A", 4.0)
    halo("Aureola", (0, 0, 0), (math.radians(64), 0, 0), 1.0, 0.17, mat, light, 0.03)
    orb = sphere("Orbe", 0.42, (0, 1.8, 0.1))
    assign(orb, emissive("Orbe", "#FFE2B8", 5.0))
    area_light(scene, "Llave", (-3, -3, 4), (0, 0, 0), 3.0, 700, "#FFFFFF")
    area_light(scene, "Contraluz", (2, 4, 2), (0, 0, 0), 4.0, 900, "#CFE0FF")
    camera(scene, (0, -4.2, 0.0), (0, 0, 0), lens=60)
    set_look(scene, "AgX - Base Contrast", "None")


# ---------------------------------------------------------------- the icons


def superellipse(size, n=5.0, steps=160):
    """Points of a superellipse |x|^n + |y|^n = 1, scaled to `size` (the squircle tile)."""
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s = math.cos(t), math.sin(t)
        x = math.copysign(abs(c) ** (2 / n), c) * size / 2
        y = math.copysign(abs(s) ** (2 / n), s) * size / 2
        pts.append((x, y))
    return pts


def rounded_rect(cx, cy, w, h, r, steps=10):
    r = min(r, w / 2, h / 2)
    pts = []
    corners = [(cx + w / 2 - r, cy + h / 2 - r, 0), (cx - w / 2 + r, cy + h / 2 - r, 90),
               (cx - w / 2 + r, cy - h / 2 + r, 180), (cx + w / 2 - r, cy - h / 2 + r, 270)]
    for x0, y0, a0 in corners:
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            pts.append((x0 + r * math.cos(a), y0 + r * math.sin(a)))
    return pts


def circle(cx, cy, r, steps=72):
    return [(cx + r * math.cos(2 * math.pi * i / steps), cy + r * math.sin(2 * math.pi * i / steps))
            for i in range(steps)]


def rounded_polygon(vertices, r, steps=8):
    """A convex polygon with rounded corners."""
    pts = []
    n = len(vertices)
    for i in range(n):
        p0, p1, p2 = Vector(vertices[i - 1]), Vector(vertices[i]), Vector(vertices[(i + 1) % n])
        a, b = (p0 - p1).normalized(), (p2 - p1).normalized()
        half = a.angle(b) / 2
        d = r / math.tan(half)
        start, end = p1 + a * d, p1 + b * d
        center = p1 + (a + b).normalized() * (r / math.sin(half))
        a0 = math.atan2(start.y - center.y, start.x - center.x)
        a1 = math.atan2(end.y - center.y, end.x - center.x)
        while a1 - a0 > math.pi:
            a1 -= 2 * math.pi
        while a0 - a1 > math.pi:
            a1 += 2 * math.pi
        for k in range(steps + 1):
            a_k = a0 + (a1 - a0) * k / steps
            pts.append((center.x + r * math.cos(a_k), center.y + r * math.sin(a_k)))
    return pts


def thick_polyline(points, width, steps=8):
    """Outline of a polyline stroked with round caps and round joins (as a polygon)."""
    # Simple approach for 2-3 point strokes: union of rounded capsules is hard,
    # so build the outline by offsetting left and right with round caps.
    left, right = [], []
    pts = [Vector(p) for p in points]
    hw = width / 2
    for i, p in enumerate(pts):
        if i == 0:
            d = (pts[1] - p).normalized()
        elif i == len(pts) - 1:
            d = (p - pts[i - 1]).normalized()
        else:
            d1 = (p - pts[i - 1]).normalized()
            d2 = (pts[i + 1] - p).normalized()
            d = (d1 + d2).normalized()
        normal = Vector((-d.y, d.x))
        scale = hw
        if 0 < i < len(pts) - 1:
            d1 = (p - pts[i - 1]).normalized()
            cos_half = max(0.2, normal.dot(Vector((-d1.y, d1.x))))
            scale = hw / cos_half
        left.append(p + normal * scale)
        right.append(p - normal * scale)
    out = [tuple(v) for v in left]
    end_dir = (pts[-1] - pts[-2]).normalized()
    base = math.atan2(end_dir.y, end_dir.x) + math.pi / 2
    for k in range(1, steps):
        a = base - math.pi * k / steps
        out.append((pts[-1].x + hw * math.cos(a), pts[-1].y + hw * math.sin(a)))
    out += [tuple(v) for v in reversed(right)]
    start_dir = (pts[1] - pts[0]).normalized()
    base = math.atan2(start_dir.y, start_dir.x) - math.pi / 2
    for k in range(1, steps):
        a = base - math.pi * k / steps
        out.append((pts[0].x + hw * math.cos(a), pts[0].y + hw * math.sin(a)))
    return out


def gear(cx, cy, r_out, r_in, teeth, hole):
    pts = []
    steps = teeth * 8
    for i in range(steps):
        a = 2 * math.pi * i / steps
        phase = (i % 8) / 8
        r = r_out if 0.12 < phase < 0.5 else r_in
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return [pts, circle(cx, cy, hole)]


def leaf(cx, cy, length, width, angle, steps=40):
    """A vesica (two arcs) leaf pointing at `angle`."""
    pts = []
    for i in range(steps):
        t = i / (steps - 1)
        pts.append((length * (t - 0.5), width / 2 * math.sin(math.pi * t) ** 0.9))
    for i in range(steps - 2, 0, -1):
        t = i / (steps - 1)
        pts.append((length * (t - 0.5), -width / 2 * math.sin(math.pi * t) ** 0.9))
    ca, sa = math.cos(angle), math.sin(angle)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]


def curve_object(scene, name, loops, depth, bevel, z=0.0):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "2D"
    data.fill_mode = "BOTH"
    data.extrude = depth
    data.bevel_depth = bevel
    data.bevel_resolution = 6
    data.resolution_u = 12
    for loop in loops:
        spline = data.splines.new("POLY")
        spline.points.add(len(loop) - 1)
        for point, (x, y) in zip(spline.points, loop):
            point.co = (x, y, 0.0, 1.0)
        spline.use_cyclic_u = True
        spline.use_smooth = True
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location.z = z
    return obj


TILE_DEPTH = 0.05
TILE_TOP = 2 * TILE_DEPTH  # extrude grows both ways; the face sits at +depth, plus bevel


def icon_scene(scene, tile_top, tile_bottom, tile_roughness=0.3):
    scene.render.film_transparent = True
    sky_world(scene, stops=[(0.0, "#B9BCC6"), (0.5, "#E9EAEE"), (1.0, "#FFFFFF")],
              sun_dir=(-0.3, -0.4, 1.0), sun_color="#FFFFFF", sun_power=4.0, strength=0.75)
    tile = curve_object(scene, "Tile", [superellipse(0.86)], TILE_DEPTH, 0.012)
    assign(tile, gradient_material("Tile", tile_top, tile_bottom, roughness=tile_roughness,
                                   span=(-0.43, 0.43)))
    area_light(scene, "Llave", (-1.1, 1.3, 2.4), (0, 0, 0), 0.7, 70, "#FFFFFF")
    area_light(scene, "Relleno", (1.8, -1.2, 1.8), (0, 0, 0), 2.4, 18, "#F4F6FF")
    area_light(scene, "Contra", (0.0, 2.4, 0.7), (0, 0, 0.1), 1.2, 45, "#FFFFFF")
    cam = camera(scene, (0.0, -0.55, 3.2), (0, 0, 0.02), lens=85)
    cam.data.sensor_width = 36
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    return TILE_DEPTH + 0.012


def frosted(name, tint="#FFFFFF", roughness=0.18):
    return glass(name, tint=tint, roughness=roughness, ior=1.45)


def icon_arca(scene):
    top = icon_scene(scene, "#4FA8FF", "#1446D8")
    back = curve_object(scene, "Carpeta atrás",
                        [rounded_polygon([(-0.29, 0.25), (-0.29, -0.2), (0.29, -0.2), (0.29, 0.17),
                                          (-0.02, 0.17), (-0.08, 0.25)], 0.035)],
                        0.02, 0.01, z=top + 0.02)
    assign(back, porcelain("Papel", "#CFE3FF"))
    front = curve_object(scene, "Carpeta delante", [rounded_rect(0, -0.05, 0.62, 0.34, 0.05)],
                         0.03, 0.012, z=top + 0.08)
    assign(front, porcelain("Carpeta", "#FFFFFF", 0.25))


def icon_uriel(scene):
    top = icon_scene(scene, "#3B2F9E", "#0E0B2E")
    orb = sphere("Orbe", 0.16, (0, -0.05, top + 0.17))
    assign(orb, emissive("Orbe", "#F3E8FF", 1.6))
    light = emissive("Luz Uriel", "#FFC877", 12.0)
    halo("Aureola", (0, 0.04, top + 0.42), (math.radians(72), 0, 0), 0.2, 0.028,
         glass("Cristal Uriel", tint="#FFE7C2", roughness=0.02, dispersion=0.5, film=300.0),
         light, 0.008)


def icon_terminal(scene):
    top = icon_scene(scene, "#31363F", "#0B0D11", tile_roughness=0.22)
    chevron = curve_object(scene, "Chevron",
                           [thick_polyline([(-0.2, 0.12), (-0.06, 0.0), (-0.2, -0.12)], 0.06)],
                           0.012, 0.006, z=top + 0.02)
    assign(chevron, emissive("Brillo terminal", "#F2F6FF", 3.0))
    under = curve_object(scene, "Cursor", [rounded_rect(0.12, -0.13, 0.17, 0.055, 0.02)],
                         0.012, 0.006, z=top + 0.02)
    assign(under, emissive("Cursor", "#8FB8FF", 3.5))


def icon_ajustes(scene):
    top = icon_scene(scene, "#5B6577", "#262C38", tile_roughness=0.25)
    g = curve_object(scene, "Engranaje", gear(0, 0, 0.29, 0.235, 10, 0.1), 0.04, 0.012,
                     z=top + 0.04)
    assign(g, principled("Aluminio", **{"Base Color": hex_rgb("#E4E7EE"), "Metallic": 1.0,
                                        "Roughness": 0.22, "Anisotropic": 0.6})[0])
    hub = curve_object(scene, "Eje", [circle(0, 0, 0.06)], 0.05, 0.01, z=top + 0.05)
    assign(hub, principled("Eje", **{"Base Color": hex_rgb("#9AA3B5"), "Metallic": 1.0,
                                     "Roughness": 0.12})[0])


def icon_eden(scene):
    top = icon_scene(scene, "#FFFFFF", "#DCE7E4")
    green = porcelain("Hoja", "#2FC27A", 0.28)
    green2 = porcelain("Hoja clara", "#7BE3A8", 0.28)
    l1 = curve_object(scene, "Hoja izquierda", [leaf(-0.1, 0.06, 0.38, 0.2, math.radians(130))],
                      0.025, 0.012, z=top + 0.05)
    l2 = curve_object(scene, "Hoja derecha", [leaf(0.1, 0.12, 0.42, 0.22, math.radians(55))],
                      0.025, 0.012, z=top + 0.06)
    stem = curve_object(scene, "Tallo", [thick_polyline([(0.0, -0.27), (0.0, -0.05), (0.04, 0.05)],
                                                        0.035)], 0.02, 0.008, z=top + 0.04)
    assign(l1, green2)
    assign(l2, green)
    assign(stem, porcelain("Tallo", "#1E9E5E"))


def ellipse(cx, cy, rx, ry, steps=96):
    return [(cx + rx * math.cos(2 * math.pi * i / steps), cy + ry * math.sin(2 * math.pi * i / steps))
            for i in range(steps)]


def icon_navegador(scene):
    top = icon_scene(scene, "#3FE0CF", "#067A8E")
    white = porcelain("Globo")
    z = top + 0.04
    parts = [
        [circle(0, 0, 0.275), list(reversed(circle(0, 0, 0.237)))],
        [ellipse(0, 0, 0.125, 0.275), list(reversed(ellipse(0, 0, 0.089, 0.237)))],
        [thick_polyline([(-0.25, 0.0), (0.25, 0.0)], 0.034)],
        [thick_polyline([(-0.205, 0.135), (0.205, 0.135)], 0.03)],
        [thick_polyline([(-0.205, -0.135), (0.205, -0.135)], 0.03)],
    ]
    for i, loops in enumerate(parts):
        assign(curve_object(scene, f"Trazo {i}", loops, 0.025, 0.01, z=z), white)


def icon_foto(scene):
    top = icon_scene(scene, "#FFC066", "#F04E23")
    ring = curve_object(scene, "Anillo", [circle(0, 0, 0.3), circle(0, 0, 0.22)], 0.05, 0.012,
                        z=top + 0.05)
    assign(ring, principled("Anillo", **{"Base Color": hex_rgb("#17191E"), "Roughness": 0.3,
                                         "Coat Weight": 1.0})[0])
    lens = sphere("Lente", 0.22, (0, 0, top + 0.02))
    lens.scale.z = 0.45
    assign(lens, glass("Lente", tint="#BFD8FF", roughness=0.01, dispersion=0.6, film=380.0))
    inner = curve_object(scene, "Diafragma", [circle(0, 0, 0.12), circle(0, 0, 0.05)], 0.01,
                         0.004, z=top + 0.03)
    assign(inner, principled("Diafragma", **{"Base Color": hex_rgb("#2A3550"), "Metallic": 1.0,
                                             "Roughness": 0.3})[0])
    dot = sphere("Piloto", 0.028, (0.21, 0.21, top + 0.11))
    assign(dot, emissive("Piloto", "#FFE6C2", 4.0))


def icon_video(scene):
    top = icon_scene(scene, "#FF6B7E", "#C8103F")
    tri = curve_object(scene, "Play",
                       [rounded_polygon([(-0.13, 0.21), (-0.13, -0.21), (0.23, 0.0)], 0.05)],
                       0.04, 0.014, z=top + 0.04)
    assign(tri, porcelain("Play"))


def icon_musica(scene):
    top = icon_scene(scene, "#FF7CC8", "#9C1FC0")
    white = porcelain("Nota")
    heads = [circle(-0.13, -0.16, 0.08), circle(0.15, -0.11, 0.08)]
    for i, loop in enumerate(heads):
        assign(curve_object(scene, f"Cabeza {i}", [loop], 0.03, 0.012, z=top + 0.04), white)
    for i, (x0, y0, y1) in enumerate([(-0.065, -0.16, 0.2), (0.215, -0.11, 0.25)]):
        assign(curve_object(scene, f"Plica {i}", [rounded_rect(x0, (y0 + y1) / 2, 0.045,
                                                              y1 - y0, 0.02)],
                            0.03, 0.01, z=top + 0.04), white)
    beam = curve_object(scene, "Barra",
                        [rounded_polygon([(-0.087, 0.24), (-0.087, 0.17), (0.237, 0.22),
                                          (0.237, 0.29)], 0.015)], 0.03, 0.01, z=top + 0.04)
    assign(beam, white)


def icon_codigo(scene):
    top = icon_scene(scene, "#9F7CFF", "#4B1FC9")
    white = porcelain("Código")
    left = thick_polyline([(-0.1, 0.17), (-0.26, 0.0), (-0.1, -0.17)], 0.06)
    right = thick_polyline([(0.1, 0.17), (0.26, 0.0), (0.1, -0.17)], 0.06)
    slash = thick_polyline([(0.05, 0.22), (-0.05, -0.22)], 0.055)
    for i, loop in enumerate((left, right, slash)):
        assign(curve_object(scene, f"Trazo {i}", [loop], 0.03, 0.012, z=top + 0.04), white)


def icon_juegos(scene):
    top = icon_scene(scene, "#A8F05A", "#1E8E46")
    body = curve_object(scene, "Mando", [rounded_rect(0, 0, 0.62, 0.32, 0.16)], 0.045, 0.016,
                        z=top + 0.04)
    assign(body, porcelain("Mando"))
    dark = principled("Botones", **{"Base Color": hex_rgb("#163A24"), "Roughness": 0.3,
                                    "Coat Weight": 1.0})[0]
    cross = [rounded_rect(-0.15, 0, 0.13, 0.04, 0.012), rounded_rect(-0.15, 0, 0.04, 0.13, 0.012)]
    for i, loop in enumerate(cross):
        assign(curve_object(scene, f"Cruceta {i}", [loop], 0.012, 0.005, z=top + 0.11), dark)
    for i, (x, y) in enumerate([(0.13, 0.04), (0.19, -0.03)]):
        assign(curve_object(scene, f"Botón {i}", [circle(x, y, 0.028)], 0.012, 0.005,
                            z=top + 0.11), dark)


def icon_papelera(scene):
    top = icon_scene(scene, "#FFFFFF", "#D9E0E9")
    slate = porcelain("Papelera", "#5E6B80", 0.3)
    z = top + 0.04
    lid = curve_object(scene, "Tapa", [rounded_rect(0, 0.2, 0.46, 0.055, 0.027)], 0.025, 0.01,
                       z=z + 0.01)
    handle = curve_object(scene, "Asa", [rounded_rect(0, 0.245, 0.15, 0.06, 0.03),
                                         list(reversed(rounded_rect(0, 0.245, 0.09, 0.025, 0.012)))],
                          0.02, 0.008, z=z)
    slots = [list(reversed(rounded_rect(x, -0.055, 0.034, 0.25, 0.017))) for x in (-0.075, 0, 0.075)]
    body = curve_object(scene, "Cubo",
                        [rounded_polygon([(-0.19, 0.15), (-0.155, -0.26), (0.155, -0.26),
                                          (0.19, 0.15)], 0.035)] + slots, 0.03, 0.012, z=z)
    for obj in (lid, handle, body):
        assign(obj, slate)


def icon_descargas(scene):
    top = icon_scene(scene, "#63C8FF", "#0B6FD0")
    white = porcelain("Descarga")
    z = top + 0.04
    arrow = curve_object(scene, "Flecha",
                         [rounded_polygon([(-0.045, 0.25), (0.045, 0.25), (0.045, 0.02),
                                           (0.15, 0.02), (0.0, -0.14), (-0.15, 0.02),
                                           (-0.045, 0.02)], 0.02)], 0.03, 0.012, z=z)
    tray = curve_object(scene, "Bandeja",
                        [thick_polyline([(-0.24, -0.08), (-0.24, -0.23), (0.24, -0.23),
                                         (0.24, -0.08)], 0.05)], 0.025, 0.01, z=z)
    assign(arrow, white)
    assign(tray, white)


def sheet(scene, white, z, w=0.42, h=0.54, fold=0.15):
    """A sheet of paper with its top right corner folded."""
    x, y = w / 2, h / 2
    page = curve_object(scene, "Hoja", [rounded_polygon([(-x, y), (-x, -y), (x, -y), (x, y - fold), (x - fold, y)],
                                                        0.03)], 0.02, 0.01, z=z)
    assign(page, white)
    inset = 0.012  # the bevel grows outwards
    corner = curve_object(scene, "Esquina", [rounded_polygon([(x - fold + inset, y - 2.4 * inset),
                                                              (x - fold + inset, y - fold + inset),
                                                              (x - 2.4 * inset, y - fold + inset)], 0.01)],
                          0.008, 0.005, z=z + 0.036)
    return corner


def icon_documento(scene):
    top = icon_scene(scene, "#DCE8FF", "#7F9FE6")
    z = top + 0.03
    corner = sheet(scene, porcelain("Hoja"), z)
    assign(corner, porcelain("Esquina", "#9DB9F5"))
    blue = porcelain("Texto", "#3F74E8")
    for i, (w, y) in enumerate([(0.13, 0.13), (0.27, 0.035), (0.27, -0.06), (0.19, -0.155)]):
        assign(curve_object(scene, f"Línea {i}", [rounded_rect(-0.135 + w / 2, y, w, 0.036, 0.018)],
                            0.006, 0.004, z=z + 0.032), blue)


def icon_notas(scene):
    top = icon_scene(scene, "#FFE48A", "#F0A81C")
    z = top + 0.03
    white = porcelain("Nota")
    assign(curve_object(scene, "Nota", [rounded_rect(0, 0, 0.5, 0.52, 0.06)], 0.02, 0.01, z=z), white)
    assign(curve_object(scene, "Cabecera", [rounded_rect(0, 0.185, 0.4, 0.07, 0.03)], 0.008, 0.005, z=z + 0.032),
           porcelain("Cabecera", "#F7B52B"))
    grey = porcelain("Renglón", "#C3B79A")
    for i, (w, y) in enumerate([(0.38, 0.06), (0.38, -0.04), (0.24, -0.14)]):
        assign(curve_object(scene, f"Renglón {i}", [rounded_rect(-0.19 + w / 2, y, w, 0.03, 0.015)],
                            0.004, 0.003, z=z + 0.032), grey)


def icon_calculadora(scene):
    top = icon_scene(scene, "#FFFFFF", "#CBD3E1")
    z = top + 0.03
    screen = curve_object(scene, "Pantalla", [rounded_rect(0, 0.205, 0.525, 0.13, 0.04)], 0.012, 0.008, z=z)
    assign(screen, principled("Pantalla", **{"Base Color": hex_rgb("#1A2130"), "Roughness": 0.15,
                                             "Coat Weight": 1.0})[0])
    digit = curve_object(scene, "Cifra", [rounded_rect(0.185, 0.205, 0.075, 0.03, 0.012)], 0.004, 0.002, z=z + 0.022)
    assign(digit, emissive("Cifra", "#BFE3FF", 3.0))
    slate, orange = porcelain("Tecla", "#5E6B80", 0.3), porcelain("Operación", "#FF8A1E", 0.3)
    for row in range(3):
        for column in range(4):
            key = curve_object(scene, f"Tecla {row}{column}",
                               [rounded_rect(-0.2175 + 0.145 * column, 0.05 - 0.14 * row, 0.09, 0.086, 0.028)],
                               0.018, 0.01, z=z)
            assign(key, orange if column == 3 else slate)


def icon_comprimido(scene):
    top = icon_scene(scene, "#FFB98A", "#C2571A")
    z = top + 0.035
    white = porcelain("Caja")
    assign(curve_object(scene, "Caja", [rounded_rect(0, -0.045, 0.5, 0.37, 0.05)], 0.028, 0.012, z=z), white)
    assign(curve_object(scene, "Tapa", [rounded_rect(0, 0.195, 0.57, 0.12, 0.04)], 0.034, 0.012, z=z + 0.006), white)
    brown = porcelain("Cinta", "#C2571A", 0.3)
    assign(curve_object(scene, "Asa", [rounded_rect(0, 0.03, 0.18, 0.055, 0.027)], 0.006, 0.004, z=z + 0.044), brown)


def icon_captura(scene):
    top = icon_scene(scene, "#7BE8C3", "#0B8A6C")
    z = top + 0.04
    white = porcelain("Marco")
    for i, (sx, sy) in enumerate([(-1, 1), (1, 1), (1, -1), (-1, -1)]):
        corner = thick_polyline([(sx * 0.24, sy * 0.1), (sx * 0.24, sy * 0.24), (sx * 0.1, sy * 0.24)], 0.055)
        assign(curve_object(scene, f"Esquina {i}", [corner], 0.025, 0.01, z=z), white)
    assign(curve_object(scene, "Aro", [circle(0, 0, 0.12), list(reversed(circle(0, 0, 0.082)))], 0.025, 0.01, z=z),
           white)
    assign(curve_object(scene, "Punto", [circle(0, 0, 0.045)], 0.025, 0.01, z=z), white)


def icon_monitor(scene):
    top = icon_scene(scene, "#3A4356", "#11141C", tile_roughness=0.22)
    pulse = thick_polyline([(-0.31, -0.02), (-0.16, -0.02), (-0.08, 0.17), (0.03, -0.2), (0.11, 0.05), (0.15, -0.02),
                            (0.31, -0.02)], 0.042)
    line = curve_object(scene, "Pulso", [pulse], 0.012, 0.006, z=top + 0.02)
    assign(line, emissive("Pulso", "#5CF2A5", 3.2))


def icon_informacion(scene):
    top = icon_scene(scene, "#A9C6FF", "#3158D8")
    white = porcelain("Letra")
    z = top + 0.04
    assign(curve_object(scene, "Punto", [circle(0, 0.2, 0.055)], 0.03, 0.012, z=z), white)
    stem = [(-0.09, 0.08), (0.05, 0.08), (0.05, -0.185), (0.11, -0.185), (0.11, -0.255), (-0.11, -0.255),
            (-0.11, -0.185), (-0.045, -0.185), (-0.045, 0.01), (-0.09, 0.01)]
    assign(curve_object(scene, "Palo", [rounded_polygon(stem, 0.018)], 0.03, 0.012, z=z), white)


def icon_enlace(scene):
    """Two links of a chain, tilted, one through the other."""
    top = icon_scene(scene, "#8AD8FF", "#2264F0")
    white = porcelain("Eslabón")
    angle = math.radians(45)
    for i, side in enumerate((-1, 1)):
        loops = [rounded_rect(0, 0, 0.36, 0.21, 0.105), list(reversed(rounded_rect(0, 0, 0.245, 0.095, 0.0475)))]
        link = curve_object(scene, f"Eslabón {i}", loops, 0.022, 0.012, z=top + 0.045 + 0.02 * i)
        link.location.x, link.location.y = side * 0.105 * math.cos(angle), side * 0.105 * math.sin(angle)
        link.rotation_euler = (0, 0, angle)
        assign(link, white)


def icon_disco(scene):
    top = icon_scene(scene, "#EEF1F6", "#A3AEC2")
    z = top + 0.04
    metal = principled("Aluminio", **{"Base Color": hex_rgb("#D3D9E4"), "Metallic": 1.0, "Roughness": 0.28})[0]
    assign(curve_object(scene, "Cuerpo", [rounded_rect(0, 0, 0.6, 0.36, 0.07)], 0.04, 0.014, z=z), metal)
    assign(curve_object(scene, "Frente", [rounded_rect(0, -0.1, 0.5, 0.075, 0.03)], 0.006, 0.004, z=z + 0.055),
           principled("Frente", **{"Base Color": hex_rgb("#2A3244"), "Roughness": 0.25, "Coat Weight": 1.0})[0])
    assign(curve_object(scene, "Luz", [circle(0.2, -0.1, 0.017)], 0.004, 0.002, z=z + 0.067),
           emissive("Luz", "#6CF0A8", 6.0))


def icon_carpeta(scene):
    """The folder of the file manager: no tile, blue glass-like lacquer."""
    top = icon_scene(scene, "#FFFFFF", "#FFFFFF")
    bpy.data.objects.remove(bpy.data.objects["Tile"], do_unlink=True)
    back = curve_object(scene, "Carpeta atrás",
                        [rounded_polygon([(-0.42, 0.33), (-0.42, -0.31), (0.42, -0.31), (0.42, 0.24), (-0.01, 0.24),
                                          (-0.09, 0.33)], 0.055)], 0.03, 0.012, z=top - 0.02)
    assign(back, gradient_material("Fondo", "#2E7BF2", "#1D55CC", roughness=0.3, span=(-0.31, 0.33)))
    paper = curve_object(scene, "Papel", [rounded_rect(0, 0.14, 0.74, 0.3, 0.035)], 0.008, 0.004, z=top + 0.025)
    assign(paper, porcelain("Papel", "#F4F8FF"))
    front = curve_object(scene, "Carpeta delante", [rounded_rect(0, -0.065, 0.88, 0.53, 0.075)], 0.036, 0.016,
                         z=top + 0.07)
    assign(front, gradient_material("Frente", "#8CC4FF", "#3C82F6", roughness=0.26, span=(-0.33, 0.2)))


ICONS = {
    "arca": icon_arca, "uriel": icon_uriel, "terminal": icon_terminal, "ajustes": icon_ajustes,
    "eden": icon_eden, "navegador": icon_navegador, "foto": icon_foto, "video": icon_video,
    "musica": icon_musica, "codigo": icon_codigo, "juegos": icon_juegos,
    "papelera": icon_papelera, "descargas": icon_descargas, "documento": icon_documento,
    "notas": icon_notas, "calculadora": icon_calculadora, "comprimido": icon_comprimido,
    "captura": icon_captura, "monitor": icon_monitor, "informacion": icon_informacion,
    "enlace": icon_enlace, "disco": icon_disco, "carpeta": icon_carpeta,
}


# ----------------------------------------------------------------- the logo


LOGO_GOLD = [(0.0, "#F26A00"), (0.35, "#FF9200"), (0.7, "#FFB81C"), (1.0, "#FFDF70")]


def object_axis(tree, axis):
    """The object coordinate of the surface along `axis`, as a node output."""
    coords = tree.nodes.new("ShaderNodeTexCoord")
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(coords.outputs["Object"], sep.inputs["Vector"])
    return sep.outputs[axis]


def distance_to(tree, point):
    """Distance from the surface to a point of the plane of the tile, as a node output."""
    flat = tree.nodes.new("ShaderNodeCombineXYZ")
    for axis in "XY":
        tree.links.new(object_axis(tree, axis), flat.inputs[axis])
    distance = tree.nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = (*point, 0)
    tree.links.new(flat.outputs["Vector"], distance.inputs[0])
    return distance.outputs["Value"]


def ramp(tree, value, span, stops):
    """Colour stops along `value`, which goes from span[0] to span[1]."""
    rng = tree.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = span
    node = tree.nodes.new("ShaderNodeValToRGB")
    node.color_ramp.interpolation = "B_SPLINE"  # no visible bands between colours
    elements = node.color_ramp.elements
    while len(elements) < len(stops):
        elements.new(0.5)
    for element, (position, color) in zip(elements, stops):
        element.position = position
        element.color = hex_rgb(color)
    tree.links.new(value, rng.inputs["Value"])
    tree.links.new(rng.outputs["Result"], node.inputs["Fac"])
    return node.outputs["Color"]


def logo_light(mark, scale, flat, steps=200):
    """The light as a tube that follows the drawing: seen from above, its width is the
    space between the two circles, and two spheres round the tips."""
    x, y = mark.tip_centre
    end = math.atan2(y, x)
    data = bpy.data.curves.new("Luz", "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = 1.0
    data.bevel_resolution = 20
    data.use_fill_caps = True
    spline = data.splines.new("POLY")
    spline.points.add(steps)
    for i, point in enumerate(spline.points):
        angle = -end + 2 * end * i / steps
        width = max(mark.thickness(angle), 2 * mark.tip)
        middle = mark.inner + width / 2
        point.co = (middle * math.cos(angle) * scale, middle * math.sin(angle) * scale, 0.0, 1.0)
        point.radius = width / 2 * scale
    spline.use_smooth = True
    tube = bpy.data.objects.new("Luz", data)
    bpy.context.scene.collection.objects.link(tube)
    tips = [sphere("Punta", mark.tip * scale, (x * scale, s * y * scale, 0)) for s in (-1, 1)]
    turn = math.radians(-mark.angle)  # the drawing measures angles with y downwards
    for part in (tube, *tips):
        px, py, _ = part.location
        part.location = (px * math.cos(turn) - py * math.sin(turn),
                         px * math.sin(turn) + py * math.cos(turn), 0)
        part.rotation_euler = (0, 0, turn)
        part.scale = (1, 1, flat)
    return [tube, *tips]


def build_logo(scene):
    """The icon of LUCIUS: a porcelain world and the first light behind it, at dawn."""
    scene.render.film_transparent = True
    sky_world(scene, stops=[(0.0, "#A48FB8"), (0.5, "#E6D9EC"), (1.0, "#FFFFFF")],
              sun_dir=(-0.3, -0.4, 1.0), sun_color="#FFFFFF", sun_power=3.0, strength=0.5)
    area_light(scene, "Llave", (-1.7, 1.9, 2.2), (0, 0, 0), 1.3, 58, "#FFFFFF")
    area_light(scene, "Relleno", (1.8, -1.2, 1.8), (0, 0, 0), 2.4, 26, "#FFF4F6")
    area_light(scene, "Contra", (0.0, 2.4, 0.7), (0, 0, 0.1), 1.2, 42, "#FFFFFF")
    camera(scene, (0.0, -0.5, 3.2), (0, 0, 0.02), lens=85).data.sensor_width = 36
    scene.view_settings.view_transform = "Khronos PBR Neutral"

    mark, size, bevel = lucius_logo.SIMBOLO, 0.86, 0.014
    x0, y0, x1, y1 = mark.frame()
    scale = size * lucius_logo.ICON_SYMBOL / max(x1 - x0, y1 - y0)
    wx, wy = -(x0 + x1) / 2 * scale, (y0 + y1) / 2 * scale
    top = TILE_DEPTH + bevel

    # The tile: the colours of dawn, curved like a horizon, and the glow of the light.
    tile = curve_object(scene, "Tile", [superellipse(size, steps=320)], TILE_DEPTH, bevel)
    mat, tree, bsdf = principled("Tile", **{"Roughness": 0.34, "Coat Weight": 0.2,
                                            "Coat Roughness": 0.12})
    drop = size * lucius_logo.HORIZON
    stops = [(1 - position, color) for position, color in reversed(lucius_logo.ALBA)]
    dawn = ramp(tree, distance_to(tree, (0, -drop)), (drop - size / 2, drop + size / 2), stops)
    tree.links.new(dawn, bsdf.inputs["Base Color"])
    turn = math.radians(-mark.angle)  # the drawing measures angles with y downwards
    ahead = (mark.inner + mark.light * 0.35) * scale * 0.62
    glow = tree.nodes.new("ShaderNodeMapRange")
    glow.interpolation_type = "SMOOTHERSTEP"
    glow.inputs["From Min"].default_value = mark.world * scale * 2.15
    glow.inputs["From Max"].default_value = mark.world * scale
    glow.inputs["To Max"].default_value = 0.15
    tree.links.new(distance_to(tree, (wx + ahead * math.cos(turn), wy + ahead * math.sin(turn))),
                   glow.inputs["Value"])
    # Emission: some of its own colour, which keeps the shadows clean, plus the glow.
    warm = tree.nodes.new("ShaderNodeVectorMath")
    warm.operation = "SCALE"
    warm.inputs[0].default_value = hex_rgb("#FFB07A")[:3]
    tree.links.new(glow.outputs["Result"], warm.inputs["Scale"])
    total = tree.nodes.new("ShaderNodeVectorMath")
    total.operation = "MULTIPLY_ADD"
    total.inputs[1].default_value = (0.25, 0.25, 0.25)
    tree.links.new(dawn, total.inputs[0])
    tree.links.new(warm.outputs["Vector"], total.inputs[2])
    tree.links.new(total.outputs["Vector"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.0
    assign(tile, mat)

    # The light. Its colour comes from its own glow, so the base is darker; and it shines
    # more on its surroundings than towards the camera, to light them without burning out.
    gold, tree, bsdf = principled("Luz", **{"Roughness": 0.18, "Coat Weight": 0.7,
                                            "Coat Roughness": 0.06})
    color = ramp(tree, object_axis(tree, "X"), (-0.10, (mark.lift + mark.outer) * scale), LOGO_GOLD)
    dark = tree.nodes.new("ShaderNodeVectorMath")
    dark.operation = "SCALE"
    dark.inputs["Scale"].default_value = 0.55
    tree.links.new(color, dark.inputs[0])
    tree.links.new(dark.outputs["Vector"], bsdf.inputs["Base Color"])
    tree.links.new(color, bsdf.inputs["Emission Color"])
    rays = tree.nodes.new("ShaderNodeLightPath")
    power = tree.nodes.new("ShaderNodeMapRange")
    power.inputs["To Min"].default_value = 5.5
    power.inputs["To Max"].default_value = 0.62
    tree.links.new(rays.outputs["Is Camera Ray"], power.inputs["Value"])
    tree.links.new(power.outputs["Result"], bsdf.inputs["Emission Strength"])
    for part in logo_light(mark, scale, flat=0.6):
        part.location += Vector((wx, wy, top + 0.05))
        assign(part, gold)

    radius = mark.world * scale * 0.965  # its height hides part of the gap
    world = sphere("Mundo", radius, (wx, wy, top + radius * 0.72 * 0.95))
    world.scale.z = 0.72
    assign(world, porcelain("Mundo", "#FFFFFF", 0.22))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser()
    parser.add_argument("asset")
    parser.add_argument("output")
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=600)
    parser.add_argument("--samples", type=int, default=64)
    args = parser.parse_args(argv)

    scene = reset_scene()
    scene.cycles.samples = args.samples
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    moment = args.asset.partition("cielo-")[2]
    if moment in CIELOS:
        build_cielo(scene, moment)
    elif args.asset == "aureola":
        build_aureola(scene)
    elif args.asset.startswith("icon-"):
        ICONS[args.asset[5:]](scene)
    elif args.asset == "logo":
        build_logo(scene)
    else:
        sys.exit(f"unknown asset {args.asset}")
    scene.render.filepath = args.output
    start = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {args.asset} {args.width}x{args.height} {args.samples} spp "
          f"in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
