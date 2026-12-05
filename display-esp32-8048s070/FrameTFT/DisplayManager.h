#pragma once

#include <Arduino.h>
#include <Arduino_GFX_Library.h>
#include <SPI.h>
#include <SD.h>
#include <PNGdec.h>


#define TFT_BLACK       0x0000
#define TFT_NAVY        0x000F
#define TFT_DARKGREEN   0x03E0
#define TFT_DARKCYAN    0x03EF
#define TFT_MAROON      0x7800
#define TFT_PURPLE      0x780F
#define TFT_OLIVE       0x7BE0
#define TFT_LIGHTGREY   0xC618
#define TFT_DARKGREY    0x7BEF
#define TFT_BLUE        0x001F
#define TFT_GREEN       0x07E0
#define TFT_CYAN        0x07FF
#define TFT_RED         0xF800
#define TFT_MAGENTA     0xF81F
#define TFT_YELLOW      0xFFE0
#define TFT_WHITE       0xFFFF
#define TFT_ORANGE      0xFDA0
#define TFT_GREENYELLOW 0xB7E0
#define TFT_PINK        0xFE19




#ifndef DISPLAY_USE_TOUCH
#define DISPLAY_USE_TOUCH 1
#endif

#if DISPLAY_USE_TOUCH
#include <Wire.h>
#endif



class DisplayManager
{
public:
  DisplayManager();

  bool begin();
  bool initSD();

  void backlight(int on);
  void clear(uint16_t color = 0x0000);
  void drawLine(int x1, int y1, int x2, int y2, uint16_t color);
  void drawRect(int x, int y, int width, int height, uint16_t color);
  void fillRect(int x, int y, int width, int height, uint16_t color);
  void drawText(int x, int y, const char *text,
                uint16_t textColor = 0xFFFF,
                uint16_t backgroundColor = 0x0000,
                uint8_t size = 2);

  // Schnelle Darstellung ohne Transparenz.
  bool showPNG(const char *filename, int x = 0, int y = 0);

  // Transparente Pixel bleiben unverändert.
  // V1.5 unterstützt 8-Bit RGBA (PNG-Typ 6) und Gray+Alpha (Typ 4).
  // Alpha >= threshold wird gezeichnet; kleinere Werte werden übersprungen.
  bool showPNGAlpha(const char *filename, int x = 0, int y = 0,
                    uint8_t threshold = 128);

  int width() const;
  int height() const;
  bool saveScreenshotToSD(const char* filename);
  void nativeReadRow(int y, int w, uint16_t* buffer);
 
  void drawCircle(int16_t x, int16_t y, int16_t radius, uint16_t color);


#if DISPLAY_USE_TOUCH
  bool initTouch();
  bool getTouch(uint16_t &x, uint16_t &y);
  bool wasPressed(uint16_t &x, uint16_t &y);
#endif

private:
  static DisplayManager *instance;

  bool openAndDecodePNG(const char *filename, int x, int y, bool alphaMode,
                        uint8_t alphaThreshold);

  static void *pngOpenCallback(const char *filename, int32_t *size);
  static void pngCloseCallback(void *handle);
  static int32_t pngReadCallback(PNGFILE *handle, uint8_t *buffer, int32_t length);
  static int32_t pngSeekCallback(PNGFILE *handle, int32_t position);
  static int pngDrawCallback(PNGDRAW *draw);
  int drawPngLine(PNGDRAW *draw);
  void scaleLine(uint16_t *dst, const uint16_t *src, int srcW) const;
  uint8_t alphaAt(const PNGDRAW *draw, int x) const;

  



#if DISPLAY_USE_TOUCH
  bool gt911Read(uint16_t reg, uint8_t *data, size_t length);
  bool gt911WriteByte(uint16_t reg, uint8_t value);
#endif

  static constexpr int LCD_WIDTH = 800;
  static constexpr int LCD_HEIGHT = 480;
  static constexpr int PIN_TFT_BL = 2;

  static constexpr int PIN_DE = 41;
  static constexpr int PIN_VSYNC = 40;
  static constexpr int PIN_HSYNC = 39;
  static constexpr int PIN_PCLK = 42;

  static constexpr int PIN_R0=14, PIN_R1=21, PIN_R2=47, PIN_R3=48, PIN_R4=45;
  static constexpr int PIN_G0=9, PIN_G1=46, PIN_G2=3, PIN_G3=8, PIN_G4=16, PIN_G5=1;
  static constexpr int PIN_B0=15, PIN_B1=7, PIN_B2=6, PIN_B3=5, PIN_B4=4;

  static constexpr int HSYNC_POLARITY=0, HSYNC_FRONT_PORCH=180,
                       HSYNC_PULSE_WIDTH=30, HSYNC_BACK_PORCH=16;
  static constexpr int VSYNC_POLARITY=0, VSYNC_FRONT_PORCH=12,
                       VSYNC_PULSE_WIDTH=13, VSYNC_BACK_PORCH=10;
  static constexpr int PCLK_ACTIVE_NEG=0;
  static constexpr int PCLK_FREQUENCY=16000000;
  //static constexpr int BOUNCE_BUFFER_SIZE_PX=4000;
  static constexpr int BOUNCE_BUFFER_SIZE_PX=16000;

  static constexpr int PIN_SD_CS=10, PIN_SD_MOSI=11,
                       PIN_SD_SCK=12, PIN_SD_MISO=13;
  static constexpr uint32_t SD_FREQUENCY=10000000;

#if DISPLAY_USE_TOUCH
  static constexpr int TOUCH_SDA=19, TOUCH_SCL=20,
                       TOUCH_INT=18, TOUCH_RST=38;
  static constexpr uint8_t GT911_ADDR=0x5D;
  static constexpr uint16_t GT911_REG_STATUS=0x814E;
  static constexpr uint16_t GT911_REG_POINTS=0x814F;
#endif

  Arduino_ESP32RGBPanel *_bus;
  Arduino_RGB_Display *_display;
  SPIClass _sdSPI;
  PNG _png;
  File _pngFile;
  // 1200 deckt die 1152 px breite Frame-Seite ab (PNG_MAX_BUFFERED_PIXELS passt mit).
  uint16_t _pngLineBuffer[1200];
  uint16_t _pngScaledBuffer[LCD_WIDTH];

  int _pngTargetX;
  int _pngTargetY;
  bool _pngAlphaMode;
  uint8_t _pngAlphaThreshold;

#if DISPLAY_USE_TOUCH
  bool _touchInitialized;
  bool _touchWasDown;
#endif
};

extern DisplayManager Display;
