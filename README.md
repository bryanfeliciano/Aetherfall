# Aetherfall

**Alpha 0.18 · First-person cooperative dark fantasy dungeon crawler**

Explore procedural crypts, caves and labyrinths with up to three friends. Trade, train and customize your equipment in the star-lit cathedral sanctuary, then face multi-floor expeditions and mythic bosses. Low-poly, eight-direction sprites and a lightweight Canvas2D renderer capture a modernized Daggerfall aesthetic.

![Cathedral sanctuary](docs/screenshots/cathedral.png)

## Quick start (Windows)

**Requirements:** Python 3.11 or later with the Windows Python launcher, and a modern desktop browser. No paid dependencies or runtime packages.

1. Download the repository using **Code → Download ZIP**, then extract it to a writable folder. Alternatively, clone the repository using its GitHub HTTPS URL.
2. Open that folder and double-click **Setup.bat**. It checks your Python installation.
3. Double-click **Start_Server.bat**. Leave its terminal open.
4. Open [http://localhost:8080](http://localhost:8080), create a character and choose **Solo expedition**.
5. Approach the glowing dungeon gate, face it, and press **G** to enter.

From PowerShell in the project directory:

```powershell
.\Setup.bat
.\Start_Server.bat
```

On Linux or macOS, open a terminal in the project directory and run:

```bash
python3 --version
python3 server.py
```

Use Python 3.11 or newer. Open the same localhost address in your browser. Stop the server with Ctrl+C.

## Gameplay screenshots

These images are captures from the actual game renderer using reproducible seeded server-state fixtures. They show the game's native Canvas2D view.

| Crypt of Embers | Master Orvan |
| --- | --- |
| ![Skeleton encounter](docs/screenshots/crypt-combat.png) | ![Sanctuary blacksmith](docs/screenshots/blacksmith.png) |
| **Manticore encounter** | |
| ![Manticore encounter](docs/screenshots/manticore.png) | |

## Play with friends

Only the host needs the game files and Python. Friends join using their browsers. Four adventurers maximum per room.

- **Same network:** run `Start_Private_Beta.bat`, enter the host's private LAN IPv4 address, and share `http://HOST_IP:8080` with your friends.
- **Remote private multiplayer:** use a trusted private VPN such as Tailscale. See the [private multiplayer deployment guide](BETA_DEPLOYMENT.md) for HTTPS hosting, controller support and troubleshooting.
- Create a **Host private party** on the host. Share the generated room code. Friends select **Join friends** and enter that code. Everyone must ready together.

The server is designed for trusted private play. Keep it accessible only to invited players.

## Controls

| Action | Keyboard / mouse | Xbox controller |
| --- | --- | --- |
| Move / look | WASD / mouse | Left / right stick |
| Strike | Left mouse / Space | RT |
| Block or ward | C / right Shift | LT |
| Sprint | Left Shift | A |
| Dodge | R | B |
| Interact | G | D-pad up |
| Favorites | Z | X |
| Swap weapon | B | Tap Y |
| Class power | Q | D-pad right |
| Spell cast | F | D-pad left |
| Healing potion | H | D-pad down |

Use the fullscreen button or V to enter fullscreen. The in-game Controls menu contains the full mapping.

## Saving and updates

Progress is stored by the host in `save.db`. Stop the server before backing up or transferring it. Keep your browser profile and server address consistent so the saved character credential remains available. See the [upgrade instructions](docs/GAME_GUIDE.md) for details.

## Project documentation

- [Complete game guide](docs/GAME_GUIDE.md)
- [Private multiplayer and troubleshooting](BETA_DEPLOYMENT.md)
- [Changelog](CHANGELOG.md) and [release notes](RELEASE_NOTES.md)
- [Development log](DEVELOPMENT.md), [feature checklist](CHECKLIST.md) and [test results](TEST_RESULTS.md)
- [Standalone RPG design](DESIGN.md) and [development handoff](HANDOFF.md)

## Development

Run the automated server and gameplay test suite from the project root:

```bash
python3 -m unittest -q
```

The Alpha 0.18 release passed all 70 Python tests along with native renderer tests. Live browser and physical Windows/controller verification are pending. Screenshot recreation uses `tools/capture_screenshots.py` and the optional development-only Node package `@napi-rs/canvas`.

**Status:** private alpha. The separate standalone RPG design is preserved in this repository.
