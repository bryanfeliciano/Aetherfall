# Alpha 0.16 private beta preview verification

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


Alpha 0.9: 53 Python tests pass (48 prior plus five workshop regressions). Direct tests cover owner-held target identity, destructive action rejection, specialist-only authority, station proximity/state, exact operation, profession XP, ingredient cost, cancellation/decline, timeout, departure, restart refund, insufficient ingredients and dungeon departure. An actual threaded HTTP test submits a request, rejects a stranger and races two acceptance calls; exactly one returns 200, the other returns 400, with a single upgrade and experience award. Node input, rune and JS syntax tests pass; 45 native cathedral arch crossing/turning render combinations pass (5.66 ms/frame development average). HTML IDs checked for duplicates. Chromium smoke failed at launcher startup because /usr/lib/chromium/chromium was missing, so the new menu/crafting layout and physical Xbox inputs require real browser verification.

Reproduce: python -m unittest -q test_game test_simulation test_workshop.

Extracted Alpha 0.9 archive passed all 53 Python tests and the input/rune checks. ZIP integrity verified.


Alpha 0.10: 55 Python test methods passed. New tests exercise 350 seeded layouts across ordinary and mythic regions, verify deterministic regeneration, sealed exterior, entrance, connectivity and the reserved arena, and test 20 spawned mythic encounters with clear seven-by-seven combat areas, Hydra heads and Lich phylactery. Additional 960 seeded layouts pass connectivity checks. The walkable tile count is 359–597 across that sample. Node controller, rune and JS syntax checks passed. Native Canvas2D render of a new layout averaged 10.05 ms/frame over five frames. Expanded optional Playwright smoke checks fullscreen workspace tabs, selected equipment, visible HUD and generator version. It could not launch because the Chromium executable was missing. Real browser visual/input testing remains pending.


Alpha 0.11: 57 automated tests passed, including 280 normal/mythic cave maps across seven themes checked for deterministic regeneration, perimeter, clearance, walkable area and connectivity. Twenty mythic encounter cases verify a seven-by-seven boss clearance, five Hydra heads and Lich phylactery. Node controller and rune tests passed. Live browser gameplay remains pending.


Alpha 0.12: 59 tests passed including 160 new layout variants, sealed perimeter, deterministic connectivity, broad boss arenas, pit floor collision, line of sight across void, walking safety and sprint fall recovery. Native Canvas2D pit rendering exercised the chasm floor and ray behavior. Actual browser visual/gamepad verification remains pending.


Alpha 0.13: 60 Python test methods pass, including the new threaded HTTP party/account test covering four character slots, server-owned starting customization and talent, shared bank, invalid input, owner-only slot selection, private host/mode/capacity, party roster, messages/ping and throttling, safe leave and group readiness. Native Canvas customization test renders four distinct armor and weapon variants from shipped atlases. JS syntax, controller mapping and rune tests pass. Playwright could not launch because the installed Chromium executable is missing. Actual Windows/browser/controller visual verification remains pending.


Alpha 0.14: 61 Python tests passed, including a new cosmetic stat invariance regression for weapon and armor appearance, attack damage/range, inventory identity, material conservation, value and persistence. Native Canvas verified 45 arch-free sanctuary crossing/turning renders, 12 customized sword/dagger/greatsword first-person poses and four distinct equipment preview combinations. The private server launcher served a game page on loopback and rejected a wildcard address. JS syntax, controller and rune tests passed. Windows, physical controller, actual browser and private remote network verification remain pending.


Alpha 0.15: 65 Python test methods passed. Four new tests cover two-client three-floor descent and extraction, return/start skip rejection, static map snapshot reuse, deterministic 200 stronghold/catacomb variants, 490 class-directed boss loot rolls, spell enchantment effects, gold merchant transactions and distant enemy awareness. The browser API rejects all deferred crafting/profession actions. Native rendering, input and rune checks remain available; real Windows/browser/controller verification is pending.

Native Canvas render profile fixture (12 frames each): 480×270 6.68 ms, 640×360 5.93 ms, 960×540 5.83 ms. These short warmed/cold sample timings are not hardware FPS or comparative performance guarantees. Input/glyph/customization checks passed.

Alpha 0.16: two additional regression tests cover real HTTP station entry, remote order rejection, unknown recipe rejection, exact gold and component deductions, repeated unaffordable commission rejection, unchanged equipped item, quote cache reuse, persistent new item, legacy crafting rejection, full inventory rejection, and elemental mythic commissions. All 67 Python tests passed together. Controller, rune and cosmetic sprite checks passed, as did JS syntax and HTML ID checks. A native Canvas2D sanctuary rendering with the blacksmith sprite averaged 13.80 ms over five frames in this environment. The live browser smoke was attempted, but the Playwright Chromium executable is missing. Visual menu behavior and physical Windows/controller input still need live testing.

The extracted Alpha 0.16 archive passed all 67 Python tests. A synthetic DOM fixture also verified green improvement and red tradeoff styling, including lower windup, plus submission of the selected recipe ID. ZIP integrity passed.

## Alpha 0.17

67 automated tests passed. All 80 frames were checked for visible, unclipped bounds. Native Canvas2D rendered a 20-skeleton fixture at 8.12 ms/frame at 480×270, 8.27 at 640×360 and 8.31 at 960×540 across 12 frames per resolution. The atlas uses 13.18 MiB of raw RGBA pixels. Windows browser frame time, controller play and subjective parry readability remain unverified.

## Alpha 0.18

All 70 Python tests pass, including forced-invalid layouts across 24 floor indices, bounded fallback, boss part checks and three-floor gate-to-extraction simulation. Node input, glyph, customization, live palette and directional roster checks passed. JS syntax and all 44 new atlases validated by the offline bake bounds checks. Browser UI smoke was attempted but Chromium is unavailable in this environment. Fullscreen appearance, real controller use and live multiplayer visual performance still require Windows playtesting.
