# ARGON's Quartermaster

Quartermaster, the Wi-Fi and Bluetooth wardriver, made for the **Argon POD 2.8" display module** on a Raspberry Pi Zero 2 W. The menu is all icons: tap one to open it, or use the four buttons on the POD. You get the full Quartermaster: wardriving with GPS, WiGLE logs and uploads, Drive Alerts, Recon, extra Wi-Fi adapters, nodes and aircraft.

<img src="docs/screens/pod.png" width="440" alt="The ARGON's Quartermaster menu on the Argon POD: eight icons in two rows, with the four buttons K1 Left, K2 Back, K3 OK and K4 Right above the screen">

This is its own app with its own SD card image. It is separate from Quartermaster for the M5Stack CardputerZero and from the DIY Waveshare version, and it never changes either of them, the CardputerZero AppStore or their updates.

- [What you need](#what-you-need)
- [Put it on an SD card](#put-it-on-an-sd-card)
- [Controls](#controls)
- [Screens](#screens)
- [Settings for the POD](#settings-for-the-pod)
- [Log in and copy your logs](#log-in-and-copy-your-logs)
- [Updating](#updating)
- [Not yet checked on a real POD](#not-yet-checked-on-a-real-pod)
- [Credits and license](#credits-and-license)

The [user guide](docs/guide.md) has every screen and setting in more detail.

## What you need

| Part | What to use |
| --- | --- |
| Pi | A Raspberry Pi Zero 2 W (or 2 WH) fitted in the Argon POD. |
| Screen | The Argon POD 2.8" display module: a 320×240 touchscreen with four buttons, K1 to K4. |
| Hub (optional) | The POD USB hub module, to plug in a GPS, extra Wi-Fi adapters, nodes or an RTL-SDR stick. |
| GPS | A USB GPS that sends standard NMEA data. Nothing is logged until the GPS has a fix. |
| Card | A microSD card of 8 GB or more. |

The POD has no buzzer, so alerts show on the screen without a sound. A USB sound card or speaker works if you want the tones.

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
7. Write the card, put it in the Pi and switch the POD on. The first start takes a few minutes and the Pi may restart once. Then the menu appears.

**Prefer a file?** The [latest release](https://github.com/valleytechsolutions/ARGONs-Quartermaster/releases/latest) has the image itself, `argons-quartermaster-<version>-argon-pod.img.xz`. Write it with **Use custom** in Imager or with balenaEtcher, without unpacking it. A card written this way starts with the default login and no Wi-Fi network.

**Already set up the POD with Argon's own script?** Use a fresh card. This image sets up the screen, touch and buttons itself and turns Argon's `argonpodd` service off, so the two never fight over the buttons.

## Controls

The four buttons sit in a row. From left to right:

| Button | What it does |
| --- | --- |
| **K1** (far left) | Move left on the menu, or up in a list. Hold it to keep moving. |
| **K2** | **Back**. Press it twice quickly, or hold it, to jump straight to the menu. |
| **K3** | **OK**: open, choose or confirm. Hold it for **More**, the list of everything else the screen can do. |
| **K4** (far right) | Move right on the menu, or down in a list. Hold it to keep moving. |

**Touch.** Tap an icon on the menu to open it. Every other screen has a row of five thumb-sized pads along the bottom:

| Pad | What it does |
| --- | --- |
| **‹** (left) | Back. Hold it to go straight to the menu. |
| **▲** and **▼** | Move up and down. Hold to keep moving. |
| **OK** | Open, choose or confirm. The small word under it says what it does on this screen. |
| **•••** More | The list of everything else the screen can do, such as **Filter**, **Alerts**, **Upload now** or **Delete**. |

You can also tap a line in a list to choose it, then tap it again to open it, and tap an alert to hide it. In a question such as "Stop the wardrive?", tap an answer to pick it and tap it again to confirm.

**On the menu**, hold your finger on the screen, or hold **K3**, for **More**: **Start wardrive**, **Calibrate touch** and **Shut down**.

**Typing.** A text box, such as a WiGLE key, opens a keyboard that fills the screen. **ABC** switches to capitals, then **#+=** to symbols, **⌫** deletes and **OK** saves. The buttons work there too: K1 and K4 move, K3 types the key, K2 cancels.

**A USB keyboard** plugged into the hub works as well, with the same keys as on the CardputerZero.

The touchscreen is resistive: a fingernail or a stylus works best.

## Screens

Quartermaster drew these pictures itself with sample data, at twice the size of the screen. They are not photos.

| | |
| --- | --- |
| <img src="docs/screens/menu.png" width="320" alt="The menu"><br>**The menu.** Tap an icon. The top line names the chosen one, here how many radios will scan. | <img src="docs/screens/wardrive.png" width="320" alt="A wardrive"><br>**Wardrive.** Live counts, the bands in use and the strongest networks and devices. |
| <img src="docs/screens/more.png" width="320" alt="The More list"><br>**More.** Everything else a screen can do, here the filter and the alert controls. | <img src="docs/screens/stop.png" width="320" alt="Stop the wardrive?"><br>**Stop.** OK on the wardrive asks first. The log is saved and uploaded to your sites. |
| <img src="docs/screens/alert.png" width="320" alt="A Drive Alert"><br>**Drive Alerts.** A Flock camera nearby. Tap the alert to hide it. | <img src="docs/screens/recon.png" width="320" alt="Recon"><br>**Recon.** Surveillance gear around you, sorted by threat. |
| <img src="docs/screens/hardware.png" width="320" alt="Hardware"><br>**Hardware.** GPS, Wi-Fi, Bluetooth, nodes and the RTL-SDR, all found by themselves. | <img src="docs/screens/logs.png" width="320" alt="Logs"><br>**Logs.** Saved drives, ready to upload again or delete. |
| <img src="docs/screens/keys.png" width="320" alt="Keys"><br>**Keys.** WiGLE and the other upload sites. | <img src="docs/screens/keyboard.png" width="320" alt="The keyboard"><br>**Typing a key** on the full-screen keyboard. Keys show as dots. |
| <img src="docs/screens/settings-screen.png" width="320" alt="Settings"><br>**Settings**, with the POD's own screen settings. | <img src="docs/screens/calibrate.png" width="320" alt="Calibrate touch"><br>**Calibrate touch.** Tap the centre of four crosses. |

## Settings for the POD

Open **Settings** and go to **SCREEN**:

- **Screen way up**: choose **Upside down** if the POD is held the other way up. The picture, the touch and the buttons all turn round, so K1 stays your left button.
- **Screen colours**: choose **Swap red and blue** if red things show blue on your screen.
- **Calibrate touch**: tap the centre of four crosses so that taps land where you touch. It is saved for the next start. **Back** cancels and keeps the old one.

## Log in and copy your logs

You log in over your network with SSH. On Windows, PuTTY works: connect to `quartermaster.local`, port 22. The default login is `pi` with password `pi`.

**Change the password right away**: log in, type `passwd` and follow the prompts. The Pi reminds you at each login until you do.

Your drives are in `~/quartermaster/logs`, Recon and Drive Alert logs in `~/quartermaster/recon` and aircraft captures in `~/quartermaster/aircraft`. The easiest way to get them onto your phone or computer is the setup page: open **Keys**, choose **Set up from a phone or PC** and tap a log on the page. On a Windows PC, [WinSCP](https://winscp.net/) with the same name and login copies whole folders. Most people never need this, because Quartermaster uploads to WiGLE and your other sites by itself once you add your keys under **Keys**.

**Shutting down.** On the menu, hold **K3** (or hold your finger on the screen), choose **Shut down** and confirm. Wait a few seconds for the screen to go dark, then unplug the power.

## Updating

In **Settings**, **Check for updates** asks GitHub whether a newer version is out. Nothing updates by itself. To update, flash the newest image (copy your logs first, because flashing erases the card). Or, logged in to the Pi, install the new package from the release:

```sh
wget https://github.com/valleytechsolutions/ARGONs-Quartermaster/releases/latest/download/SHA256SUMS
wget https://github.com/valleytechsolutions/ARGONs-Quartermaster/releases/download/v1.3.0/argons-quartermaster_1.3.0_all.deb
sha256sum --check --ignore-missing SHA256SUMS && sudo apt install ./argons-quartermaster_1.3.0_all.deb && sudo reboot
```

Put the new version number in place of `1.3.0`.

## Not yet checked on a real POD

Everything was built from the Argon POD's own screen and touch set-up and tested in software and in an emulated Pi, but not yet on a real POD. If any of these is off on yours, the fix is in **Settings**:

| What | If it is wrong |
| --- | --- |
| The picture is the right way round | **Screen way up** |
| Red shows as red | **Screen colours** |
| Taps land where you touch | **Calibrate touch** |
| K1 is the far-left button | **Screen way up** also swaps the button order |

Please report anything else in [Issues](https://github.com/valleytechsolutions/ARGONs-Quartermaster/issues).

## Credits and license

ARGON's Quartermaster is by Valleytech Custom Solutions (Your Pal Kal), built on Quartermaster for the CardputerZero and the DIY Raspberry Pi version. Deep scan's deauth, 5 GHz and evil-twin logic comes from SquachWatch-CYD by Talking Sasquach (GPL-3.0). The Flock probe tiers and signature come from flock-you by colonelpanichacks (MIT), with community research by @NitekryDPaul and DeFlockJoplin. The Argon POD and its name belong to Argon Forty. This project is not made by Argon Forty.

License: [GPL-3.0](LICENSE). See the [changelog](CHANGELOG.md) for what changed in each version.
