#pragma once

#include <Arduino.h>
#include "DisplayManager.h"

class ImageButton
{
public:
  ImageButton(
    int x,
    int y,
    int width,
    int height,
    const char *imageOff,
    const char *imageOn,
    bool initialState = false
  );

  bool draw();

  void setState(bool on, bool redraw = true);
  bool getState() const;
  void toggle(bool redraw = true);

  bool contains(uint16_t touchX, uint16_t touchY) const;
  bool handleTouch(uint16_t touchX, uint16_t touchY);

  void setEnabled(bool enabled);
  bool isEnabled() const;

private:
  int _x;
  int _y;
  int _width;
  int _height;

  const char *_imageOff;
  const char *_imageOn;

  bool _state;
  bool _enabled;
};
