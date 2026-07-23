# -*- coding: utf-8 -*-

import time
from machine import UART
from fpioa_manager import fm

# 亚博 K210 外扩串口标准方向：
#   IO8 = TX
#   IO6 = RX

fm.register(
    8,
    fm.fpioa.UART1_TX,
    force=True
)

fm.register(
    6,
    fm.fpioa.UART1_RX,
    force=True
)

uart = UART(
    UART.UART1,
    115200,
    8,
    0,
    1,
    timeout=0,
    read_buf_len=4096
)

print("K210 UART RX TEST")
print("TX = IO8")
print("RX = IO6")
print("WAIT STM32 DATA...")

while True:
    count = uart.any()

    if count > 0:
        data = uart.read(count)

        if data:
            print(
                "RX =",
                [hex(value) for value in data]
            )

    time.sleep_ms(5)
