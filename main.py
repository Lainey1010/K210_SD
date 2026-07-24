# -*- coding: utf-8 -*-

import os
import sys
import gc
import time


# ============================================================
# K210 SD卡总启动入口
#
# 模式：
#
#   MODE_DIGIT
#       原数字识别项目
#
#   MODE_ROAD
#       道路视觉项目
#
#   MODE_CIRCLE_DIGIT
#       圆框数字1/2/3持续搜索
#       当前比赛使用
#
# 请使用UTF-8编码保存。
# ============================================================


MODE_DIGIT = 1

MODE_ROAD = 2

MODE_CIRCLE_DIGIT = 3


# ============================================================
# 当前上电自动运行模式
# ============================================================

RUN_MODE = MODE_CIRCLE_DIGIT


# ============================================================
# 启动指定应用
# ============================================================

def run_app(folder_name):

    app_dir = (
        "/sd/"
        + folder_name
    )


    print("")
    print("================================")
    print("K210 AUTO START")
    print("RUN MODE =", folder_name)
    print("APP DIR  =", app_dir)
    print("================================")


    os.chdir(
        app_dir
    )


    if app_dir not in sys.path:

        sys.path.append(
            app_dir
        )


    gc.collect()


    try:

        print(
            "FREE MEMORY =",
            gc.mem_free()
        )

    except Exception:

        pass


    # --------------------------------------------------------
    # 防止IDE中重复运行时残留旧app模块。
    # --------------------------------------------------------

    if "app" in sys.modules:

        del sys.modules[
            "app"
        ]


    # --------------------------------------------------------
    # 导入app.py。
    #
    # app.py内部会启动对应正式程序。
    # --------------------------------------------------------

    import app


# ============================================================
# 上电启动
# ============================================================

try:

    # 给电源、SD卡和摄像头一点稳定时间。
    time.sleep_ms(
        1500
    )


    gc.collect()


    if RUN_MODE == MODE_DIGIT:

        run_app(
            "shuzi_shibie"
        )


    elif RUN_MODE == MODE_ROAD:

        run_app(
            "road_vision"
        )


    elif RUN_MODE == MODE_CIRCLE_DIGIT:

        run_app(
            "yuankuang_shuzi"
        )


    else:

        print(
            "ERROR: INVALID RUN_MODE"
        )

        while True:
            time.sleep_ms(
                1000
            )


except Exception as error:

    print("")
    print("==============================")
    print("APP RUN ERROR")
    print("==============================")

    sys.print_exception(
        error
    )


    while True:

        time.sleep_ms(
            1000
        )
