# Wi-Fi setup

Covers `wifi.py`, `render/setup.py` and `web/portal.py` (#308). All three import nothing else from the package, so `examples/inky` can carry copies.

## What the hardware allows (tested on a Pi 5, Raspberry Pi OS trixie, NetworkManager 1.52)

- **One mode at a time.** Hosting a hotspot while joined to a network crashes the BCM43455 firmware (raspberrypi/linux#7092), so a join drops the hotspot first and a failed one reopens it.
- **Scanning works with the hotspot up.** A connected phone loses 0-4.5 s of traffic per scan and stays on; about one scan in three comes back empty. `Setup._open` still scans before raising, which is cheaper and always full; `_retry` scans with it up.
- **No OWE.** `key-mgmt owe` makes `nmcli` report success and the radio come up plain open, with wpa_supplicant rejecting the key management in the journal. Never trust a successful `nmcli connection up` to mean the security you asked for. WPA2 (`wpa-psk`) needs no PMF tuning.
- **NetworkManager never leaves an active hotspot for a saved network that comes back**, so the app drops it (`_retry`). After a failed join it falls back to a saved network in range within seconds, which is why `_join` reopens the hotspot at once.
- Wi-Fi is rfkill-blocked until a country is set; Imager sets one. Imager's networks are netplan-generated on trixie: change them with `nmcli`, never `/etc/netplan`.

## Where it runs

- On the Pi's own service, with or without a panel or a screen (`service._wifi_setup`): a phone lists the hotspot by name.
- While the hotspot is up, the panel shows the setup screen in 1-bit. On a frame that is offline the kiosk page shows it too, as see-through greyscale ink on the kiosk's paper, for an HDMI screen on the Pi or a computer over USB. On one that is online the kiosk keeps the birds; `server._setup_shown` asks on each request, so it follows a cable or a join. Holding A is the only way to open it by hand.

## Captive portal

- iOS opens the portal by itself once every name resolves to the frame and port 80 reaches the frame's port: the `dnsmasq-shared.d` file and the `nft` redirect in `Nmcli.open`. Android is untested; DHCP option 114 is sent for it and changes nothing on iOS.
- `dnsmasq-shared.d` is read by every shared connection's dnsmasq, and the USB gadget's (`rpi-usb-gadget`) is one. The file holds anything only while the hotspot is up, and dnsmasq reads it at start, so an already running gadget is untouched.
- While the hotspot is up, a client in `wifi.SUBNET` only ever gets the portal (`server._on_hotspot`), never the admin or the kiosk, whatever path it asks for.
- The hotspot's state gates that, not the subnet alone: Kubernetes' default pod CIDR is also 10.42.0.0/24, so a reverse proxy there would otherwise keep getting the portal.

## Root

- Changes and scans go through `sudo -n`; the checks that repeat run plain (`Nmcli._look`), as each sudo call leaves two lines in the journal. Raspberry Pi OS images from 2026-04-13 give the first user no passwordless sudo, so `install.sh` writes a narrow rule (`ensure_sudoers`) naming the commands `Nmcli` runs through sudo. A new one of those needs a line there, and a frame already installed only gets it by re-running the install. `Nmcli.allowed` asks `sudo -l` for `nmcli`, `nft -f -` and `tee` only, and a no turns the whole setup off. Leave a new command out of it, or every frame that has not re-run the install loses the setup.
- "Online" is a default route (`Nmcli.online`), not a device NetworkManager calls connected. The USB gadget's shared profile stays "connected" with no cable plugged in, so counting devices would keep every frame with gadget mode "online" and the hotspot shut. The gadget counts once a computer shares its connection over it, which gives a default route.

## Defaults

- `wifi_setup` is on for updated frames too, against the usual rule that a release reproduces the previous one's behaviour: it only acts on a frame with no network. A frame offline on purpose with a local BirdNET-Go showed birds before and shows the setup screen now, after `GRACE` with a saved network and at once without one, until the switch is turned off. Accepted for the Inky and HDMI alike.
