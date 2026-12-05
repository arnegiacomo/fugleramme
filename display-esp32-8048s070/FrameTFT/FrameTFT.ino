#include <WiFi.h>
#include <HTTPClient.h>
#include "DisplayManager.h"
#include "SystemTools.h"
#include "ImageButton.h"

#include "ConfigManager.h"


String mac;
int dy;
char szTemp[300];

const unsigned long FETCH_INTERVAL_MS = 30000;

// ETag der letzten 200-Antwort; als If-None-Match zurueckgesendet.
String etag;
unsigned long lastFetch = 0;

//---------------------------------

ImageButton SreenshotButton(
  700,                         // X
  50,                          // Y
  70,                          // Touchbreite
  70,                          // Touchhoehe
  "/icons/screenshot.png",
  "/icons/screenshot2.png",
  false                        // Startzustand AUS
);


//----------------------------------------------------
void setup()
{
  Serial.begin(115200);
  delay(1500);

  Serial.println(__TIME__);
  Serial.println(__DATE__);
  Serial.println(__FILE__);

  System.printHeader();

  if (!System.preCheck())
  {
    //return;
  }

  if (!Display.begin())
  {
    return;
  }

  if (!System.postCheck(Display))
  {
    Display.backlight(10);
  }

  Display.clear();

  if (!Display.showPNG("/background.png", 0, 0))
  {
    Display.backlight(100);
  }

  SreenshotButton.draw();

  Serial.println("ImageButton bereit");
  dy = 22;
  Display.drawText(0 , dy, __DATE__, TFT_GREEN);

  if ( loadConfigSD() == false)  // lade konfiguration, WLAN, Frame-Host, ...
     {
     Display.drawText(400 , dy*2,"no SD-Card - use default",TFT_RED);
     }

  snprintf(szTemp,sizeof(szTemp),"SSID: %s",config.wifiSSID.c_str());
  Display.drawText(0 , dy*2,szTemp,TFT_GREEN);

  if (config.wifiPASS == "DefaultPasswort")
     {
     Display.drawText(0 , dy*3,"passwort missing - STOP WORKING !!!",TFT_RED);
     delay(5000);
     while(1);
     }

  snprintf(szTemp,sizeof(szTemp),"Frame: %s:%d",config.frameHost.c_str(),config.framePort);
  Display.drawText(0 , dy*4,szTemp,TFT_GREEN);

  if (setup_wifi() == WL_CONNECTED)
     Display.drawText(0 , dy*5,"wifi connected",TFT_GREEN);
  else
     Display.drawText(0 , dy*5,"no wifi",TFT_RED);

  lastFetch = millis();
  fetchCollage();

  Serial.printf("Heap frei: %u\n", ESP.getFreeHeap());
  Serial.printf("PSRAM frei: %u\n", ESP.getFreePsram());

  delay(2000);
  Display.backlight(100);
}
//----------------------------------------------------------
int setup_wifi() {

  delay(10);
  // We start by connecting to a WiFi network
  Serial.println();
  Serial.print("Connecting to ");
  Serial.println(config.wifiSSID.c_str());
  Serial.flush();

  WiFi.begin(
  config.wifiSSID.c_str(),
  config.wifiPASS.c_str()
   );

  int i;
  i=0;
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    i++;
    Serial.print(".");
    if ( i> 20) break;    // nach 10s timeout
  }

  if (WiFi.status() == WL_CONNECTED)
     {
     Serial.println("");
     Serial.println("WiFi connected");
     Serial.println("IP address: ");
     Serial.println(WiFi.localIP());
     Serial.flush();

     snprintf(szTemp,sizeof(szTemp),"IP: %s",WiFi.localIP().toString().c_str());
     Display.drawText(0 , dy*6,szTemp,TFT_GREEN);

     // MAC-Adresse auslesen
     mac = WiFi.macAddress();
     Serial.print("MAC: ");
     Serial.println(mac);
     }

  Serial.flush();

  return(WiFi.status());
}

//-----------------------------------------------------------------------
// Hole /collage.png vom Pi. Bei 304 bleibt das Bild auf dem Glas.

bool fetchCollage()
{
  HTTPClient http;
  static const char* headerKeys[] = {"ETag"};
  http.collectHeaders(headerKeys, 1);

  String url = String("http://") + config.frameHost
             + ":" + config.framePort + "/collage.png";

  if (!http.begin(url))
  {
    Serial.println("[FRAME] begin fehlgeschlagen (dns/connect?)");
    http.end();
    return false;
  }

  if (etag.length())
    http.addHeader("If-None-Match", etag);

  Serial.printf("[FRAME] GET %s (etag %s)\n", url.c_str(), etag.length() ? "gesetzt" : "leer");
  Serial.flush();

  int code = http.GET();
  Serial.printf("[FRAME] GET zurueck: code=%d\n", code);
  Serial.flush();

  if (code == 304)
  {
    Serial.println("[FRAME] 304 - unveraendert");
    http.end();
    return true;
  }

  if (code != 200)
  {
    Serial.printf("[FRAME] GET code=%d\n", code);
    http.end();
    return false;
  }

  etag = http.header("ETag");

  File file = SD.open("/collage.png", FILE_WRITE);
  if (!file)
  {
    Serial.println("[FRAME] /collage.png nicht oeffenbar");
    http.end();
    return false;
  }

  NetworkClient* in = http.getStreamPtr();
  uint8_t buf[2048];
  long remaining = http.getSize();
  long total = 0;

  while (remaining > 0)
  {
    while (!in->available() && remaining > 0)
      delay(1);

    int n = in->read(buf, (remaining < (long)sizeof(buf)) ? remaining : (long)sizeof(buf));
    if (n <= 0)
      break;

    file.write(buf, n);
    total += n;
    remaining -= n;
  }

  file.close();
  http.end();

  Serial.printf("[FRAME] gespeichert: %ld Bytes, etag '%s'\n", total, etag.c_str());

  if (!Display.showPNG("/collage.png", 0, -10))
  {
    Serial.println("[FRAME] PNG konnte nicht angezeigt werden");
    return false;
  }

  return true;
}

//-------------------------------------------------------------------

void loop()
{
#if DISPLAY_USE_TOUCH
  uint16_t x = 0;
  uint16_t y = 0;

  if (Display.wasPressed(x, y))
  {
    if (SreenshotButton.handleTouch(x, y))
    {
      Serial.printf("Screenshoot ist jetzt: %s\n", SreenshotButton.getState() ? "EIN" : "AUS" );
      Display.showPNGAlpha("/icons/screenshot2.png", 700, 50);
      Display.saveScreenshotToSD("/screenshot.bmp");
      Display.showPNGAlpha("/icons/screenshot.png", 700, 50);
    }
  }
#endif

  if (millis() - lastFetch >= FETCH_INTERVAL_MS)
  {
    lastFetch = millis();
    fetchCollage();
  }

  delay(10);
}