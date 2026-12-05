#include "ImageButton.h"

ImageButton::ImageButton(
  int x,
  int y,
  int width,
  int height,
  const char *imageOff,
  const char *imageOn,
  bool initialState
)
  : _x(x),
    _y(y),
    _width(width),
    _height(height),
    _imageOff(imageOff),
    _imageOn(imageOn),
    _state(initialState),
    _enabled(true)
{
}

bool ImageButton::draw()
{
  const char *filename = _state ? _imageOn : _imageOff;

  if (filename == nullptr || filename[0] == '\0')
  {
    Serial.println("ImageButton: ungueltiger Dateiname");
    return false;
  }

  return Display.showPNGAlpha(filename, _x, _y);
}

void ImageButton::setState(bool on, bool redraw)
{
  if (_state == on)
  {
    return;
  }

  _state = on;

  if (redraw)
  {
    draw();
  }
}

bool ImageButton::getState() const
{
  return _state;
}

void ImageButton::toggle(bool redraw)
{
  _state = !_state;

  if (redraw)
  {
    draw();
  }
}

bool ImageButton::contains(uint16_t touchX, uint16_t touchY) const
{
  return
    touchX >= _x &&
    touchX < (_x + _width) &&
    touchY >= _y &&
    touchY < (_y + _height);
}

bool ImageButton::handleTouch(uint16_t touchX, uint16_t touchY)
{
  if (!_enabled || !contains(touchX, touchY))
  {
    return false;
  }

  toggle(true);
  return true;
}

void ImageButton::setEnabled(bool enabled)
{
  _enabled = enabled;
}

bool ImageButton::isEnabled() const
{
  return _enabled;
}
