# Development log and technical decisions

## Baseline
Extracted the complete 0.1 ZIP, retained the original and committed its contents to a local Git baseline. Python byte compilation and Node syntax checks passed. Started original server and joined with two distinct HTTP clients, confirmed both observed wave 1. Existing art reference preserved in concept/.

## Architecture
Retain Python standard-library HTTP server, SQLite and JavaScript Canvas. Existing code had a demonstrably functioning shared-room vertical slice, and a WASM rewrite would delay gameplay and introduce a toolchain. No external runtime dependencies. Server owns movement, combat, loot, currency, item ownership and market escrow. Polling at roughly 15 Hz remains acceptable for development; server tick 20 Hz. DDA raycasting replaces linear ray marching, with a fixed canvas and ~30 FPS budget, cached directional pixel sprites, and navigation maps cached per occupied target cell. The benchmark below is preliminary. Reconsider WebSockets, interpolation and Rust/WASM after profiling on target hardware.

## Verification
- Baseline Python and JS syntax and two-client HTTP shared wave: passed.
- Updated Python byte compilation and Node syntax: passed.
- Four automated test methods: passed. Includes connectivity of 20 generated layouts, bounded rune validation, two independent clients, readiness, movement, restart persistence, class loot, EP gain, crafting, capacity, cosmetics, single marketplace purchase and repeat-purchase rejection, death/descendants, echo recovery once, boss resistance, parry and party wipe.
- Simulation microbenchmark: 200 update calls, four players, wave 11, 0.046 seconds in the Linux execution environment. Artificial tight loop, no rendering/network benchmark and no real-time latency/FPS claim.
- Browser test attempted through Playwright and system Chromium. Installed launcher failed because /usr/lib/chromium/chromium was absent. No actual browser gameplay verified in this environment. Syntax checks do not establish that every interaction renders correctly.
- Windows, LAN and VPN tests pending; setup scripts provided but not executed on Windows.

## Remaining work / resume point
Begin with real browser solo and 4-player gameplay testing; check performance using a low-end machine and the Dell G15. Continue with interpolation/reconnect and persistent expedition checkpoints, account recovery and private invitation controls; improve combat feel and class kits, eight-direction art and weapon-specific animations. Replace simplified rune sequence with typed graph/drawing editor, add bounded martial transitions and school mastery, expand profession recipes and contribution permissions, then deepen lineage/relic judgment and echo behavior. Test all through UI and add atomic crash/retry tests before wider play. Keep the standalone specification untouched. Artificing is deliberately deferred.

## Known limitations
- Private bearer-token account persistence; no password/credential recovery or transport encryption. Room code is a shared secret. No public deployment.
- Room state is in memory. No reconnect replay, expedition checkpoint, explicit idempotent request IDs, or migration framework beyond initial schema.
- Raycast dungeon uses a tile grid. Sprite silhouettes, two-frame directional variants and cosmetic palette layers are procedural placeholders; no production atlas or full weapon-specific animations.
- Basic progression and class affinities share many actions. Enemy Warden resistance is signature-based; echo behavior is generic. No full boss replication, complex AI or full class-specific ability trees yet.
- Crafting is simplified, uses generic materials and NPC-equivalent access. No shared crafting chest, detailed material component conservation, alchemy experiments or player-generated recipe graphs.
- Relic awakening is level/EP-based and reforging transfers accumulated EP once; deeper judgment and fully equipped relic identity need further work.
- Test suite checks selected transactions and simulation paths; concurrent purchases, durable profile consistency after crashes and live browser rendering need further tests.


## Alpha 0.3 development checkpoint
User reported successful Alpha 0.2 launch on the Windows Dell G15. Baseline preserved in the prior ZIP and local Git history. Alpha 0.3 extends the authority-based combat and spell rules without changing the database table format.

Verification: Python byte compilation, Node syntax and nine automated test methods passed. Tests cover existing baseline paths, bounded multi-target spell mechanics, frost status, class/secondary power activation and cooldown, weapon reach, collision-safe dodge, legacy profile loading, new enemy roster and the upgraded two-client HTTP flow including casting a Nova and class power. Actual Alpha 0.3 browser/Windows multiplayer gameplay remains unverified here. No new runtime dependencies.

Resume: validate Alpha 0.3 visually on the host, improve animation atlases and support role mechanics, then expand the cooperative profession/crafting contribution system and spell discovery. Full typed graph/drawing, martial transition graph, deeper lineage, persistent expedition checkpoints and robust retry handling remain incomplete.

## Alpha 0.4 development checkpoint
User verified Alpha 0.3 Shield Bash and potion count, but reported the basic attack was unavailable. The exact browser-side cause could not be reproduced locally. Added held-input repetition, queued attacks after recovery, explicit buttons, sanctuary practice, server-confirmed animation type and visible feedback. Integration tests verify a practice swing, buffered attack after a class power and weapon durability consumption; deterministic simulation verifies actual sword damage after Shield Bash.

Crafting now supports named resources, specialization-specific experience, target equipment slots, ingredient escrow for party work orders, matching-profession fulfillment and cancellation/refund on shutdown recovery. Rune research and three spell slots persist. Existing saves receive defaults.

Verification: Python compilation, Node syntax and twelve test methods passed. No live Alpha 0.4 Windows/browser test yet. User should verify the attack controls; the attack regression is covered at the server level. Full freely drawn rune graphs, detailed metallurgy and alchemy mini-games, freeform martial transitions, production art and expedition checkpoints remain pending. Work order records are room-scoped and expire on restart; reserved inventory is recovered from the profile.

## Alpha 0.5 development checkpoint
User verified the Alpha 0.4 attack fix on Windows and reported that stamina did not visibly drain. Stamina currently regenerates at 14/s and sanctuary swings are intentionally free; combat balancing is deferred at user request.

Implemented SQLite expedition checkpoints with deterministic map regeneration, surviving enemy HP, active roster runtime state and same-room restart/reconnect. Checkpoints write at approximately one-second intervals in combat and alongside persistent changes/rewards. Pending attacks, AI windups, cooldowns and temporary effects are reset on restart rather than replayed. Work orders still refund reserved materials on restart. A disconnected living expedition pauses, allowing the original roster to reconnect. New floor transitions regenerate the map and reset position at the entrance after each third cleared wave. Added four floor color palettes, ally minimap markers, randomized inherited talents, lineage records and ancestral relic equip/reforge preserving UUID and EP.

Verification: fourteen automated test methods pass, Python compilation and JavaScript syntax pass. HTTP integration now restarts the server during an active two-client expedition, checks seed/wave and reconnects both accounts. Simulation checks retained enemy HP, position, stamina, pause, floor transition and relic identity/EP through reforge and equip/unequip. Alpha 0.5 live Windows/browser test remains pending. Checkpoints do not preserve exact transient timers, and loaded private rooms still rely on bearer tokens and room codes. Cross-room membership guards operate on loaded rooms; avoid deliberately joining two expeditions with the same browser account after a restart. No production art or freeform rune/stance graph editor in this release.

## Alpha 0.6 art integration checkpoint
User verified Alpha 0.5 pursuit, health and stamina on Windows. The two separately preserved art kits supplied the source imagery. Build-time pipeline extracts cells, removes near-neutral connected backgrounds, normalizes sprite size and builds compact atlases; the game still has no external runtime dependencies. The 176 sprite cells use ~2.04 MB of PNG assets including textures. Source sheets remain outside the game ZIP.

The Canvas2D client renders perspective textured floor/ceiling through a 320x180 pixel buffer and DDA wall columns with depth shading. Actors use directional billboard sprites and per-pixel cached palette tinting. Sword poses and spell-cast pose sequences are rendered with source sprites; most other weapons use a static sprite transformed in screen space. The sanctuary includes decorative forge, stations and altar with local menu interaction; these props have no dedicated collision or full NPC system yet. Current maps are still tile-grid, with no true sloped/arched geometry. Enemy rotations are idle source poses; full attack/walk frame atlases remain pending. Custom cloth/metal/trim masking is approximate, and independent modular armor overlays and weapon component sprites are not fully assembled yet.

Mimics: two concealed chests per wave where placement permits, with the second chest a mimic on waves 2, 5, 8, etc. A closed genuine chest and mimic use the same graphic; G verifies range, facing and line of sight on the server. Loot and states are persisted, and an activated mimic joins the existing combat AI. Greatsword is an original heavy fantasy weapon with a distinct sprite, recipe, cost and reach.

Verification: 16 automated gameplay tests pass, syntax checks pass. Test fixtures render the actual client renderer via native Canvas2D at 640x360, with ~8.95 ms combat and ~8.36 ms sanctuary average across five frames in this environment (not a Windows/browser performance claim). Two rendered fixture captures are under previews/. Actual Windows browser gameplay of Alpha 0.6 remains pending; prior Chromium executable limitation still applies. Next resume step is verifying input, FPS and visuals on user hardware, then improve sanctuary geometry, independent equipment overlays, combat animations and freeform rule editors.

## Alpha 0.6.1 Paloma checkpoint
User confirmed Alpha 0.6 works on Windows. Added Paloma at user request, with selectable ancestry, original pixel portraits and plate/cloth eight-direction sprites. Existing profiles retain their original ancestry. Descendant appearance uses the first ancestry listed, matching the existing portrait logic. Runtime atlases now contain 194 entries; the Paloma source sheets are included outside the web directory for art regeneration. Ancestry does not alter combat balance. All 17 automated test methods passed and a native Canvas2D fixture confirmed the Paloma world rendering; live browser verification is pending.

## Alpha 0.6.2 Paloma redesign
Replaced Paloma source portraits and directional art with the rotund comedic design requested by the user. Character creation flavor text reflects the joke. Existing class stats and saved identities are preserved. All 17 tests passed, and the new appearance rendered in a native Canvas2D test fixture. The live browser release remains to be verified.

## Alpha 0.6.3 Paloma meme warning
Paloma is an explicitly selectable challenge ancestry, with a visible warning and an ancestry multiplier of 0.65 for HP, mana, damage, movement and regeneration. New random characters and randomly chosen second parents exclude Paloma; existing Paloma lineages can pass on the ancestry. The first ancestry determines the phenotype and multiplier. Existing classes remain usable. All 18 tests passed. Live Windows confirmation pending.

## Unreleased exploration and region work
User requested accumulating changes before another release and magical-school-inspired environment themes. New generator version two produces 31x23 maps with six varied rooms, linked corridors and at least one loop. Legacy checkpoint records assume version one. New floor transitions adopt version two; old saved coordinates remain on their original map until then. Chest placement prefers separated wall-adjacent niches. Unopened chests remain after wave clear and can trigger optional mimic combat; safe return to entrance is deliberate. Client minimap reveals nearby visible cells and remembers explored tiles using local storage (visual exploration, not authoritative secrecy).

Three original regions added to the existing floor rotation: Scholastic Undercroft (damp stone and abandoned studies), Serpent Cistern (green carved stone and turquoise flames), Veiled Archive (black glazed stone, violet lighting and astronomical relics). New source sheets outside web, compact atlas includes 206 sprite entries and extended textures. Native Canvas2D fixture tests all three palettes; rendered previews in previews/. Twenty automated gameplay tests pass. This work is committed to development, and no release ZIP has been generated.

## Unreleased sound, traps, spell circles and martial styles
Added procedural WebAudio, with class/armor-dependent footfall weight, stereo distance approximation, damp-region dripping, nearby torch crackles, damage/cast cues and saved sound settings. Audio nodes are bounded and released after playback. Live device playback is pending. The client displays armed magic runes; the server verifies proximity, facing and line of sight for the three counterplay paths. Rogues disarm, arcane classes spend mana to dispel, and any character can spend one of three per-wave pebbles to activate a rune from a distance. Triggered/dispelled state survives checkpoints.

New characters receive three basic Bolt spells. First wave clear unlocks custom inscription and martial training; four rings unlock at 4/12/25 successful casts. Efficient/Quickening and signature expertise affect resource/cast time calculations. Existing saves migrate without losing already-inscribed spells. Multiple targets count as a single successful cast for circle progression. The first iteration is structured ring slots, not freehand recognition.

Martial sequences apply move profiles to actual accepted melee attacks; 2/3/4 slots progress with landed hits, and body augmentations are fictional stat tradeoffs. Functional equipment assembly adds component multipliers and material costs. Defaults preserve the old balance and old items load normally. Full visual piece-by-piece overlays remain in development. Regional opponent concepts are in DESIGN.md; new enemy variants have not yet been implemented. 25 tests passed, JS syntax and native Canvas2D rune preview passed. No release build generated.

## Mythic boss art checkpoint
Created four direction/pose reference sheets plus a boss lineup, Manticore-specific attack states, modular Hydra heads, Lich phylactery/throne props, six elemental Dragon variant concepts, dragon hoard props and an environment preview. Stored original source files and cell manifest under art_sources/bosses. User specified Manticore flybys/stinger/bite grabs/claws, independent Hydra head timing/direction and elimination, Lich gem prerequisite and elemental/necromantic magic, and dungeon hints for each Dragon element. Recorded as requirements. No runtime boss mechanics or game release generated.

Dragon-scale crafting requirement recorded: rare elemental boss loot for exceptional weapons, armor and magical channeling implements. Implementation is dependent on the planned Dragon encounter and expanded metallurgy/enchanting systems.

## Regional art and controller requirement checkpoint
Preserved 11 additional source sheets under art_sources/expansion: regional enemy roster and four cardinal rotations for each of eight enemies, interactive doors/gates/rune trap states, skeleton walk/attack animation poses, and first-person weapon/shield viewmodels. User explicitly requested future Xbox controller support; documented analog movement/look, remapping, combat/menu navigation and alternate spell/style editor input in DESIGN.md. No new game build generated.

## Unreleased Warhammer addition
Added an original royal-inspired heavy Warhammer as a craftable and reforgable equipment archetype, with a short stun effect, distinct combat timings and dedicated first-person pose sprites. Source art and optimized atlas are committed; native renderer fixture and the new craft/attack test pass. No release generated.

Corrected the Royal Warhammer to a long two-handed silhouette and adjusted its abstract in-game reach. Rebuilt the inventory and first-person pose atlas; renderer fixture and all 26 tests passed.

Added Royal Plate appearance style with eight directional sprites, original black/gold/red stag-inspired motif and adjustable cloth/metal/custom trim. Source is under art_sources/royal_plate; dark metal masking refined for the warhammer and Royal Plate. The original motif remains baked into this specific style until separate heraldry overlays are authored. Paloma continues to use its own unique silhouette. Renderer fixture and all 26 tests passed.

## Unreleased first-person pose integration (December 3)

Integrated four expansion sheets into compact atlases for axe, mace, bow, dagger, staff, gauntlets, greatsword and shield. Combat now supplies accepted action windup and recovery durations to the renderer, including component and technique modifiers. Raised guard uses a dedicated shield pose and suppresses the weapon pose to avoid overlapping extra hands. Compiled atlas has 254 sprite cells and approximately 3.8 MB of runtime assets. All 26 automated gameplay tests passed, JavaScript syntax check passed, and the native Canvas2D axe preview averaged 7.86 ms over five frames. Windows/browser gameplay, visual checks of every pose and shield impact animation remain pending.

Resume with regional enemies and their individual mechanics, followed by boss encounters and loot, expanded crafting materials, and controller input. Preserve the prior release until the accumulated changes are ready for a new playtest.

## Unreleased fullscreen, controller input and favorites

Fullscreen now targets the entire game interface and letterboxes the existing 640x360 Canvas2D viewport. The minimap, action feedback, quick menus, controls and sanctuary panels remain accessible. Keyboard/mouse and standard-mapped Xbox-compatible controller input use the existing authoritative API. Controller polling uses animation frames, dead-zone filtering, pressed-edge detection and bounded menu-repeat timing; movement and attack/guard input continue to use the existing server movement/combat pipeline. Turn sensitivities and dead-zone presets persist per browser. Native HTML crafting controls can be navigated by controller; typing and color pickers may need mouse/keyboard. Full key/button rebinding and physical hardware verification remain outstanding.

Inventory and favorites menus support up to eight bookmarked weapons, awakened ancestral relics or stocked potion types. Both potion types are bookmarked by default for new and migrated profiles. Favorite weapon swapping during a wave waits for recovery and imposes a 500 ms recovery; server validation prevents swapping unowned equipment. Switching relics preserves identity and inventory capacity. Bookmarks survive restart and stale weapon IDs are pruned on persistence. Potion favorites use the actual existing consumable counts. Menus do not pause multiplayer.

Verification: all 28 Python tests passed including HTTP restart persistence and two dedicated favorites tests. Node Gamepad mapping test passed (dead zone, analog axes, button edges, hold, repeat, reconnect and unavailable API). All edited JS files passed syntax checks and HTML IDs were audited. Attempted optional end-to-end Playwright Chromium test; the system Chromium launcher points to a missing binary and no cached Playwright Chromium exists. Test is preserved under tools/test_browser.py and requires a working browser. Browser fullscreen, actual navigation, remote-origin gamepad access and physical Xbox hardware must still be tested. No new numbered alpha release generated.

## Unreleased primary and backup weapon loadouts

Added a starter secondary weapon to every class, with daggers for most casters and short swords for martial classes, Clerics and Rogues. Existing profiles receive the sidearm matching their saved class without replacing the existing active weapon. The short sword has a distinct combat profile and uses the existing arming-sword inventory sprite and scaled sword viewmodel. Its shorter recovery and lower stamina cost complement heavy weapons, while daggers allow casters to attack at zero mana. Primary/backup state is persistent and the two equipped weapons are outside backpack capacity.

Keyboard B, tap Y on Xbox-style controllers, and the viewport button swap the equipped slots. Holding Y for 400 ms retains secondary class power; the controller gesture emits either the swap or ability exactly once. Swaps require recovery and impose a 500 ms delay during combat. Assign a backup from the inventory in sanctuary, retain both weapons' EP, durability, appearance and enchantments, or favorite either slot. Ancestral relic identity is synchronized for both slots; death creates new starter weapons while preserving the existing ancestral relic. Crafting targets either equipped weapon; specialist equipment orders remain bound to the original gear ID across swaps.

Verification: 31 Python tests pass, including direct HTTP swap and persistence, empty-mana dagger combat, heavy weapon recovery, assignment and ownership, legacy migration, relic identity on swap/death and crafting order target. Node controller tests pass including Y tap/hold separation. Native Canvas2D short-sword HUD preview rendered at 9.82 ms average over five frames. JS syntax checks pass. The optional browser smoke test now includes Y swaps, but live browser and hardware testing remain unavailable because the Chromium executable is missing. No new numbered alpha release generated.

## Unreleased revised Xbox layout, sprint and ward

Reassigned X to Favorites, LB/RB to opening and scrolling inventory, A to held sprint, B to dodge, LT to block or ward, and RT to attack (staff/scepter cast the selected spell on controller during combat). Y retains quick weapon swap and hold for secondary power. Moved interact to D-pad up, potion to down, cast to left and primary class power to right; the new Spells quick-menu tab supports grimoire selection. Menus retain A select, B close, X favorite, Y backup assignment, bumper list navigation and D-pad left/right tabs. Keyboard left Shift sprints and right Shift/right mouse guards.

Server-authoritative sprint uses 4.8 base speed, 18 stamina/s of actual movement, suppresses stamina regeneration while sprinting, stops on guard/attack windup/exhaustion and recovers after release or 20 stamina. Arcane ward consumes 10 mana/s plus 8 per absorbed hit, deflects timed hits and reduces sustained incoming damage to 25%; its visual uses first-person spell art and a cyan ward outline. Low mana drops the ward; a melee sidearm uses the existing stamina guard. The ward and sprint are transient runtime states and clear on death.

Verification: 33 Python tests pass, including sprint speed/cost/regeneration/guard priority/exhaustion and ward mana use/deflection/low mana/sidearm fallback. Node mapping tests verify X and bumper meanings, A held sprint, D-pad actions and Y gestures. All JS syntax checks pass. Native renderer ward preview averaged 13.82 ms over five frames. Optional browser smoke script updated for revised menu controls; browser binary and physical controller remain unavailable. No new numbered alpha release generated.

## Alpha 0.7 release — December 3, 2026

Packaged all accumulated code and runtime assets into a compact Windows-ready ZIP with the existing Python standard-library server and no paid or external runtime dependencies. The original concept reference, boss/loot/expansion manifests and design specifications are included; raw high-resolution art is retained in the separate full development checkpoint. Verified 33 Python tests from the extracted archive, synthetic controller mapping, client script syntax, all 19 HTTP-served PNG sheets, and bounds of 254 atlas entries. A real Alpha 0.6.3 server created a temporary old-version Wizard profile and active expedition; the new server restored that profile, bank, original map and wave, added the correct dagger and favorite defaults, and accepted ward, weapon swap and attack actions. Native Canvas2D previews averaged 8.01 ms (ward) and 9.16 ms (short sword) over five frames on development hardware. The live browser smoke remains blocked by missing Chromium executable; actual Windows/physical controller, live audio and LAN/VPN tests remain pending. See TEST_RESULTS.md and RELEASE_NOTES.md. Resume with regional enemy mechanics and art integration, followed by mythic boss encounters and crafting loot.
