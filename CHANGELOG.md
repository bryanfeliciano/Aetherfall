# Changelog

Alpha 0.17 introduces the Ossuary swordsman. A keyed Blender model supplies eight directional sprite views for idle, walking, windup, impact and recovery. Enter the first dungeon and circle a sword skeleton to see the change. Its raised sword telegraphs the existing server-timed attack.


## 0.16 private beta preview — NPC blacksmith

- Master Orvan, a weathered veteran smith with a custom pixel sprite and sanctuary forge.
- Fixed-price weapon commissions across all eleven weapon types, four common materials and discovered mythic components.
- Craftable filter, component cost breakdown, weapon sprite preview and color-coded active/backup equipment comparisons.
- Server-side proximity, inventory, component and gold validation with persistent delivery.
- Ordinary components from enemies and chests, mythic components from bosses, and shared nearby-party rewards.
- Quote payload reused until equipment, inventory, currency or components change.

## 0.15 private beta preview — Multi-floor expeditions and focused browser gameplay
- Crafting, enchanting, alchemy, metallurgy and cooperative profession work orders reserved for the standalone RPG; browser menus and endpoints disabled.
- Three-floor initial expedition and four-floor later runs with physical descents, party readiness, final boss extraction and persistent floor checkpoints.
- Six layout families including strongholds and catacombs; more separated treasure pockets and awareness-based enemy activation.
- Class-directed randomized enchantments, direct mythic equipment rewards, gold quartermaster and repair services.
- Low/Balanced/High render profiles, map reuse over HTTP and cached editor refresh.
- 65 automated tests pass; six layout examples and deployment guide included.

## 0.14 private beta preview — Starry sanctuary and cosmetic armory
- Open-air cathedral sanctuary with a seamless night panorama and removal of freestanding arch rendering.
- Eighteen new original equipment modules: four blade geometries, three pommels, three breastplates, three shoulder styles, two helmets and three faceplates, plus the sky panorama.
- Free visual-only shape and palette customization for sword-family weapons and armor, persistent on equipped items, with a larger Armory preview and separate material-consuming performance tuning.
- Customized sword, dagger and greatsword first-person poses.
- Private Windows beta hosting launcher, LAN and remote private HTTPS instructions.
- 61 automated Python tests and native sanctuary/equipment render checks.

## 0.13 development preview — Characters, parties and modular equipment
- Four saved character slots with shared account vault, persistent names, profession/talent selection and live race, armor and weapon previews.
- Host, solo, join and resume modes, generated room codes, party roster, ready states, room chat and positional pings.
- Eight original modular pixel sprites: four crests, two guards, hood and mantle; additional appearance options for creation and Armory.
- Guard geometry, grip/trim and material preview rendering; sword pose overlays; account/room ownership validation.
- 60 automated Python tests and native customization renders.

## 0.12 development preview — Four expedition layouts
- Distinct dungeon, cave, labyrinth and pit layouts rotate through floors independently of regional themes.
- Seeded labyrinths, looping paths and landmarks; open chasms, bridges, walkways and fall penalties; layout labels on gates/HUD.
- Eight versioned generators (normal/mythic for all four families), legacy floor preservation, pit-aware line of sight and AI navigation.
- 59 tests pass, including 160 new layout cases and pit traversal.

## 0.11 development preview — Noise caverns
- Original multi-scale noise cave generation with warped contours, winding tunnel walkers, rock bridges, large cave pockets and embedded regional ruins.
- 45 × 33 bounded maps, proven connectivity and reserved mythic arenas; versions 1–6 preserved.
- 57 automated tests, including 280 cave layout checks and 20 new mythic spawn cases.

## 0.10 development preview — Expedition interface and organic dungeons
- Consolidated readable gameplay HUD, location header, larger map, primary/backup loadout and clickable spell/potion slots.
- Full-screen tabbed station, backpack and cooperative workspace with equipment cards, inventory inspection, larger controls and visible transaction errors.
- Seeded 39 × 29 irregular room generation, cross/L/octagonal chambers, variable passages, alternate routes and treasure niches.
- Large mythic arena generation and broad boss placement; legacy maps remain deterministic.
- 55 automated tests pass; 960 layout connectivity checks and 20 mythic spawn cases.

## 0.9 development preview — Gothic ledger and cooperative workshop
- Cathedral-inspired starting menu with class sprite and descriptions, private expedition form, and controller selection navigation.
- Restyled physical station interfaces with station and recipe sprite previews, resource inventory indicators and selected output.
- Targeted equipment requests from the cathedral backpack to an occupied forge or enchantment station, including material upgrades, repair, temper and words of power.
- Owner-held item reservation and ingredient escrow, exact identity and recipient validation, cancellation, rejection, timeout, departure and restart refunds.
- First dungeon clearance fully restores surviving party resources.
- 53 gameplay/API tests pass, including concurrent duplicate acceptance rejection.

## 0.8.3 development preview — Physical sanctuary services
- Twelve visible cathedral stations with authoritative facing/range checks and service-specific menus.
- Station-specific recipe, market, library and guild data; no remote banking, crafting, training or trading shortcuts.
- Blue minimap station markers, named world props and interact prompts, independent per-player station sessions.
- Defeated players spawn at the ancestral altar on safe return, preserving recovery access.
- 47 gameplay tests pass.

## 0.8.2 development preview — Cathedral and fullscreen hotfix
- Cathedral arches render as fixed world-space vertical planes with near clipping, source-alpha runs and per-column sprite occlusion.
- C / right Shift guard in fullscreen; K opens controls; LT unchanged. Right-mouse guard is permitted only in windowed pointer-lock play outside Opera.
- 45 native crossing/turning renders, input-policy tests and 45 gameplay tests passed.

## 0.8.1 development preview — The workshops
- Named, linked spell circles with four link profiles in addition to Direct, actual compiler effects and freehand selection of discovered glyphs.
- Eight martial moves, conditional sequence entries, three named style profiles and re-equippable unlocked augmentations.
- Alchemy experiments, mana/stamina/cleansing tonics, weapon tempering and words-of-power enchantments.
- Active/backup equipment editing, direction-selectable sprite preview and modular helmet/cape/shoulder overlays.
- Inventory salvage; favorite cleanup, resource and ownership validation.
- 45 gameplay tests, six-glyph recognition tests and synthetic controller tests pass.

## 0.8 development preview — Mythic encounters
- Four mythic boss families with dedicated sprites, larger chambers and distinct attack cycles; elemental dragon variants and cathedral gateway clues.
- Hydra head and Lich phylactery objectives, with per-part checkpoint state and protection across all damage paths.
- Eight regional enemy abilities, bounded elemental hazards and temporary magical statuses.
- Persistent finite boss loot, provenance, mythic forge, affinity resistance and channeling bonuses.
- 40 gameplay tests and controller mapping tests passed.

## 0.7.1 alpha — Cathedral and dungeon progression
- Separate cathedral sanctuary with pointed arches, textured stone, stained glass, nave carpet, furnishings and real gateway interaction.
- Unlock the next region on each dungeon clearance, preserve cleared gates and active expedition checkpoints.
- Version 3 themed connected maps, distinct ceiling heights, new materials and region-specific decor. Eight previously authored regional enemy sprites are integrated as basic melee variants.
- Enemy windup/strike/recovery/walk states; true skeleton pose frames, mimic poses and timed directional sprite motion for other enemies.
- 35 gameplay tests and controller mapping tests passed.

## 0.7 alpha — December 3, 2026
- Procedural WebAudio footsteps with class/armor-dependent weight, nearby torch crackle, dripping water, combat cues and mute/volume settings.
- Magical rune hazards with server-authoritative proximity effects, pebble activation, rogue disarming and arcane dispelling. Trap states and remaining pebbles persist through checkpoints.
- Starter grimoire and progressive four-ring spell circles, gated after the first wave, with Efficient/Quickening modifiers and expertise-based cost/cast time reduction.
- Custom martial sequences with 2–4 slots, training through landed attacks and optional magical body augmentations with tradeoffs.
- Functional weapon profile/balance/pommel and armor chest/pauldron/greave assembly, with resource costs and stat previews.
- Proposals for original region-specific enemies and bosses.
- 25 automated gameplay test methods passing; rune hazard renderer fixture checked. Live WebAudio playback and new editor interactions remain to be verified.

- Versioned 31x23 procedural maps with six varied chambers, connected corridors, loops and alcoves. Existing version-one checkpoints retain their original layouts.
- Better-spaced chest locations and initial encounter positions.
- Locally remembered exploration minimap, player heading, and discovered chest markers.
- Post-wave treasure exploration; unopened mimics can re-activate combat without incrementing the wave. Safe return-to-sanctuary action.
- Three additional original regions: Scholastic Undercroft, Serpent Cistern and Veiled Archive, with distinctive textures, decor and ambient lighting.
- Twenty automated gameplay tests passing; three region renderer fixtures verified.

### first-person combat sprites
- Added dedicated weapon pose atlases for seven weapon archetypes and raised shield artwork.
- Animation durations follow server-confirmed combat windup and recovery.
- Native renderer smoke test and 26 gameplay tests passed.

### Fullscreen, controls & favorites
- Full-game fullscreen retains minimap, inventory, expedition and controls overlays.
- Standard Xbox-style controller mapping, menu navigation and persistent sensitivity/dead-zone presets.
- Eight persistent favorite slots for owned weapons, awakened relics and healing potion types, with combat recovery and stock enforcement.
- 28 Python tests and Node controller mapping test passed. Physical-controller and live fullscreen testing remain pending.

### Primary / backup loadouts
- Class-appropriate starter daggers and short swords, with independently persistent gear and combat stats.
- B / tap Y quick swap, separate hold-Y ability, sanctuary backup assignment, quick favorites and equipped-weapon HUD.
- Both loadout slots work with crafting, equipment evolution, favorites and ancestral relics.
- 31 gameplay tests and synthetic controller gesture tests passed.

### Revised Xbox controls
- X Favorites; LB/RB inventory and list navigation; A sprint; B dodge; LT guard/ward; RT attack/cast.
- Added grimoire quick-menu tab and reassigned D-pad combat actions.
- Server-authoritative stamina sprint and mana-consuming magical ward with first-person visual feedback.
- 33 gameplay tests and controller mapping tests passed.

### Equipment art
- Craftable Royal Warhammer with dedicated first-person poses and Royal Plate armor style.
- 33 gameplay tests and synthetic controller tests passed.

## 0.6.3 alpha
- Selecting Paloma displays a clear meme-ancestry warning.
- Paloma receives a 35% penalty to maximum HP/mana, damage, movement speed and resource regeneration, with no compensating racial bonuses. Random new characters exclude Paloma.
- All 18 automated gameplay tests passed, including Paloma disadvantage and progression checks.

## 0.6.2 alpha
- Paloma redesigned with a squat spherical silhouette, vacant expression and ill-fitting gear in all sixteen directions. Character creation describes its complete lack of aura.
- All 17 automated gameplay tests and updated renderer smoke test passed.

## 0.6.1 alpha
- Added Paloma, the pigeon-headed humanoid ancestry, with two portraits and sixteen plate/cloth directional sprite cells.
- Character creation now offers a choice of all eight ancestries or Random.
- Ancestry persists through reconnects and is shared in multiplayer snapshots; Paloma uses its dedicated in-world sprite.
- Seventeen automated test methods; verified Paloma in a rendered Canvas2D test fixture.

## 0.6 alpha
- Replaced placeholder dungeon blocks and enemies with optimized art-kit textures, perspective floor/ceiling rendering and eight-direction pixel sprites.
- First-person sword pose animation, rune-casting poses, inventory icons, class and armor previews, ancestry portraits, in-world sanctuary props and HUD.
- Fullscreen view, distance shading and lightweight localized torch/altar glows.
- Treasure chests with server-hidden mimic identities, reveal and combat states, one-time loot and persisted opened/defeated status.
- Rare craftable Greatsword, expanded armor palettes and independent custom cloth, trim and metal colors; plate and cloth styles.
- 176 sprite cells and 64x64 wall/floor/ceiling textures in approximately 2 MB of runtime assets.
- Sixteen automated gameplay test methods; native Canvas2D screenshot smoke tests and optional art rebuild tooling.

## 0.5 alpha
- Persistent active expedition checkpoints with map seed, floor, wave, remaining enemies and player runtime state.
- Reconnection of previously admitted players after host restart; pause when no living players are connected.
- New procedural floor after every third cleared wave, four atmospheric themes and ally markers.
- Persistent lineage history, randomized inherited ancestry and talents.
- Ancestral relic worthiness earned through bosses and parries, identity-preserving reforge and equip.
- Fourteen automated test methods, including restart/reconnect and relic identity.
- Stamina regeneration balance carried forward for a future combat tuning milestone.

## 0.4 alpha
- Buffered attacks during recovery, held Space and mouse strikes, independent Strike/Cast buttons, practice swings and authoritative attack feedback. Errors remain visible briefly instead of vanishing on the next poll.
- Named ingredients with wave-dependent loot and generic-material fallback, armor/weapon crafting targets, individual profession levels.
- Cooperative specialist work orders with reserved materials, cancellation, completion checks and restart refunds.
- Greater potions, Frost Ward, discoverable Void/Radiance rune aspects and three persistent grimoire slots.
- Twelve automated test methods, including normal attack after Shield Bash and order escrow tests.

## 0.3 alpha
- Fourteen class powers and secondary-class skill access, with resource costs and cooldowns.
- Weapon-specific attack damage, reach, windup, recovery and first-person silhouettes.
- Spell compiler accepts elemental rune combinations, Bolt/Cone/Nova forms and Focus/Lingering modifiers, with bounded target counts and status effects.
- Dodge, stance cycling, healing consumables, technique/spell mastery, level-scaled resources.
- Archer and Sentinel enemy roles, Warden rage phase, enemy attack telegraphs and health bars.
- Nearby party members receive partial rewards on kills; persistent 0.2 profiles migrate with defaults.
- Nine automated test methods, including upgraded HTTP integration.

## 0.2 alpha
- Procedural connected crypts, bounded enemy counts, navigation and adaptive Warden bosses.
- Timed strike windup, telegraphed enemy attacks, guard/parry, ready checks and wipe recovery.
- Fourteen classes, class affinities, level/XP, basic multiclass, structured gear and EP.
- Inventory capacity upgrades, crafting materials, simplified profession specialization and recipe stations.
- Rune combinations, martial stances and technique choices.
- Persistent account profiles, bank, escrow marketplace and community records.
- Fallen echo encounters/recovery, descendants and reserved relic awakening/reforging.
- Gothic client, minimap, directional pixel sprites and cosmetic controls.
- DDA raycast and cached navigation; local and private network launchers.
- Automated HTTP and rules/simulation tests.

## 0.1 baseline
Fixed map, initial polling server, basic attacks, loot and bank.

### Unreleased — Full dungeon-clear restoration
- A successful dungeon clear restores surviving party members to maximum health, mana and stamina and removes temporary harmful conditions.
- Applies once per dungeon clearance; fallen characters still use the ancestral altar.

## Alpha 0.18

- Converted 19 enemy types (including bosses), eight playable ancestries and Orvan to directional low-poly mesh-derived sprite sheets, with six keyed poses per sheet. Skeleton retains its ten-pose sheet.
- Added live outfit preview, eight viewing angles, instantaneous color input, true viewport-sized fullscreen with floating HUD, and route guidance.
- Validated dungeon connectivity, encounter capacity and boss chambers before spawn; entrance scout and bounded regeneration avoid empty or invalid floors.
