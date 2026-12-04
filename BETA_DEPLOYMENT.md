# Aetherfall 0.15 — Private beta deployment

This guide is for hosting a private playtest on your Windows Dell G15. Your friends need a modern browser and, for remote sessions, access to the same private network. The host runs the game server and stores all expedition and character progress. The game has no paid runtime dependencies.

## 1. Install and test locally

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/windows/) with the Windows Python launcher. Skip this if your earlier build already worked.
2. Stop any old Aetherfall server with Ctrl+C. Extract the entire new ZIP to a folder such as `C:\Games\Aetherfall-0.15`. Keep earlier builds separately.
3. If upgrading, while both servers are stopped, copy the old `save.db` into the new folder. Make a separate backup first. If any `save.db-wal` or `save.db-shm` files remain, preserve those too and copy the database after a clean server shutdown.
4. Double-click `Setup.bat` and then `Start_Server.bat`. From PowerShell in that folder, the equivalent commands are:

   ```powershell
   .\Setup.bat
   .\Start_Server.bat
   ```

5. Open [http://localhost:8080](http://localhost:8080) on the host. Create or select a character, then enter a **Solo expedition**. Verify movement, attacks, station interaction and the Armory.
6. When updating, keep using your prior browser profile and hostname to retain the local account credential. If resuming a prior active expedition, choose Resume expedition and enter its original room code.

## 2. Play with friends on the same Wi-Fi or Ethernet

1. Close the local server. Open PowerShell in the game folder. Find the host's private LAN IPv4 address:

   ```powershell
   ipconfig
   ```

   Look under the active Wi-Fi/Ethernet adapter for an IPv4 address, typically starting with 192.168 or 10.
2. Run `Start_Private_Beta.bat` and enter that address. The launcher binds only the chosen interface. If Windows prompts for firewall access, allow the Python server on your private network.
3. Everyone, including the host, can open `http://HOST_IP:8080` in a browser. Replace HOST_IP with the real address. Keep the terminal running. Use each player's own browser profile.
4. Host chooses **Host private party**, generates a room code and enters. Friends choose **Join friends**, enter the same code and enter the cathedral. The party supports four adventurers total.
5. Open Party to see who is connected. All living connected players must ready together before a dungeon starts.

## 3. Play remotely over the internet (recommended private HTTPS)

Tailscale offers a free Personal plan supporting up to six users in a tailnet. Its Serve feature exposes a local service privately over HTTPS, so friends do not need to install Python or receive your game files. HTTPS also helps browsers expose the Gamepad API.

1. Install Tailscale on the host and each friend's computer. Each person signs in with their own account. See [Windows installation](https://tailscale.com/docs/install/windows) and [Personal plan details](https://tailscale.com/docs/account/manage-plans/free-plans-discounts).
2. In the Tailscale admin console, invite only the friends participating in the playtest. Review access controls and restrict their access to the game host as appropriate. See [Inviting users vs sharing a device](https://tailscale.com/docs/reference/inviting-vs-sharing).
3. On the host, run `Start_Server.bat` (the local server, bound to localhost). Leave the terminal open.
4. In a second PowerShell window on the host, run:

   ```powershell
   tailscale serve --bg 8080
   ```

   If prompted, open the displayed Tailscale configuration URL and enable HTTPS certificates and Serve, then retry.
5. Copy the **private HTTPS URL** printed by Tailscale, typically ending in `.ts.net`. Share it only with your invited friends. They must have Tailscale connected before opening it. See [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve) and [Serve CLI](https://tailscale.com/docs/reference/tailscale-cli/serve).
6. Host a private party in Aetherfall, share the generated room code, and have friends use Join friends as above. The host may still use localhost to preserve their existing local account. Each friend should always use the same HTTPS URL and browser profile for their save credential.
7. To stop the private HTTPS share, run:

   ```powershell
   tailscale serve --https=443 off
   ```

   Then stop Aetherfall with Ctrl+C. Keep the save database.

If you prefer direct private VPN-IP hosting, find the host's Tailscale IPv4 address using `tailscale ip -4`, run `Start_Private_Beta.bat`, and enter the address. Friends open `http://VPN_IP:8080`. This alternative uses HTTP and may limit Gamepad API availability in some browsers. Use Serve for controller support where available. The included server is intended for trusted private play. Keep the game behind your private network, and do not publicly forward port 8080 or use Tailscale Funnel.

## 4. Troubleshooting

| Problem | Check |
|---|---|
| Setup.bat is not recognized in PowerShell | Use `.\Setup.bat` from the extracted folder. |
| Python not found | Install Python with the Windows launcher and run `py -3 --version`. |
| Port 8080 already occupied | Stop old Aetherfall servers. The private launcher accepts a different port. |
| Friends cannot reach the host | Verify the host process is running, the correct IP/HTTPS URL is used, the private network is connected, and Windows allows the intended connection. |
| LAN works, remote doesn't | Verify both devices can reach each other on Tailscale and that access controls permit the host service. Use `tailscale serve status` on the host for the HTTPS option. |
| Join says room not found | Host must enter the created party first. Confirm everyone uses the same host URL and room code. |
| Room full or active | Four players max. Join while the party is in the sanctuary, or resume an existing member's active expedition. |
| Character seems missing | Use the same browser profile and server origin. Localhost, LAN IP, and HTTPS names have separate browser local storage. |
| Controller unavailable remotely | Try the private HTTPS setup, a Chromium-based browser and a standard-mapped Xbox controller. Press a controller button after focusing the page. |
| Blank or older interface | Press Ctrl+F5 and make sure the server is running from the newly extracted folder. |
| Performance problems | Keep the laptop plugged in, close unnecessary apps, and use the normal fixed-resolution game view. |

## 5. Host playtest checklist

- Test one solo run and one two-player private room before inviting the full party.
- Check ready states, chat, pings, and a dungeon clear with both players.
- Ask each player to keep their own browser profile. The browser account credential is private and should never be shared.
- When upgrading or backing up, stop the server cleanly. Keep a dated copy of `save.db` and any remaining SQLite sidecar files.
- This is a private alpha/demo. The Linux automated integration and native renderer tests pass, but physical Windows/controller and remote network conditions require a live playtest.
