# -*- coding: utf-8 -*-

import sensor
import image
import time
import lcd
import gc
import sys

# ============================================================
# Load road vision configuration
# ============================================================

ROAD_CONFIG_DIR = "/sd/config"

if ROAD_CONFIG_DIR not in sys.path:
    sys.path.append(ROAD_CONFIG_DIR)

import road_config as cfg

print("ROAD CONFIG LOADED")


# ============================================================
# 加载公共视觉串口模块
# ============================================================

COMMON_DIR = "/sd/common"

if COMMON_DIR not in sys.path:
    sys.path.append(COMMON_DIR)

import vision_uart


# ============================================================
# 当前道路参数档位
# ============================================================

active_profile_id = cfg.DEFAULT_ROAD_PROFILE
active_profile_name = cfg.get_profile_name(active_profile_id)

RED_THRESHOLD = cfg.get_profile(
    active_profile_id
)["RED_THRESHOLD"]

uart_rx_buffer = bytearray()

print("ROAD PROFILE =", active_profile_name)
print("ROAD RED THRESHOLD =", RED_THRESHOLD)


# ============================================================
# 红线、十字路口、停车区识别 + K210串口通信
# ============================================================
#
# 文件编码：
#   UTF-8
#
# 串口接线：
#   K210 IO8 TX  -> STM32 PA3（USART2_RX）
#   K210 IO6 RX  <- STM32 PA2（USART2_TX）
#   K210 GND     <-> STM32 GND
#
# 串口参数：
#   115200，8位数据位，无校验，1位停止位
#
# 固定帧：
#   AA 55 CMD DATA1 DATA2 DATA3 CHECKSUM
#
# CHECKSUM：
#   前6字节累加和低8位
#
# 命令：
#   0x30：道路循迹状态
#   0x31：道路事件状态
#
# 注意：
#   K210到STM32发送的是二进制帧。
#   CanMV IDE终端中的print是调试文本，不会写入IO8。
# ============================================================


# ============================================================
# 图像参数
# ============================================================

IMAGE_WIDTH = cfg.IMAGE_WIDTH
IMAGE_HEIGHT = cfg.IMAGE_HEIGHT
IMAGE_CENTER_X = cfg.IMAGE_CENTER_X
IMAGE_CENTER_Y = cfg.IMAGE_CENTER_Y


# ============================================================
# LAB阈值
# ============================================================

BLACK_THRESHOLD = cfg.BLACK_THRESHOLD


# ============================================================
# 检测区域
# ============================================================

ROI_FAR = cfg.ROI_FAR
ROI_MID = cfg.ROI_MID
ROI_NEAR = cfg.ROI_NEAR
ROI_STOP = cfg.ROI_STOP


# ============================================================
# 红线过滤参数
# ============================================================

RED_MIN_PIXELS = cfg.RED_PIXELS_THRESHOLD
RED_MIN_AREA = cfg.RED_AREA_THRESHOLD

RED_MIN_WIDTH = cfg.RED_MIN_WIDTH
RED_MIN_HEIGHT = cfg.RED_MIN_HEIGHT

RED_MERGE_MARGIN = 4

MAX_LINE_JUMP = 60
LINE_LOST_RESET_FRAMES = 3

LINE_FILTER_OLD_WEIGHT = 1
LINE_FILTER_TOTAL_WEIGHT = 2


# ============================================================
# 十字路口参数
# ============================================================

CROSS_MIN_WIDTH = cfg.CROSS_MIN_WIDTH
CROSS_MIN_HEIGHT = cfg.CROSS_MIN_HEIGHT

HORIZONTAL_MIN_WIDTH = 100
HORIZONTAL_RATIO_X10 = 28

CROSS_CONFIRM_FRAMES = cfg.CROSS_CONFIRM_FRAMES
CROSS_RELEASE_FRAMES = cfg.CROSS_RELEASE_FRAMES


# ============================================================
# 停车区参数
# ============================================================

BLACK_MIN_PIXELS = 12
BLACK_MIN_AREA = 15

BLACK_BLOB_MIN_WIDTH = 3
BLACK_BLOB_MAX_WIDTH = 45

BLACK_BLOB_MIN_HEIGHT = 3
BLACK_BLOB_MAX_HEIGHT = 65

BLACK_BLOB_MIN_AREA = 15
BLACK_BLOB_MAX_AREA = 1800

BLACK_BLOB_MIN_PIXELS = 12
BLACK_BLOB_MAX_PIXELS = 1200

STOP_ENTER_THRESHOLD = cfg.STOP_ENTER_THRESHOLD
STOP_LEAVE_THRESHOLD = cfg.STOP_LEAVE_THRESHOLD

STOP_CONFIRM_FRAMES = cfg.STOP_CONFIRM_FRAMES
STOP_RELEASE_FRAMES = cfg.STOP_RELEASE_FRAMES


# ============================================================
# 循迹来源
# ============================================================

LINE_SOURCE_NONE = 0
LINE_SOURCE_NEAR = 1
LINE_SOURCE_MID = 2

MID_FALLBACK_MAX_JUMP = 80
LINE_HOLD_FRAMES = 2


# ============================================================
# 通信协议
# ============================================================

K210_UART_TX_IO = 8
K210_UART_RX_IO = 6

CMD_ROAD_LINE_STATE = 0x30
CMD_ROAD_EVENT_STATE = 0x31
CMD_SET_ROAD_PROFILE = 0x40

ROAD_EVENT_NONE = 0
ROAD_EVENT_CROSS_ENTER = 1
ROAD_EVENT_CROSS_LEAVE = 2
ROAD_EVENT_STOP_ENTER = 3
ROAD_EVENT_STOP_LEAVE = 4

UART_BAUDRATE = cfg.UART_BAUDRATE
UART_SEND_INTERVAL_MS = cfg.UART_SEND_INTERVAL_MS
DEBUG_PRINT_INTERVAL_MS = cfg.DEBUG_PRINT_INTERVAL_MS

print("CROSS MIN WIDTH =", CROSS_MIN_WIDTH)


# ============================================================
# 公共 UART 初始化
# ============================================================

vision_uart.init(
    tx_pin=K210_UART_TX_IO,
    rx_pin=K210_UART_RX_IO,
    baudrate=UART_BAUDRATE,
    force_reinit=True
)


# ============================================================
# 摄像头初始化
# ============================================================

sensor.reset()

sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)

sensor.set_hmirror(False)
sensor.set_vflip(False)

sensor.set_auto_gain(True)
sensor.set_auto_whitebal(True)
sensor.set_auto_exposure(True)

sensor.skip_frames(time=3000)

sensor.set_auto_gain(False)
sensor.set_auto_whitebal(False)
sensor.set_auto_exposure(True)

sensor.skip_frames(time=500)

lcd.init()

clock = time.clock()

gc.collect()


# ============================================================
# 结果结构
# ============================================================

class LineResult:
    def __init__(self):
        self.valid = False

        self.cx = IMAGE_CENTER_X
        self.cy = 0

        self.x = 0
        self.y = 0
        self.w = 0
        self.h = 0

        self.pixels = 0
        self.area = 0

        self.error = 0
        self.horizontal = False


# ============================================================
# 工具函数
# ============================================================

def apply_road_profile(profile_id):
    global active_profile_id
    global active_profile_name
    global RED_THRESHOLD

    if profile_id not in cfg.ROAD_PROFILES:
        print("ROAD PROFILE INVALID:", profile_id)
        return False

    profile = cfg.get_profile(profile_id)

    active_profile_id = profile_id
    active_profile_name = profile["NAME"]
    RED_THRESHOLD = profile["RED_THRESHOLD"]

    print(
        "ROAD PROFILE CHANGED",
        "id=",
        active_profile_id,
        "name=",
        active_profile_name,
        "red=",
        RED_THRESHOLD
    )

    return True


def process_uart_commands():
    global uart_rx_buffer

    if vision_uart.any() <= 0:
        return

    data = vision_uart.read()

    if data:
        uart_rx_buffer.extend(data)

    while len(uart_rx_buffer) >= 7:
        if (
            uart_rx_buffer[0] != 0xAA or
            uart_rx_buffer[1] != 0x55
        ):
            uart_rx_buffer = uart_rx_buffer[1:]
            continue

        checksum = 0

        for index in range(6):
            checksum += uart_rx_buffer[index]

        checksum &= 0xFF

        if checksum != uart_rx_buffer[6]:
            uart_rx_buffer = uart_rx_buffer[1:]
            continue

        command = uart_rx_buffer[2]
        data1 = uart_rx_buffer[3]

        uart_rx_buffer = uart_rx_buffer[7:]

        if command == CMD_SET_ROAD_PROFILE:
            apply_road_profile(data1)


def bool_to_int(value):
    if value:
        return 1

    return 0


def encode_line_x(line_x):
    if line_x < 0:
        line_x = 0

    if line_x > 319:
        line_x = 319

    return (
        int(line_x) * 255 + 159
    ) // 319


def send_road_line_state(
    line_valid,
    line_x,
    line_error,
    line_source,
    cross_valid,
    stop_valid
):
    status = 0

    if line_valid:
        status |= 0x01

    if line_source == LINE_SOURCE_NEAR:
        status |= 0x02

    elif line_source == LINE_SOURCE_MID:
        status |= 0x04

    if cross_valid:
        status |= 0x08

    if stop_valid:
        status |= 0x10

    if line_error < -128:
        line_error = -128

    if line_error > 127:
        line_error = 127

    encoded_x = encode_line_x(line_x)
    encoded_error = int(line_error) + 128

    vision_uart.send_frame(
        CMD_ROAD_LINE_STATE,
        encoded_x,
        encoded_error,
        status
    )


def send_road_event_state(
    cross_count,
    stop_count,
    road_event
):
    vision_uart.send_frame(
        CMD_ROAD_EVENT_STATE,
        cross_count,
        stop_count,
        road_event
    )


def is_horizontal_blob(blob):
    width = blob.w()
    height = blob.h()

    if height <= 0:
        return False

    ratio_x10 = width * 10 // height

    if width >= CROSS_MIN_WIDTH:
        return True

    if (
        width >= HORIZONTAL_MIN_WIDTH and
        ratio_x10 >= HORIZONTAL_RATIO_X10
    ):
        return True

    return False


def calculate_red_blob_score(
    blob,
    last_x,
    has_last_x
):
    score = blob.pixels()
    score += blob.area() // 5

    center_distance = abs(
        blob.cx() - IMAGE_CENTER_X
    )

    score += IMAGE_CENTER_X - center_distance

    if blob.h() >= RED_MIN_HEIGHT:
        score += 30

    if is_horizontal_blob(blob):
        score += 40

    if has_last_x:
        jump = abs(
            blob.cx() - last_x
        )

        if jump <= MAX_LINE_JUMP:
            score += MAX_LINE_JUMP - jump
        else:
            score -= jump * 2

    return score


def detect_red_line(
    img,
    roi,
    last_x,
    has_last_x
):
    result = LineResult()

    blobs = img.find_blobs(
        [RED_THRESHOLD],
        roi=roi,
        pixels_threshold=RED_MIN_PIXELS,
        area_threshold=RED_MIN_AREA,
        merge=True,
        margin=RED_MERGE_MARGIN
    )

    best_blob = None
    best_score = -1000000

    for blob in blobs:
        if blob.pixels() < RED_MIN_PIXELS:
            continue

        if blob.area() < RED_MIN_AREA:
            continue

        if blob.w() < RED_MIN_WIDTH:
            continue

        if blob.h() < RED_MIN_HEIGHT:
            continue

        score = calculate_red_blob_score(
            blob,
            last_x,
            has_last_x
        )

        if score > best_score:
            best_score = score
            best_blob = blob

    if best_blob is None:
        return result

    result.valid = True

    result.cx = best_blob.cx()
    result.cy = best_blob.cy()

    result.x = best_blob.x()
    result.y = best_blob.y()
    result.w = best_blob.w()
    result.h = best_blob.h()

    result.pixels = best_blob.pixels()
    result.area = best_blob.area()

    result.error = (
        result.cx - IMAGE_CENTER_X
    )

    result.horizontal = is_horizontal_blob(
        best_blob
    )

    return result


def filter_line_x(
    old_x,
    new_x,
    old_valid
):
    if not old_valid:
        return new_x

    return (
        old_x * LINE_FILTER_OLD_WEIGHT +
        new_x
    ) // LINE_FILTER_TOTAL_WEIGHT


def is_valid_black_blob(blob):
    width = blob.w()
    height = blob.h()
    area = blob.area()
    pixels = blob.pixels()

    if width < BLACK_BLOB_MIN_WIDTH:
        return False

    if width > BLACK_BLOB_MAX_WIDTH:
        return False

    if height < BLACK_BLOB_MIN_HEIGHT:
        return False

    if height > BLACK_BLOB_MAX_HEIGHT:
        return False

    if area < BLACK_BLOB_MIN_AREA:
        return False

    if area > BLACK_BLOB_MAX_AREA:
        return False

    if pixels < BLACK_BLOB_MIN_PIXELS:
        return False

    if pixels > BLACK_BLOB_MAX_PIXELS:
        return False

    return True


def find_stop_blocks(img, roi):
    valid_blobs = []

    blobs = img.find_blobs(
        [BLACK_THRESHOLD],
        roi=roi,
        pixels_threshold=BLACK_MIN_PIXELS,
        area_threshold=BLACK_MIN_AREA,
        merge=False
    )

    for blob in blobs:
        if is_valid_black_blob(blob):
            valid_blobs.append(blob)

    return valid_blobs


def draw_roi(img, roi, color):
    img.draw_rectangle(
        roi[0],
        roi[1],
        roi[2],
        roi[3],
        color=color,
        thickness=1
    )


def draw_line_result(
    img,
    result,
    color
):
    if not result.valid:
        return

    img.draw_rectangle(
        result.x,
        result.y,
        result.w,
        result.h,
        color=color,
        thickness=2
    )

    img.draw_cross(
        result.cx,
        result.cy,
        color=color,
        size=7,
        thickness=2
    )


def draw_stop_blocks(
    img,
    blobs,
    color
):
    for blob in blobs:
        img.draw_rectangle(
            blob.rect(),
            color=color,
            thickness=1
        )


# ============================================================
# 状态变量
# ============================================================

near_last_x = IMAGE_CENTER_X
near_last_valid = False
near_lost_count = 0

line_control_last_x = IMAGE_CENTER_X
line_control_last_valid = False
line_control_lost_count = 0

cross_detect_count = 0
cross_release_count = 0

cross_valid = False
cross_enter_event = False
cross_leave_event = False
cross_total_count = 0

stop_confirm_count = 0
stop_release_count = 0

stop_valid = False
stop_enter_event = False
stop_leave_event = False
stop_total_count = 0

last_uart_send_ms = time.ticks_ms()
last_print_ms = time.ticks_ms()


# ============================================================
# 主循环
# ============================================================

while True:
    clock.tick()

    process_uart_commands()

    img = sensor.snapshot()

    far_result = detect_red_line(
        img,
        ROI_FAR,
        IMAGE_CENTER_X,
        False
    )

    mid_result = detect_red_line(
        img,
        ROI_MID,
        IMAGE_CENTER_X,
        False
    )

    near_result = detect_red_line(
        img,
        ROI_NEAR,
        near_last_x,
        near_last_valid
    )

    if near_result.valid:
        near_lost_count = 0

        near_result.cx = filter_line_x(
            near_last_x,
            near_result.cx,
            near_last_valid
        )

        near_result.error = (
            near_result.cx - IMAGE_CENTER_X
        )

        near_last_x = near_result.cx
        near_last_valid = True

    else:
        near_lost_count += 1

        if near_lost_count >= LINE_LOST_RESET_FRAMES:
            near_lost_count = LINE_LOST_RESET_FRAMES
            near_last_x = IMAGE_CENTER_X
            near_last_valid = False

    stop_blobs = find_stop_blocks(
        img,
        ROI_STOP
    )

    stop_block_count = len(stop_blobs)

    mid_cross_candidate = (
        mid_result.valid and
        mid_result.horizontal and
        mid_result.w >= CROSS_MIN_WIDTH and
        mid_result.h >= CROSS_MIN_HEIGHT
    )

    line_support_valid = (
        far_result.valid or
        near_result.valid
    )

    cross_candidate = (
        mid_cross_candidate and
        line_support_valid
    )

    stop_enter_candidate = (
        stop_block_count >=
        STOP_ENTER_THRESHOLD
    )

    stop_leave_candidate = (
        stop_block_count <=
        STOP_LEAVE_THRESHOLD
    )

    cross_enter_event = False
    cross_leave_event = False

    stop_enter_event = False
    stop_leave_event = False

    if cross_candidate:
        cross_detect_count += 1
        cross_release_count = 0

        if cross_detect_count >= CROSS_CONFIRM_FRAMES:
            cross_detect_count = CROSS_CONFIRM_FRAMES

            if not cross_valid:
                cross_valid = True
                cross_enter_event = True
                cross_total_count += 1

    else:
        cross_detect_count = 0

        if cross_valid:
            cross_release_count += 1

            if cross_release_count >= CROSS_RELEASE_FRAMES:
                cross_release_count = 0
                cross_valid = False
                cross_leave_event = True

        else:
            cross_release_count = 0

    if not stop_valid:
        stop_release_count = 0

        if stop_enter_candidate:
            stop_confirm_count += 1

            if stop_confirm_count >= STOP_CONFIRM_FRAMES:
                stop_confirm_count = 0
                stop_valid = True
                stop_enter_event = True
                stop_total_count += 1

        else:
            stop_confirm_count = 0

    else:
        stop_confirm_count = 0

        if stop_leave_candidate:
            stop_release_count += 1

            if stop_release_count >= STOP_RELEASE_FRAMES:
                stop_release_count = 0
                stop_valid = False
                stop_leave_event = True

        else:
            stop_release_count = 0

    line_control_valid = False
    line_control_source = LINE_SOURCE_NONE

    line_control_x = IMAGE_CENTER_X
    line_control_error = 0

    if not cross_valid:
        if near_result.valid:
            line_control_valid = True
            line_control_source = LINE_SOURCE_NEAR

            line_control_x = near_result.cx
            line_control_error = near_result.error

            line_control_lost_count = 0

        elif mid_result.valid:
            mid_jump = abs(
                mid_result.cx - line_control_last_x
            )

            if (
                not line_control_last_valid or
                mid_jump <= MID_FALLBACK_MAX_JUMP
            ):
                line_control_valid = True
                line_control_source = LINE_SOURCE_MID

                line_control_x = (
                    line_control_last_x +
                    mid_result.cx
                ) // 2

                line_control_error = (
                    line_control_x -
                    IMAGE_CENTER_X
                )

                line_control_lost_count = 0

        if not line_control_valid:
            line_control_lost_count += 1

            if (
                line_control_last_valid and
                line_control_lost_count <= LINE_HOLD_FRAMES
            ):
                line_control_valid = True
                line_control_source = LINE_SOURCE_NONE

                line_control_x = line_control_last_x
                line_control_error = (
                    line_control_x -
                    IMAGE_CENTER_X
                )

            else:
                line_control_valid = False
                line_control_source = LINE_SOURCE_NONE
                line_control_x = IMAGE_CENTER_X
                line_control_error = 0

    else:
        line_control_valid = False
        line_control_source = LINE_SOURCE_NONE
        line_control_x = IMAGE_CENTER_X
        line_control_error = 0
        line_control_lost_count = 0

    if line_control_valid:
        line_control_last_x = line_control_x
        line_control_last_valid = True

    elif line_control_lost_count > LINE_HOLD_FRAMES:
        line_control_last_x = IMAGE_CENTER_X
        line_control_last_valid = False

    road_event = ROAD_EVENT_NONE

    if cross_enter_event:
        road_event = ROAD_EVENT_CROSS_ENTER

        line_control_last_x = IMAGE_CENTER_X
        line_control_last_valid = False
        line_control_lost_count = 0

        near_last_x = IMAGE_CENTER_X
        near_last_valid = False
        near_lost_count = 0

        print(
            "EVENT CROSS ENTER",
            "total=",
            cross_total_count
        )

    elif cross_leave_event:
        road_event = ROAD_EVENT_CROSS_LEAVE

        line_control_last_x = IMAGE_CENTER_X
        line_control_last_valid = False
        line_control_lost_count = 0

        near_last_x = IMAGE_CENTER_X
        near_last_valid = False
        near_lost_count = 0

        print(
            "EVENT CROSS LEAVE",
            "total=",
            cross_total_count
        )

    elif stop_enter_event:
        road_event = ROAD_EVENT_STOP_ENTER

        print(
            "EVENT STOP ENTER",
            "blocks=",
            stop_block_count,
            "total=",
            stop_total_count
        )

    elif stop_leave_event:
        road_event = ROAD_EVENT_STOP_LEAVE

        print(
            "EVENT STOP LEAVE",
            "blocks=",
            stop_block_count,
            "total=",
            stop_total_count
        )

    # 事件立即发送，防止50ms周期遗漏
    if road_event != ROAD_EVENT_NONE:
        send_road_event_state(
            cross_total_count,
            stop_total_count,
            road_event
        )

    now_uart_ms = time.ticks_ms()

    if time.ticks_diff(
        now_uart_ms,
        last_uart_send_ms
    ) >= UART_SEND_INTERVAL_MS:
        last_uart_send_ms = now_uart_ms

        send_road_line_state(
            line_control_valid,
            line_control_x,
            line_control_error,
            line_control_source,
            cross_valid,
            stop_valid
        )

        send_road_event_state(
            cross_total_count,
            stop_total_count,
            ROAD_EVENT_NONE
        )

    draw_roi(img, ROI_FAR, (0, 0, 255))
    draw_roi(img, ROI_MID, (0, 255, 0))
    draw_roi(img, ROI_NEAR, (255, 255, 0))
    draw_roi(img, ROI_STOP, (255, 0, 255))

    draw_line_result(
        img,
        far_result,
        (0, 0, 255)
    )

    draw_line_result(
        img,
        mid_result,
        (0, 255, 0)
    )

    draw_line_result(
        img,
        near_result,
        (255, 0, 0)
    )

    draw_stop_blocks(
        img,
        stop_blobs,
        (255, 0, 255)
    )

    img.draw_line(
        IMAGE_CENTER_X,
        0,
        IMAGE_CENTER_X,
        IMAGE_HEIGHT - 1,
        color=(255, 255, 255),
        thickness=1
    )

    if line_control_valid:
        img.draw_string(
            2,
            2,
            "X=" + str(line_control_x),
            color=(255, 255, 255),
            scale=1
        )

        img.draw_string(
            2,
            18,
            "E=" + str(line_control_error),
            color=(255, 255, 255),
            scale=1
        )

        if line_control_source == LINE_SOURCE_NEAR:
            source_text = "N"

        elif line_control_source == LINE_SOURCE_MID:
            source_text = "M"

        else:
            source_text = "H"

        img.draw_string(
            90,
            2,
            source_text,
            color=(255, 255, 0),
            scale=1
        )

    elif cross_valid:
        img.draw_string(
            2,
            2,
            "CROSS",
            color=(255, 255, 0),
            scale=1
        )

    else:
        img.draw_string(
            2,
            2,
            "LINE LOST",
            color=(255, 0, 0),
            scale=1
        )

    img.draw_string(
        2,
        34,
        "B=" + str(stop_block_count),
        color=(255, 0, 255),
        scale=1
    )

    img.draw_string(
        205,
        2,
        "C=" + str(cross_total_count),
        color=(255, 255, 255),
        scale=1
    )

    img.draw_string(
        205,
        18,
        "S=" + str(stop_total_count),
        color=(255, 255, 255),
        scale=1
    )

    img.draw_string(
        205,
        34,
        "P=" + str(active_profile_id),
        color=(255, 255, 255),
        scale=1
    )

    lcd.display(img)

    now_ms = time.ticks_ms()

    if time.ticks_diff(
        now_ms,
        last_print_ms
    ) >= DEBUG_PRINT_INTERVAL_MS:
        last_print_ms = now_ms

        print(
            "TX",
            "line_valid=",
            bool_to_int(line_control_valid),
            "source=",
            line_control_source,
            "x=",
            line_control_x,
            "error=",
            line_control_error,
            "cross=",
            bool_to_int(cross_valid),
            "stop=",
            bool_to_int(stop_valid),
            "cross_total=",
            cross_total_count,
            "stop_total=",
            stop_total_count,
            "fps=",
            clock.fps()
        )

    gc.collect()
