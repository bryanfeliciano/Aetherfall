# Aetherfall — Alpha 0.14 private beta preview

A local first-person dungeon expedition for one to four players. Python 3.11+ and a modern desktop browser are the only runtime requirements.

## Windows

1. Extract the entire ZIP into a writable folder.
2. Install Python 3.11 or newer from https://www.python.org/downloads/ if needed. Include the Windows Python launcher.
3. Double-click Setup.bat. If using PowerShell inside the extracted folder, run `.\Setup.bat`. It checks Python and requires no package downloads.
4. Double-click Start_Server.bat (PowerShell: `.\Start_Server.bat`) and keep the terminal open.
5. Open http://localhost:8080 in Chrome, Edge or Firefox.
6. Choose a name, private room code, class and ancestry. Paloma, the rotund, decidedly unheroic pigeon-headed humanoid, is available alongside the other seven ancestries. Paloma is an opt-in meme ancestry with 35% lower maximum health, maximum mana, damage, movement speed and resource regeneration; no random new character receives it. Existing characters retain their saved ancestry; use a different browser profile to create another character. Join the room. You begin inside the cathedral sanctuary. Follow the nave to the glowing gate and face it, then press G (controller D-pad up) to ready your party. The Ready / enter next gate button is a convenient alternative.
7. Press Ctrl+C in the server terminal to stop. Your character and bank are stored in save.db automatically.

## Upgrade from Alpha 0.2–0.13

Stop the old server with Ctrl+C. Back up your current folder and save.db. Extract this ZIP into a separate folder and copy your existing save.db into it while both servers are stopped. Start the new server on the same address and port, and use the same browser profile to retain your account token. Existing character records receive defaults for the new fields, including a class-appropriate sidearm and a favorites list. Keep the old folder and database backup until you have confirmed the upgrade. If the browser displays an older interface, refresh it with Ctrl+F5.

## Character creation and private parties (Alpha 0.14)

Choose Create new character in the starting ledger, then name, class, ancestry, profession and starting talent. Vitality adds 10 base HP, Attunement adds 10 base mana, and Resolve reduces guard damage. Choose armor silhouette, helmet, faceplate, breastplate, pauldrons, cape, palette, heraldry, trim, grip, crossguard, blade style and pommel with live sprite previews. Sword-family shape options are shown for relevant weapons. The starting outfit remains editable at the Armory. All appearance changes are free and purely cosmetic. The separate Performance tuning section changes combat stats only through functional crafting. Existing characters retain their equipment and progression.

Up to four saved characters share one account vault. Their progression, inventory and ancestral histories are independent. The original browser token becomes the account owner on migration. Use the same browser profile and server address to recover your character list. When upgrading a previous active expedition, choose Resume expedition and enter its original room code (often CRYPT). The account uses local bearer credentials; clearing browser data loses that credential.

- Host private party creates an unused invite code for up to four distinct accounts. Share the host address and room code.
- Join friends checks the room code and shows capacity and expedition status before joining.
- Solo expedition creates a one-player reserved room.
- Resume expedition uses an existing room and saved character. Active expeditions reserve their member roster; finish or return safely before switching characters.

Open Party in gameplay to see the roster, HP, connection and ready state, leader, invite code, room chat and quick pings. Healing/help/regroup pings mark the sender's position on the minimap for 12 seconds. All living connected party members must ready together. Leave expedition in the Party menu during a sanctuary to return to character selection. Chat/pings are transient and do not survive server restart. The host address still follows the LAN/VPN setup below.

## Private multiplayer

See [BETA_DEPLOYMENT.md](BETA_DEPLOYMENT.md) for complete Windows, LAN and private HTTPS/VPN deployment instructions, including the new single-interface private launcher.

- LAN: use Start_Private_Multiplayer.bat on the host. Run ipconfig and find the host's private IPv4 address. Friends open http://HOST_IP:8080 and enter the same room code. Allow Python through the private Windows firewall profile if prompted. Each player should use a separate browser profile or device.
- Remote private networking: install and configure a trusted private VPN such as Tailscale on the host and friends' devices. Use the host's VPN IP in the URL above. Limit network access to invited friends. HTTP traffic is unencrypted at the application layer. Do not forward port 8080 to the public internet. The included server is intended for trusted private play and does not have production authentication.
- All active living players must ready up together. Join during a sanctuary. The room supports four players. Departing players become inactive after 25 seconds and are removed after a sanctuary timeout. Rejoin using the same browser and room code to resume while the server is running.
- On restart, personal progress, gear, bank, map seed, wave, enemy HP and last checkpointed character position/resources survive. Resume using the same room code and browser token. Active expeditions are checkpointed approximately once per second and immediately when persistent combat rewards or transactions change. A disconnected living party pauses if nobody is active. Combat timers restart on load. A different room code begins a separate expedition when the prior room is no longer occupied.

## Interface and expedition layouts (Alpha 0.14)

The open-air cathedral sanctuary has a rotating starry sky above its Gothic walls and pillars. The freestanding archway rendering path has been removed. The expedition view uses a separate location and menu header, larger explored map, and a full-width combat HUD. HP, mana, stamina, both weapon slots, spells, potions and interaction actions are visible in the HUD. Click Character to open the full-screen workspace. The Backpack page shows equipped items, inventory capacity and the selected item's details. At a sanctuary station, Station, Backpack and Cooperative workshop tabs switch between services without leaving the station. Esc or controller B returns to gameplay; D-pad navigation uses the existing panel controls.

New expeditions rotate through four layouts: constructed dungeons (39 × 29), natural noise caves (45 × 33), labyrinths (39 × 29) and pits (39 × 29). Layout names appear on gates and the HUD. Labyrinths have seeded maze corridors and loops. Pits feature open chasms, perimeter walkways and bridges. Walking stops at a chasm edge; sprinting into one during an active encounter inflicts 22% maximum HP damage (minimum 10), drains stamina and returns the player to the entrance. Enemies navigate around chasms and ranged attacks can cross them. Mythic floors reserve a large open arena. Existing saved floors keep their original generator version and layout. The next newly generated floor uses the new generator, so no existing active expedition is relocated.

## Controls and systems

Enter fullscreen with the **Fullscreen** button, the ⛶ viewport button or **V**. The entire gameplay interface stays accessible in fullscreen, including the minimap, favorites, inventory, controls, expedition menu and sanctuary panels. Escape releases pointer lock; use the visible toolbar or Escape again to open the expedition menu. Browser fullscreen and pointer lock require a permitted user gesture. The canvas keeps its lightweight fixed internal resolution.

| Action | Keyboard / mouse | Xbox-compatible controller |
|---|---|---|
| Move | WASD | Left stick |
| Turn | Mouse / left and right arrows | Right stick (horizontal) |
| Attack / repeat | Left mouse / Space | RT (casts selected spell with staff/scepter in combat) |
| Block / parry or ward | C / right Shift | LT |
| Sprint (hold) | Left Shift | A |
| Cast spell | F | D-pad left |
| Class power | Q | D-pad right |
| Secondary power | E | Hold Y |
| Swap primary / backup | B | Tap Y |
| Interact / open chest | G | D-pad up |
| Evade | R | B |
| Healing potion | H | D-pad down |
| Greater potion | J | X → Favorites |
| Grimoire selection | 1–3 | Inventory → Spells tab |
| Cycle stance | T | Right stick click |
| Throw pebble | X | Left stick click |
| Favorites | Z | X |
| Inventory / scroll items | I | LB / RB |
| Expedition menu | Escape after releasing lock | Menu / Start |
| Controls | K | View / Back |
| Fullscreen | V or ⛶ button | Use a mouse or keyboard to enter |

Connect an Xbox-compatible controller before or after joining, then press a button so the browser exposes it. Standard-mapped controllers use the above layout. The Controls menu offers persistent mouse and controller turn sensitivity presets and controller dead zone presets. Use the bumpers, D-pad up/down or left stick to select items, A to activate, X to favorite/unfavorite, B to close and D-pad left/right to change tabs. In character and crafting panels, D-pad up/down moves focus, left/right adjusts a select or numeric field and A activates a button or expands a section. Text entry and color pickers may require a keyboard or mouse. On localhost, modern Chromium-based browsers generally expose the Gamepad API. On private LAN/VPN HTTP origins browser security policies may require HTTPS for gamepad access. Use keyboard/mouse if the API is unavailable. Physical controller and live Windows fullscreen verification remain pending.

**Sprinting and guarding:** In fullscreen, hold C or right Shift to block or ward. Right-click guarding is disabled in fullscreen and in Opera because native right-button mouse gestures may conflict with browser tab navigation. In other windowed browsers it remains available after pointer lock. Controller LT remains the guard control. Hold A while moving to sprint. Base speed rises from 3 to 4.8 tile units/s and movement costs 18 stamina/s at full stick deflection. Sprinting stops during guard, attack windup or exhaustion, and stationary or blocked movement does not consume sprint stamina. LT raises a physical guard with melee weapons or a magical ward with staff/scepter. Wards consume 10 mana/s while held and 8 mana when absorbing a hit; a timed deflection negates the hit, while sustained warding absorbs 75% of incoming damage. Low mana drops the ward. Swapping to a sidearm restores access to physical guarding. RT casts with staff/scepter during combat and attacks with other weapons. D-pad left always casts the selected spell.

**Weapon loadouts:** Every class starts with a primary and a lightweight backup. Wizard, Sorcerer, Warlock, Necromancer, Summoner, Druid, Ranger and Monk receive a dagger; Warrior, Berserker, Paladin, Rogue, Cleric and Spellsword receive a short sword. A short sword deals 20 base damage with a 9 stamina cost, 140 ms windup and 480 ms recovery before component and character modifiers. Daggers are faster and consume less stamina. Backup attacks work even with empty mana. Swap with **B**, a tap of **Y**, or the viewport's weapon button (hold Y for a secondary class power). Both slots are equipped gear and do not occupy backpack inventory slots. The active slot and other weapon are displayed in the HUD and saved. At the sanctuary, select a backpack weapon and choose Set backup (B / Y in the quick inventory); the previous backup is returned to your inventory unless it is the ancestral relic, which returns to its relic record. Equip active replaces whichever slot is currently drawn. The crafting station can target the active or the other equipped weapon; appearance and assembly edits apply to the active weapon. During a wave, swapping requires attack recovery and adds a 500 ms delay. Each weapon independently retains its durability, evolution, materials, enchantment and cosmetics.

**Favorites:** Open Inventory, mark a weapon or potion type with its star (or X on the controller), then open Favorites. Keep up to eight favorites, including an awakened ancestral relic. Select a favorite weapon to swap after attack recovery; select a potion to consume one from your actual stock. Bookmarking does not create inventory items or potions. Empty potion types remain bookmarked, and sold/lost weapons are automatically removed. Favorites persist with the character across server restarts. Menus leave the multiplayer simulation running, so open them somewhere safe.

Use the minimap to locate enemies. Each cleared dungeon unlocks the next region. Return to the cathedral using the entrance portal or Return to Cathedral button to reveal the next gate. The golden minimap marker shows the available gate; earlier doors stay visible as cleared. Up to seven recent gates are displayed. Treasure chests appear during combat; a chest may be a hidden mimic. Regular third-wave Wardens adapt to repeated techniques/spells; mythic floors use their own encounters instead. Archers appear from wave two, shielded Sentinels from wave four. Nearby party members receive shared progression and materials on enemy defeat.

### Cathedral service stations

Walk to a station, face its prop and press **G** or **D-pad up**. The station panel displays the services available there. Press Escape or controller B to close and resume movement. Blue minimap markers indicate stations; the Expedition menu lists their distances. The server validates the station and range at every service operation.

| Station | Services |
|---|---|
| Forge & Anvil | Smithing, repairs, shaping, tempering, mythic forge and salvage |
| Alchemy laboratory | Potions and experimental infusions |
| Enchanting altar | Enchantments and words of power |
| Rune lectern | Rune research, custom spell circles and glyph inscription |
| Martial training | Stances, conditional styles, body augmentations and multiclassing |
| Tailoring workbench | Backpacks and bags of holding |
| Equipment armory | Appearance and functional assembly |
| Account bank | Deposit and withdraw |
| Aether Exchange | Sell, list and buy inventory items |
| Community library | Publish spells/gear and recover eligible echoes |
| Profession guild | Specialize, fulfill or cancel specialist orders |
| Ancestral altar | Restore resources and manage ancestral relics |

Personal inventory, favorites, weapon swapping and previously trained spells/styles remain accessible while adventuring. Body augmentation changes require the martial station. Recipes are restricted to the appropriate station, and work orders are posted at the recipe station and managed at the guild. Defeated characters return to the ancestral altar so they can restore even when unable to walk. First full dungeon clearance restores living party members to full health, mana and stamina.

### Advanced spellcraft and martial training

After clearing your first wave, visit the Rune lectern. Name a spell, choose runes in unlocked rings, select a form and modifier, and connect consecutive rings. Direct links preserve the original stats. Amplify strengthens a spell at higher cost, Recycle lowers mana use with a damage tradeoff, Fork adds a target, and Resonance rewards matching adjacent runes. Fork and Resonance unlock at ring three. The preview shows estimated damage, mana cost, cast time, reach and target count. Save three named grimoire slots and select from the Spells menu.

Use Draw a rune to trace one of six discovered fictional glyphs with the mouse. Select the destination ring and guide; drawing in either stroke direction is supported. A clear recognized shape selects a discovered rune. Dropdowns remain available for controller users.

Custom martial styles now have a name, three saved profile slots, eight moves and optional move conditions. The sequence skips a condition that is not satisfied, such as After parry, After evade, Low stamina or Target staggered. When no condition matches, the default technique is used. The Styles quick menu equips saved profiles after recovery; switching body augmentations requires sanctuary access. Purchased augmentations can be re-equipped without paying again. Progression remains based on landed melee hits.

### Cooperative equipment workshop

1. Have a friend visit the Profession Guild and specialize in Smithing or Enchanting. They must approach the corresponding forge or enchanting altar, face it, and press G / D-pad up to open the station.
2. While in the cathedral, open Inventory → Character & backpack. Under Cooperative workshop, choose your active weapon, backup, armor or an item from your backpack.
3. Choose the friend at the occupied station, then the exact work and optional inscription modifier. The quote shows required raw ingredients and the specialist discount. Send the request to reserve those ingredients.
4. Your friend sees the request under Requested work at their station. They can complete the specified work or decline. The improved item remains in your ownership, retains its ID and EP, and never enters their inventory. They earn profession experience. You can cancel an outstanding request from your panel.
5. Pending equipment cannot be sold, listed, salvaged or modified. Equipment can still be moved between your own slots. Requests expire after two minutes or when either member disconnects; starting an expedition also refunds reserved supplies. Restarting the server refunds pending supplies when the profile next loads.

Supported work includes material upgrades, repair, weapon tempering, basic enchantments and compatible words of power. Ancestral relics remain exclusive to the altar. Public orders still support ordinary recipe crafting through the guild. Only one outgoing request per player is allowed. Actual physical proximity, recipient identity, profession, recipe, costs and ownership are checked by the server.

### Advanced crafting

Visit the corresponding cathedral workbench and select an equipped item in the crafting target selector. The Alchemy laboratory uses two magical reagents and a mixing rhythm. Preview the result before brewing healing, mana, stamina or cleansing infusions. Tonics can be favorited and used during combat. Temper a weapon with a Keen, Enduring, Swift or Balanced profile for tradeoffs in damage, attack timing and maximum durability. Re-inscribing words of power provides weapon or armor effects; potency, efficiency and stability change the actual combat statistics. The existing profession levels advance with each completed activity.

Equipment appearance now supports the active and backup weapons separately, armor head/cape/shoulder overlays, and a direction-selectable sprite preview. Individual overlay positions remain approximate and depend on the base sprite. Select an unwanted backpack item and choose Salvage at the sanctuary to reclaim ordinary crafting resources and some EP-dependent materials.

### Mythic expeditions and loot

| Floor | Mythic encounter | Mechanic |
|---|---|---|
| 3 | Manticore | Flyby, stinger, bite-grab and claw attack cycle; evade to escape a grab |
| 5 | Hydra | Five separately targetable and staggered-breath heads; destroy them before damaging the body |
| 7 | Lich | Destroy the phylactery; elemental attacks and bounded undead summons |
| 9 | Elemental Dragon | Element shown on the cathedral gateway, themed hoard, breath and claw phases |

The mythic sequence repeats every eight floors. Dragon elements rotate across six variants. Guardian wards, ember zones, ink disruption, fragment splitting, coiled defenses, time distortion and repeated-spell resistance distinguish the regional regular enemies. Defeated bosses award finite rare components to the killer and nearby party members. Dragon drops retain the elemental provenance. At the cathedral, visit Forge & Anvil, select an owned component and the active weapon, other equipped weapon or armor. Forging uses the rare drop plus three generic materials; scales support armor and weapons, while fangs and claws support weapons. A Dragon Scale staff or scepter lowers spell cost and casting time. Element-matched armor mitigates the corresponding magical effect. Unused horns, bones, essences and other rare ingredients remain in mythic stock for later recipe expansion. Lich loot can unlock a rune and recover one eligible historical weapon.

Between waves, return to the cathedral and interact with the physical service stations. Restore health, bank carried gold, withdraw in sets of five, select inventory items to equip/sell/list/archive. Kills grant class-specific weapons or armor, XP, materials, gold and weapon EP. Materials improve metallurgy, enchantment, storage and restoration. Potion crafting stocks consumable healing potions; Greater Potion restores 85 HP. Crafting uses named ingredients, with generic materials as the solo fallback. Choose a weapon or armor as the crafting target. Profession levels are tracked separately. Post one specialist order by reserving ingredients; another member of the party with the matching profession can fulfill it for a gold/experience reward. Orders are cancelled and ingredients restored on leaving, dying or restarting. Rune Research unlocks Void and Radiance. Inscribe up to three spell slots and equip them during an expedition using 1–3. Successful strikes improve mastery of the chosen technique or spell signature. Select profession for a matching crafting discount. Craft a rare Greatsword at the smithing station using the new recipe; it is heavy, slow and powerful. The equipment appearance panel provides color presets, independently customizable cloth/trim/metal colors, heraldry choices and plate or cloth sprite styles. At level three choose a second class. Combine up to three elemental runes with Bolt, Cone or Nova and an optional Focus or Lingering modifier, choose a stance/technique and customize equipment appearance. Buy escrowed gear with banked gold in the Aether Exchange. Publish learned spell configurations to the community Library. Death loses carried gold and inventory, records an echo, and generates a descendant with a parent-derived ancestry and randomized talent. The lineage records up to 20 ancestors. Your initial ancestral relic preserves its identity and EP. Reach level three and five worthiness points (boss kills and parries) to awaken it. Reforge its weapon form at the sanctuary for five materials, or equip the awakened relic in place of the current weapon. Restore after death for free.

## Troubleshooting

- 'py' missing: reinstall Python with the launcher enabled. Alternatively open a terminal in the extracted folder and run python server.py.
- Port occupied: close other game processes or run py -3 server.py --port 8081 and open http://localhost:8081.
- Friends cannot connect: verify the host used the private multiplayer launcher, check private firewall/VPN permissions, private IP and port.
- Room full: wait for disconnected members to time out in sanctuary.
- Bank appears empty: use the same browser profile and URL origin. Local storage contains the account token. Keep that data private and do not clear it. There is no password recovery.
- Server shutdown: stop with Ctrl+C before copying save.db. Back up the browser profile and database. Delete the database only if intentionally starting all characters from scratch.
- Slow client: close other tabs and lower system display scaling or window size. The renderer is capped at approximately 30 FPS with a 640x360 internal canvas, a 320x180 floor/ceiling pass, and approximately 7.5 MB of prebuilt runtime sprite and texture atlases. The source art kits are separate downloads.
- Basic attack: press or hold Space, left mouse or use Strike. Practice swings work in sanctuary. During combat the feedback displays windup, queued attack, damage, resource shortage or a miss. If you still cannot attack, report that feedback and whether the swing animates.
- If a right-button gesture closes your tab in Opera, use C, right Shift or controller LT for guard. K opens controls.
- Browser error: open Developer Tools Console and report the exact message and server terminal output.

## Developer commands

Linux/macOS: python3 server.py. Windows: py -3 server.py.
Tests: python -m unittest -v test_game test_simulation test_workshop test_party
Syntax: python -m py_compile server.py rules.py; node --check web/game.js; node --check web/input.js. Controller mapping verification: node tools/test_input.js; node tools/test_runes.js. Optional browser smoke: python tools/test_browser.py (Playwright and Chromium required for development only; set AETHER_CHROMIUM to the executable path when using an existing Chromium install).
Configuration: --host, --port and AETHER_DB environment variable. Optional art rebuild: python tools/build_assets.py PATH_TO_ART_KIT_01 PATH_TO_ART_KIT_02 (requires Pillow, NumPy and SciPy only when regenerating the atlas). No additional game runtime libraries are needed.
SQLite schema is initialized automatically at startup; no database or credentials are shipped.

See RELEASE_NOTES.md, TEST_RESULTS.md, DEVELOPMENT.md, CHANGELOG.md, CHECKLIST.md, DESIGN.md and HANDOFF.md. This is an incremental alpha with simplified systems; consult the checklist for unfinished mechanics and verification status.
