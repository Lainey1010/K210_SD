# -*- coding: utf-8 -*-

import os
import sys
import gc

MODE_DIGIT = 1
MODE_ROAD = 2

# 当前运行模式：道路识别
RUN_MODE = MODE_ROAD


def run_app(folder_name):
    app_dir = "/sd/" + folder_name

    print("================================")
    print("RUN MODE =", folder_name)
    print("APP DIR  =", app_dir)

    os.chdir(app_dir)

    if app_dir not in sys.path:
        sys.path.append(app_dir)

    gc.collect()
    print("FREE MEMORY =", gc.mem_free())

    if "app" in sys.modules:
        del sys.modules["app"]

    import app


try:
    if RUN_MODE == MODE_DIGIT:
        run_app("shuzi_shibie")
    elif RUN_MODE == MODE_ROAD:
        run_app("road_vision")
    else:
        print("ERROR: INVALID RUN_MODE")
except Exception as error:
    print("APP RUN ERROR:")
    sys.print_exception(error)

    while True:
        pass
