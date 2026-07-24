# -*- coding: utf-8 -*-
"""
K210 / MaixPy standalone test for model-297142.kmodel.

Run this file from CanMV IDE. It does not change /sd/main.py and does not
initialize UART, so it can be tested without affecting the existing projects.
"""

import gc
import sys
import time

import KPU as kpu
import image
import lcd
import sensor


MODEL_PATH = "/sd/yuankuang_shuzi/model-297142.kmodel"
INPUT_SIZE = (224, 224)

# Keep the exact class order exported by MaixHub.
LABELS = ["1", "3", "2"]
ANCHORS = [
    1.03, 1.06,
    1.50, 1.53,
    1.78, 1.81,
    2.38, 2.41,
    1.25, 1.22,
]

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
    x, y, width, height = obj.rect()
    class_id = obj.classid()
    score = obj.value()
    label = LABELS[class_id]

    img.draw_rectangle((x, y, width, height), color=(255, 0, 0), thickness=2)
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
    task = None

    try:
        lcd.init(type=1)
        lcd.rotation(0)
        lcd.clear(lcd.BLACK)
        init_camera()

        print("MODEL =", MODEL_PATH)
        print("LABELS =", LABELS)
        print("Loading model...")

        task = kpu.load(MODEL_PATH)
        kpu.init_yolo2(
            task,
            CONFIDENCE_THRESHOLD,
            NMS_THRESHOLD,
            len(ANCHORS) // 2,
            ANCHORS,
        )

        print("Model loaded. Detection started.")

        while True:
            img = sensor.snapshot()
            start_ms = time.ticks_ms()
            objects = kpu.run_yolo2(task, img)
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
        if task is not None:
            kpu.deinit(task)
        gc.collect()


if __name__ == "__main__":
    main()
