#pragma once

#include <Arduino.h>

struct AppConfig {
  String wifiSSID   = "DefaultWLAN";
  String wifiPASS   = "DefaultPasswort";

  String frameHost  = "bird-watcher.fritz.box";
  uint16_t framePort = 8080;
};

extern AppConfig config;

bool loadConfigSD();