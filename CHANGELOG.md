# Changelog

## 1.5.18

Everything from Quartermaster 1.5.18 that runs on a Raspberry Pi. Install it from **Settings > Check for updates**.

- **Scans keep moving on a slow SD card.** Recorded data is still confirmed to storage, but Wi-Fi scans no longer wait for it. If storage falls too far behind, recording pauses new entries and says so, as before.
- **A long drive is one entry in Logs.** Logs are still saved in parts of up to 8 MB because the upload sites limit file size, but a finished drive shows as one entry: the report covers the whole drive, Upload sends every part and Delete removes every part.
- **Saving a full log part uses about half the memory**, and the final summary is written faster.
- **Your own alert sounds are kept after a restart** instead of being converted again, so a busy POD no longer plays a short beep in their place.
- **A Wi-Fi scan that times out** now names the adapter and says it took too long.
- **Check for updates** points to Settings > Home Wi-Fi when the POD is offline.

## 1.5.17

Everything from Quartermaster 1.5.17 that runs on a Raspberry Pi. Install it from **Settings > Check for updates**.

- **RTL-SDR Blog V4L.** Matched receiver tools ship with the app and are used automatically only while a Blog V4L is plugged in. Other receivers keep the system tools. Reception on a real V4L is not confirmed yet.
- **Choose RTL-SDR or HackRF for Listen**, with AM broadcast presets where the receiver supports them. The receiver, mode, gain and frequency are kept across restarts.
- **Clearer USB aircraft receivers:** ADSBee USB and HackRF USB have plain names.
- **6 GHz on tri-band adapters.** The package now brings wireless-regdb, which holds each country's allowed channels, and the image build checks the MT7921AU and MT7925U drivers and firmware. Diagnostics explains a missing 6 GHz band. Linux enables no 6 GHz channel until the Pi has a Wi-Fi country, so set one in Raspberry Pi Imager (Localisation) or with `raspi-config`.
- **Long drives do less repeated work:** reused record slots, fewer repeated Bluetooth snapshots and faster grouped alerts, with the same logs.
- **USB radios that come back are shared again** after they finish a scan.
- **Hardware and node details open** without the CardputerZero-only files.
- **Cleaner recovery:** a node's serial port is freed after a failed open, upload keys are written safely, and an upload is retried when the site's address is briefly missing.
- **Mesh names stay text** in the mesh summary spreadsheet.

## 1.5.16

ARGON's Quartermaster is now Quartermaster 1.5.16, with everything from the DIY Raspberry Pi builds, and a new screen made for touch.

- Everything new in Quartermaster since 1.3.0: the Radio tile (LoRa mesh with Meshtastic and MeshCore, aircraft, listening to stations), Stats, the Node tile, Logs with wardrive reports and uploads in one place, Home Wi-Fi, themes, faster scanning, more alerts and alert tones, the fox hunt in Recon, the newest USB adapter and GPS support, and the fixes and speedups from every release up to 1.5.16.
- A new touch screen: eight big tiles on Home, no on-screen controls, **‹** to go back and **⋯** for More. Swipe to scroll and to change pages. Questions have big answer buttons.
- No extra text on screen: no button hints along the bottom, and a word under a tile only when there is something to know.
- The buttons: K1 up, K4 down (both keep moving when held), K3 OK (hold for More), K2 back (hold for Home).
- In-app updates: **Settings > Check for updates** installs a newer version from this project's releases after checking that the file is exactly the one published, then restarts by itself.
- **Settings > Terminal**: a Linux terminal on the POD, with an on-screen keyboard that has Esc, Tab, Ctrl and the arrow keys. A USB keyboard works too.
- **Settings > Shut down or restart**.
- USB keyboards can be plugged in at any time.
- Nothing that only works on the CardputerZero, such as the Scout Cap and the top connector, is included.

## 1.3.1

Made from testing on a real Argon POD.

- Gold shows as gold. The screen takes its colors in blue-green-red order, so 1.3.0 showed the gold as blue. **Screen colors** in Settings now swaps back only if your screen needs it.
- No more touch pads along the bottom. The four buttons do the navigating, and every screen uses the full 320×240: the wardrive list shows twice as many networks, and Settings, Logs, Recon, the alert lists, aircraft and nodes show more lines.
- A slim line along the bottom says what K3 and K2 do on each screen, and when holding K3 has more.
- Tap a line to choose it, tap it again to open it, and hold a finger anywhere for More.
- Questions such as "Stop the wardrive?" sit in the middle of the screen.

## 1.3.0

The first release of ARGON's Quartermaster, Quartermaster 1.3.0 made for the Argon POD 2.8" display module on a Raspberry Pi Zero 2 W.

- A ready SD card image, `argons-quartermaster-1.3.0-argon-pod.img.xz`, that starts straight into Quartermaster, with a Raspberry Pi Imager manifest so Imager lists it by name.
- The 320×240 screen is driven directly, with only the changed lines sent each frame.
- An icon-only menu: tap an icon to open it.
- Five thumb-sized pads along the bottom of every other screen: Back (hold for the menu), up, down, OK and More.
- The four buttons: K1 left or up, K2 back (twice or held for the menu), K3 OK (held for More), K4 right or down.
- A full-screen keyboard for upload keys and other text.
- Settings for the POD: **Screen way up**, **Screen colors** and **Calibrate touch**.
- **Shut down** on the menu's More list.
- Its own package, `argons-quartermaster`, and its own update check against this repository. It never installs beside Quartermaster for the CardputerZero or the DIY package, and it never touches the CardputerZero AppStore.
