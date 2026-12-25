"""Verify the public Blender-native capability probe without rebuilding it."""
import json
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
report = {"checks": {}}


def check(name, ok, detail=None):
    report["checks"][name] = {"ok": bool(ok), "detail": detail}


def z_sum(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    return sum(v.co.z for v in evaluated.data.vertices)


def world_centroid_z(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    return sum((evaluated.matrix_world @ v.co).z for v in evaluated.data.vertices) / len(evaluated.data.vertices)


def fcurve_count():
    total = 0
    for action in bpy.data.actions:
        # Blender 4.5 exposes legacy fcurves and the layered action API. Use
        # whichever is present so the check stays useful across 4.x builds.
        try:
            total += len(action.fcurves)
        except Exception:
            pass
        try:
            for layer in action.layers:
                for strip in layer.strips:
                    for slot in action.slots:
                        try:
                            total += len(strip.channelbag(slot).fcurves)
                        except Exception:
                            pass
        except Exception:
            pass
    return total


scene = bpy.context.scene
rig = bpy.data.objects.get("PROBE_Rig")
jar = bpy.data.objects.get("PROBE_Jar")
lid = bpy.data.objects.get("PROBE_Lid")
seal = bpy.data.objects.get("PROBE_Lid_Seal")
liquid = bpy.data.objects.get("PROBE_Liquid")
camera = scene.camera

check("blender_4_5_or_newer", bpy.app.version >= (4, 5, 0), bpy.app.version_string)
check("metric_scene", scene.unit_settings.system == "METRIC", scene.unit_settings.system)
check("frame_range_1_48", (scene.frame_start, scene.frame_end) == (1, 48))
check("fps_24", scene.render.fps == 24, scene.render.fps)
check("no_linked_libraries", len(bpy.data.libraries) == 0)
external_images = [
    image.name
    for image in bpy.data.images
    if image.source == "FILE" and not image.packed_file
]
check("no_unpacked_external_images", not external_images, external_images)

mesh_objects = [obj for obj in bpy.data.objects if obj.type == "MESH"]
check("mesh_objects_at_least_12", len(mesh_objects) >= 12, len(mesh_objects))
check("materials_at_least_5", len(bpy.data.materials) >= 5, len(bpy.data.materials))

mods = {}
for name in ("PROBE_Jar", "PROBE_Lid", "PROBE_Lid_Seal", "PROBE_Liquid", "PROBE_Blade_Hub"):
    obj = bpy.data.objects.get(name)
    mods[name] = [m.type for m in obj.modifiers] if obj else []
check(
    "live_modifier_types",
    "SUBSURF" in mods["PROBE_Lid_Seal"]
    and "BEVEL" in mods["PROBE_Jar"]
    and "SOLIDIFY" in mods["PROBE_Jar"]
    and "ARMATURE" in mods["PROBE_Lid"]
    and "NODES" in mods["PROBE_Liquid"],
    mods,
)
check("no_core_modifier_applied", all("ARMATURE" in mods[n] or "NODES" in mods[n] for n in ("PROBE_Lid", "PROBE_Liquid")))

check("armature_three_bones", rig is not None and len(rig.data.bones) >= 3, [b.name for b in rig.data.bones] if rig else None)
check("armature_path", rig is not None and rig.data.bones.get("CTRL_Lid") is not None and rig.data.bones.get("CTRL_Blade") is not None)
pose_limit = [
    c for c in rig.pose.bones["CTRL_Lid"].constraints if c.type == "LIMIT_ROTATION"
] if rig else []
check("lid_limit_rotation", bool(pose_limit), [c.type for c in pose_limit])
armature_children = [
    obj.name
    for obj in bpy.data.objects
    if any(m.type == "ARMATURE" and m.object == rig for m in obj.modifiers)
]
check("real_armature_deformers", len(armature_children) >= 4, armature_children)

actions = list(bpy.data.actions)
check("action_data", len(actions) >= 1, [a.name for a in actions])
check("fcurves_present", fcurve_count() >= 4, fcurve_count())

# Run the actual rig and geometry node at different frames.
scene.frame_set(1)
bpy.context.view_layer.update()
lid_value_1 = rig.pose.bones["CTRL_Lid"].rotation_euler.x if rig else None
blade_value_1 = rig.pose.bones["CTRL_Blade"].rotation_euler.y if rig else None
liquid_1 = z_sum(liquid) if liquid else None
lid_centroid_1 = world_centroid_z(lid) if lid else None
scene.frame_set(20)
bpy.context.view_layer.update()
lid_value_20 = rig.pose.bones["CTRL_Lid"].rotation_euler.x if rig else None
blade_value_20 = rig.pose.bones["CTRL_Blade"].rotation_euler.y if rig else None
liquid_20 = z_sum(liquid) if liquid else None
lid_centroid_20 = world_centroid_z(lid) if lid else None
check(
    "lid_pose_changes",
    lid_value_1 is not None and abs(lid_value_20 - lid_value_1) > 0.2,
    [lid_value_1, lid_value_20],
)
check(
    "blade_pose_changes",
    blade_value_1 is not None and abs(blade_value_20 - blade_value_1) > 1.0,
    [blade_value_1, blade_value_20],
)
check(
    "geometry_nodes_animate",
    liquid_1 is not None and abs(liquid_20 - liquid_1) > 1e-6,
    [liquid_1, liquid_20],
)
check(
    "armature_deforms_lid",
    lid_centroid_1 is not None and abs(lid_centroid_20 - lid_centroid_1) > 0.005,
    [lid_centroid_1, lid_centroid_20],
)

# Re-open the evaluation at a settled frame; the single-variable driver must
# resolve without user scripts or external files.
driver_test = bpy.data.objects.get("PROBE_Driver_Check")
check("driver_object", driver_test is not None)
bpy.context.view_layer.update()
driver_value = driver_test.rotation_euler.z if driver_test else None
check(
    "driver_expression_evaluates",
    driver_value is not None and abs(driver_value - 1.2) < 1e-4,
    driver_value,
)

check("camera_present", camera is not None, camera.name if camera else None)
track = [c for c in camera.constraints if c.type == "TRACK_TO"] if camera else []
check("camera_track_to", bool(track), [c.type for c in track])
check("render_engine", scene.render.engine in {"BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"}, scene.render.engine)
check("resolution_at_least_960x540", scene.render.resolution_x >= 960 and scene.render.resolution_y >= 540, [scene.render.resolution_x, scene.render.resolution_y])

preview = HERE / "preview.png"
check("preview_present", preview.exists() and preview.stat().st_size > 1000, preview.stat().st_size if preview.exists() else None)

report["blender_version"] = bpy.app.version_string
report["file"] = Path(bpy.data.filepath).name
report["checks_passed"] = sum(1 for c in report["checks"].values() if c["ok"])
report["checks_total"] = len(report["checks"])
report["result"] = "PASS" if all(c["ok"] for c in report["checks"].values()) else "FAIL"

(HERE / "VERIFY_REPORT.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print("VERIFY_JSON=" + json.dumps(report, ensure_ascii=False))
sys.exit(0 if report["result"] == "PASS" else 1)
