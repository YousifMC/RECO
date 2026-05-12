#include "WiFi.h"
#include "esp_camera.h"
#include "HTTPClient.h"
#include "WiFiClient.h"

#define WIFI_SSID "A"
#define WIFI_PASSWORD "66666666"
#define SERVER_URL "http://127.0.0.1:5000"

#define PIR_PIN 13
#define FLASH_LED_PIN 4

// AI Thinker ESP32-CAM pin mapping
#define PWDN_GPIO_NUM 32
#define RESET_GPIO_NUM -1
#define XCLK_GPIO_NUM 0
#define SIOD_GPIO_NUM 26
#define SIOC_GPIO_NUM 27
#define Y9_GPIO_NUM 35
#define Y8_GPIO_NUM 34
#define Y7_GPIO_NUM 39
#define Y6_GPIO_NUM 36
#define Y5_GPIO_NUM 21
#define Y4_GPIO_NUM 19
#define Y3_GPIO_NUM 18
#define Y2_GPIO_NUM 5
#define VSYNC_GPIO_NUM 25
#define HREF_GPIO_NUM 23
#define PCLK_GPIO_NUM 22

WiFiClient wifiClient;
bool motionDetected = false;
unsigned long lastMotionMillis = 0;
const unsigned long motionCooldown = 5000;

void connectWiFi() {
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
  }
}

bool initCamera() {
  camera_config_t config;
  memset(&config, 0, sizeof(config));
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size = FRAMESIZE_SVGA;
  config.jpeg_quality = 10;
  config.fb_count = 1;

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    return false;
  }

  return true;
}

void sendImage(camera_fb_t *fb) {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
  }

  HTTPClient http;
  http.begin(wifiClient, SERVER_URL);
  http.addHeader("Content-Type", "image/jpeg");
  http.addHeader("Connection", "close");

  int httpResponseCode = http.POST(fb->buf, fb->len);

  if (httpResponseCode > 0) {
    String response = http.getString();
  }

  http.end();
}

void setup() {
  pinMode(PIR_PIN, INPUT);
  pinMode(FLASH_LED_PIN, OUTPUT);
  digitalWrite(FLASH_LED_PIN, HIGH);

  if (!initCamera()) {
    while (true) {
      delay(1000);
    }
  }

  connectWiFi();
}

void loop() {
  bool pirState = digitalRead(PIR_PIN) == HIGH;

  if (pirState && !motionDetected && millis() - lastMotionMillis > motionCooldown) {
    motionDetected = true;
    lastMotionMillis = millis();
    digitalWrite(FLASH_LED_PIN, HIGH);
    delay(100);

    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) {
    } else {
      sendImage(fb);
      esp_camera_fb_return(fb);
    }

    digitalWrite(FLASH_LED_PIN, LOW);
  }

  if (!pirState) {
    motionDetected = false;
  }

  delay(100);
}
