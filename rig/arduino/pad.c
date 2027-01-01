/* pad.c : Arduino Uno (ATmega328P, 16 MHz) 假裝成兩支 FC / SFC 手把。未在真機驗證。
   D2 Latch(輸入) D3 1P Clock(輸入) D8 2P Clock(輸入) D6 1P Data(輸出) D7 2P Data(輸出) D13 LED(緩衝用完)
   指撥開關 (接 GND = 按下): D4 D5 D9 D10 D11 D12 A0 A1 = 前 8 鍵, A2 A3 A4 A5 = SFC 的 A X L R
   鍵序 (先送的在高位): SFC = B Y Select Start 上 下 左 右 A X L R 0 0 0 0 ; FC = A B Select Start 上 下 左 右

   為什麼這樣寫:
   - 只有 Latch 用中斷。Clock 的上升緣由硬體旗標記住 (D3 = INT1 旗標, D8 = Timer1 捕捉旗標)，
     在中斷裡輪詢旗標，所以 FC 那種不到 1 us 的低電位也不會漏，兩支手把的 Clock 也可以各走各的。
   - 其他工作 (序列埠) 全部不用中斷，所以 Latch 的反應時間固定。
   - 主機沒開機時 (0.25–0.5 秒沒有 Latch)，Data 腳改回輸入，不倒灌電。

   封包 (兩個方向相同): A5 型別 序號 長度 內容 CRC8(型別..內容, 多項式 07)
   電腦→板: C 設定[模式, 位元數, 視窗(2 byte, 4us 為單位), 略過 Latch 數(2)] ; D 資料[4 byte/筆: 1P 高低 2P 高低] ; M 手動[4 byte] ; E 結束 ; Q 問狀態
   板→電腦: K 收到[下一個序號, 空位] ; N 重送[期待的序號, 空位] ; T 狀態 ; H 開機
   模式: 0 只聽 1 播放 2 手動。視窗內的第二次以後 Latch 重送同一筆 (SMB3 一幀讀四次以上)；視窗 0 = 每次 Latch 換一筆。 */
#ifndef F_CPU
#define F_CPU 16000000UL
#endif
#include <avr/io.h>
#include <avr/interrupt.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32;
#define BASE 0x30                                   /* D4 D5 內建上拉 */
static volatile u16 ringA[256], ringB[256]; static volatile u8 head, tail;      /* 256 筆, 約 4.2 秒 */
static volatile u8 mode, bits = 16, ended, seen, live; static volatile u16 window, skip, under; static volatile u32 latches, used;
static volatile u8 clkA, clkB; static volatile u16 t0; static volatile u16 manA, manB; static u16 curA, curB;
static volatile u8 rx[64], rh, rt; static u8 tx[64], th, tt;
#define RXPOLL() do { if (UCSR0A & _BV(RXC0)) { u8 h_ = rh; rx[h_] = UDR0; rh = (h_ + 1) & 63; } } while (0)

/* 下一次 Latch 要送的東西先算好 (nA nB pre)，Latch 一來先輸出第一鍵，其他的之後再做 */
static volatile u16 nA, nB; static volatile u8 kind; volatile u8 pre = BASE | 0xC0;
static inline __attribute__((always_inline)) void prep(void) {         /* 呼叫時中斷要關著 */
    u16 a = 0, b = 0; u8 o = BASE, k = 0;
    if (mode == 2) { a = manA; b = manB; }
    else if (mode == 1) {
        if (skip) k = 1;
        else if (live) { a = curA; b = curB; }                          /* 視窗內: 同一筆 */
        else if (head != tail) { u8 t = tail; a = ringA[t]; b = ringB[t]; k = 2; }
        else k = 3;
    }
    if (!(a & 0x8000)) o |= 0x40; if (!(b & 0x8000)) o |= 0x80;
    nA = a; nB = b; kind = k; pre = o;
}
ISR(INT0_vect, ISR_NAKED) { asm volatile("push r24\n lds r24, pre\n out %0, r24\n pop r24\n sbi %1, 1\n rjmp latch_isr\n" :: "I"(_SFR_IO_ADDR(PORTD)), "I"(_SFR_IO_ADDR(EIFR))); }      /* 約 1 us 內輸出。1P Clock 的旗標要在這裡清：主機第一下 Clock 約 5 us 就來，等到 latch_isr 再清會把它清掉 */
void latch_isr(void) __asm__("latch_isr") __attribute__((signal, used, externally_visible));
void latch_isr(void) {
    u16 a, b; u8 o, na, nb, la, lb, q, nbit = bits;
    if (mode == 1 && nbit == 16 && !(PIND & 4)) return;          /* 雜訊: Latch 沒有維持住。FC 的 Latch 只有約 3.4 us，來不及檢查 */
again:
    if (mode) DDRD |= 0xC0;
    a = nA; b = nB; o = pre;
    EIFR = 1; TIFR1 = _BV(ICF1); na = nb = 0; la = lb = 0; q = TCNT2; latches++; seen = 1;
    switch (kind) { case 1: skip--; break; case 2: curA = a; curB = b; tail++; used++; t0 = TCNT1; live = window != 0; break; case 3: if (!ended && used) { under++; PORTB |= _BV(5); } }
    if (nbit == 8) { a |= 0xff; b |= 0xff; }
    for (;;) {
        if (EIFR & 2) { u8 t = TCNT0; EIFR = 2; if (!na || (u8)(t - la) >= 2) { la = t; a = a << 1 | 1; if (a & 0x8000) o &= ~0x40; else o |= 0x40; if (mode) PORTD = o; na++; q = TCNT2; } }  /* 1 us 內的第二個緣當雜訊；第一個緣處理得晚，不能再長 */
        if (TIFR1 & _BV(ICF1)) { u8 t = TCNT0; TIFR1 = _BV(ICF1); if (!nb || (u8)(t - lb) >= 2) { lb = t; b = b << 1 | 1; if (b & 0x8000) o &= ~0x80; else o |= 0x80; if (mode) PORTD = o; nb++; q = TCNT2; } }
        else RXPOLL();
        if (EIFR & 1) { clkA = na; clkB = nb; prep(); PORTD = pre; goto again; }
        if (na >= nbit && nb >= nbit) break;
        if ((u8)(TCNT2 - q) > 125) break;           /* 500 us 沒有 Clock */
    }
    clkA = na; clkB = nb; prep();
}

static u8 crc(u8 c, u8 x) { c ^= x; for (u8 i = 0; i < 8; i++) c = c & 0x80 ? c << 1 ^ 7 : c << 1; return c; }
static void put(u8 x) { u8 n = (th + 1) & 63; if (n == tt) return; tx[th] = x; th = n; }        /* 滿了就丟, CRC 會讓電腦發現 */
static u8 oseq; static void send(u8 ty, const u8 *p, u8 n) { u8 c = crc(crc(crc(0, ty), oseq), n); put(0xA5); put(ty); put(oseq++); put(n); while (n--) { c = crc(c, *p); put(*p++); } put(c); }
static u8 want; static u8 room(void) { return (u8)(tail - head - 1); }
static void ack(u8 ty) { u8 p[2] = { want, room() }; send(ty, p, 2); }
static void status(void) { u32 l, u; u16 w; u8 a, b; cli(); l = latches; u = used; w = under; a = clkA; b = clkB; sei(); u8 p[14] = { l, l >> 8, l >> 16, l >> 24, u, u >> 8, u >> 16, u >> 24, w, w >> 8, a, b, room(), mode }; send('T', p, 14); }

static u16 dip(void) { u8 d = ~PIND, b = ~PINB, c = ~PINC; u16 w = 0;
    if (d & 0x10) w |= 0x8000; if (d & 0x20) w |= 0x4000; if (b & 2) w |= 0x2000; if (b & 4) w |= 0x1000; if (b & 8) w |= 0x800; if (b & 16) w |= 0x400;
    if (c & 1) w |= 0x200; if (c & 2) w |= 0x100; if (c & 4) w |= 0x80; if (c & 8) w |= 0x40; if (c & 16) w |= 0x20; if (c & 32) w |= 0x10; return w; }

static u8 st, fty, fsq, fln, fi, fc, buf[36]; static u16 hostA, hostB;
static void frame(void) {
    if (fty == 'Q') { status(); return; }
    if (fty == 'C') {                               /* 設定會重設序號與緩衝 */
        cli(); mode = buf[0]; bits = buf[1]; window = buf[2] | buf[3] << 8; skip = buf[4] | buf[5] << 8; head = tail = 0; ended = live = 0; used = latches = 0; under = 0; curA = curB = 0; if (!mode) { DDRD &= ~0xC0; PORTD = BASE; } prep(); sei();
        PORTB &= ~_BV(5); hostA = hostB = 0; want = fsq + 1; ack('K'); return; }
    if (fsq != want) { ack((u8)(want - fsq) == 1 ? 'K' : 'N'); return; }     /* 上一個的回覆掉了 → 再回一次 */
    if (fty == 'D') { u8 n = fln / 4, h = head; if (n > room()) { ack('N'); return; } for (u8 i = 0; i < n; i++) { u8 *p = buf + i * 4; ringA[h] = p[0] << 8 | p[1]; ringB[h] = p[2] << 8 | p[3]; h++; } cli(); head = h; prep(); sei(); }
    else if (fty == 'M') { hostA = buf[0] << 8 | buf[1]; hostB = buf[2] << 8 | buf[3]; }
    else if (fty == 'E') ended = 1;
    want++; ack('K');
}
static void parse(u8 x) {
    switch (st) {
    case 0: if (x == 0xA5) st = 1; return;
    case 1: fty = x; fc = crc(0, x); st = 2; return;
    case 2: fsq = x; fc = crc(fc, x); st = 3; return;
    case 3: fln = x; fc = crc(fc, x); fi = 0; st = x > sizeof buf ? 0 : x ? 4 : 5; return;
    case 4: buf[fi++] = x; fc = crc(fc, x); if (fi == fln) st = 5; return;
    default: st = 0; if (x == fc) frame(); else ack('N');
    }
}

int main(void) {
    DDRD = 0x02; PORTD = BASE; DDRB = 0x20; PORTB = 0x1E; DDRC = 0; PORTC = 0x3F;      /* D8 不上拉 */
    UBRR0 = 16; UCSR0A = _BV(U2X0); UCSR0B = _BV(RXEN0) | _BV(TXEN0); UCSR0C = 6;     /* 115200 (實際 117647, +2.1%) */
    TCCR0A = 0; TCCR0B = 2; TCCR2A = 0; TCCR2B = 4; TCCR1A = 0; TCCR1B = _BV(ICES1) | 3;  /* T0 0.5us, T1/T2 4us */
    EICRA = 0x0F; EIMSK = 1; EIFR = 3; TIFR1 = 0xff;
    if (dip()) mode = 2;                            /* 開機時有開關打開 → 不用電腦也能手動 */
    sei(); send('H', (const u8 *)"PAD1", 4);
    u16 last = 0; u8 tick = 0, first = 1;
    for (;;) {
        cli(); RXPOLL(); sei();
        if (rt != rh) { u8 x = rx[rt]; rt = (rt + 1) & 63; parse(x); }
        if (tt != th && (UCSR0A & _BV(UDRE0))) { UDR0 = tx[tt]; tt = (tt + 1) & 63; }
        if (mode == 2) { u16 w = dip() | hostA; if (w != manA || hostB != manB || first) { cli(); manA = w; manB = hostB; prep(); sei(); first = 0; } }
        cli(); u16 n = TCNT1; if (live && window && (u16)(n - t0) >= window) { live = 0; prep(); } sei();      /* 視窗過期, 計時器繞回也不會誤判 */
        if ((u16)(n - last) >= 15625) { last = n; if (++tick & 1) status(); if (!(tick & 3)) { if (!seen) { DDRD &= ~0xC0; PORTD = BASE; } seen = 0; } }    /* 狀態每 125 ms, 斷線檢查每 250 ms */
    }
}
