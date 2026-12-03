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
