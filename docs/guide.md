# ARGON's Quartermaster user guide

This guide covers ARGON's Quartermaster on the Argon POD 2.8" display module with a Raspberry Pi Zero 2 W. The [README](https://github.com/valleytechsolutions/ARGONs-Quartermaster#readme) explains how to put it on an SD card.

ARGON's Quartermaster is the same app as Quartermaster for the DIY Raspberry Pi builds: the same wardriving, alerts, Recon, logs, uploads, radios and nodes. Only the screen and the controls are made for the POD.

A few words used in this guide:

- **Wardrive:** a drive or walk where Quartermaster records the Wi-Fi networks and Bluetooth devices it hears, with their GPS positions.
- **Adapter:** a Wi-Fi radio. The Pi has one built in. You can plug in more on the hub.
- **Log:** the file a wardrive makes. Upload sites such as WiGLE read it.
- **GPS fix:** the moment your GPS knows where you are. Nothing is logged without one.

In this guide:

- [Touch and buttons](#touch-and-buttons)
- [Home](#home)
- [Wardrive](#wardrive)
- [Drive Alerts and Recon](#drive-alerts-and-recon)
- [Logs and uploads](#logs-and-uploads)
- [Radio, Stats and Node](#radio-stats-and-node)
- [Hardware and USB](#hardware-and-usb)
- [Settings](#settings)
- [Updates](#updates)
- [Terminal](#terminal)
- [Shutting down](#shutting-down)
- [Logging in](#logging-in)
- [Troubleshooting](#troubleshooting)

## Touch and buttons

![The POD with its four buttons, K1 Up, K2 Back, K3 OK and K4 Down](screens/pod.png)

The whole screen is for the app. There are no on-screen controls.

**Touch:**

- **Tap** a tile, a line or a button to open or choose it. In Settings, the first tap picks a line and a second tap changes it.
- **‹** at the top left goes back.
- **⋯** at the top right opens **More**, the extra things the screen can do, such as **Filter**, **Alerts**, **Upload now** or **Delete**. Holding a finger on the screen opens it too.
- **Swipe** up or down to scroll a list. Swipe left or right to step between pages, such as the Stats pages.
- **Tap an alert** to hide it.

The screen is resistive, so it reacts to pressure: a fingernail or a stylus works best. If taps land in the wrong place, use **Calibrate touch**.

**Buttons:**

| Button | Press | Hold |
| --- | --- | --- |
| **K1** (far left) | Up, or the previous tile | Keeps moving |
| **K2** | Back | Straight to Home |
| **K3** | OK: open, choose or confirm | **More** |
| **K4** (far right) | Down, or the next tile | Keeps moving |

In a question such as **Stop the wardrive?**, K1 and K4 move between the answers and K3 picks one.

**Typing.** A text box opens a keyboard that fills the screen. **ABC** switches to capitals, **#+=** to numbers and symbols, **⌫** deletes and **OK** saves. With the buttons, K1 and K4 move along the keys, K3 types, hold K3 switches letters and symbols, and K2 cancels. Upload keys show as dots while you type.

![The full-screen keyboard](screens/keyboard.png)

**A USB keyboard** on the hub works too, and can be plugged in at any time: the arrow keys move, **Enter** is OK, **Esc** goes back and **Tab** opens More.

## Home

![Home](screens/menu.png)

Eight tiles: **Wardrive**, **Recon**, **Logs**, **Radio**, **Hardware**, **Settings**, **Stats** and **Node**. Tap one to open it. A word under a tile shows only when there is something to know, such as **GPS fix** or the time of a running wardrive. The dot at the top right is the GPS: green with a fix.

**More** on Home has **Settings**, **Calibrate touch** and **Shut down or restart**.

## Wardrive

![A wardrive](screens/wardrive.png)

Tap **Wardrive** to start. Every Wi-Fi adapter scans at once, with Bluetooth beside them. The big numbers are the Wi-Fi networks, the Bluetooth devices and the total found. Rows are logged only while the GPS has a fix, so WiGLE accepts every one.

**More** has the **Filter**, **Alerts** and the other wardrive actions.

![Stop the wardrive?](screens/stop.png)

To stop, press **K3** or choose **Stop** in More. **Stop + save** saves the log and sends it to your upload sites. **Stop, don't save** throws the drive away. **Cancel** keeps driving.

The wardrive keeps running when you go back to Home. The Wardrive tile then shows the time.

## Drive Alerts and Recon

![A Drive Alert during a wardrive](screens/alert.png)

**Drive Alerts** warn you during a wardrive about cameras, trackers and other gear nearby, such as Flock cameras, Axon body cameras and Meta glasses. Tap an alert to hide it. The POD has no speaker, so alerts are silent unless a USB sound card is plugged in.

![Recon, ready to start](screens/recon-ready.png)

**Recon** looks only for that kind of gear and lists what it finds, without making a wardrive log. Tap **Start Recon**.

![Recon](screens/recon.png)

Tap a line to see its details and the fox hunt that helps you walk towards it. **More** has **Stop Recon**, **Show all devices** and the sort order.

## Logs and uploads

![Logs](screens/logs.png)

**Logs** lists your saved drives. Tap one to see its report. **More** has **Upload again**, **Delete** and the upload status.

With **Settings > Send logs** on **Automatic** (the default), finished logs go to your upload sites whenever the Pi is online. Upload keys are under **Settings > Keys**:

| Site | Where to find the key |
| --- | --- |
| [WiGLE](https://wigle.net) | Account page, then **Show My Token**. You need both the **API Name** and the **API Token**. |
| [WDGWars](https://wdgwars.pl) | Profile, then **Generate API key**. |
| [Wardrift](https://wardrift.net) | Dashboard, then **API Keys**. Create a key for a wardriving device. |

The easiest way is **Set up from a phone or PC**, the first line of Keys: scan the QR code, enter the PIN shown on the POD, paste your keys and press **Save keys**. The same page lets you download your logs.

## Radio, Stats and Node

**Radio** has LoRa mesh (Meshtastic and MeshCore) with a USB LoRa stick, aircraft with an RTL-SDR stick, and listening to stations. **Stats** shows your totals and your upload sites' standings; swipe left or right for the next page. **Node** adds and updates Quartermaster ESP32 nodes and Biscuit nodes over USB.

## Hardware and USB

![Hardware](screens/hardware.png)

**Hardware** shows everything Quartermaster found by itself: the GPS, each Wi-Fi adapter and its bands, Bluetooth, nodes, LoRa sticks and RTL-SDR sticks. Plug things into the POD's USB hub at any time; they show up by themselves.

Every USB device that works with Quartermaster on the DIY Pi builds works here: the same Wi-Fi adapters (Realtek, MediaTek and Atheros, with their firmware already installed), USB GPS receivers, ESP32 and Biscuit nodes, USB LoRa sticks, RTL-SDR sticks, USB sound cards and USB keyboards. The Zero 2 W's own Wi-Fi covers 2.4 GHz only; add a USB adapter for 5 GHz or 6 GHz.

Radios draw power. If an adapter keeps dropping out, use a stronger power supply.

## Settings

![Settings](screens/settings.png)

Settings has the same choices as Quartermaster on the DIY Pi builds, such as **Send logs**, **Alerts**, **Watch list**, **Theme**, **Home Wi-Fi**, **Keys** and **Deep scan**. The line at the bottom explains the chosen setting.

The **ARGON POD** section is only on the POD:

![The POD's own settings](screens/settings-pod.png)

| Setting | What it does |
| --- | --- |
| **Screen way up** | **Upside down** turns the picture, the touch and the buttons round, for a POD held the other way up. |
| **Screen colors** | **Swap red and blue** only if the gold shows as blue. |
| **Calibrate touch** | Tap the center of four crosses, one after another, so that taps land where you touch. It is kept for the next start. **K2** cancels and keeps the old one. |
| **Terminal** | A Linux terminal on the POD. See [Terminal](#terminal). |
| **Shut down or restart** | Saves a running scan, then shuts down or restarts the Pi. |

![Calibrate touch](screens/calibrate.png)

## Updates

![Updates](screens/updates.png)

**Settings > Check for updates** asks GitHub whether a newer ARGON's Quartermaster is out. When one is, tap **Install update** and confirm. The POD must stay powered and online. Quartermaster downloads the new version from this project's GitHub releases, checks that the file is exactly the one published, installs it and restarts by itself, with your settings, keys and logs kept. Stop a wardrive or Recon first.

Nothing is downloaded or installed unless you ask.

## Terminal

**Settings > Terminal** opens a Linux terminal on the POD, for when you need one and have no computer. It logs in as the Pi's user (`pi` unless you set another one in Raspberry Pi Imager), so it asks for that user's password first.

Tap the keyboard symbol at the top right, or hold **K3**, to show or hide the on-screen keyboard. Its top row has **Esc**, **Tab**, **Ctrl**, the arrow keys and the symbols a shell needs most. A USB keyboard works too, including Ctrl. **K2** or **‹** closes the terminal and ends its session.

## Shutting down

Choose **Shut down or restart** in **More** on Home or in **Settings**, then confirm. A running wardrive is saved first. Wait for the screen to go dark, then unplug the power.

## Logging in

You only need this to change the password or copy files by hand. **Settings > Terminal** works for the first, without a computer.

- On Windows, use PuTTY: connect to `quartermaster.local` on port 22. If that name is not found, use the Pi's address from your router.
- The default login is `pi` with password `pi`. A user set in Raspberry Pi Imager replaces it.
- **Change the password right away**: type `passwd` and follow the prompts.
- Your drives are in `~/quartermaster/logs`, Recon and Drive Alert logs in `~/quartermaster/recon`, aircraft captures in `~/quartermaster/aircraft` and recordings in `~/quartermaster/listen`. WinSCP copies them to a Windows PC with the same name and login.
- No Wi-Fi country set in Imager? Type `sudo raspi-config nonint do_wifi_country US`, with your two-letter country in place of `US`. Until then Wi-Fi keeps to the channels allowed everywhere.
- The app's own log: `sudo journalctl -b -u quartermaster@_quartermaster.service`.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| The screen stays white or black | Check that the POD display module is seated on all 40 pins. Give the first start a few minutes. |
| The picture is upside down | **Settings > Screen way up**. |
| Gold shows as blue | **Settings > Screen colors**. |
| Taps land in the wrong place | **Calibrate touch**, from **Settings** or from **More** on Home. Press firmly with a fingernail. |
| Buttons do the wrong thing | Set **Screen way up** to match how you hold the POD. Never run Argon's own `argonpodd` service beside this app. |
| No GPS | Check **Hardware**. The GPS must send NMEA on USB. Outdoors, a first fix can take a few minutes. |
| Nothing is logged | Rows are logged only with a GPS fix. |
| The update could not start | Check that the POD is online, then try again. The Pi must have been set up from this project's image or package. |
| The Pi never shows up on the network | The Zero 2 W joins only 2.4 GHz networks. Write the card again with your 2.4 GHz network in Imager. |
