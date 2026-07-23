# -*- coding: utf-8 -*-

from machine import UART
from fpioa_manager import fm


# ============================================================
# K210 统一视觉串口发送模块
# ============================================================
#
# 固定 7 字节协议：
#   AA 55 CMD DATA1 DATA2 DATA3 CHECKSUM
#
# CHECKSUM：
#   前 6 字节累加和的低 8 位
#
# 默认接线：
#   K210 IO8 TX -> STM32 PA3 USART2_RX
#   K210 IO6 RX <- STM32 PA2 USART2_TX
#   K210 GND    <-> STM32 GND
# ============================================================

FRAME_HEAD_1 = 0xAA
FRAME_HEAD_2 = 0x55
FRAME_SIZE = 7

DEFAULT_TX_PIN = 8
DEFAULT_RX_PIN = 6
DEFAULT_BAUDRATE = 115200

_uart = None
_uart_id = UART.UART1
_tx_pin = DEFAULT_TX_PIN
_rx_pin = None
_baudrate = DEFAULT_BAUDRATE


def limit_u8(value):
    value = int(value)

    if value < 0:
        return 0
    if value > 255:
        return 255
    return value


def init(
    tx_pin=DEFAULT_TX_PIN,
    rx_pin=None,
    baudrate=DEFAULT_BAUDRATE,
    uart_id=UART.UART1,
    force_reinit=False
):
    """初始化公共视觉串口，并返回 UART 对象。"""

    global _uart
    global _uart_id
    global _tx_pin
    global _rx_pin
    global _baudrate

    if _uart is not None:
        if not force_reinit:
            return _uart
        try:
            _uart.deinit()
        except Exception:
            pass
        _uart = None

    _uart_id = uart_id
    _tx_pin = int(tx_pin)
    _rx_pin = rx_pin
    _baudrate = int(baudrate)

    fm.register(
        _tx_pin,
        fm.fpioa.UART1_TX,
        force=True
    )

    if _rx_pin is not None:
        fm.register(
            int(_rx_pin),
            fm.fpioa.UART1_RX,
            force=True
        )

    _uart = UART(
        _uart_id,
        _baudrate,
        8,
        0,
        1,
        timeout=100,
        read_buf_len=64
    )

    print(
        "VISION UART READY",
        "tx=",
        _tx_pin,
        "rx=",
        _rx_pin,
        "baud=",
        _baudrate
    )

    return _uart


def deinit():
    """关闭公共视觉串口，允许 IDE 中不复位再次运行。"""

    global _uart

    if _uart is None:
        return

    try:
        _uart.deinit()
    except Exception:
        pass

    _uart = None


def is_ready():
    return _uart is not None


def get_uart():
    return _uart


def calculate_checksum(frame):
    checksum = 0

    for index in range(6):
        checksum += frame[index]

    return checksum & 0xFF


def build_frame(command, data1, data2, data3):
    frame = bytearray(FRAME_SIZE)

    frame[0] = FRAME_HEAD_1
    frame[1] = FRAME_HEAD_2
    frame[2] = limit_u8(command)
    frame[3] = limit_u8(data1)
    frame[4] = limit_u8(data2)
    frame[5] = limit_u8(data3)
    frame[6] = calculate_checksum(frame)

    return frame


def send_frame(command, data1, data2, data3):
    if _uart is None:
        print("VISION UART ERROR: NOT INITIALIZED")
        return False

    frame = build_frame(command, data1, data2, data3)
    written = _uart.write(frame)
    return written is not None


def send_raw(data):
    """发送已有的多帧快照字节，不改变其中任何字段。"""

    if _uart is None:
        print("VISION UART ERROR: NOT INITIALIZED")
        return False
    if data is None:
        return False

    written = _uart.write(data)
    return written is not None


def any():
    if _uart is None:
        return 0

    try:
        return _uart.any()
    except Exception:
        return 0


def read():
    if _uart is None:
        return None

    try:
        return _uart.read()
    except Exception:
        return None
