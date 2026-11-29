# ARGON's Quartermaster user guide

This guide is for ARGON's Quartermaster on the Argon POD 2.8" display module with a Raspberry Pi Zero 2 W. The [README](https://github.com/valleytechsolutions/ARGONs-Quartermaster#readme) explains how to put it on an SD card.

A few words used everywhere here:

- **Wardrive:** a drive or walk where Quartermaster records the Wi-Fi networks and Bluetooth devices it hears, with their GPS positions.
- **Adapter:** a Wi-Fi radio. The Pi has one built in. You can plug in more on the hub.
- **Log:** the file a wardrive makes. Upload sites such as WiGLE read it.
- **GPS fix:** the moment your GPS knows where you are. Nothing is logged without one.

In this guide:

- [Controls](#controls)
- [The menu](#the-menu)
- [Wardrive](#wardrive)
- [Drive Alerts and Recon](#drive-alerts-and-recon)
- [Logs and uploads](#logs-and-uploads)
- [Keys](#keys)
- [Hardware](#hardware)
- [Settings](#settings)
- [Shutting down](#shutting-down)
- [Logging in](#logging-in)
- [Troubleshooting](#troubleshooting)

## Controls

![The POD with its four buttons, K1 Left, K2 Back, K3 OK and K4 Right](screens/pod.png)

| Button | Press | Hold |
| --- | --- | --- |
| **K1** (far left) | Left on the menu, up in a list | Keeps moving |
| **K2** | Back | Straight to the menu. Two quick presses do the same. |
| **K3** | OK: open, choose or confirm | **More**: what else the screen can do |
| **K4** (far right) | Right on the menu, down in a list | Keeps moving |

The line along the bottom of each screen says what **K3** and **K2** do there. **Hold K3 More** shows when the screen has more to offer. Nothing else is drawn on the screen for the buttons, so every screen uses the full 320×240.

**Touch.** Tap an icon on the menu to open it. On other screens, tap a line to choose it and tap it again to open it. Tap an alert to hide it. In a question, tap an answer to pick it and tap it again to confirm. Hold a finger anywhere on the screen for **More**.

The screen is resistive, so it reacts to pressure: a fingernail or a stylus works best. If taps land in the wrong place, use **Calibrate touch** (see [Settings](#settings)).

**More.** Many screens can do more than move and choose, such as **Filter**, **Alerts**, **Upload now**, **Test keys** or **Delete**. Hold **K3**, or hold a finger on the screen, to see the list for the screen you are on. Move with **K1** and **K4**, choose with **K3**, or tap a line. **K2** closes the list. While an alert shows, the list also has **Dismiss alert**, and during a wardrive **Quiet 10 min**.

**Typing.** A text box opens a keyboard that fills the screen. **ABC** switches to capitals, **#+=** to numbers and symbols, **⌫** deletes and **OK** saves. With the buttons, K1 and K4 move along the keys, K3 types and K2 cancels. Upload keys show as dots while you type.

**A USB keyboard** on the hub works too, with the same keys as Quartermaster on the CardputerZero: the arrow keys move, **Enter** is OK, **Esc** goes back. Plug it in before switching on.

![The full-screen keyboard](screens/keyboard.png)

## The menu

![The menu](screens/menu.png)

Eight icons, in two rows: **Wardrive**, **Recon**, **Logs**, **Uploads**, **Hardware**, **Settings**, **Keys** and **About**. Tap one to open it, or move with **K1** and **K4** and press **K3**. The top line names the chosen icon and what it is doing, such as how many radios will scan or how long the wardrive has run.

Hold your finger on the menu, or hold **K3**, for **More**: **Start wardrive** (or **Stop wardrive**), **Calibrate touch** and **Shut down**. **Back** never closes the app from the menu.

## Wardrive

![A wardrive](screens/wardrive.png)

Open **Wardrive** to start. Every Wi-Fi adapter scans at once, with Bluetooth beside them. The big numbers are the Wi-Fi networks and Bluetooth devices heard, and the rows logged. The coloured tags show each band and how many networks it found. Below them are the strongest networks and devices right now.

Rows are logged only while the GPS has a fix, so WiGLE accepts every one. **GPS 14** at the top right means 14 satellites. **More** has the **Filter** (all, Wi-Fi, Bluetooth, 5 GHz and more) and **Alerts**.

![Stop the wardrive?](screens/stop.png)

To stop, press **OK**. Quartermaster asks first. **Stop + save** saves the log and sends it to your upload sites. **Stop, don't save** throws the drive away. **Cancel** keeps driving.

The wardrive keeps running when you go back to the menu. The Wardrive icon then shows the time.

## Drive Alerts and Recon

![A Drive Alert](screens/alert.png)

**Drive Alerts** warn you during a wardrive about cameras, trackers and other gear nearby, such as Flock cameras, Axon body cameras and Meta glasses. The alert shows over the wardrive. Tap it to hide it. **More** has **Dismiss alert** and **Quiet 10 min**. The POD has no buzzer, so alerts are silent unless a USB sound card is plugged in.

![Recon](screens/recon.png)

**Recon** looks only for that kind of gear and lists what it finds, sorted by threat, without making a wardrive log. Open it from the menu and choose **Start recon** under **More**. Open a line to see its details and a signal finder that helps you walk towards it.

**Settings** has **Alert from**, which decides how sure Quartermaster must be before it alerts, and **Watch list**, to turn each kind of alert on or off.

## Logs and uploads

![Logs](screens/logs.png)

**Logs** lists your saved drives. Open one to see it. **More** has **Upload again** and **Delete**.

With **Settings > Send logs** on **Automatic** (the default), finished logs go to your upload sites whenever the Pi is online. **Uploads** shows how each site is doing and has **Upload now** and **Test keys** under **More**.

| Site | Wi-Fi and Bluetooth | Aircraft and mesh |
| --- | --- | --- |
| [WiGLE](https://wigle.net) | Yes | No |
| [WDGWars](https://wdgwars.pl) | Yes | Yes |
| [Wardrift](https://wardrift.net) | Yes | Yes |

## Keys

![Keys](screens/keys.png)

**Keys** holds your upload keys.

| Site | Where to find the key |
| --- | --- |
| WiGLE | Account page, then **Show My Token**. You need both the **API Name** and the **API Token**. |
| WDGWars | Profile, then **Generate API key**. |
| Wardrift | Dashboard, then **API Keys**. Create a key for a wardriving device. |

**From your phone or computer (easiest).** The Pi must be on your Wi-Fi (set it in Raspberry Pi Imager). Open **Keys** and choose the first line, **Set up from a phone or PC**. Scan the QR code with your phone, or type the address into a browser on the same network and enter the PIN shown on the POD. Paste your keys and press **Save keys**. The same page lets you download your logs, with no commands at all.

![Phone setup](screens/phone-setup.png)

**On the POD.** Choose a key and type it on the keyboard. Quartermaster checks it when you save it.

## Hardware

![Hardware](screens/hardware.png)

**Hardware** shows everything Quartermaster found by itself: the GPS, each Wi-Fi adapter and its bands, Bluetooth, Quartermaster nodes, a Biscuit node and an RTL-SDR stick for aircraft. Move through the cards with **▲** and **▼**. Plug things in through the POD's USB hub. A Zero 2 W's own Wi-Fi covers 2.4 GHz; add a USB adapter for 5 GHz or 6 GHz.

Radios draw power. If an adapter keeps dropping out, use a stronger power supply.

## Settings

![Settings](screens/settings.png)

Settings has the same choices as Quartermaster on the CardputerZero, such as **Send logs**, **Alert from**, **Watch list**, **Live list shows**, **Start wardrive on launch** and **Deep scan**. The line at the bottom explains the chosen setting. **OK** changes it.

Three settings under **SCREEN** are only on the POD:

![The POD's screen settings](screens/settings-screen.png)

| Setting | What it does |
| --- | --- |
| **Screen way up** | **Upside down** turns the picture, the touch and the buttons round, for a POD held the other way up. K1 stays your left button. |
| **Screen colours** | **Swap red and blue** only if the gold shows as blue. |
| **Calibrate touch** | Tap the centre of four crosses, one after another, so that taps land where you touch. It is kept for the next start. **K2** cancels and keeps the old one. |

![Calibrate touch](screens/calibrate.png)

**Check for updates** asks GitHub whether a newer version is out. Nothing is ever downloaded or installed by itself.

## Shutting down

On the menu, hold **K3** or hold your finger on the screen, choose **Shut down** and confirm. A running wardrive is saved first. Wait a few seconds for the screen to go dark, then unplug the power.

## Logging in

You only need this to change the password or copy files by hand. The Pi must be on your network.

- On Windows, use PuTTY: connect to `quartermaster.local` on port 22. If that name is not found, use the Pi's address from your router.
- The default login is `pi` with password `pi`. A user set in Raspberry Pi Imager replaces it.
- **Change the password right away**: type `passwd` and follow the prompts.
- Your drives are in `~/quartermaster/logs`, Recon and Drive Alert logs in `~/quartermaster/recon` and aircraft captures in `~/quartermaster/aircraft`. WinSCP copies them to a Windows PC with the same name and login.
- No Wi-Fi country set in Imager? Type `sudo raspi-config nonint do_wifi_country US`, with your two-letter country in place of `US`. Until then Wi-Fi keeps to the channels allowed everywhere.
- The app's own log: `sudo journalctl -b -u quartermaster@_quartermaster.service`.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| The screen stays white or black | Check that the POD display module is seated on all 40 pins. Give the first start a few minutes. |
| The picture is upside down | **Settings > Screen way up**. |
| Gold shows as blue | **Settings > Screen colours**. |
| Taps land in the wrong place | **Calibrate touch**, from **Settings** or from **More** on the menu. Press firmly with a fingernail. |
| Buttons do the wrong thing | If the right-hand button moves left, set **Screen way up**. Never run Argon's own `argonpodd` service beside this app. |
| No GPS | Check **Hardware**. The GPS must send NMEA on USB. Outdoors, a first fix can take a few minutes. |
| Nothing is logged | Rows are logged only with a GPS fix. |
| The Pi never shows up on the network | The Zero 2 W joins only 2.4 GHz networks. Write the card again with your 2.4 GHz network in Imager. |
