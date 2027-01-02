/* Raspberry Pi Pico for the breadboard trial of version 2: two PS5 pads on cables, through a USB hub with its own power supply -> ESP32 (../pad_bt). Not tried on real hardware yet.
   Arduino IDE: board package "Raspberry Pi Pico/RP2040" by Earle Philhower, board "Raspberry Pi Pico", Tools > USB Stack > "Adafruit TinyUSB Host (native)". No other library.
   The socket decides who is who: odd sockets of the hub (1, 3) = 1P, even ones = 2P. If that place is taken, the other one.
   GP0 -> ESP32, GP1 <- computer (USB serial adapter). The light is on while a pad is there. To load another program hold BOOTSEL while plugging the Pico into the computer. */
#include <Arduino.h>
#include <Adafruit_TinyUSB.h>
#include "wired.h"
Adafruit_USBH_Host USBHost; Wired wired; uint8_t who[2] = {0, 0};   // USB address of the pad of 1P and 2P

void setup() {
    pinMode(LED_BUILTIN, OUTPUT); Serial1.setTX(0); Serial1.setRX(1); Serial1.setFIFOSize(256); Serial1.begin(115200); wired.write = [](const uint8_t *d, int n) { Serial1.write(d, n); };
    USBHost.begin(0);
}
void loop() {
    USBHost.task(); while (Serial1.available()) wired.byte(Serial1.read());
    wired.tick(millis()); digitalWrite(LED_BUILTIN, who[0] || who[1]);
}
extern "C" {
void tuh_hid_mount_cb(uint8_t address, uint8_t part, uint8_t const *, uint16_t) {
    uint16_t maker, kind; tuh_vid_pid_get(address, &maker, &kind); if (maker != 0x054C || (kind != 0x0CE6 && kind != 0x0DF2)) return;      // DualSense, DualSense Edge
    tuh_bus_info_t at; int p = tuh_bus_info_get(address, &at) && at.hub_addr && !(at.hub_port & 1); if (who[p]) p = !p;
    if (who[p]) return;
    who[p] = address; tuh_hid_receive_report(address, part);
}
void tuh_hid_umount_cb(uint8_t address, uint8_t) { for (int p = 0; p < 2; p++) if (who[p] == address) { who[p] = 0; wired.gone(p); } }
void tuh_hid_report_received_cb(uint8_t address, uint8_t part, uint8_t const *r, uint16_t n) { for (int p = 0; p < 2; p++) if (who[p] == address) { wired.report(p, r, n); tuh_hid_receive_report(address, part); } }
}
