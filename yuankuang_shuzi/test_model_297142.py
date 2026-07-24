# -*- coding: utf-8 -*-
"""
K210 / MaixPy standalone test for model-297142.kmodel.

Run this file from CanMV IDE. It does not change /sd/main.py and does not
initialize UART, so it can be tested without affecting the existing projects.
"""

import gc
import sys
import time

import image
import lcd
import sensor
from maix import KPU


MODEL_PATH = "/sd/yuankuang_shuzi/model-297142.kmodel"
INPUT_SIZE = (224, 224)

# Keep the exact class order exported by MaixHub.
LABELS = ["1", "3", "2"]
ANCHORS = (
    1.03, 1.06,
    1.50, 1.53,
    1.78, 1.81,
    2.38, 2.41,
    1.25, 1.22,
)

CONFIDENCE_THRESHOLD = 0.50
NMS_THRESHOLD = 0.30


def init_camera():
    sensor.reset()
    sensor.set_pixformat(sensor.RGB565)
    sensor.set_framesize(sensor.QVGA)
    sensor.set_windowing(INPUT_SIZE)
    sensor.set_hmirror(False)
    sensor.set_vflip(False)
    sensor.skip_frames(time=1500)
    sensor.run(1)


def draw_detection(img, obj):
    x = int(obj[0])
    y = int(obj[1])
    width = int(obj[2])
    height = int(obj[3])
    class_id = int(obj[4])
    score = float(obj[5])
    label = LABELS[class_id]

    img.draw_rectangle(x, y, width, height, color=(255, 0, 0))
    img.draw_cross(x + width // 2, y + height // 2, color=(0, 255, 0), size=5)
    img.draw_string(
        x,
        y,
        "%s %.2f" % (label, score),
        color=(255, 0, 0),
        scale=2,
    )

    print(
        "digit=%s score=%.3f rect=(%d,%d,%d,%d)"
        % (label, score, x, y, width, height)
    )


def main():
    detector = KPU()
    model_loaded = False

    try:
        lcd.init()
        lcd.clear(lcd.BLACK)
        init_camera()

        print("MODEL =", MODEL_PATH)
        print("LABELS =", LABELS)
        print("Loading model...")

        detector.load_kmodel(MODEL_PATH)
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
            classes=3,
        )

        print("Model loaded. Detection started.")

        while True:
            img = sensor.snapshot()
            start_ms = time.ticks_ms()
            img.pix_to_ai()
            detector.run_with_output(img)
            objects = detector.regionlayer_yolo2()
            elapsed_ms = time.ticks_diff(time.ticks_ms(), start_ms)

            if objects:
                for obj in objects:
                    draw_detection(img, obj)

            img.draw_string(
                2,
                202,
                "297142 %dms" % elapsed_ms,
                color=(255, 255, 0),
                scale=1,
            )
            lcd.display(img)
            gc.collect()

    except Exception as error:
        print("MODEL TEST ERROR:")
        sys.print_exception(error)
        raise

    finally:
        if model_loaded:
            detector.deinit()
        gc.collect()


if __name__ == "__main__":
    main()
