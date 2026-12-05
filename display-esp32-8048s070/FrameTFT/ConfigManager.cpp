#include "ConfigManager.h"
#include <SD.h>

AppConfig config;

bool loadConfigSD()
{
  File file = SD.open("/config.ini", FILE_READ);

  if (!file) {
    Serial.println("[CONFIG] Keine config.ini - Defaultwerte");
    return false;
  }

  Serial.println("[CONFIG] Lese SD-Konfiguration");

  while (file.available()) {

    String line = file.readStringUntil('\n');
    line.trim();

    if (line.isEmpty() || line.startsWith("#"))
      continue;

    int pos = line.indexOf('=');
    if (pos < 0) continue;

    String key = line.substring(0, pos);
    String value = line.substring(pos + 1);

    key.trim();
    value.trim();

    // Optionale Anführungszeichen entfernen
    if (value.length() >= 2 &&
       value.startsWith("\"") &&
       value.endsWith("\"")) {

       value = value.substring(1, value.length() - 1);
       }

    if (key == "WIFI_SSID")
      config.wifiSSID = value;

    else if (key == "WIFI_PASS")
      config.wifiPASS = value;

    else if (key == "FRAME_HOST")
      config.frameHost = value;

    else if (key == "FRAME_PORT") {
      int port = value.toInt();
      if (port >= 1 && port <= 65535)
        config.framePort = port;
    }


  }

  file.close();

  Serial.println("[CONFIG] Konfiguration geladen");
  Serial.println("[CONFIG] WLAN: " + config.wifiSSID);
  Serial.println("[CONFIG] Frame: " + config.frameHost);

  return true;
}