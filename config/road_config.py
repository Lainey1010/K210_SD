# -*- coding: utf-8 -*-

# ============================================================
# 道路视觉参数配置
# ============================================================
#
# 现场光线改变时，优先修改本文件。
# 不需要修改 road_vision/app.py 的识别流程。
# ============================================================


# ============================================================
# 道路视觉参数档位
# ============================================================
#
# 档位 0：CURRENT，当前测试通过参数。
# 档位 1：OLD，旧版红色 LAB 参数。
# 档位 2/3：预留，实际测量后再加入 ROAD_PROFILES。
# ============================================================

ROAD_PROFILE_CURRENT = 0
ROAD_PROFILE_OLD = 1
ROAD_PROFILE_BRIGHT = 2
ROAD_PROFILE_DARK = 3

DEFAULT_ROAD_PROFILE = ROAD_PROFILE_CURRENT

ROAD_PROFILES = {
    ROAD_PROFILE_CURRENT: {
        "NAME": "CURRENT",
        "RED_THRESHOLD": (0, 40, 52, 7, -8, 47),
    },
    ROAD_PROFILE_OLD: {
        "NAME": "OLD",
        "RED_THRESHOLD": (0, 20, 42, 7, 2, 67),
    },
}


def get_profile(profile_id):
    if profile_id not in ROAD_PROFILES:
        profile_id = DEFAULT_ROAD_PROFILE

    return ROAD_PROFILES[profile_id]


def get_profile_name(profile_id):
    return get_profile(profile_id)["NAME"]


# ============================================================
# 默认启动参数
# ============================================================

_active_profile = get_profile(DEFAULT_ROAD_PROFILE)
RED_THRESHOLD = _active_profile["RED_THRESHOLD"]


# ============================================================
# 黑色区域 LAB 阈值
# ============================================================

BLACK_THRESHOLD = (0, 10, -28, 27, -28, 17)


# ============================================================
# 图像尺寸
# ============================================================

IMAGE_WIDTH = 320
IMAGE_HEIGHT = 240

IMAGE_CENTER_X = 160
IMAGE_CENTER_Y = 120


# ============================================================
# 道路检测区域
# ============================================================

ROI_FAR = (20, 45, 280, 45)
ROI_MID = (20, 105, 280, 50)
ROI_NEAR = (20, 170, 280, 60)
ROI_STOP = (20, 55, 280, 145)


# ============================================================
# 红色色块过滤参数
# ============================================================

RED_PIXELS_THRESHOLD = 70
RED_AREA_THRESHOLD = 100

RED_MIN_WIDTH = 20
RED_MIN_HEIGHT = 12


# ============================================================
# 十字路口判定
# ============================================================

CROSS_MIN_WIDTH = 120
CROSS_MIN_HEIGHT = 12

CROSS_CONFIRM_FRAMES = 3
CROSS_RELEASE_FRAMES = 4


# ============================================================
# 停车区域判定
# ============================================================

STOP_ENTER_THRESHOLD = 7
STOP_LEAVE_THRESHOLD = 4

STOP_CONFIRM_FRAMES = 2
STOP_RELEASE_FRAMES = 3


# ============================================================
# 串口与日志
# ============================================================

UART_BAUDRATE = 115200

UART_SEND_INTERVAL_MS = 50
DEBUG_PRINT_INTERVAL_MS = 300
