# WORLD TV V2 — remote-only appliance

2026-12-07 / staged prototype. Existing repair profile, PVR, favourites and database are retained. Not yet tested on the physical HP. Do not install until job 73 results and button events have been reviewed.

## Target behavior
- Isolated Wi-Fi; Ethernet removed only after firewall and wireless testing. Never join ordinary household SSID.
- Boot / Xfce login -> independent hotkey listener -> wait for isolated IPv4 route -> existing repaired Kodi fullscreen launcher.
- Last TV channel through optional Kodi service; favourites fallback if playback has not started and viewer remains on home screen. If Kodi itself hangs, independent recovery menu is the fallback.
- TV: Up/down channel +/- within selected PVR group; left/right volume; center channel OSD; back previous screen; home favourites; rewind previous channel (Number0); play/pause mute; fast-forward TV guide. Menus: normal arrow/select/back. Favourites order unchanged. Select or create a small PVR group in Kodi UI; favourites are not themselves a PVR group.
- Three-line button: X11 global hotkey -> separate Tk menu, even if Kodi stalls, provided Xfce/X11/input remain responsive and the global hotkey can be grabbed. Confirm Kodi restart, suspend, PC reboot, shutdown; desktop maintenance.
- No destructive action on a short press. Emergency long-press is optional only after repeat/release events are measured; menu recovery has priority.
- REGZA power/input via HDMI-CEC optional future work. Do not assume PC/DP adapter supports CEC. Bluetooth suspend wake hardware-dependent; full shutdown wake not promised.

## Phase A — hardware and pairing
Job 73 is read-only. Verify Wi-Fi and Bluetooth radios, X11, xbindkeys, tkinter and repaired launcher. If missing hardware, inspect actual PC before buying. If Bluetooth exists, pair via Mint Bluetooth manager: hold remote Home about 10 seconds, select the remote, pair/trust and verify reconnect. Avoid resetting other devices. Check model label if possible. Install only missing packages from Mint official repositories when needed (e.g. xbindkeys, python3-tk, x11-utils, wmctrl); do not install before report.

Run python3 worldtv-v2.py capture with remote paired; focus xev window, press each of 11 buttons once and hold Home/Menu separately. Record only corresponding KeyPress/KeyRelease keysym/keycode, not unrelated keyboard inputs or MAC addresses. Some consumer keys may be intercepted by Xfce. For those, use evtest on identified remote input device, and Kodi debug key records if needed. X11 keycode is NOT Kodi key ID. Use documented Kodi key names or actual Kodi ID. Turn debug logging off afterwards; report only button events, never whole logs.

## Phase B — isolated Wi-Fi
1. Keep Ethernet connected. In OpenWrt LuCI, inspect current interface names and firewall zone membership. Add a NEW WPA2-AES (or supported WPA2/WPA3) AP on existing world-TV interface/bridge, not management or WAN. Match existing isolated zone and IPv4/IPv6 rules. Do not reset or alter existing LAN assignments. Save router backup locally before edits. Never put passwords, SSIDs, MACs or backup in GitHub.
2. On HP connect using Mint network applet or local script wifi-migration.sh connect; choose dedicated SSID and enter password locally. Keep wired recovery available.
3. Verify wireless IP, internet playback, household/management isolation via existing firewall policy and controlled checks. IPv6 default route must be absent or isolation explicitly verified. IP in expected subnet is NOT proof of isolation.
4. Disconnect LAN temporarily only after wireless configuration is ready; use wifi-migration.sh check <isolated-subnet> to confirm selected route is actually Wi-Fi. If failure, reconnect LAN. Existing wired profile unchanged. No automatic router changes.

## Phase C — installation / manual test
Run Python syntax check first. Create local config JSON (do not commit):
```json
{
  "isolated_subnet": "192.0.2.0/24",
  "ipv6_isolation_verified": false,
  "menu_xbind": "F12",
  "kodi_keys": {
    "up":"up","down":"down","left":"left","right":"right",
    "ok":"return","back":"escape","home":"browser_home",
    "rewind":"rewind","play":"play_pause","forward":"fastforward"
  }
}
```
Illustrative config using documentation subnet and placeholder keys, NOT actual settings. Replace subnet and all special key names/IDs with measured values. F12 only for keyboard test, then actual menu button. Xfce must not intercept keys mapped to Kodi.

Close Kodi normally; run python3 worldtv-v2.py install /path/to/local-config.json. Installer adds uniquely named files in repair profile, refuses to overwrite different existing files, does not enable autostart. Existing keymaps stay intact. Do not edit original ~/.kodi. Test ~/.local/bin/worldtv-v2.py menu, then bind, then start. Check focus above fullscreen and global capture, including controlled Kodi stall. Failed global shortcut requires adjustment before removing keyboard. Verify buttons in playback, lists, guide, virtual keyboard and confirmation menu. For last-channel startup, enable staged local service add-on in Kodi UI if detected and compatible; turn off duplicate native PVR startup if enabled. Test successful last-channel start and unavailable-stream fallback; otherwise use favourites startup screen. No web server enabled.

Select everyday PVR group and verify Up/Down stay within it; disable channel-switch confirmation only if desired. Test volume over HDMI PCM and previous-channel toggle. Passthrough may not be software-volume controlled.

## Phase D — autostart / wake / rollback
After stable manual tests: ~/.local/bin/worldtv-v2.py enable-autostart creates only V2 desktop autostart; does not change auto-login. If login screen appears, decide whether to enable local auto-login separately. Reboot once, verify connection then fullscreen. Test suspend from menu and remote wake (keep PC power button accessible). On resume Kodi normally persists; if not, use menu restart and inspect logs. Do not rely on BT wake until tested. Retain keyboard for maintenance, not daily use.

To disable autostart: ~/.local/bin/worldtv-v2.py disable-autostart. Stop only V2 xbindkeys instance (identify by dedicated config path). Close Kodi before removing only zz-worldtv-v2.xml and service.worldtv.v2.startup in path read from play61-profile.txt, after disabling add-on. Keep all pre-existing configs; no database, PVR, favourites or original profile deletion. Reconnect wired network if Wi-Fi fails. Leave AP disabled if isolation cannot be confirmed.

## Acceptance
Wi-Fi route and isolation, no keyboard in daily use, all eleven buttons, favourite/group handling, TV audio, menu above fullscreen, confirmed Kodi-only restart without changing database/profile, PC suspend/reboot/shutdown, BT reconnect and wake if supported, cold-start behavior, last-channel/fallback, preserved existing data. Report actual results separately from design. Untested prototype; no claim of live functionality yet.
