# Bird watcher

The fugleramme bird page on a small colour display, set up for a
window. A Raspberry Pi 4 (4 GB) runs BirdNET-Go and fugleramme; the
only screen is a Waveshare ESP32-S3 8048S070 (800x480, touch, SD)
next to the window. No Inky panel, no MQTT, no middleman: the ESP32
pulls the page over HTTP.

`pi-deployment-helper.md` in this folder holds the Pi's deployment
facts a fresh setup is not told, and `HACKING.md` is the build and
maintenance notes for whoever changes it.

## How it works

- The Pi listens with a USB mic (a Logitech C920). BirdNET-Go
  classifies, fugleramme renders the collage and serves it at
  `http://<pi>:8080/collage.png` - 1152x720, the kiosk's 16:10 shape
  at 720p - with ETag and 304 support.
- The ESP32 fetches that URL every 30 s, sending the stored ETag.
  A 304 means nothing changed and the glass keeps its picture. A 200
  is written to the SD card as `/collage.png`, decoded, rescaled
  1152 -> 800 and drawn at y = -10, which crops the page's 10 px
  paper margin top and bottom.
- During an outage the display simply keeps the last picture and
  retries forever. Nothing needs restarting after the Pi comes back.
- BirdNET-Go's own UI is on the Pi at `:8090`. Detections, history
  and statistics live there, not in fugleramme.

## Installing the Pi

1. Flash Raspberry Pi OS Lite 64-bit with Raspberry Pi Imager:
   hostname `bird-watcher`, SSH enabled, Wi-Fi configured. The
   hostname matters, the ESP32 resolves the Pi by name.
2. Install fugleramme by hand:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/arnegiacomo/fugleramme/main/install.sh | bash
   ```

   The prompts, in order:
   - "Do you have BirdNET-Go installed?" - 1, install it here,
     alongside the frame (the installer brings its own container).
   - Ports 8080 and 8090 - defaults, Enter.
   - "install ... ?" for each missing dependency - yes.
   - "continue installation without a USB mic?" - plug the C920 in
     before running the script; this should not appear.
   - "enable USB gadget mode?" - no, as always here.
   - "reboot now?" - yes; SPI/I2C and the group changes need it,
     and BirdNET-Go listens again on its own after the reboot.

   See the repo's `docs/install.md` for the details.
3. BirdNET-Go (`:8090`) settings:
   - Attach the mic: a fresh container starts with no audio source.
     The device's stable id comes from
     `GET /api/v2/system/audio/devices` (`stableId` field); see
     `pi-deployment-helper.md` for the PATCH.
   - Species language German (`locale: de`).
   - Location close to Kiel - latitude 54.356, longitude 10.084:
     the range filter's species list is computed from it.
4. Frame admin (`:8080`) settings that matter for this display:
   - Aspect 16:10, Resolution 720p - the 1152x720 page.
   - Names: German primary, scientific secondary.
   - Species limit around 12: the panel shows the page at 0.69x, so
     fewer, larger birds keep the labels readable.
   - The owner's look: spotlight on, layout voids, ranking rarest,
     lookback all time, label size xlarge, style classic.
5. Router (FRITZ!Box): a static lease for the Pi and its name
   `bird-watcher.fritz.box`. The ESP32 resolves the name, so no
   address is ever filled into the sketch.
6. Swapping the Pi board changes its MAC, and with it the lease:
   re-point the lease in the FRITZ!Box or the display loses the Pi.

## Installing the ESP32

The sketch lives in `FrameTFT/` here. `sd-card/Doku/MQTT2TFT/` (in
the fugleramme checkout, gitignored there) is the older MQTT
reference and stays untouched.

1. SD card, FAT32:
   - `config.ini` with `WIFI_SSID`, `WIFI_PASS`, `FRAME_HOST`
     (`bird-watcher.fritz.box`) and `FRAME_PORT` (8080). The card is
     the config source; the sketch reads it at every boot.
   - `background.png` (optional start image) and
     `icons/screenshot.png`, `icons/screenshot2.png` for the touch
     button that saves a `/screenshot.bmp` for debugging.
2. Workstation tooling: `arduino-cli`, core `esp32:esp32`, libraries
   `GFX Library for Arduino` and `PNGdec`. The PNGdec buffer needs
   the one-line patch described in `HACKING.md`.
3. Build and flash (the board shows up as `/dev/ttyUSB0`):

   ```bash
   arduino-cli compile --fqbn "esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,CDCOnBoot=default" display-esp32-8048s070/FrameTFT
   arduino-cli upload  -p /dev/ttyUSB0 --fqbn "esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,CDCOnBoot=default" display-esp32-8048s070/FrameTFT
   arduino-cli monitor -p /dev/ttyUSB0 -c 115200
   ```

4. After the upload the board does not restart by itself: pulse
   DTR/RTS (or power-cycle it) or it keeps running the old app.
5. On the monitor you should see the hardware checks, the WiFi
   join, one `200` fetch and then `304`s every 30 s.

## Running it

- **Remove a false detection** (a bird played from a phone, say):
  find its id with `GET http://<pi>:8090/api/v2/detections/recent`,
  take the `csrf` cookie from any BirdNET-Go response, then
  `DELETE http://<pi>:8090/api/v2/detections/<id>` with that cookie
  and an `X-CSRF-Token` header carrying the same value. A 204 means
  it is gone, and the page drops the bird on its next render.
- **Check the Pi's health** over ssh:

  ```bash
  ssh bird-watcher.fritz.box
  vcgencmd measure_temp     # under ~70 C is comfortable
  vcgencmd get_throttled    # 0x0 means no throttling, no undervoltage
  ```

  birdnet-go sitting at 100 % of a core for long stretches means the
  classifier falls behind real time on the Pi 4; the fix is the
  smaller model in BirdNET-Go's settings.
- **The display needs nothing.** It retries forever, and after a
  power cut its first fetch is always a fresh page (the ETag lives
  only in its RAM).