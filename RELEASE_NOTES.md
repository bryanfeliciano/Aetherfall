# Aetherfall Alpha 0.7

Released December 3, 2026. This release is the accumulated development checkpoint following Alpha 0.6.3.

## New gameplay and presentation

- Seven rotating dungeon environments, larger connected procedural floors, a discovery-based minimap, post-wave exploration and hidden mimic chests.
- Ambient audio, class/armor-weighted footsteps, dungeon props and magical rune traps with class-specific counterplay.
- Progressive four-ring spell inscription, spell mastery, three grimoire slots, customizable martial sequences and magical body augmentations.
- Functional component-based gear assembly, new Royal Warhammer, Royal Plate and dedicated first-person weapon poses.
- Full-game fullscreen, Xbox-style controller support, eight persistent favorites and independently evolving primary and backup weapons for all 14 classes.
- Stamina-consuming sprint, physical guarding and mana-consuming magical wards.

## Quick start on Windows

Extract the ZIP into a fresh folder. Run Setup.bat, then Start_Server.bat. In PowerShell use `.\Setup.bat` and `.\Start_Server.bat`. Open http://localhost:8080. For an existing character, back up and copy save.db from the previous alpha while the servers are stopped; use the same browser profile and URL. A fresh install creates its database automatically.

Press V for fullscreen, B for weapon swap, Z for favorites and C for the control reference. On an Xbox controller, X opens Favorites, LB/RB open and scroll inventory, A sprints, B dodges, LT guards or wards, RT attacks or casts with a staff, and Y swaps weapons (hold Y for secondary ability).

See README.md for LAN/private VPN hosting, controls, troubleshooting and save migration.

## Scope and known limitations

The package includes the full Python multiplayer service, browser JavaScript/HTML client, all runtime atlases/textures, tests, Windows launchers and both the browser and standalone design documents. No database, credentials or paid runtime dependencies are included. The separately preserved raw source art checkpoint is needed only for rebuilding atlases.

The Manticore, Hydra, Lich and elemental Dragon encounter and loot designs, plus eight regional enemy designs, are included as documentation. Their encounters and additional sprites have not yet been integrated into the runtime. Adaptive Wardens remain the implemented bosses. Further modular overlays, freehand rune recognition, advanced crafting experimentation and controller rebinding are future work. Actual Windows fullscreen, live audio, physical controller, LAN/VPN play and low-end hardware performance for Alpha 0.7 remain to be verified. The browser API may require a secure origin for controllers on LAN/VPN HTTP addresses.
