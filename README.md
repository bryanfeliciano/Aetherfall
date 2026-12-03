# Aetherfall — browser alpha 0.3

A local first-person dungeon expedition for one to four players. Python 3.11+ and a modern desktop browser are the only runtime requirements.

## Windows

1. Extract the entire ZIP into a writable folder.
2. Install Python 3.11 or newer from https://www.python.org/downloads/ if needed. Include the Windows Python launcher.
3. Double-click Setup.bat. It checks Python and requires no package downloads.
4. Double-click Start_Server.bat and keep the terminal open.
5. Open http://localhost:8080 in Chrome, Edge or Firefox.
6. Choose a name, private room code and class. Enter the dungeon, click Ready / depart and explore the crypt.
7. Press Ctrl+C in the server terminal to stop. Your character and bank are stored in save.db automatically.

## Upgrade from Alpha 0.2

Stop the old server with Ctrl+C. Back up your current folder and save.db. Extract this ZIP into a separate folder and copy your existing save.db into it while both servers are stopped. Start the new server on the same address and port, and use the same browser profile to retain your account token. Existing character records receive defaults for the new fields.

## Private multiplayer

- LAN: use Start_Private_Multiplayer.bat on the host. Run ipconfig and find the host's private IPv4 address. Friends open http://HOST_IP:8080 and enter the same room code. Allow Python through the private Windows firewall profile if prompted. Each player should use a separate browser profile or device.
- Remote private networking: install and configure a trusted private VPN such as Tailscale on the host and friends' devices. Use the host's VPN IP in the URL above. Limit network access to invited friends. HTTP traffic is unencrypted at the application layer. Do not forward port 8080 to the public internet. The included server is intended for trusted private play and does not have production authentication.
- All active living players must ready up together. Join during a sanctuary. The room supports four players. Departing players become inactive after 25 seconds and are removed after a sanctuary timeout. Rejoin using the same browser and room code to resume while the server is running.
- On restart, personal progress, gear and bank survive. The expedition map and wave do not. Use a different room code for a new expedition after the prior room times out.

## Controls and systems

WASD moves. Left and right arrows turn, or click the view for pointer lock. Left click while locked or Space strikes, F casts the inscribed rune combination, Q uses your class power, E uses your second class power, R evades backward, T cycles stances, H consumes a crafted healing potion, and Shift guards. Time guard onset just before an enemy attack to parry. Escape releases the mouse. Use the minimap to locate enemies. Every third wave features a Warden that adapts to repeatedly used techniques/spells and attacks faster below half health. Archers appear from wave two, shielded Sentinels from wave four. Nearby party members receive shared progression and materials on enemy defeat.

Between waves, use the sanctuary buttons and expandable panels. Restore health, bank carried gold, withdraw in sets of five, select inventory items to equip/sell/list/archive. Kills grant class-specific weapons or armor, XP, materials, gold and weapon EP. Materials improve metallurgy, enchantment, storage and restoration. Potion crafting stocks consumable healing potions. Successful strikes improve mastery of the chosen technique or spell signature. Select profession for a matching crafting discount. At level three choose a second class. Combine up to three elemental runes with Bolt, Cone or Nova and an optional Focus or Lingering modifier, choose a stance/technique and customize equipment appearance. Buy escrowed gear with banked gold in the Aether Exchange. Publish learned spell configurations to the community Library. Death loses carried gold and inventory, records an echo, and generates a descendant; the initial relic is reserved and may awaken through experience. Restore after death for free.

## Troubleshooting

- 'py' missing: reinstall Python with the launcher enabled. Alternatively open a terminal in the extracted folder and run python server.py.
- Port occupied: close other game processes or run py -3 server.py --port 8081 and open http://localhost:8081.
- Friends cannot connect: verify the host used the private multiplayer launcher, check private firewall/VPN permissions, private IP and port.
- Room full: wait for disconnected members to time out in sanctuary.
- Bank appears empty: use the same browser profile and URL origin. Local storage contains the account token. Keep that data private and do not clear it. There is no password recovery.
- Server shutdown: stop with Ctrl+C before copying save.db. Back up the browser profile and database. Delete the database only if intentionally starting all characters from scratch.
- Slow client: close other tabs and lower system display scaling or window size. The renderer is capped at approximately 30 FPS with a 640x360 internal canvas.
- Browser error: open Developer Tools Console and report the exact message and server terminal output.

## Developer commands

Linux/macOS: python3 server.py. Windows: py -3 server.py.
Tests: python -m unittest -v test_game test_simulation
Syntax: python -m py_compile server.py rules.py and node --check web/game.js (Node optional for development only).
Configuration: --host, --port and AETHER_DB environment variable.
SQLite schema is initialized automatically at startup; no database or credentials are shipped.

See DEVELOPMENT.md, CHANGELOG.md, CHECKLIST.md, DESIGN.md and HANDOFF.md. This is an incremental alpha with simplified systems; consult the checklist for unfinished mechanics and verification status.
