# Alpha 0.7 verification

Date: December 3, 2026. Linux development workspace. The same Python and JavaScript sources are shipped to Windows. No changes to user save data were made during testing.

| Verification | Result |
|---|---|
| Python gameplay simulation and HTTP integration suite | PASS — 33 test methods |
| Controller mapping, analog dead zones, edge/hold behavior and Y gestures | PASS — synthetic Node Gamepad API |
| Python compilation and JavaScript syntax | PASS |
| Release ZIP extraction and integrity check | PASS |
| Server startup and HTTP client static asset delivery from extracted ZIP | PASS — 19 PNG sheets, 254 sprite entries and all client scripts |
| Sprite atlas rectangle bounds | PASS — 254 entries across 18 atlases, excluding texture sheet |
| Upgrade from original Alpha 0.6.3 ZIP | PASS — actual old server created a Wizard and active expedition, moved and deposited gold; copied SQLite using backup API; new server retained account token, bank, class, weapon identity, map and wave, added a dagger and favorites, and accepted ward, swap and attack |
| Native Canvas2D renderer — ward and short sword | PASS — averaged 8.01 ms and 9.16 ms per frame respectively across five frames at 640×360, development hardware only |
| Live browser/Fullscreen test | BLOCKED — installed Chromium launcher points to a missing /usr/lib/chromium/chromium executable |
| Physical Xbox controller, live WebAudio, Windows launcher, LAN/VPN and low-end hardware | PENDING — require target environment |

## Reproduce

From the extracted folder:

- Python suite: `python -m unittest -v test_game test_simulation`
- Controller mapping: `node tools/test_input.js` (Node optional for development)
- Live browser smoke (optional dev dependencies only): `python tools/test_browser.py`, requires Playwright and an installed Chromium. Set AETHER_CHROMIUM if using a system executable.

## Manual playtest on the target PC

1. Launch the server, join a room, enter fullscreen with V, and open menus.
2. Verify X opens Favorites, LB/RB open and scroll inventory, A sprints, LT guards/wards, RT attacks/casts, B dodges, and tap Y swaps weapons.
3. Select a Wizard and exhaust mana, then switch to its dagger and attack. Verify both weapons' durability and EP remain separate.
4. Complete a wave, inspect the unlocked rune and martial editors, craft a potion, favorite a weapon and verify inventory counts.
5. Restart the server with the same browser and room to verify saved progress. Perform a two-player private session if available.

See RELEASE_NOTES.md for further limitations.
