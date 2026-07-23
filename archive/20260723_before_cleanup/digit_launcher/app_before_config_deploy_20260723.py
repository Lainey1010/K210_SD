# -*- coding: utf-8 -*-

import gc
import time

# 等待供电、SD卡和摄像头硬件稳定
time.sleep_ms(1500)
gc.collect()

print("AUTO START MEDICINE DIGIT")

SCRIPT_PATH = (
    "/sd/shuzi_shibie/projects/medicine_digit/model/"
    "digit_detect_stable_293508.py"
)

print("RUN SCRIPT:", SCRIPT_PATH)

try:
    with open(SCRIPT_PATH, "r") as file:
        code = file.read()

    gc.collect()
    exec(code, globals())

except Exception as e:
    print("DIGIT APP ERROR:")
    import sys
    sys.print_exception(e)

    while True:
        time.sleep_ms(1000)