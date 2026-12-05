#pragma once
#include <Arduino.h>
#include "DisplayManager.h"
class SystemTools
{
public:
  void printHeader() const;
  bool preCheck() const;
  bool postCheck(DisplayManager &display);
  void printMemory() const;
private:
  void printResult(const char *name,bool ok,const char *okText="OK",const char *errorText="ERROR") const;
};
extern SystemTools System;
