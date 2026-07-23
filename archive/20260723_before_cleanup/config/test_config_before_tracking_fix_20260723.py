# -*- coding: utf-8 -*-

# 在 CanMV IDE 中单独运行本文件；只检查配置和路径，不启动摄像头。
import os
import sys

CONFIG_DIR = "/sd/config"

if CONFIG_DIR not in sys.path:
    sys.path.append(CONFIG_DIR)

import road_config
import digit_config


def check_file(path, label):
    try:
        stat_result = os.stat(path)
        print(label, "OK", path, "SIZE =", stat_result[6])
        return True
    except Exception as error:
        print(label, "ERROR", path, error)
        return False


print("ROAD CONFIG LOADED")
print("RED THRESHOLD =", road_config.RED_THRESHOLD)
print("CROSS MIN WIDTH =", road_config.CROSS_MIN_WIDTH)
print("ROAD UART BAUDRATE =", road_config.UART_BAUDRATE)

print("DIGIT CONFIG LOADED")
print("MIN CONFIDENCE =", digit_config.MIN_CONFIDENCE)
print("VOTE WINDOW =", digit_config.VOTE_WINDOW)
print("DIGIT UART BAUDRATE =", digit_config.UART_BAUDRATE)

script_ok = check_file(
    digit_config.DETECT_SCRIPT_PATH,
    "DIGIT SCRIPT"
)
model_ok = check_file(
    digit_config.MODEL_PATH,
    "DIGIT MODEL"
)

if script_ok and model_ok:
    print("CONFIG TEST PASS")
else:
    print("CONFIG TEST FAIL")
