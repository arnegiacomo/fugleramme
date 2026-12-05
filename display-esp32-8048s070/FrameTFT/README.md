# FrameTFT

The ESP32 side of the bird watcher: the sketch on the Waveshare
ESP32-S3 8048S070 (800x480 colour LCD, touch, SD, PSRAM) that shows
the fugleramme page from the Pi next to the window.

Every 30 s it fetches `http://FRAME_HOST:FRAME_PORT/collage.png`
with the stored ETag. A 304 keeps the picture on the glass; a 200 is
written to the SD card as `/collage.png`, decoded and drawn. During
an outage it retries forever, so nothing needs restarting after the
Pi comes back. No MQTT, no JPEGDEC, no base64.

## Hardware and toolchain

- ESP32-8048S070 V1.3, 800x480, SD over SPI. 2.4 GHz WiFi only.
- arduino-cli, no Arduino IDE, no PlatformIO. The verified
  combination: core `esp32:esp32@3.3.12`, `GFX Library
  for Arduino@1.7.0`, `PNGdec@1.1.6`.

## Build and flash

The board shows up as `/dev/ttyUSB0` (the account needs to be in
`dialout`):

```bash
arduino-cli compile --fqbn "esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,CDCOnBoot=default" display-esp32-8048s070/FrameTFT
arduino-cli upload  -p /dev/ttyUSB0 --fqbn "esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,CDCOnBoot=default" display-esp32-8048s070/FrameTFT
arduino-cli monitor -p /dev/ttyUSB0 -c 115200
```

After the upload the board does not restart by itself: the upload's
RTS reset does not reboot it, and it keeps running the old app. Pulse
DTR/RTS with pyserial or power-cycle it.

## The PNGdec patch

The installed PNGdec's buffer must cover the 1152 px wide page. In
`~/Arduino/libraries/PNGdec/src/PNGdec.h`:

```cpp
#define PNG_MAX_BUFFERED_PIXELS ((1152*4 + 1)*2)
```

Without it, wider PNGs fail with error 2.

## The SD card

- `/config.ini` - `WIFI_SSID`, `WIFI_PASS`, `FRAME_HOST`,
  `FRAME_PORT`. The card is the config source; the sketch reads it at
  every boot. `config.ini` in this folder is a placeholder copy.
- `/background.png` - start image, optional.
- `/icons/screenshot.png`, `/icons/screenshot2.png` - for the touch
  button that saves `/screenshot.bmp` for debugging.
- `/collage.png` - written by the sketch, the newest page.

## The picture

The page is 1152x720 (the kiosk's 16:10 shape at 720p), the screen
800x480. Each decoded line resamples linearly to 800 px and is drawn
at y = -10: the page's 10 px paper margin falls off top and bottom,
because the PNG callback skips lines outside the display. The
horizontal resample and the vertical row mapping share one factor -
see `../HACKING.md`, which also records the other traps that bit
during the build.