# 圆框数字正式模块

> 正式部署日期：2026-07-24  
> 目标平台：K210，MicroPython v2.1.1，CanMV_Yahboom

## 正式运行文件

| 文件 | 用途 |
|---|---|
| `app.py` | 圆框数字应用入口，由 `/sd/main.py` 导入 |
| `digit_search_uart.py` | 比赛用持续识别与 UART 发送程序 |
| `model-297142.kmodel` | 圆框数字 1/2/3 模型 |

上电启动链：

```text
/sd/main.py
  -> MODE_CIRCLE_DIGIT
  -> /sd/yuankuang_shuzi/app.py
  -> digit_search_uart.main()
```

## 正式识别逻辑

- 模型输入：`224 x 224`
- 标签顺序：`["1", "3", "2"]`
- 持续搜索圆框数字 1/2/3
- 最近 5 次可靠检测中至少 3 票确认
- 获胜数字平均置信度至少 `0.60`
- 连续 3 帧没有 SAFE 可靠检测后清空视觉历史
- K210 只报告当前数字，不保存起点数字、不比较目标、不决定停车

## UART

```text
K210 IO8 TX -> STM32 PA3 USART2_RX
K210 GND    <-> STM32 GND
baudrate    = 115200
```

公共发送模块：

```text
/sd/common/vision_uart.py
```

固定 7 字节帧：

```text
AA 55 01 DIGIT VALID CONF CHECKSUM
```

- `DIGIT`：稳定数字 1、2、3；无稳定结果时为 0
- `VALID`：稳定结果为 1，否则为 0
- `CONF`：平均置信度百分数 0～100
- `CHECKSUM`：前 6 字节累加和低 8 位

## 辅助目录

```text
/sd/yuankuang_shuzi/test/   模型、UART 和历史测试脚本
/sd/yuankuang_shuzi/tools/  数据采集工具
/sd/yuankuang_shuzi/dataset/ 训练数据
```

MaixHub 原始示例使用旧式 `import KPU as kpu`，不适用于当前雅博固件，只能作为导出参数参考。正式程序使用：

```python
from maix import KPU
```

## 脱机上电验证

1. 在 CanMV IDE 中停止当前程序。
2. 断开 USB 和 K210 电源，等待 2～3 秒。
3. 单独给 K210 上电，不点击 IDE 运行。
4. 等待约 1.5 秒启动延时和 5 秒相机自动调整。
5. LCD 应显示绿色安全区和 `TX D:0 V:0 C:0`。
6. 放入数字后应显示 `TX D:数字 V:1 C:置信度`。
7. STM32 应持续收到命令 `0x01`。

也可在 CanMV IDE 中单独打开 `/sd/yuankuang_shuzi/digit_search_uart.py` 运行调试。
