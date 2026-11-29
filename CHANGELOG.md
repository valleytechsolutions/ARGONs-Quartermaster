# Changelog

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
