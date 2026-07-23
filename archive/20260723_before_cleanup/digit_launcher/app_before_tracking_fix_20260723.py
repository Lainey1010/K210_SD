# -*- coding: utf-8 -*-

import gc
import time
import sys

CONFIG_DIR = "/sd/config"

if CONFIG_DIR not in sys.path:
    sys.path.append(CONFIG_DIR)

import digit_config as cfg

time.sleep_ms(1500)

# 等待供电、SD卡和摄像头硬件稳定
time.sleep_ms(1500)
gc.collect()

print("AUTO START MEDICINE DIGIT")

print("SCRIPT =", cfg.DETECT_SCRIPT_PATH)
print("MODEL =", cfg.MODEL_PATH)

try:
    with open(cfg.DETECT_SCRIPT_PATH, "r") as file:
        code = file.read()

    gc.collect()
    exec(code, globals())

except Exception as e:
    print("DIGIT APP ERROR:")
    sys.print_exception(e)

    while True:
        time.sleep_ms(1000)
