# Changelog

## 1.3.1

Made from testing on a real Argon POD.

- Gold shows as gold. The screen takes its colours in blue-green-red order, so 1.3.0 showed the gold as blue. **Screen colours** in Settings now swaps back only if your screen needs it.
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
- Settings for the POD: **Screen way up**, **Screen colours** and **Calibrate touch**.
- **Shut down** on the menu's More list.
- Its own package, `argons-quartermaster`, and its own update check against this repository. It never installs beside Quartermaster for the CardputerZero or the DIY package, and it never touches the CardputerZero AppStore.
