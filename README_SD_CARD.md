# K210 SD 卡文件说明

> 更新日期：2026-07-23  
> 当前状态：道路识别、数字识别、独立配置和公共 UART 模块均已部署。  
> 注意：K210 写入的部分文件时间显示为 2060 年，该时间不可靠，请以文件用途和文件名判断版本。

## 1. 当前启动模式

K210 上电后首先执行：

```text
/sd/main.py
```

当前设置为：

```python
RUN_MODE = MODE_ROAD
```

即默认启动道路识别。

需要启动数字识别时，只修改 `/sd/main.py` 中这一行：

```python
RUN_MODE = MODE_DIGIT
```

测试结束后如需恢复道路识别，改回：

```python
RUN_MODE = MODE_ROAD
```

## 2. 当前生效文件

下列文件是目前应当使用和维护的最新版本。

| 功能 | 当前生效文件 | 说明 |
|---|---|---|
| 模式启动器 | `/sd/main.py` | 选择道路或数字识别 |
| 公共 UART | `/sd/common/vision_uart.py` | UART 初始化、7 字节组帧、校验和与发送 |
| 公共 UART 测试 | `/sd/common/test_vision_uart.py` | 在 CanMV IDE 中单独测试公共串口模块 |
| 道路配置 | `/sd/config/road_config.py` | LAB 阈值、ROI、十字、停车和发送周期 |
| 数字配置 | `/sd/config/digit_config.py` | 模型、检测、去重、跟踪和 UART 参数 |
| 配置测试 | `/sd/config/test_config.py` | 检查两套配置与数字模型路径 |
| 道路主程序 | `/sd/road_vision/app.py` | 当前道路识别算法 |
| 数字启动器 | `/sd/shuzi_shibie/app.py` | 读取数字配置并执行数字主程序 |
| 数字主程序 | `/sd/shuzi_shibie/projects/medicine_digit/model/digit_detect_stable_293508.py` | 当前真正执行的数字识别算法 |
| 数字模型 | `/sd/shuzi_shibie/projects/medicine_digit/model/model-293508.kmodel` | 当前神经网络模型 |

### 公共串口协议

道路和数字识别当前都通过：

```text
/sd/common/vision_uart.py
```

发送固定 7 字节帧：

```text
AA 55 CMD DATA1 DATA2 DATA3 CHECKSUM
```

道路命令号仍为：

```text
0x30  道路循迹状态
0x31  道路事件状态
```

数字快照命令号仍为：

```text
0x10  快照开始
0x11  数字项目
0x12  快照结束
```

不要在道路或数字程序中重新添加独立的 `UART()`、`fm.register()`、帧头或校验和代码。

### STM32 选择道路参数档位

道路模式支持 STM32 通过 `0x40` 命令动态选择红色 LAB 参数档位：

```text
AA 55 40 PROFILE_ID 00 00 CHECKSUM
```

当前档位：

```text
0 = CURRENT = (0, 40, 52, 7, -8, 47)
1 = OLD     = (0, 20, 42, 7, 2, 67)
2 = BRIGHT  = 预留，尚未启用
3 = DARK    = 预留，尚未启用
```

双向串口标准接线：

```text
K210 TXD -> STM32 PA3（USART2_RX）
K210 RXD <- STM32 PA2（USART2_TX）
K210 GND <-> STM32 GND
```

对应 K210 内部引脚：

```text
K210 IO8 / 插座 TXD -> STM32 PA3 USART2_RX
K210 IO6 / 插座 RXD <- STM32 PA2 USART2_TX
```

道路模式启动时显示 `P=0` 或 `P=1`。独立接收测试文件：

```text
/sd/common/test_road_profile_rx.py
```

修改接线后，建议先在 CanMV IDE 单独运行该文件，不要先运行 `/sd/main.py`。

按 KEY1，预期收到：

```text
RX = ['0xaa', '0x55', '0x40', '0x0', '0x0', '0x0', '0x3f']
```

按 KEY2，预期收到：

```text
RX = ['0xaa', '0x55', '0x40', '0x1', '0x0', '0x0', '0x40']
```

STM32 端已实现 `0x40` 道路参数档位发送。

当前按键对应关系：

```text
KEY1 / PE4 -> CURRENT -> P=0
KEY2 / PE3 -> OLD     -> P=1
KEY3 / PE2 -> BRIGHT  -> 预留
KEY4 / PE1 -> DARK    -> 预留
```

STM32 每次选择档位后，每 200 ms 重复发送一次，共发送 10 次。
发送过程为非阻塞，不影响底盘、循迹和编码器任务。

CanMV 固件中的 `bytearray` 不支持如下删除写法：

```python
del uart_rx_buffer[0]
del uart_rx_buffer[0:7]
```

道路程序 `/sd/road_vision/app.py` 的 `process_uart_commands()` 已改为切片重新赋值：

```python
uart_rx_buffer = uart_rx_buffer[1:]
uart_rx_buffer = uart_rx_buffer[7:]
```

因此按 KEY1 / KEY2 收到 `0x40` 档位帧后，不会再因为 `bytearray` 删除操作崩溃。

## 3. 数字主脚本的同步副本

SD 卡中还有一份：

```text
/sd/shuzi_shibie/projects/medicine_digit/digit_detect_stable_293508.py
```

它是为了避免历史工具引用旧路径而保留的同步副本。目前它与 `model` 目录中的主脚本内容一致。

真正由 `digit_config.py` 指定并执行的是：

```text
/sd/shuzi_shibie/projects/medicine_digit/model/digit_detect_stable_293508.py
```

以后修改数字算法时：

1. 以 `model` 目录中的文件为主。
2. 修改并测试通过后，再同步到上一级目录。
3. 不要只修改上一级副本，否则实际启动可能看不到变化。

## 4. 历史备份文件

2026-07-23 整理后，历史备份不再散放在正式运行目录中，已经统一移动到：

```text
/sd/archive/20260723_before_cleanup/
```

归档目录结构：

```text
/sd/archive/20260723_before_cleanup/root/
/sd/archive/20260723_before_cleanup/common/
/sd/archive/20260723_before_cleanup/config/
/sd/archive/20260723_before_cleanup/road_vision/
/sd/archive/20260723_before_cleanup/digit_launcher/
/sd/archive/20260723_before_cleanup/digit_model/
/sd/archive/legacy_yuntai/
```

当前正式目录只保留一套生效文件。下方列出的 `before_`、`backup_` 和“暂时不用”文件名均为历史来源说明；实际查找和恢复时，应优先到 `/sd/archive/` 中查找。

文件名中含有以下内容的文件均为历史备份，不会被当前启动流程自动执行：

```text
before_
_backup
backup_
暂时不用
```

### 根目录备份

```text
/sd/main_before_config_deploy_20260723.py
/sd/main暂时不用.py
```

- `main_before_config_deploy_20260723.py`：部署统一模式启动器之前的厂商欢迎页。
- `main暂时不用.py`：较早的模式启动器草稿，不是当前入口。

不要把它们误改名为 `main.py`。

### 道路程序备份

```text
/sd/road_vision/app_before_config_deploy_20260723.py
/sd/road_vision/app_before_common_uart.py
```

- `app_before_config_deploy_20260723.py`：道路参数接入独立配置前的版本。
- `app_before_common_uart.py`：道路程序接入公共 UART 前的版本。

当前应使用：

```text
/sd/road_vision/app.py
```

### 配置文件备份

```text
/sd/config/digit_config_before_tracking_fix_20260723.py
/sd/config/test_config_before_tracking_fix_20260723.py
```

它们包含旧的“9 帧投票”命名，不符合当前目标跟踪结构，仅供回溯，不应恢复为现行配置。

### 数字启动器备份

```text
/sd/shuzi_shibie/app_before_config_deploy_20260723.py
/sd/shuzi_shibie/app_before_tracking_fix_20260723.py
```

当前应使用：

```text
/sd/shuzi_shibie/app.py
```

### 数字主程序备份

下面这些备份在 `medicine_digit` 和 `medicine_digit/model` 两个目录中各有一份：

```text
digit_detect_stable_293508_before_path_fix_20260723.py
digit_detect_stable_293508_before_config_deploy_20260723.py
digit_detect_stable_293508_before_tracking_fix_20260723.py
digit_detect_before_common_uart.py
```

用途依次为：

| 备份名称 | 保存时点 |
|---|---|
| `before_path_fix` | 修正 `/sd/shuzi_shibie/...` 模型路径之前 |
| `before_config_deploy` | 接入 `digit_config.py` 之前 |
| `before_tracking_fix` | 纠正“9 帧投票”为目标跟踪参数之前 |
| `before_common_uart` | 接入公共 UART 模块之前 |

这些文件不参与当前运行。

## 5. 模型附带文件

目录：

```text
/sd/shuzi_shibie/projects/medicine_digit/model
```

除当前模型和主程序外，还有：

```text
maixhub_main_293508.py
maixhub_report_293508.json
TEST_293508.txt
```

它们是模型导出代码、训练/导出报告和测试记录，属于参考文件，不是当前自动启动入口。

模型文件名必须保持：

```text
model-293508.kmodel
```

不要随意改名，因为 `/sd/config/digit_config.py` 中保存了它的绝对路径。

## 6. 采集照片、训练辅助和旧项目

### 数字采集数据

```text
/sd/shuzi_shibie/digit_capture
```

其中大量 `.jpg` 是数字样本照片，不是程序备份。除非已经在电脑上另行保存并确认不再需要训练数据，否则不要删除。

### 数字采集工具

```text
/sd/shuzi_shibie/projects/medicine_digit/capture_digit_dataset.py
/sd/shuzi_shibie/projects/medicine_digit/run_capture.py
/sd/shuzi_shibie/projects/medicine_digit/cleanup_capture.py
```

这些是数据采集和清理工具，不会由当前 `main.py` 自动执行。

### 早期云台项目

```text
/sd/shuzi_shibie/projects/yuntai
```

这里包含旧云台视觉程序、诊断脚本、文档和大量 `backups`。它与当前道路识别和数字识别启动流程相互独立。

除非需要恢复旧云台功能，否则不要从该目录复制 `main.py` 或 UART 文件到 SD 根目录。

## 7. 日常只需要修改哪些文件

### 现场调整道路识别

只改：

```text
/sd/config/road_config.py
```

红色 LAB 参数应修改 `ROAD_PROFILES` 中对应档位：

```python
ROAD_PROFILES = {
    ROAD_PROFILE_CURRENT: {
        "NAME": "CURRENT",
        "RED_THRESHOLD": (...),
    },

    ROAD_PROFILE_OLD: {
        "NAME": "OLD",
        "RED_THRESHOLD": (...),
    },
}
```

不要在文件其他位置重新定义独立的 `RED_THRESHOLD`。

其他常用参数：

```text
BLACK_THRESHOLD
ROI_FAR / ROI_MID / ROI_NEAR / ROI_STOP
CROSS_MIN_WIDTH
STOP_ENTER_THRESHOLD
UART_SEND_INTERVAL_MS
```

### 现场调整数字识别

只改：

```text
/sd/config/digit_config.py
```

常用参数：

```text
INFERENCE_MODE
CONF_THRESHOLD
NMS_THRESHOLD
MIN_BOX_AREA / MAX_BOX_AREA
DUPLICATE_IOU
TRACK_HISTORY
TRACK_CONFIRM_HITS
TRACK_DELETE_MISSES
UART_SEND_INTERVAL_MS
DEBUG_PRINT
```

不要修改与模型绑定的：

```text
LABELS
ANCHORS
```

不要修改 UART 帧头、命令号和字段顺序。

## 8. 推荐测试顺序

### 第一步：配置检查

在 CanMV IDE 中打开并运行：

```text
/sd/config/test_config.py
```

应看到：

```text
CONFIG TEST PASS
```

### 第二步：公共 UART 检查

运行：

```text
/sd/common/test_vision_uart.py
```

应看到：

```text
FRAME = ['0xaa', '0x55', '0xf0', '0x1', '0x2', '0x3', '0xf5']
VISION UART TEST PASS
```

测试结束后复位 K210。

### 第三步：K210 UART 接收测试

修改为标准接线后，先不要运行 `/sd/main.py`，先在 CanMV IDE 单独运行：

```text
/sd/common/test_road_profile_rx.py
```

应看到：

```text
K210 UART RX TEST
TX = IO8
RX = IO6
WAIT STM32 DATA...
```

按 KEY1，预期收到：

```text
RX = ['0xaa', '0x55', '0x40', '0x0', '0x0', '0x0', '0x3f']
```

按 KEY2，预期收到：

```text
RX = ['0xaa', '0x55', '0x40', '0x1', '0x0', '0x0', '0x40']
```

接收测试通过后复位 K210。

### 第四步：道路识别

确保：

```python
RUN_MODE = MODE_ROAD
```

复位后应看到：

```text
RUN MODE = road_vision
ROAD CONFIG LOADED
VISION UART READY tx= 8 rx= 6 baud= 115200
ROAD PROFILE = CURRENT
P=0
TX line_valid= ...
```

也可以在 CanMV IDE 中使用下面的方式直接运行正式道路程序：

```python
# -*- coding: utf-8 -*-

import os
import sys
import gc

APP_DIR = "/sd/road_vision"

print("================================")
print("ROAD APP IDE TEST")
print("APP DIR =", APP_DIR)

try:
    os.chdir(APP_DIR)

    if APP_DIR not in sys.path:
        sys.path.append(APP_DIR)

    gc.collect()

    if "app" in sys.modules:
        del sys.modules["app"]

    import app

except Exception as error:
    print("ROAD APP RUN ERROR:")
    sys.print_exception(error)

    while True:
        pass
```

正式道路程序运行后，按 KEY2 应看到：

```text
ROAD PROFILE CHANGED id= 1 name= OLD red= (0, 20, 42, 7, 2, 67)
```

屏幕显示：

```text
P=1
```

按 KEY1 应看到：

```text
ROAD PROFILE CHANGED id= 0 name= CURRENT red= (0, 40, 52, 7, -8, 47)
```

屏幕显示：

```text
P=0
```

### 第五步：道路参数按键切换测试

STM32 当前专项测试任务表必须包含：

```c
{ Key_Update,                  10U, 0U },
{ K210_Comm_Update,             5U, 0U },
{ Test_K210_RoadProfileUpdate, 10U, 0U },
```

按键接线：

```text
KEY1 -> PE4
KEY2 -> PE3
KEY3 -> PE2
KEY4 -> PE1
按键公共端 -> GND
```

测试结果：

```text
按 KEY1：K210 显示 P=0，使用 CURRENT 参数
按 KEY2：K210 显示 P=1，使用 OLD 参数
按 KEY3：当前只提示 BRIGHT 未启用
按 KEY4：当前只提示 DARK 未启用
```

STM32 USART1 日志应出现：

```text
KEY1 -> ROAD PROFILE CURRENT
KEY2 -> ROAD PROFILE OLD
```

档位同步日志最终应满足：

```text
remaining=0
last_ok=1
busy 通常为 0
```

### 第六步：数字识别

临时修改：

```python
RUN_MODE = MODE_DIGIT
```

复位后应看到：

```text
RUN MODE = shuzi_shibie
DIGIT CONFIG LOADED
VISION UART READY tx= 8 rx= None baud= 115200
MODEL 293508 READY
UART SNAPSHOT: ...
```

## 9. 备份恢复规则

需要恢复某个备份时，不要直接覆盖且不留记录。推荐流程：

1. 先把当前生效文件复制为新的备份。
2. 在新备份名中写明日期和恢复原因。
3. 将目标历史文件复制到正确的生效路径。
4. 检查绝对路径、UTF-8 编码和配置变量名。
5. 运行配置测试、UART 测试和对应识别程序。

例如恢复道路程序前，先保存当前版本：

```text
app_before_restore_YYYYMMDD.py
```

再把选定备份复制为：

```text
/sd/road_vision/app.py
```

## 10. 当前整理结果

- 道路参数按键切换已完成：`KEY1 / PE4 -> P=0 / CURRENT`，`KEY2 / PE3 -> P=1 / OLD`。
- K210 串口已统一为标准方向：`IO8 / TXD -> STM32 PA3`，`IO6 / RXD <- STM32 PA2`，两端 GND 共地。
- STM32 端已完成 `0x40` 档位发送，并支持 KEY1 / KEY2 切换。
- 正式道路程序已经修复 CanMV `bytearray` 删除兼容问题，`process_uart_commands()` 使用切片重新赋值。
- 整理前已完成电脑整卡备份：`K210_SD_FULL_BACKUP_20260723_profile_button_passed`。
- 整理前已生成压缩备份：`K210_SD_FULL_BACKUP_20260723_profile_button_passed.zip`。
- SD 卡正式目录只保留当前生效文件；历史文件已移动到 `/sd/archive/20260723_before_cleanup/`，旧云台项目已移动到 `/sd/archive/legacy_yuntai/`。
- 未删除数字采集照片、模型导出报告、训练测试记录和历史备份。
