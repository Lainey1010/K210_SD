# -*- coding: utf-8 -*-

import gc

# ============================================================
# 圆框数字采集管理器
# 参数优先使用 CanMV IDE 入口代码传入的值。
# 请使用 UTF-8 编码保存。
# ============================================================


# 如果入口程序没有定义参数，才使用下面的默认值。
try:
    ACTION
except NameError:
    ACTION = "capture"

try:
    DIGIT
except NameError:
    DIGIT = 1

try:
    CAPTURE_COUNT
except NameError:
    CAPTURE_COUNT = 20

try:
    PREVIEW_SECONDS
except NameError:
    PREVIEW_SECONDS = 15

try:
    INTERVAL_MS
except NameError:
    INTERVAL_MS = 500


def run_action():
    print("MANAGER PARAMETERS")
    print("ACTION =", ACTION)
    print("DIGIT =", DIGIT)
    print("CAPTURE_COUNT =", CAPTURE_COUNT)
    print("PREVIEW_SECONDS =", PREVIEW_SECONDS)
    print("INTERVAL_MS =", INTERVAL_MS)

    if ACTION == "capture":
        exec(
            open(
                "/sd/yuankuang_shuzi/"
                "capture_digit_dataset.py"
            ).read()
        )
    else:
        print("ERROR: unsupported ACTION =", ACTION)


gc.collect()
run_action()
gc.collect()