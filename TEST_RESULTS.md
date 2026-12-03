# Alpha 0.8.3 development preview verification

- 45 Python gameplay and HTTP integration test methods pass, including linked compilation and validation, named spell persistence, conditional move selection and profile switching, augmentation purchase, tonic brewing and consumption, temper/repair, enchanting, backup components, visual part persistence and salvage ownership.
- Node recognized all six glyph guide templates in both stroke directions; degenerate and locked inputs rejected.
- Synthetic Gamepad mapping and JS/Python syntax tests pass.
- Synthetic DOM startup/editor state smoke passed with actual HTML IDs and a server snapshot, including equipment slot changes and spell-link preview. This is a simulated DOM test, not real browser gameplay.
- Native Canvas2D modular armor fixture rendered with actual sprites and overlays at roughly 12 ms per frame over five frames in the development environment.
- Windows browser and physical controller verification remain pending; the local Chromium executable is unavailable.

Reproduce: python -m unittest -v test_game test_simulation; node tools/test_runes.js; node tools/test_input.js. No user save data was modified.

Extracted ZIP verification: all 45 tests and both Node checks passed from the packaged source. An actual Alpha 0.8 profile with a two-rune legacy grimoire entry migrated into the extracted 0.8.1 HTTP server with Direct links. Named spell inscription, conditional style training, brewing, tempering, word inscription and appearance actions were verified over HTTP. The glyph script served successfully.

Hotfix: fixed arch projection assertions and 45 native crossing/turning renders (6.59 ms/frame development average) passed. Right-mouse input policy assertions passed for fullscreen, Opera and pointer-lock cases. The optional browser smoke includes keyboard C guard while fullscreen; actual Opera/Windows testing remains pending.

Station milestone: 47 tests pass, including HTTP rejection of banking outside a station, wrong-station crafting and distant entry, independent player sessions, recipe filtering, and defeated-player restoration. Native station fixture rendered at 11.42 ms/frame average. Actual Windows/browser station interaction remains pending.

Extracted 0.8.3 archive passed all 47 tests and the controller/glyph checks. A real 0.8.2 profile created at the forge migrated successfully; remote crafting was rejected, physical forge entry exposed only smithing recipes, and Steel crafting succeeded through HTTP. Station access closed successfully.
