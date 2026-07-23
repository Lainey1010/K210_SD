# -*- coding: utf-8 -*-

# 在 CanMV IDE 中单独运行本文件。
import sys

COMMON_DIR = "/sd/common"

if COMMON_DIR not in sys.path:
    sys.path.append(COMMON_DIR)

import vision_uart


vision_uart.init(
    tx_pin=6,
    baudrate=115200,
    force_reinit=True
)

frame = vision_uart.build_frame(0xF0, 1, 2, 3)

print("READY =", vision_uart.is_ready())
print("LENGTH =", len(frame))
print("FRAME =", [hex(value) for value in frame])

if len(frame) != 7:
    raise ValueError("FRAME LENGTH ERROR")

expected = (0xAA, 0x55, 0xF0, 0x01, 0x02, 0x03, 0xF5)

for index in range(7):
    if frame[index] != expected[index]:
        raise ValueError("FRAME CONTENT ERROR")

if not vision_uart.send_frame(0xF0, 1, 2, 3):
    raise RuntimeError("UART SEND ERROR")

print("VISION UART TEST PASS")
