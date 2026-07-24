# 圆框数字模型 297142

部署目录：`/sd/yuankuang_shuzi/`

## 文件

| 文件 | 用途 |
|---|---|
| `model-297142.kmodel` | K210 模型 |
| `test_model_297142.py` | 推荐的雅博 CanMV 固件兼容测试脚本，不初始化 UART |
| `maixhub_main_297142.py` | MaixHub 原始导出示例，模型路径已改为当前目录；其旧式 `import KPU` 接口不适用于当前雅博固件 |
| `maixhub_report_297142.json` | 训练与导出报告 |

模型输入为 `224 x 224`，检测类别顺序必须保持为：

```python
["1", "3", "2"]
```

模型导出报告中的最佳验证结果为 `0.897`（epoch 80）。

## 测试

1. 将 SD 卡插入 K210，并在 CanMV IDE 中连接开发板。
2. 打开 `/sd/yuankuang_shuzi/test_model_297142.py`。
3. 点击运行。屏幕会显示检测框、数字、置信度和单帧推理耗时。
4. 串口终端会输出 `digit`、`score` 和 `rect`。

该脚本不会修改 `/sd/main.py`，不会改变当前默认的道路识别启动模式，也不会占用 UART 引脚。

当前开发板显示为 `MicroPython v2.1.1 / CanMV_Yahboom / K210`，因此测试脚本使用：

```python
from maix import KPU
```

以及 `KPU()`、`load_kmodel()`、`run_with_output()` 和 `regionlayer_yolo2()` 对象式接口。不要替换为 MaixHub 原始示例中的 `import KPU as kpu`。

如画面方向与实际安装相反，修改 `init_camera()` 中的：

```python
sensor.set_hmirror(False)
sensor.set_vflip(False)
```

如漏检较多，可将 `CONFIDENCE_THRESHOLD` 从 `0.50` 调低到 `0.40`；误检较多则调高。
