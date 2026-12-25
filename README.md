# Blender 4.5 native product-pipeline probe

A compact, self-contained proof-of-capability for a Blender-native product
ground-truth (GT) bid. It is **not** the proposed FP-01 food processor, does
not contain any client material, and is not an art-quality product asset.

![Probe preview](preview.png)

The preview is a plain technical probe: a simplified jar, lid, seal, blade
group and liquid surface. It is included to show that the file is real and
opens/renders; it is not a rendering of the final paid deliverable.

## What is in the sample

- `native_probe.blend` — Blender 4.5.18 LTS file, 19 objects, 7 materials.
- `build_probe.py` — self-contained script that rebuilds the scene with
  standard Blender Python only (no add-ons, no network, no external files).
- `verify_probe.py` — opens the existing `.blend` and asserts structure and
  frame behavior; exits non-zero on any failure and writes `VERIFY_REPORT.json`.
- `preview.png` — 960×540 Cycles render of the simplified probe.
- `VERIFY_REPORT.json` — result of the last verification run.

The saved file uses `BLENDER_EEVEE_NEXT`; the preview was rendered once with
Cycles after saving, so the shipped file keeps its EEVEE settings.

## Native structures demonstrated

- live **Bevel**, **Solidify**, **Subdivision Surface**, **Armature** and
  **Geometry Nodes** modifiers; none of the core structures are applied;
- a three-bone armature (`ROOT`, `CTRL_Lid`, `CTRL_Blade`) with real vertex
  groups and armature deformation on the lid/cap/seal and blade objects;
- a `LIMIT_ROTATION` constraint on `CTRL_Lid` and a `TRACK_TO` constraint on
  the camera;
- 48-frame / 24 fps F-curve animation: the lid opens and closes, the blade
  spins and the Geometry Nodes liquid surface ripples;
- an exposed `Amplitude` input on the liquid Geometry Nodes group;
- a single-variable driver (`rpm * 0.001`) that evaluates to `1.2` at
  `rpm = 1200`;
- zero linked libraries, zero external images, zero external files.

## Reproduce

Blender 4.5.18 LTS was used. Open the shipped file directly, or rebuild it:

```bash
blender -b --factory-startup --python build_probe.py
blender -b native_probe.blend --python verify_probe.py
```

Expected verification result:

```json
{"checks_passed": 27, "checks_total": 27, "result": "PASS"}
```

The command exits with code 0 only on PASS. The checks cover file version,
units/frame range, no external libraries/images, live modifier types, real
armature deformation, constraint presence, F-curves, per-frame lid/blade/liquid
changes, armature-driven mesh movement, driver evaluation, camera constraint
and render settings.

## Scope and limits

This is a **pipeline probe**, not the final GT. The proposed deliverable is a
larger 70+ part, 240-frame product asset with its own design, four 1080p stills
and a 10-second 1080p MP4. Those are deliverables after award, not claimed as
completed here. This probe only tests that the native build, save/reopen,
verification and rendering path works in the stated Blender version.

The shipped `.blend` has local user-directory metadata stripped from its file
binary. Rebuilding it locally will naturally write the builder's own local
paths back into the file; that is a property of rebuilding on your machine.

## License

MIT for this self-authored probe; see [LICENSE](LICENSE). The proposed FP-01
deliverable will carry its own internal-evaluation license and is not published
by this repository.
