# Troubleshooting

Symptom to cause.

## curl says the certificate is not yet valid

```
curl: (60) SSL certificate problem: certificate is not yet valid
```

The Pi has no battery-backed clock, so on a fresh install its time might still
be behind the certificate's start date until it syncs over the network. Wait a
moment and run the same command again.

If it keeps failing, check the clock has caught up:

```bash
timedatectl          # System clock synchronized: yes
sudo timedatectl set-ntp true
```

## Installation stops partway

If the repository was successfully cloned but failed on setup:

```bash
~/fugleramme/install.sh
```

It reuses the checkout and skips setup that is already complete (idempotent).

## SSH over USB

**computer sees no USB device.** Check you're in the Pi's data port (see
[Install](install.md#4-usb-gadget-mode-optional)), and not through a hub.
Confirm the cable carries data by plugging a phone into it. Then on the Pi, over the network:

```bash
cat /sys/class/udc/*/state
```

`not attached` means the Pi never saw a host - on a Pi 5 that's almost always an
old bootloader, so run the EEPROM step in [Install](install.md#4-usb-gadget-mode-optional).
`configured` means the link is up and the problem is on the computer.

**Device shows up, but no gadget.** `sudo dmesg | grep -i gadget` should say
`bound driver g_ether`. If not, check for leftover manual `dtoverlay=dwc2` lines
in `/boot/firmware/config.txt` fighting the package - there should be one at most.

**Device shows up, SSH hangs.** Check your computer got an address on the link:
`ifconfig | grep 10.12.194`. Use `10.12.194.1`, not `<host>.local`, which
resolves to the Wi-Fi address. Disable any VPN - they tend to swallow local
subnets.

## apt can't resolve deb.debian.org

The Pi has no route out. The USB link only joins your computer and the Pi, so share
the computer's connection over it:

- **macOS**: System Settings → General → Sharing → Internet Sharing. Share from
  your active connection, to **Raspberry Pi USB Gadget**.
- **Windows**: enable ICS, per the
  [rpi-usb-gadget README](https://github.com/raspberrypi/rpi-usb-gadget?tab=readme-ov-file#windows-setup--troubleshooting-ics--rndis).

**SSH dies the moment sharing is enabled.** Its DHCP replaces `10.12.194.1` with
a leased address. Reconnect as `<host>.local`, or look up the lease your computer
handed out (macOS: `cat /var/db/dhcpd_leases`).

## Computer loses internet with the cable plugged in

The Pi hands out a default route over USB and the computer prefers it over Wi-Fi.
Demote the gadget interface in your computer's network service order, so Wi-Fi
comes first. On macOS, list every service with the gadget last:

```bash
sudo networksetup -ordernetworkservices "Wi-Fi" ... "Raspberry Pi USB Gadget"
```

SSH keeps working - `10.12.194.1` is a directly connected route.

## Checking the connection to BirdNET-Go

`fugleramme-check` tests that BirdNET-Go, or BirdWeather, returns everything the frame needs:

```bash
ssh <user>@<host>.local
cd ~/fugleramme
uv run fugleramme-check
```

Each line says `ok` or `FAIL`, what came back, and how long it took. It uses the
detector saved on the admin page. Add `--detector http://<host>:<port>`
(and `--password`), or a station's page or ID (several separated by commas), to try another without saving it. Put
`FUGLERAMME_LOG_LEVEL=DEBUG` in front to also see every request it makes.

In the container:

```bash
docker compose exec fugleramme fugleramme-check --config /data/settings.json
```

## Page is empty, or the detector is unreachable

Run the [check](#checking-the-connection-to-birdnet-go) first. If nothing
answers, check the address on the admin page's Detector tab -
**Test connection** says whether it is reachable, needs credentials, or is fine.
The password field is right below the address. For a BirdWeather station,
check the ID and that the station is public. If Fugleramme runs
BirdNET-Go for you, `docker ps` should show it. If it answers but finds no
birds, that's BirdNET-Go's side - open its own page and check the mic.

"Credentials rejected", but the password is right? If BirdNET-Go's base URL starts with `https://`, the frame needs the `https://` address too.

The frame holds its last page while the detector is away rather than wiping the
glass, so a short outage looks like nothing happening at all.

## Slow detector

If [`fugleramme-check`](#checking-the-connection-to-birdnet-go) says `did not answer within 30s`, BirdNET-Go is running, but slow to answer. This might mean a large database or a slow network. Try waiting longer:

```bash
FUGLERAMME_DETECTOR_TIMEOUT=60 uv run fugleramme-check
```

If that passes, try it on the frame:

```bash
sudo systemctl edit fugleramme-frame
```

```ini
[Service]
Environment=FUGLERAMME_DETECTOR_TIMEOUT=60
```

In the container:

```bash
docker compose exec -e FUGLERAMME_DETECTOR_TIMEOUT=60 fugleramme fugleramme-check --config /data/settings.json
```

If that passes, add it to the compose file and run `docker compose up -d`:

```yaml
    environment:
      FUGLERAMME_DETECTOR_TIMEOUT: 60
```

The setting is kept across updates.

For more detailed logs, set `FUGLERAMME_LOG_LEVEL=DEBUG` the same way. The frame
then logs each request to BirdNET-Go and how long it took.

## Only scientific/latin bird names are available

BirdNET-Go keeps its settings behind a password even when detections are public, and the species names come from those settings. Set the
password on the Detector tab. (OIDC not supported yet - turn on Basic Authentication in BirdNET-Go as well, and use that password)

## Locked out of the admin page

Set a new password in the settings file:

```bash
ssh <user>@<host>.local
nano ~/fugleramme/detector/data/settings.json   # "admin_password": "a-new-one"
```

The frame reads the file as you save it (no restart needed). Keep it valid
JSON: a broken file is ignored, and after a restart the admin page is open. (Fix it before you press a button on the frame or save on the admin page, since both replace the file)

In the container the file is `/data/settings.json` in the volume, so edit it
from inside:

```bash
docker compose exec fugleramme sed -i 's/"admin_password": "[^"]*"/"admin_password": "a-new-one"/' /data/settings.json
```

Changing `FUGLERAMME_ADMIN_PASSWORD` in the compose file does nothing once that
file exists. The variables only seed a setting the file doesn't carry yet, and a
saved file carries every one of them.
See [Settings from environment variables](container.md#settings-from-environment-variables).

## The admin page does not work on your own domain name

If you open the admin page at an address like `http://birds.example.com`, it needs a
password. Open it at `http://<ip address>:8080/admin` instead,
[turn on sign-in with a password](operations.md#enabling-authentication-for-the-admin-page),
and your own address should work again.

Without a password, a website you visit could pretend to be your frame's address and
change its settings.

You don't need a password if you use the IP address, the `.local` hostname, a common router hostname like `birds.lan`, or `https://`.

## "Too many attempts" on the login page

After five wrong passwords the frame refuses sign-ins from that address for
fifteen minutes. (Your own typos count too). Wait it out, or restart the frame:

```bash
ssh <user>@<host>.local
sudo systemctl restart fugleramme-frame
```

In the container, `docker compose restart fugleramme` does the same.

If you get blocked without typing anything wrong, someone else's guesses are
being counted against you. That usually happens behind a reverse proxy, where every
visitor has the proxy's address (same as you). Tick **The frame is behind a reverse proxy**
under [Security → Admin access](operations.md#behind-a-reverse-proxy).

## Frame won't start after an update

The detector (BirdNET-Go) keeps running, but the page is gone and
`journalctl -u fugleramme-frame -n 20` shows something like:

```
error: Failed to read metadata from: `.../fugleramme-<version>.dist-info`
  cause: EOF while parsing a value at line 1 column 0
```

A file in the Python environment was likely left empty during the update.
Try to rebuild the environment:

```bash
ssh <user>@<host>.local
cd ~/fugleramme
rm -rf .venv
uv sync --extra panel
sudo systemctl restart fugleramme-frame
```

If this happens to you, please open a [bug report](https://github.com/arnegiacomo/fugleramme/issues/new/choose) - the cause isn't known yet.

## Panel stays blank

```bash
journalctl -u fugleramme-frame -f
```

Look for `Inky panel initialised`. If it says not detected, check `ls /dev/spidev*`
and that your login picked up the `spi`, `i2c` and `gpio` groups (`id`) - the
first install needs a reboot. The kiosk on `:8080` works either way, so a
live web view with a blank panel points here.
