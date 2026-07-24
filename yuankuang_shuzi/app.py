# -*- coding: utf-8 -*-

import gc
import sys


# ============================================================
# 圆框数字识别应用入口
#
# 功能：
#   启动圆框数字1/2/3持续搜索程序。
#
# 正式识别代码：
#   digit_search_uart.py
#
# 请使用UTF-8编码保存。
# ============================================================


APP_DIR = "/sd/yuankuang_shuzi"

if APP_DIR not in sys.path:
    sys.path.append(APP_DIR)


gc.collect()


print("================================")
print("START CIRCLE DIGIT APP")
print("================================")


import digit_search_uart


digit_search_uart.main()
