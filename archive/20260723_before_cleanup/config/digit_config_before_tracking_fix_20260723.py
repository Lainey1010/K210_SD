# -*- coding: utf-8 -*-

# ============================================================
# 数字识别参数配置
# ============================================================

# 模型与脚本路径
MODEL_PATH = (
    "/sd/shuzi_shibie/projects/"
    "medicine_digit/model/model-293508.kmodel"
)

DETECT_SCRIPT_PATH = (
    "/sd/shuzi_shibie/projects/"
    "medicine_digit/model/digit_detect_stable_293508.py"
)

# 图像参数
IMAGE_WIDTH = 320
IMAGE_HEIGHT = 240

# 识别置信度
MIN_CONFIDENCE = 0.48

# 稳定投票
VOTE_WINDOW = 9
VOTE_MIN_COUNT = 6
VOTE_MIN_AVG_CONFIDENCE = 0.55

# 多目标数量
MAX_DIGITS = 8

# 去重参数
IOU_THRESHOLD = 0.40

# UART
UART_BAUDRATE = 115200
UART_SEND_INTERVAL_MS = 200

# 调试输出
DEBUG_PRINT = True
