/* ESP32 on the pad shield, version 2: PS5 pads by Bluetooth -> Uno -> real console, and a light for every button. Not tried on real hardware yet.
   Arduino IDE: board package "esp32_bluepad32", board "ESP32 Dev Module". The Uno keeps its program (../../pad.c).
   First pad = 1P, second = 2P. Hold the board's BOOT button for 2 seconds to forget all pads.
   READY light: on = you can play, slow blinking = the console is off, fast blinking = the Uno does not answer. */
#include <Arduino.h>
#include <Bluepad32.h>
#include "link.h"
// GPIO of the lights, in the order A, B, Select, Start, Up, Down, Left, Right. test_esp32.py compares all pins with ../pins.json
const uint8_t LIGHT[2][8] = {{14, 27, 25, 26, 32, 33, 12, 13}, {16, 4, 18, 5, 23, 22, 21, 19}};
const uint8_t READY_LIGHT = 2, TO_UNO = 17, FROM_UNO = 35, BOOT_BUTTON = 0;
ControllerPtr pads[2]; Link uno;

void on_connect(ControllerPtr c) {
    for (int i = 0; i < 2; i++) if (!pads[i]) { pads[i] = c; c->setPlayerLEDs(1 << i); c->setColorLED(i ? 200 : 0, 0, i ? 0 : 200); return; }
    c->disconnect();                                                // a third pad
}
void on_disconnect(ControllerPtr c) { for (int i = 0; i < 2; i++) if (pads[i] == c) pads[i] = nullptr; }
void lights(uint16_t w, bool ready) {
    for (int p = 0; p < 2; p++) for (int i = 0; i < 8; i++) digitalWrite(LIGHT[p][i], w >> (p ? 7 - i : 15 - i) & 1);
    digitalWrite(READY_LIGHT, ready);
}
void setup() {
    for (int p = 0; p < 2; p++) for (int i = 0; i < 8; i++) pinMode(LIGHT[p][i], OUTPUT);
    pinMode(READY_LIGHT, OUTPUT); pinMode(BOOT_BUTTON, INPUT_PULLUP);
    lights(0xffff, true); delay(700); lights(0, false);             // all lights once: shows a bad solder joint
    Serial2.begin(115200, SERIAL_8N1, FROM_UNO, TO_UNO); uno.write = [](const uint8_t *d, int n) { Serial2.write(d, n); };
    BP32.setup(&on_connect, &on_disconnect); BP32.enableVirtualDevice(false);      // no mouse from the touch pad
}
void loop() {
    static uint32_t boot = 0; static bool forgot = false;
    BP32.update(); uint32_t now = millis(); uint16_t w = 0;
    for (int i = 0; i < 2; i++) { ControllerPtr c = pads[i]; w = w << 8 | (c && c->isConnected() && c->isGamepad() ? pad_byte(c->dpad(), c->axisX(), c->axisY(), c->buttons(), c->miscButtons()) : 0); }
    uno.press(w, now);
    while (Serial2.available()) uno.byte(Serial2.read(), now);
    uno.tick(pads[0] || pads[1], now);
    lights(w, uno.state == Link::READY || now / (uno.state == Link::WAIT ? 500 : 100) % 2);
    if (digitalRead(BOOT_BUTTON)) { boot = now; forgot = false; }
    else if (!forgot && now - boot > 2000) { forgot = true; BP32.forgetBluetoothKeys(); }
    delay(1);
}
