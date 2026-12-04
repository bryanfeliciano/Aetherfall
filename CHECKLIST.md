# Feature completion checklist

Status: T = implemented with an automated test of the identified path; I = implemented but not separately verified; P = partial; O = outstanding.

| Feature | Status | Scope |
|---|---|---|
| Original prototype extraction and execution | T | Syntax and two-client smoke |
| Hidden chest mimics | T | Reveal, loot once, checkpoint persistence |
| Procedural connected dungeon | T | Six layout families, 200 new stronghold/catacomb tests, prior cave tests, chasm navigation and mythic arenas |
| Solo/co-op readiness, movement, wave progression | T | Host/join/resume/solo, party roster, chat/pings and HTTP ready tests; live UI pending |
| Timed attacks, parry, wipe | T | Simulation and attack-after-power regression tests |
| Adaptive Warden boss | T | Repeated-signature resistance and rage phase |
| Mythic bosses and regional enemies | T | Four boss encounters, staged attacks, regional abilities, Hydra and Lich objectives tested; live playtest/balance pending |
| Mythic materials and provenance | T | Direct class-directed enchanted boss equipment and elemental provenance |
| Classes, multidiscipline and progression | P | 14 class powers, stat sets, secondary power and class loot; deeper skill trees and feats pending |
| Modular equipment and EP | P | Per-slot editing, material upgrades, original modular blades, pommels, guards, breastplates, faceplates, helmets, shoulder pieces and heraldry, visual-only customization previews and salvage; full direction-specific modular artwork pending |
| Inventory, pack, bag | T | Capacity test |
| Rune spellcraft | P | Four-ring linked compiler, forms/modifiers/mastery, named grimoire and six recognized glyphs; general arbitrary graph drawing pending |
| Martial customization | P | Conditional moves, three saved profiles, eight moves, augmentation unlocks; richer pose sets pending |
| NPC blacksmith | Implemented and HTTP-tested | Fixed weapon commissions, resource costs, active/backup stats and persistent delivery |
| Player smithing/metallurgy/enchanting/alchemy | Excluded | Reserved for standalone RPG; browser actions disabled |
| Cooperative professions | Excluded | Standalone RPG only; legacy design retained |
| Gothic entry menu and workshop interfaces | I | Full-screen tabbed workspace, data-driven HUD, inventory inspector and sprite previews; live browser verification pending |
| Full dungeon-clear restoration | T | Living party HP, mana, stamina, harmful statuses; optional mimic cannot repeat refill |
| Sanctuary and merchants | T | Open starry cathedral, arch-free rendering regression, physical gates, eight range-validated service stations; live browser test pending |
| Character creation | T | Four account-owned slots, names, class/ancestry/talent, appearance and HTTP validation |
| Bank and profile persistence | T | Shared account vault, prior token migration and restart tests |
| Aether Exchange | T | Escrow purchase and repeat rejection |
| Community Armory/Library | I | Publish and browse |
| Echoes and equipment recovery | P | Encounter and one-time record recovery; encounter UI not verified |
| Descendants and relic | P | Inherited ancestry, talents, lineage, judgment and preserved relic identity |
| Gothic first-person sprite rendering | P | Integrated optimized directional art, texture raycast, HUD, pose sprites; skeleton motion frames and synchronized general enemy attack phases; dedicated pose sheets for other enemies and overlays pending |
| Actual browser, Windows, LAN, VPN tests | P | User verified earlier 0.6 build; newer controls require live browser and gamepad test |
| Fullscreen game interface | I | Viewport, overlays, panels and minimap; browser smoke blocked by missing Chromium executable |
| Xbox-compatible controller support | P | Synthetic input tests pass; standard mapping, sensitivity, dead zone and navigation implemented; hardware test and rebinding pending |
| Persistent quick favorites | T | Ownership, recovery, potion inventory, eight-item limit, relic swap and restart tests |
| Primary and backup weapon loadout | T | Empty-mana attack, heavy weapon recovery, assignment, favorites, relic identity, work-order target and restart tests |
| Sprint and magical ward | T | Server movement/energy, guard priority, exhaustion, deflection and sidearm fallback tests; live controller verification pending |
| Standalone design | T | Original DESIGN.md and handoff retained |
| Artificing | Excluded | Future standalone only |

| Multi-floor expeditions | T | Three-floor HTTP party run, physical exits, extraction and checkpoint restoration |
| Persistent expedition checkpoints | T | Active room seed/wave/HP, two-client restart; transient clocks reset |
| Browser optimization | T | Static map reuse, enemy awareness, three render profiles |

## Alpha 0.17

Completed the directional skeleton pilot, including a reusable 3D source and 80 atlas cells.

## Alpha 0.18

Directional roster, live creation/armory preview, fullscreen overlay and floor validation implemented. Browser visual acceptance remains pending.
