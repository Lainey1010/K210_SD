# -*- coding: utf-8 -*-

import gc
import sys
import time

import image
import lcd
import sensor

from maix import KPU


# ============================================================
# 公共模块路径
# ============================================================

COMMON_DIR = "/sd/common"

if COMMON_DIR not in sys.path:
    sys.path.append(COMMON_DIR)

import vision_uart


# ============================================================
# 圆框数字 1/2/3
# 比赛持续搜索 + STM32串口输出测试
#
# K210职责：
#
#   1. 持续搜索数字1/2/3
#   2. 5个有效检测中3票确认
#   3. 连续3帧没有可靠目标后清空旧历史
#   4. 新数字出现后立即重新建立识别
#   5. 通过统一7字节协议发送给STM32
#
# K210不负责：
#
#   1. 保存起点数字
#   2. 比较起点数字
#   3. 决定停车
#
# 这些以后全部由STM32完成。
#
# 请使用UTF-8编码保存。
# ============================================================


# ============================================================
# 模型参数
# ============================================================

MODEL_PATH = "/sd/yuankuang_shuzi/model-297142.kmodel"

INPUT_W = 224
INPUT_H = 224

# MaixHub导出的标签顺序。
# 不允许自行修改顺序。
LABELS = [
    "1",
    "3",
    "2"
]

ANCHORS = (
    1.03, 1.06,
    1.50, 1.53,
    1.78, 1.81,
    2.38, 2.41,
    1.25, 1.22,
)


# ============================================================
# YOLO参数
# ============================================================

CONFIDENCE_THRESHOLD = 0.50
NMS_THRESHOLD = 0.30


# ============================================================
# 安全识别区域
# ============================================================

SAFE_MARGIN = 16

SAFE_X1 = SAFE_MARGIN
SAFE_Y1 = SAFE_MARGIN

SAFE_X2 = INPUT_W - SAFE_MARGIN - 1
SAFE_Y2 = INPUT_H - SAFE_MARGIN - 1

SAFE_W = INPUT_W - SAFE_MARGIN * 2
SAFE_H = INPUT_H - SAFE_MARGIN * 2


# ============================================================
# 运动搜索识别参数
# ============================================================

# 最近最多保留5次可靠检测。
HISTORY_SIZE = 5

# 至少3票确认。
VOTES_REQUIRED = 3

# 获胜数字的平均置信度不能低于0.60。
MIN_AVERAGE_CONFIDENCE = 0.60


# ============================================================
# 旧目标清除参数
#
# 连续3帧没有“SAFE可靠检测”：
#
# history清空
# stable_digit清空
# valid变为0
#
# 下一次目标出现时完全重新建立。
# ============================================================

RESET_AFTER_LOST_FRAMES = 3


# ============================================================
# 串口协议
# ============================================================

CMD_DIGIT_RESULT = 0x01

UART_BAUDRATE = 115200


# ============================================================
# 串口发送周期
#
# 每帧发送一次其实也完全够用。
#
# 7字节 × 十几/几十FPS对于115200来说压力很小。
# ============================================================

UART_SEND_DIV = 1


# ============================================================
# 调试
# ============================================================

DEBUG_PRINT = True

LCD_UPDATE_DIV = 1


# ============================================================
# 状态
# ============================================================

history = []

stable_digit = None
stable_score = 0.0
stable_valid = False

lost_count = 0

current_x = 0
current_y = 0

frame_count = 0


# ============================================================
# 摄像头
# ============================================================

def init_camera():

    sensor.reset()

    sensor.set_pixformat(
        sensor.RGB565
    )

    sensor.set_framesize(
        sensor.QVGA
    )

    # --------------------------------------------------------
    # 320x240中央裁剪成224x224。
    #
    # 不resize，不拉伸。
    # --------------------------------------------------------

    sensor.set_windowing(
        (
            INPUT_W,
            INPUT_H
        )
    )

    sensor.set_hmirror(
        False
    )

    sensor.set_vflip(
        False
    )

    sensor.set_auto_exposure(
        True
    )

    sensor.set_auto_gain(
        True
    )

    sensor.set_auto_whitebal(
        True
    )

    sensor.set_brightness(
        2
    )

    sensor.set_contrast(
        1
    )

    sensor.set_saturation(
        0
    )

    print(
        "WAIT CAMERA AUTO ADJUST..."
    )

    sensor.skip_frames(
        time=5000
    )

    sensor.run(
        1
    )

    print(
        "CAMERA READY"
    )


# ============================================================
# 当前最高置信度目标
# ============================================================

def select_best_object(objects):

    if not objects:
        return None

    best = None
    best_score = -1.0

    for obj in objects:

        score = float(
            obj[5]
        )

        if score > best_score:

            best = obj
            best_score = score

    return best


# ============================================================
# 安全区判断
# ============================================================

def is_inside_safe_area(obj):

    x = int(
        obj[0]
    )

    y = int(
        obj[1]
    )

    w = int(
        obj[2]
    )

    h = int(
        obj[3]
    )

    x2 = x + w - 1
    y2 = y + h - 1

    if x < SAFE_X1:
        return False

    if y < SAFE_Y1:
        return False

    if x2 > SAFE_X2:
        return False

    if y2 > SAFE_Y2:
        return False

    return True


# ============================================================
# 更新目标中心
# ============================================================

def update_position(obj):

    global current_x
    global current_y

    x = int(
        obj[0]
    )

    y = int(
        obj[1]
    )

    w = int(
        obj[2]
    )

    h = int(
        obj[3]
    )

    current_x = (
        x + w // 2
    )

    current_y = (
        y + h // 2
    )


# ============================================================
# 清空当前数字
#
# 注意：
# 这里只清视觉当前目标。
#
# STM32以后保存的起点数字不会受到任何影响。
# ============================================================

def reset_digit_state():

    global history

    global stable_digit
    global stable_score
    global stable_valid

    history = []

    stable_digit = None
    stable_score = 0.0
    stable_valid = False


# ============================================================
# 加入投票历史
# ============================================================

def add_history(obj):

    global history

    class_id = int(
        obj[4]
    )

    score = float(
        obj[5]
    )

    digit = LABELS[
        class_id
    ]

    history.append(
        (
            digit,
            score
        )
    )

    while (
        len(history)
        > HISTORY_SIZE
    ):

        history.pop(
            0
        )


# ============================================================
# 数字投票
# ============================================================

def update_stable_digit():

    global stable_digit
    global stable_score
    global stable_valid


    if len(history) < VOTES_REQUIRED:

        stable_valid = False

        return False


    vote_count = {
        "1": 0,
        "2": 0,
        "3": 0
    }

    score_sum = {
        "1": 0.0,
        "2": 0.0,
        "3": 0.0
    }


    for item in history:

        digit = item[0]
        score = item[1]

        vote_count[
            digit
        ] += 1

        score_sum[
            digit
        ] += score


    winner = None
    winner_votes = 0


    for digit in (
        "1",
        "2",
        "3"
    ):

        votes = vote_count[
            digit
        ]

        if votes > winner_votes:

            winner = digit
            winner_votes = votes


    if winner is None:

        stable_valid = False
        return False


    if winner_votes < VOTES_REQUIRED:

        stable_valid = False
        return False


    average_score = (
        score_sum[winner]
        / winner_votes
    )


    if (
        average_score
        < MIN_AVERAGE_CONFIDENCE
    ):

        stable_valid = False
        return False


    stable_digit = winner
    stable_score = average_score
    stable_valid = True

    return True


# ============================================================
# 没有可靠SAFE检测
#
# 注意这里和之前版本有一个重要区别：
#
# 不只是“完全没有YOLO框”才算lost。
#
# EDGE同样不能作为可靠数字确认，
# 因此连续EDGE也会逐渐清掉旧数字历史。
# ============================================================

def process_no_safe_detection():

    global lost_count

    lost_count += 1


    if (
        lost_count
        == RESET_AFTER_LOST_FRAMES
    ):

        reset_digit_state()

        if DEBUG_PRINT:

            print(
                "SEARCH RESET lost=%d"
                % lost_count
            )


# ============================================================
# 发送数字结果给STM32
# ============================================================

def send_digit_result():

    # --------------------------------------------------------
    # 已经获得稳定数字。
    # --------------------------------------------------------

    if (
        stable_valid
        and
        stable_digit is not None
    ):

        digit = int(
            stable_digit
        )

        valid = 1

        confidence = int(
            stable_score * 100
        )


    # --------------------------------------------------------
    # 当前无稳定数字。
    # --------------------------------------------------------

    else:

        digit = 0
        valid = 0
        confidence = 0


    # --------------------------------------------------------
    # AA 55 01 DIGIT VALID CONF CHECK
    # --------------------------------------------------------

    return vision_uart.send_frame(
        CMD_DIGIT_RESULT,
        digit,
        valid,
        confidence
    )


# ============================================================
# 绘制安全区
# ============================================================

def draw_safe_area(img):

    img.draw_rectangle(
        SAFE_X1,
        SAFE_Y1,
        SAFE_W,
        SAFE_H,
        color=(
            0,
            255,
            0
        ),
        thickness=2
    )


# ============================================================
# 绘制当前目标
# ============================================================

def draw_object(
    img,
    obj,
    safe
):

    x = int(
        obj[0]
    )

    y = int(
        obj[1]
    )

    w = int(
        obj[2]
    )

    h = int(
        obj[3]
    )

    class_id = int(
        obj[4]
    )

    score = float(
        obj[5]
    )

    digit = LABELS[
        class_id
    ]


    if safe:

        color = (
            0,
            255,
            0
        )

        prefix = "SAFE"

    else:

        color = (
            255,
            0,
            0
        )

        prefix = "EDGE"


    img.draw_rectangle(
        x,
        y,
        w,
        h,
        color=color,
        thickness=2
    )


    img.draw_cross(
        current_x,
        current_y,
        color=(
            255,
            255,
            255
        ),
        size=6,
        thickness=2
    )


    img.draw_string(
        2,
        2,
        "%s:%s %.2f"
        % (
            prefix,
            digit,
            score
        ),
        color=color,
        scale=1
    )


# ============================================================
# LCD稳定结果
# ============================================================

def draw_result(img):

    if stable_valid:

        img.draw_string(
            2,
            18,
            "TX D:%s V:1 C:%d"
            % (
                stable_digit,
                int(
                    stable_score * 100
                )
            ),
            color=(
                0,
                255,
                255
            ),
            scale=1
        )

    else:

        img.draw_string(
            2,
            18,
            "TX D:0 V:0 C:0",
            color=(
                255,
                255,
                0
            ),
            scale=1
        )


# ============================================================
# 主程序
# ============================================================

def main():

    global frame_count
    global lost_count

    detector = KPU()

    model_loaded = False


    try:

        # ----------------------------------------------------
        # 串口
        #
        # 视觉模块目前只需要K210 -> STM32，
        # 因此这里只启用TX。
        # ----------------------------------------------------

        vision_uart.init(
            tx_pin=8,
            rx_pin=None,
            baudrate=UART_BAUDRATE,
            force_reinit=True
        )


        # ----------------------------------------------------
        # LCD
        # ----------------------------------------------------

        lcd.init()

        lcd.clear(
            lcd.BLACK
        )


        # ----------------------------------------------------
        # Camera
        # ----------------------------------------------------

        init_camera()


        print("")
        print("==============================")
        print("DIGIT SEARCH + UART TEST")
        print("==============================")

        print(
            "MODEL =",
            MODEL_PATH
        )

        print(
            "LABELS =",
            LABELS
        )

        print(
            "UART = 115200"
        )

        print(
            "TX = IO8 -> STM32 PA3"
        )

        print(
            "CMD_DIGIT_RESULT = 0x01"
        )

        print(
            "FRAME = AA 55 01 DIGIT VALID CONF CHECK"
        )


        # ----------------------------------------------------
        # KPU
        # ----------------------------------------------------

        detector.load_kmodel(
            MODEL_PATH
        )

        model_loaded = True


        detector.init_yolo2(
            ANCHORS,

            anchor_num=5,

            img_w=224,
            img_h=224,

            net_w=224,
            net_h=224,

            layer_w=7,
            layer_h=7,

            threshold=CONFIDENCE_THRESHOLD,

            nms_value=NMS_THRESHOLD,

            classes=3
        )


        print(
            "MODEL READY"
        )

        print(
            "SEARCH STARTED"
        )

        print("")


        # ====================================================
        # 主循环
        # ====================================================

        while True:

            frame_count += 1


            # ------------------------------------------------
            # 摄像头
            # ------------------------------------------------

            img = sensor.snapshot()


            start_ms = time.ticks_ms()


            # ------------------------------------------------
            # KPU
            # ------------------------------------------------

            img.pix_to_ai()


            detector.run_with_output(
                img
            )


            objects = (
                detector.regionlayer_yolo2()
            )


            elapsed_ms = time.ticks_diff(
                time.ticks_ms(),
                start_ms
            )


            best_obj = select_best_object(
                objects
            )


            draw_safe_area(
                img
            )


            # =================================================
            # 找到YOLO目标
            # =================================================

            if best_obj is not None:

                safe = is_inside_safe_area(
                    best_obj
                )

                update_position(
                    best_obj
                )

                draw_object(
                    img,
                    best_obj,
                    safe
                )


                class_id = int(
                    best_obj[4]
                )

                digit = LABELS[
                    class_id
                ]

                score = float(
                    best_obj[5]
                )


                # ---------------------------------------------
                # SAFE：
                # 可靠检测。
                # ---------------------------------------------

                if safe:

                    lost_count = 0


                    add_history(
                        best_obj
                    )


                    update_stable_digit()


                    if DEBUG_PRINT:

                        print(
                            "SAFE "
                            "frame=%d "
                            "digit=%s "
                            "score=%.3f "
                            "hist=%d "
                            "valid=%d"
                            % (
                                frame_count,
                                digit,
                                score,
                                len(history),
                                1
                                if stable_valid
                                else 0
                            )
                        )


                # ---------------------------------------------
                # EDGE：
                #
                # 能看到，但不能作为可靠投票。
                # 同样视为“没有SAFE目标”。
                # ---------------------------------------------

                else:

                    process_no_safe_detection()


                    if DEBUG_PRINT:

                        print(
                            "EDGE "
                            "frame=%d "
                            "digit=%s "
                            "score=%.3f "
                            "lost=%d"
                            % (
                                frame_count,
                                digit,
                                score,
                                lost_count
                            )
                        )


            # =================================================
            # 完全没有YOLO目标
            # =================================================

            else:

                process_no_safe_detection()


                if DEBUG_PRINT:

                    print(
                        "SEARCH "
                        "frame=%d "
                        "lost=%d "
                        "valid=%d"
                        % (
                            frame_count,
                            lost_count,
                            1
                            if stable_valid
                            else 0
                        )
                    )


            # =================================================
            # UART发送
            # =================================================

            if (
                frame_count
                % UART_SEND_DIV
                == 0
            ):

                send_ok = (
                    send_digit_result()
                )


                if (
                    DEBUG_PRINT
                    and
                    not send_ok
                ):

                    print(
                        "UART SEND ERROR"
                    )


            # =================================================
            # LCD
            # =================================================

            draw_result(
                img
            )


            img.draw_string(
                2,
                202,
                "lost:%d %dms"
                % (
                    lost_count,
                    elapsed_ms
                ),
                color=(
                    255,
                    255,
                    255
                ),
                scale=1
            )


            if (
                frame_count
                % LCD_UPDATE_DIV
                == 0
            ):

                lcd.display(
                    img
                )


            # ------------------------------------------------
            # GC
            # ------------------------------------------------

            if (
                frame_count
                % 10
                == 0
            ):

                gc.collect()


    except Exception as error:

        print("")
        print(
            "DIGIT UART TEST ERROR:"
        )

        sys.print_exception(
            error
        )

        raise


    finally:

        if model_loaded:

            detector.deinit()

        vision_uart.deinit()

        gc.collect()


# ============================================================
# 入口
# ============================================================

if __name__ == "__main__":

    main()