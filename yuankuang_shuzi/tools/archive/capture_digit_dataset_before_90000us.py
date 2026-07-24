# -*- coding: utf-8 -*-

import sensor
import image
import lcd
import time
import os
import gc

# ============================================================
# 圆框数字数据集采集程序
#
# 只区分数字类别：
#   1
#   2
#   3
#
# 保存目录：
#   /sd/yuankuang_shuzi/dataset/1/
#   /sd/yuankuang_shuzi/dataset/2/
#   /sd/yuankuang_shuzi/dataset/3/
#
# 请使用 UTF-8 编码保存。
# ============================================================

JPEG_QUALITY = 90


def ensure_directory(path):
    """逐级创建文件夹。"""

    current_path = ""

    for part in path.split("/"):
        if not part:
            continue

        current_path += "/" + part

        try:
            os.stat(current_path)
        except Exception:
            try:
                os.mkdir(current_path)
                print("CREATE DIR:", current_path)
            except Exception as error:
                print("CREATE DIR ERROR:", current_path, error)


def get_next_image_index(folder_path):
    """
    获取下一张图片编号，避免再次运行时覆盖旧照片。

    文件名格式：
        digit_1_00001.jpg
    """

    max_index = 0

    try:
        file_names = os.listdir(folder_path)
    except Exception:
        return 1

    for file_name in file_names:
        if not file_name.lower().endswith(".jpg"):
            continue

        try:
            name_without_ext = file_name[:-4]
            image_index = int(name_without_ext.split("_")[-1])

            if image_index > max_index:
                max_index = image_index

        except Exception:
            pass

    return max_index + 1



def init_camera():
    print("CAMERA INIT START")

    sensor.reset()
    sensor.set_pixformat(sensor.RGB565)
    sensor.set_framesize(sensor.QVGA)

    sensor.set_hmirror(False)
    sensor.set_vflip(False)

    # 适当提高画面亮度和对比度。
    sensor.set_brightness(1)
    sensor.set_contrast(1)
    sensor.set_saturation(0)

    # 先开启自动曝光、自动增益和自动白平衡，
    # 让摄像头适应当前环境。
    sensor.set_auto_exposure(True)
    sensor.set_auto_gain(True)
    sensor.set_auto_whitebal(True)

    print("WAIT AUTO EXPOSURE...")
    sensor.skip_frames(time=5000)

    # 尝试读取自动曝光结果。
    try:
        current_exposure = sensor.get_exposure_us()
        print("AUTO EXPOSURE US:", current_exposure)
    except Exception as error:
        current_exposure = None
        print("GET EXPOSURE ERROR:", error)

    # 尝试读取自动增益结果。
    try:
        current_gain = sensor.get_gain_db()
        print("AUTO GAIN DB:", current_gain)
    except Exception as error:
        current_gain = None
        print("GET GAIN ERROR:", error)

    # 如果固件支持读取曝光值，则在自动曝光值基础上
    # 增加约40%的曝光时间，并锁定曝光。
    if current_exposure is not None:
        fixed_exposure = int(current_exposure * 1.4)

        # 避免曝光过长造成严重运动模糊。
        if fixed_exposure < 30000:
            fixed_exposure = 30000

        if fixed_exposure > 120000:
            fixed_exposure = 120000

        sensor.set_auto_exposure(
            False,
            exposure_us=fixed_exposure
        )

        print("FIXED EXPOSURE US:", fixed_exposure)

    else:
        # 某些亚博固件无法读取曝光值时，
        # 使用固定曝光作为备用方案。
        fixed_exposure = 60000

        sensor.set_auto_exposure(
            False,
            exposure_us=fixed_exposure
        )

        print("FALLBACK EXPOSURE US:", fixed_exposure)

    # 锁定增益，避免采集过程中画面忽明忽暗。
    if current_gain is not None:
        fixed_gain = current_gain + 3

        if fixed_gain < 6:
            fixed_gain = 6

        if fixed_gain > 18:
            fixed_gain = 18

        sensor.set_auto_gain(
            False,
            gain_db=fixed_gain
        )

        print("FIXED GAIN DB:", fixed_gain)

    else:
        fixed_gain = 12

        sensor.set_auto_gain(
            False,
            gain_db=fixed_gain
        )

        print("FALLBACK GAIN DB:", fixed_gain)

    # 白平衡继续自动，防止颜色明显偏色。
    sensor.set_auto_whitebal(True)

    # 等待固定参数生效。
    sensor.skip_frames(time=1500)

    print("CAMERA INIT FINISHED")


def init_lcd():
    try:
        lcd.init()
        lcd.clear(lcd.BLACK)

        print("LCD INIT FINISHED")
        return True

    except Exception as error:
        print("LCD INIT ERROR:", error)
        return False


def draw_status(img, line_1, line_2="", line_3=""):
    img.draw_rectangle(
        0,
        0,
        320,
        54,
        color=(0, 0, 0),
        fill=True
    )

    img.draw_string(
        4,
        3,
        line_1,
        color=(255, 255, 255),
        scale=1
    )

    img.draw_string(
        4,
        20,
        line_2,
        color=(255, 255, 255),
        scale=1
    )

    img.draw_string(
        4,
        37,
        line_3,
        color=(255, 255, 255),
        scale=1
    )


def run_preview(lcd_available):
    print("")
    print("PREVIEW START")
    print("Digit:", DIGIT)
    print("Preview seconds:", PREVIEW_SECONDS)
    print("")

    start_ms = time.ticks_ms()

    while True:
        elapsed_ms = time.ticks_diff(
            time.ticks_ms(),
            start_ms
        )

        elapsed_seconds = elapsed_ms // 1000

        if elapsed_seconds >= PREVIEW_SECONDS:
            break

        remaining_seconds = PREVIEW_SECONDS - elapsed_seconds

        img = sensor.snapshot()

        draw_status(
            img,
            "PREVIEW",
            "digit=%d" % DIGIT,
            "capture after %ds" % remaining_seconds
        )

        if lcd_available:
            lcd.display(img)

        gc.collect()

    print("PREVIEW FINISHED")


def capture_images(folder_path, lcd_available):
    start_index = get_next_image_index(folder_path)
    success_count = 0

    print("")
    print("CAPTURE START")
    print("Digit:", DIGIT)
    print("Folder:", folder_path)
    print("Start index:", start_index)
    print("Capture count:", CAPTURE_COUNT)
    print("Interval ms:", INTERVAL_MS)
    print("")

    for number in range(CAPTURE_COUNT):
        loop_start_ms = time.ticks_ms()

        image_index = start_index + number

        file_name = "digit_%d_%05d.jpg" % (
            DIGIT,
            image_index
        )

        file_path = folder_path + "/" + file_name

        # 获取原始图像。
        img = sensor.snapshot()

        try:
            # 先保存干净图片。
            # 屏幕上的文字不会被保存进训练图片。
            img.save(
                file_path,
                quality=JPEG_QUALITY
            )

            success_count += 1

            print(
                "SAVE %d/%d: %s"
                % (
                    success_count,
                    CAPTURE_COUNT,
                    file_path
                )
            )

        except Exception as error:
            print("SAVE ERROR:", file_path, error)

        # 保存后再绘制屏幕信息。
        draw_status(
            img,
            "CAPTURING %d/%d"
            % (
                number + 1,
                CAPTURE_COUNT
            ),
            "digit=%d" % DIGIT,
            file_name
        )

        if lcd_available:
            lcd.display(img)

        used_ms = time.ticks_diff(
            time.ticks_ms(),
            loop_start_ms
        )

        wait_ms = INTERVAL_MS - used_ms

        if wait_ms > 0:
            time.sleep_ms(wait_ms)

        gc.collect()

    print("")
    print("CAPTURE FINISHED")
    print("Success count:", success_count)
    print("Folder:", folder_path)


def show_finished(lcd_available, folder_path):
    start_ms = time.ticks_ms()

    while time.ticks_diff(
        time.ticks_ms(),
        start_ms
    ) < 3000:

        img = sensor.snapshot()

        draw_status(
            img,
            "CAPTURE FINISHED",
            "digit=%d count=%d"
            % (
                DIGIT,
                CAPTURE_COUNT
            ),
            folder_path
        )

        if lcd_available:
            lcd.display(img)


def check_parameters():
    if ACTION != "capture":
        raise ValueError("ACTION must be capture")

    if DIGIT not in (1, 2, 3):
        raise ValueError("DIGIT must be 1, 2 or 3")

    if CAPTURE_COUNT <= 0:
        raise ValueError("CAPTURE_COUNT must be greater than 0")

    if PREVIEW_SECONDS < 0:
        raise ValueError("PREVIEW_SECONDS cannot be negative")

    if INTERVAL_MS < 100:
        raise ValueError("INTERVAL_MS is too small")


def main():
    gc.collect()

    check_parameters()

    save_folder = (
        "/sd/yuankuang_shuzi/dataset/"
        + str(DIGIT)
    )

    ensure_directory(save_folder)

    lcd_available = init_lcd()
    init_camera()

    run_preview(lcd_available)
    capture_images(save_folder, lcd_available)
    show_finished(lcd_available, save_folder)

    gc.collect()


main()