"""Build a compact Blender-native pipeline probe.

This is deliberately not the FP-01 food-processor deliverable. It is a
self-contained sample used during bidding to show that the native structures
the proposal depends on are generated, saved, reopened and rendered with
standard Blender 4.5 LTS features only.
"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
BLEND_PATH = HERE / "native_probe.blend"
PNG_PATH = HERE / "preview.png"


def material(
    name,
    color,
    *,
    metallic=0.0,
    roughness=0.45,
    transmission=0.0,
    ior=1.45,
    alpha=1.0,
    bump=0.0,
):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        try:
            mat.surface_render_method = "DITHERED"
        except Exception:
            pass
    if bump:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 180.0
        noise.inputs["Detail"].default_value = 2.0
        bump_node = nodes.new("ShaderNodeBump")
        bump_node.inputs["Strength"].default_value = bump
        bump_node.inputs["Distance"].default_value = 0.0004
        links.new(noise.outputs["Fac"], bump_node.inputs["Height"])
        links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def aim(obj, target):
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_area(name, location, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    aim(obj, Vector((0, 0, 0.2)))
    return obj


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = 48

# Studio ---------------------------------------------------------------------
world = bpy.data.worlds.new("Probe_World")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.012, 0.016, 0.024, 1.0)
bg.inputs["Strength"].default_value = 0.4
scene.world = world

bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0, 0, 0))
floor = bpy.context.object
floor.name = "PROBE_Floor"
floor.data.materials.append(material("M_Backdrop", (0.16, 0.18, 0.21), roughness=0.62))

# Motor base ----------------------------------------------------------------
base_glass = material("M_Base_Polymer", (0.78, 0.76, 0.69), roughness=0.42, bump=0.12)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.085, depth=0.09, location=(0, 0, 0.045))
base = bpy.context.object
base.name = "PROBE_Base"
base.data.materials.append(base_glass)
base_bevel = base.modifiers.new("Base_Bevel", "BEVEL")
base_bevel.width = 0.0025
base_bevel.segments = 2
bpy.ops.object.shade_smooth()

# Jar body -------------------------------------------------------------------
jar_material = material(
    "M_Jar_Smoke", (0.25, 0.52, 0.62), roughness=0.1, alpha=0.12
)
bpy.ops.mesh.primitive_cylinder_add(
    vertices=128, radius=0.072, depth=0.24, location=(0, 0, 0.21), end_fill_type="NOTHING"
)
jar = bpy.context.object
jar.name = "PROBE_Jar"
jar.data.materials.append(jar_material)
jar_bevel = jar.modifiers.new("Jar_Bevel", "BEVEL")
jar_bevel.width = 0.0018
jar_bevel.segments = 2
jar.modifiers.new("Jar_Wall", "SOLIDIFY").thickness = 0.003
bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_circle_add(vertices=128, radius=0.072, fill_type="NGON", location=(0, 0, 0.093))
jar_bottom = bpy.context.object
jar_bottom.name = "PROBE_Jar_Bottom"
jar_bottom.data.materials.append(jar_material)

# Lid and top handle ---------------------------------------------------------
lid_material = material("M_Lid_Polymer", (0.085, 0.095, 0.115), roughness=0.28, bump=0.08)
bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=0.076, depth=0.02, location=(0, 0, 0.341))
lid = bpy.context.object
lid.name = "PROBE_Lid"
lid.data.materials.append(lid_material)
lid_bevel = lid.modifiers.new("Lid_Bevel", "BEVEL")
lid_bevel.width = 0.002
lid_bevel.segments = 2
bpy.ops.object.shade_smooth()

bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.018, depth=0.014, location=(0, 0, 0.358))
lid_cap = bpy.context.object
lid_cap.name = "PROBE_Lid_Cap"
lid_cap.data.materials.append(lid_material)
lid_cap_bevel = lid_cap.modifiers.new("Cap_Bevel", "BEVEL")
lid_cap_bevel.width = 0.002
lid_cap_bevel.segments = 2
bpy.ops.object.shade_smooth()

seal_material = material("M_Seal_Silicone", (0.32, 0.08, 0.035), roughness=0.5)
bpy.ops.mesh.primitive_torus_add(
    major_radius=0.072,
    minor_radius=0.0032,
    major_segments=96,
    minor_segments=12,
    location=(0, 0, 0.3315),
)
lid_seal = bpy.context.object
lid_seal.name = "PROBE_Lid_Seal"
lid_seal.data.materials.append(seal_material)
lid_seal.modifiers.new("Seal_Subdivision", "SUBSURF").levels = 1
bpy.ops.object.shade_smooth()

# Steel blade group -----------------------------------------------------------
steel = material("M_Steel", (0.62, 0.66, 0.7), metallic=1.0, roughness=0.18, bump=0.06)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.016, depth=0.025, location=(0, 0, 0.13))
hub = bpy.context.object
hub.name = "PROBE_Blade_Hub"
hub.data.materials.append(steel)
hub.modifiers.new("Hub_Bevel", "BEVEL").width = 0.001
blades = []
for index, angle in enumerate((0.0, math.pi / 2)):
    bpy.ops.mesh.primitive_cube_add(size=0.06, location=(0, 0, 0.13))
    blade = bpy.context.object
    blade.name = f"PROBE_Blade_{index + 1}"
    blade.scale = (0.55, 0.12, 0.022)
    blade.rotation_euler[2] = angle
    blade.data.materials.append(steel)
    blade.modifiers.new(f"Blade_{index + 1}_Bevel", "BEVEL").width = 0.001
    blades.append(blade)

# Rippled liquid surface (Geometry Nodes) ------------------------------------
liquid_material = material(
    "M_Liquid", (0.14, 0.46, 0.56), roughness=0.16
)
bpy.ops.mesh.primitive_circle_add(
    vertices=96, radius=0.062, fill_type="NGON", location=(0, 0, 0.255)
)
liquid = bpy.context.object
liquid.name = "PROBE_Liquid"
liquid.data.materials.append(liquid_material)

ng = bpy.data.node_groups.new("PROBE_GN_Ripples", "GeometryNodeTree")
ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
amp = ng.interface.new_socket(name="Amplitude", in_out="INPUT", socket_type="NodeSocketFloat")
amp.default_value = 0.008
ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
nodes = ng.nodes
links = ng.links
group_in = nodes.new("NodeGroupInput")
group_out = nodes.new("NodeGroupOutput")
set_pos = nodes.new("GeometryNodeSetPosition")
combine = nodes.new("ShaderNodeCombineXYZ")
scene_time = nodes.new("GeometryNodeInputSceneTime")
sine = nodes.new("ShaderNodeMath")
sine.operation = "SINE"
multiply = nodes.new("ShaderNodeMath")
multiply.operation = "MULTIPLY"
links.new(group_in.outputs["Geometry"], set_pos.inputs["Geometry"])
links.new(scene_time.outputs["Seconds"], sine.inputs[0])
links.new(sine.outputs[0], multiply.inputs[0])
links.new(group_in.outputs["Amplitude"], multiply.inputs[1])
links.new(multiply.outputs[0], combine.inputs["Z"])
links.new(combine.outputs[0], set_pos.inputs["Offset"])
links.new(set_pos.outputs["Geometry"], group_out.inputs["Geometry"])
gn = liquid.modifiers.new("GN_Ripples", "NODES")
gn.node_group = ng
gn[amp.identifier] = 0.008

# Armature and real deformation rig -----------------------------------------
arm_data = bpy.data.armatures.new("PROBE_Rig")
rig = bpy.data.objects.new("PROBE_Rig", arm_data)
scene.collection.objects.link(rig)
rig.show_in_front = True
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
root_bone = arm_data.edit_bones.new("ROOT")
root_bone.head = (0, 0, 0)
root_bone.tail = (0, 0, 0.05)
lid_bone = arm_data.edit_bones.new("CTRL_Lid")
lid_bone.head = (0, 0.072, 0.338)
lid_bone.tail = (0, 0.072, 0.438)
lid_bone.parent = root_bone
blade_bone = arm_data.edit_bones.new("CTRL_Blade")
blade_bone.head = (0, 0, 0.09)
blade_bone.tail = (0, 0, 0.2)
blade_bone.parent = root_bone
bpy.ops.object.mode_set(mode="OBJECT")


def bind(obj, group_name):
    vg = obj.vertex_groups.new(name=group_name)
    vg.add(range(len(obj.data.vertices)), 1.0, "REPLACE")
    mod = obj.modifiers.new("Rig_Deform", "ARMATURE")
    mod.object = rig
    mod.use_vertex_groups = True


for obj in (lid, lid_cap, lid_seal):
    bind(obj, "CTRL_Lid")
for obj in (hub, *blades):
    bind(obj, "CTRL_Blade")

# Constraint and animation ---------------------------------------------------
bpy.ops.object.mode_set(mode="POSE")
lid_pose = rig.pose.bones["CTRL_Lid"]
blade_pose = rig.pose.bones["CTRL_Blade"]
lid_pose.rotation_mode = "XYZ"
blade_pose.rotation_mode = "XYZ"
limit = lid_pose.constraints.new("LIMIT_ROTATION")
limit.owner_space = "LOCAL"
limit.use_limit_x = True
limit.min_x = math.radians(-100)
limit.max_x = 0.0

lid_pose.rotation_euler.x = 0.0
lid_pose.keyframe_insert("rotation_euler", frame=1)
lid_pose.rotation_euler.x = math.radians(-80)
lid_pose.keyframe_insert("rotation_euler", frame=16)
lid_pose.keyframe_insert("rotation_euler", frame=40)
lid_pose.rotation_euler.x = 0.0
lid_pose.keyframe_insert("rotation_euler", frame=48)
blade_pose.rotation_euler.y = 0.0
blade_pose.keyframe_insert("rotation_euler", frame=1)
blade_pose.rotation_euler.y = math.radians(1080)
blade_pose.keyframe_insert("rotation_euler", frame=40)
bpy.ops.object.mode_set(mode="OBJECT")
if rig.animation_data and rig.animation_data.action:
    rig.animation_data.action.name = "PROBE_LidAndBlade"

# A tiny driver check: it is not visible in the render, but it is part of the
# native file and exercises a single-variable driver.
control = bpy.data.objects.new("PROBE_Control", None)
scene.collection.objects.link(control)
control["rpm"] = 1200.0
bpy.ops.mesh.primitive_cube_add(size=0.012, location=(-0.5, 0.2, -1.0))
driver_test = bpy.context.object
driver_test.name = "PROBE_Driver_Check"
driver_test.hide_render = True
driver_fcurve = driver_test.driver_add("rotation_euler", 2)
driver = driver_fcurve.driver
driver.type = "SCRIPTED"
variable = driver.variables.new()
variable.name = "rpm"
variable.type = "SINGLE_PROP"
variable.targets[0].id_type = "OBJECT"
variable.targets[0].id = control
variable.targets[0].data_path = '["rpm"]'
driver.expression = "rpm * 0.001"

# Camera and lighting --------------------------------------------------------
camera_data = bpy.data.cameras.new("PROBE_Camera")
camera_data.lens = 58
camera = bpy.data.objects.new("PROBE_Camera", camera_data)
scene.collection.objects.link(camera)
camera.location = (0.48, -0.78, 0.44)
target = bpy.data.objects.new("PROBE_Camera_Target", None)
scene.collection.objects.link(target)
target.location = (0, 0, 0.22)
track = camera.constraints.new("TRACK_TO")
track.target = target
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"
scene.camera = camera

add_area("PROBE_Key", (0.55, -0.6, 0.9), 55, 0.8, (1.0, 0.96, 0.88))
add_area("PROBE_Fill", (-0.65, -0.25, 0.5), 22, 0.7, (0.78, 0.86, 1.0))
add_area("PROBE_Rim", (-0.3, 0.6, 0.85), 65, 0.5, (0.9, 0.95, 1.0))

# Render settings ------------------------------------------------------------
for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
    try:
        scene.render.engine = candidate
        break
    except Exception:
        continue
if scene.render.engine == "BLENDER_EEVEE_NEXT":
    try:
        scene.eevee.taa_render_samples = 64
    except Exception:
        pass
scene.render.resolution_x = 960
scene.render.resolution_y = 540
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = "//preview.png"
scene.frame_set(1)

# Save the source file with native structures intact, then render the preview.
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
print(f"Saved {BLEND_PATH}")
print(f"Engine {scene.render.engine}")
print(f"Objects {len(bpy.data.objects)}  Materials {len(bpy.data.materials)}")
print(f"Rig bones {len(rig.data.bones)}")
# The saved file keeps EEVEE Next. The preview is rendered once with Cycles for
# clean glass transmission; this happens after saving and is not written back.
scene.render.engine = "CYCLES"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.cycles.transmission_bounces = 8
scene.cycles.transparent_max_bounces = 8
bpy.ops.render.render(write_still=True)
print(f"Rendered {PNG_PATH}")
