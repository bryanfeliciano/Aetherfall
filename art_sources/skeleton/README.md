# Ossuary swordsman
Open OssuarySwordsman.blend in Blender. Select a timeline marker to inspect a pose. The skull, torso, shoulders, elbows, hands, hips and knees form an animated rigid joint hierarchy. The sword follows its hand. Frames 1–55 include idle, four walk poses and five attack poses. Only the compact PNG is loaded by the game.

From the project root on Linux, run these optional development commands after rebuilding the base atlas. Blender 4.3, Python, NumPy and Pillow are build-time tools.

    blender -b -P tools/build_skeleton_rig.py
    python tools/bake_skeleton.py

The first command recreates the editable model and exports posed polygons into the temporary directory. The second renders eight orthographic angles and updates the client asset manifest. Players only need the standard game setup.
