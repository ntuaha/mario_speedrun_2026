/* ESP32 for the breadboard trial of version 2: PS5 pads by Bluetooth -> Uno -> Famicom or Super Famicom, and a small screen that shows the buttons. Not tried on real hardware yet.
   Arduino IDE: board package "esp32_bluepad32", board "ESP32 Dev Module". No other library. The Uno keeps its program (../../pad.c).
   The computer and two pads on cables (Pico, ../pad_usb) can press at the same time: pc.h. Both are optional.
   First pad = 1P, second = 2P. Hold the board's BOOT button for 2 seconds to forget all pads. What the screen shows: lcd.h. It also works without the screen. */
#include <Arduino.h>
#include <Bluepad32.h>
#include "link.h"
#include "pc.h"
#include "lcd.h"
const uint8_t TO_UNO = 17, FROM_UNO = 35, SCREEN_SDA = 21, SCREEN_SCL = 22, FROM_PICO = 16, TO_PC = 4, BOOT_BUTTON = 0;      // test_esp32.py compares them with ../pins.json
ControllerPtr pads[2]; Link uno; Pc pc(uno); Lcd lcd;

void on_connect(ControllerPtr c) {
    for (int i = 0; i < 2; i++) if (!pads[i]) { pads[i] = c; c->setPlayerLEDs(1 << i); c->setColorLED(i ? 200 : 0, 0, i ? 0 : 200); return; }
    c->disconnect();                                                // a third pad
}
void on_disconnect(ControllerPtr c) { for (int i = 0; i < 2; i++) if (pads[i] == c) pads[i] = nullptr; }
void setup() {
    pinMode(TO_UNO, OUTPUT); digitalWrite(TO_UNO, 1);      // first of all: an open pin would see the Uno's 5 V through the diode
    pinMode(BOOT_BUTTON, INPUT_PULLUP); pinMode(SCREEN_SDA, OUTPUT); pinMode(SCREEN_SCL, OUTPUT);      // real outputs, never "open": 3.3 V on this side of the diodes
    lcd.sda = [](bool b) { digitalWrite(SCREEN_SDA, b); }; lcd.scl = [](bool b) { digitalWrite(SCREEN_SCL, b); }; lcd.wait = [](uint32_t us) { if (us < 5000) delayMicroseconds(us); else delay(us / 1000); };
    lcd.begin(); memcpy(lcd.want[0], "MARIO PAD       ", 16); memcpy(lcd.want[1], "screen works    ", 16); while (lcd.step()) {} delay(1500);
    Serial2.begin(115200, SERIAL_8N1, FROM_UNO, TO_UNO); uno.write = [](const uint8_t *d, int n) { Serial2.write(d, n); };
    Serial1.begin(115200, SERIAL_8N1, FROM_PICO, TO_PC); pc.write = [](const uint8_t *d, int n) { Serial1.write(d, n); }; uno.told = [](const uint8_t *d) { pc.status(d, millis()); };      // not the ESP32's own USB: Bluepad32 uses that line for its messages
    BP32.setup(&on_connect, &on_disconnect); BP32.enableVirtualDevice(false);      // no mouse from the touch pad
}
void loop() {
    static uint32_t boot = 0; static bool forgot = false;
    BP32.update(); uint32_t now = millis(); uint16_t w[2]; bool on[2];
    for (int i = 0; i < 2; i++) { ControllerPtr c = pads[i]; on[i] = c && c->isConnected() && c->isGamepad(); w[i] = on[i] ? pad_word(c->dpad(), c->axisX(), c->axisY(), c->buttons(), c->miscButtons()) : 0; }
    while (Serial1.available()) pc.byte(Serial1.read(), now);
    while (Serial2.available()) pc.from_uno(Serial2.read(), now);
    pc.tick(w, on, now);
    for (int i = 0; i < 2; i++) { on[i] |= pc.drive; w[i] |= pc.seen(i); }
    if (pc.through) lcd.run(); else lcd.show(w, on, uno);
    if (!lcd.step()) delay(1);
    if (digitalRead(BOOT_BUTTON)) { boot = now; forgot = false; }
    else if (!forgot && now - boot > 2000) { forgot = true; BP32.forgetBluetoothKeys(); }
}
