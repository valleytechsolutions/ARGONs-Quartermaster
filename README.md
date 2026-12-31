# ARGON's Quartermaster

Quartermaster, the GPS wardriver for Wi-Fi, Bluetooth, aircraft and LoRa mesh, made for the **Argon POD 2.8" touchscreen** on a Raspberry Pi Zero 2 W. It is the same app as the latest Quartermaster for the DIY Raspberry Pi builds, with a screen made for touch: big tiles, no on-screen controls, and the four POD buttons for when you would rather press than tap.

<img src="docs/screens/pod.png" width="440" alt="ARGON's Quartermaster Home on the Argon POD: eight tiles in two rows, with the four buttons K1 Up, K2 Back, K3 OK and K4 Down above the screen">

This is its own app with its own SD card image. It is separate from Quartermaster for the M5Stack CardputerZero and from the DIY Waveshare version, and it never changes either of them, the CardputerZero AppStore or their updates.

- [What you need](#what-you-need)
- [Put it on an SD card](#put-it-on-an-sd-card)
- [Touch and buttons](#touch-and-buttons)
- [Screens](#screens)
- [Updating](#updating)
- [Terminal](#terminal)
- [Log in and copy your logs](#log-in-and-copy-your-logs)
- [Credits and license](#credits-and-license)

The [user guide](docs/guide.md) has every screen and setting in more detail.

## What you need

| Part | What to use |
| --- | --- |
| Pi | A Raspberry Pi Zero 2 W (or 2 WH) fitted in the Argon POD. |
| Screen | The Argon POD 2.8" display module: a 320×240 touchscreen with four buttons, K1 to K4. |
| Hub (optional) | The POD USB hub module, to plug in a GPS, extra Wi-Fi adapters, nodes, a LoRa stick, an RTL-SDR stick or a keyboard. |
| GPS | A USB GPS that sends standard NMEA data. Nothing is logged until the GPS has a fix. |
| Card | A microSD card of 8 GB or more. |

The POD has no speaker, so alerts show on the screen without a sound. A USB sound card or speaker works if you want the tones.

## Put it on an SD card

You do not need to type any commands.

1. Install [Raspberry Pi Imager](https://www.raspberrypi.com/software/) on your computer. Use the newest version.
2. Download **[argons-quartermaster.rpi-imager-manifest](https://github.com/valleytechsolutions/ARGONs-Quartermaster/releases/latest/download/argons-quartermaster.rpi-imager-manifest)** and open it. Imager starts with ARGON's Quartermaster in its list.

   If opening the file does not start Imager, open Imager yourself. Click **App Options**, then **Edit** beside **Content Repository**. Choose **Use custom file**, pick the file you downloaded and click **Apply & Restart**.
3. Choose **Raspberry Pi Zero 2 W** and click **Next**.
4. Click **ARGON's Quartermaster**, choose the image and click **Next**. Imager downloads it for you.
5. Choose your microSD card and click **Next**.
6. Go through Imager's set-up pages with **Next**. Two are worth filling in:
   - **Localisation**: choose your capital city. This sets your Wi-Fi country, so the Pi scans every channel your country allows.
   - **Wi-Fi**: your home network, if you want to log in to the Pi from your computer. The Zero 2 W only joins 2.4 GHz networks.

   A username and password on the **User** page replace the default login (`pi`, password `pi`). SSH is already on. Do not use **Skip customisation**, because it throws away everything you entered.
7. Write the card, put it in the Pi and switch the POD on. The first start takes a few minutes and the Pi may restart once. Then Home appears.

**Prefer a file?** The [latest release](https://github.com/valleytechsolutions/ARGONs-Quartermaster/releases/latest) has the image itself, `argons-quartermaster-<version>-argon-pod.img.xz`. Write it with **Use custom** in Imager or with balenaEtcher, without unpacking it. A card written this way starts with the default login and no Wi-Fi network.

**Already set up the POD with Argon's own script?** Use a fresh card. This image sets up the screen, touch and buttons itself and turns Argon's `argonpodd` service off, so the two never fight over the buttons.

## Touch and buttons

**Touch.** Tap a tile, a line or a button to open it. **‹** at the top left goes back. **⋯** at the top right opens **More**, everything else the screen can do, such as **Filter**, **Alerts**, **Upload now** or **Delete**; holding a finger on the screen opens it too. Swipe up or down to scroll and left or right to change pages. Tap an alert to hide it. The touchscreen is resistive: a fingernail or a stylus works best.

**Buttons.** From left to right:

| Button | Press | Hold |
| --- | --- | --- |
| **K1** | Up, or the previous tile | Keeps moving |
| **K2** | Back | Straight to Home |
| **K3** | OK: open, choose or confirm | **More** |
| **K4** | Down, or the next tile | Keeps moving |

**Typing.** A text box, such as a WiGLE key, opens a keyboard that fills the screen.

**USB.** Everything that works with Quartermaster on the DIY Pi builds works on the hub, and can be plugged in at any time: Wi-Fi adapters (the Realtek, MediaTek and Atheros firmware is installed), USB GPS receivers, ESP32 and Biscuit nodes, LoRa sticks, RTL-SDR sticks, sound cards and keyboards.

## Screens

Quartermaster drew these pictures itself with sample data, at twice the size of the screen. They are not photos.

| | |
| --- | --- |
| <img src="docs/screens/menu.png" width="320" alt="Home"><br>**Home.** Tap a tile. A word under a tile shows only when there is something to know. | <img src="docs/screens/wardrive.png" width="320" alt="A wardrive"><br>**Wardrive.** Live counts of what was found. |
| <img src="docs/screens/more.png" width="320" alt="More"><br>**More.** Everything else a screen can do. | <img src="docs/screens/stop.png" width="320" alt="Stop the wardrive?"><br>**Stop.** The log is saved and uploaded to your sites. |
| <img src="docs/screens/recon.png" width="320" alt="Recon"><br>**Recon.** Surveillance gear around you, sorted by threat. | <img src="docs/screens/hardware.png" width="320" alt="Hardware"><br>**Hardware.** Everything plugged in, found by itself. |
| <img src="docs/screens/logs.png" width="320" alt="Logs"><br>**Logs.** Saved drives, their reports and uploads. | <img src="docs/screens/keyboard.png" width="320" alt="The keyboard"><br>**Typing a key** on the full-screen keyboard. |
| <img src="docs/screens/settings-pod.png" width="320" alt="Settings"><br>**Settings**, with the POD's own section. | <img src="docs/screens/updates.png" width="320" alt="Updates"><br>**Updates**, installed from inside the app. |

## Updating

Open **Settings > Check for updates**. When a newer version is out, tap **Install update** and confirm. The POD downloads it from this project's [releases](https://github.com/valleytechsolutions/ARGONs-Quartermaster/releases), checks that the file is exactly the one published, installs it and restarts by itself. Your settings, keys and logs stay. Nothing is downloaded unless you ask.

**Coming from 1.3.0 or 1.3.1?** Those versions cannot install updates themselves, so this one time, either flash the newest image (copy your logs first, because flashing erases the card) or, logged in to the Pi, install the package from the release:

```sh
wget https://github.com/valleytechsolutions/ARGONs-Quartermaster/releases/latest/download/SHA256SUMS
wget https://github.com/valleytechsolutions/ARGONs-Quartermaster/releases/download/v1.5.16/argons-quartermaster_1.5.16_all.deb
sha256sum --check --ignore-missing SHA256SUMS && sudo apt install ./argons-quartermaster_1.5.16_all.deb && sudo reboot
```

After that, every update installs from the app.

## Terminal

**Settings > Terminal** opens a Linux terminal on the POD, with an on-screen keyboard that has Esc, Tab, Ctrl and the arrow keys. It asks for the Pi user's password. A USB keyboard works too. **K2** or **‹** closes it.

## Log in and copy your logs

You log in over your network with SSH. On Windows, PuTTY works: connect to `quartermaster.local`, port 22. The default login is `pi` with password `pi`.

**Change the password right away**: log in (or open **Settings > Terminal**), type `passwd` and follow the prompts.

Your drives are in `~/quartermaster/logs`, Recon and Drive Alert logs in `~/quartermaster/recon`, aircraft captures in `~/quartermaster/aircraft` and recordings in `~/quartermaster/listen`. The easiest way to get them onto your phone or computer is the setup page: open **Settings > Keys**, choose **Set up from a phone or PC** and tap a log on the page. Most people never need this, because Quartermaster uploads to WiGLE and your other sites by itself once you add your keys.

**Shutting down.** Choose **Shut down or restart** in **More** on Home, or in **Settings**, and confirm. Wait for the screen to go dark, then unplug the power.

If the picture, the colors or the touch are off on your POD, the fixes are in **Settings > ARGON POD**: **Screen way up**, **Screen colors** and **Calibrate touch**. Please report anything else in [Issues](https://github.com/valleytechsolutions/ARGONs-Quartermaster/issues).

## Credits and license

ARGON's Quartermaster is by Valleytech Custom Solutions (Your Pal Kal), built on Quartermaster for the CardputerZero and the DIY Raspberry Pi version. Deep scan's deauth, 5 GHz and evil-twin logic comes from SquachWatch-CYD by Talking Sasquach (GPL-3.0). The Flock probe tiers and signature come from flock-you by colonelpanichacks (MIT), with community research by @NitekryDPaul and DeFlockJoplin. Adult device data comes from the buttplug.io device list (BSD-3-Clause). The Argon POD and its name belong to Argon Forty. This project is not made by Argon Forty.

License: [GPL-3.0](LICENSE). See the [changelog](CHANGELOG.md) for what changed in each version.
