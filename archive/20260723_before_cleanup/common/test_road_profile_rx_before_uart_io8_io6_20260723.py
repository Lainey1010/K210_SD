# -*- coding: utf-8 -*-

# 在 CanMV IDE 中单独运行。
# 接线：
#   K210 IO6 TX -> STM32 PA3 RX
#   K210 IO7 RX <- STM32 PA2 TX
#   两端 GND 相连

import sys
import time

CONFIG_DIR = "/sd/config"
COMMON_DIR = "/sd/common"

if CONFIG_DIR not in sys.path:
    sys.path.append(CONFIG_DIR)

if COMMON_DIR not in sys.path:
    sys.path.append(COMMON_DIR)

import road_config as cfg
import vision_uart


CMD_SET_ROAD_PROFILE = 0x40
rx_buffer = bytearray()
active_profile_id = cfg.DEFAULT_ROAD_PROFILE


def print_frame(label, frame):
    text = ""

    for value in frame:
        text += "%02X " % value

    print(label, text)


def apply_profile(profile_id):
    global active_profile_id

    if profile_id not in cfg.ROAD_PROFILES:
        print("ROAD PROFILE INVALID:", profile_id)
        return False

    active_profile_id = profile_id
    profile = cfg.get_profile(profile_id)

    print(
        "ROAD PROFILE CHANGED",
        "id=",
        active_profile_id,
        "name=",
        profile["NAME"],
        "red=",
        profile["RED_THRESHOLD"]
    )

    return True


def process_buffer():
    global rx_buffer

    while len(rx_buffer) >= 7:
        if rx_buffer[0] != 0xAA or rx_buffer[1] != 0x55:
            del rx_buffer[0]
            continue

        checksum = 0

        for index in range(6):
            checksum += rx_buffer[index]

        checksum &= 0xFF

        if checksum != rx_buffer[6]:
            print("CHECKSUM ERROR")
            del rx_buffer[0]
            continue

        command = rx_buffer[2]
        data1 = rx_buffer[3]

        del rx_buffer[0:7]

        if command == CMD_SET_ROAD_PROFILE:
            apply_profile(data1)
        else:
            print("IGNORED COMMAND:", command)


vision_uart.init(
    tx_pin=6,
    rx_pin=7,
    baudrate=cfg.UART_BAUDRATE,
    force_reinit=True
)

frame_current = vision_uart.build_frame(
    CMD_SET_ROAD_PROFILE,
    cfg.ROAD_PROFILE_CURRENT,
    0,
    0
)

frame_old = vision_uart.build_frame(
    CMD_SET_ROAD_PROFILE,
    cfg.ROAD_PROFILE_OLD,
    0,
    0
)

print_frame("CURRENT FRAME =", frame_current)
print_frame("OLD FRAME     =", frame_old)

if frame_current[6] != 0x3F:
    raise ValueError("CURRENT FRAME ERROR")

if frame_old[6] != 0x40:
    raise ValueError("OLD FRAME ERROR")

# 先用内存帧验证解析器，不依赖 STM32。
rx_buffer.extend(frame_old)
process_buffer()

if active_profile_id != cfg.ROAD_PROFILE_OLD:
    raise ValueError("OLD PROFILE SELF TEST ERROR")

rx_buffer.extend(frame_current)
process_buffer()

if active_profile_id != cfg.ROAD_PROFILE_CURRENT:
    raise ValueError("CURRENT PROFILE SELF TEST ERROR")

print("ROAD PROFILE SELF TEST PASS")
print("WAIT STM32 PROFILE FRAME...")

while True:
    if vision_uart.any() > 0:
        data = vision_uart.read()

        if data:
            rx_buffer.extend(data)
            process_buffer()

    time.sleep_ms(10)
