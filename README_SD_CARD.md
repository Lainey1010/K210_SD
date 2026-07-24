# K210 SD 卡文件说明

> 更新日期：2026-07-24  
> 当前状态：圆框数字 1/2/3 持续识别与 UART 已作为比赛正式模块部署；道路识别和原数字识别保留。  
> 注意：K210 写入的部分文件时间显示为 2060 年，该时间不可靠，请以文件用途和文件名判断版本。

## 1. 当前启动模式

K210 上电后首先执行：

```text
/sd/main.py
```

当前设置为：

```python
RUN_MODE = MODE_CIRCLE_DIGIT
```

即 K210 上电后默认启动圆框数字持续搜索，并通过 IO8 向 STM32 发送识别结果。

需要切换回原数字识别时，将 `/sd/main.py` 中这一行改为：

```python
RUN_MODE = MODE_DIGIT
```

需要切换到道路识别时，改为：

```python
RUN_MODE = MODE_ROAD
```

### 圆框数字正式模块

正式模块目录：

```text
/sd/yuankuang_shuzi/
```

正式生效文件：

```text
/sd/yuankuang_shuzi/app.py
/sd/yuankuang_shuzi/digit_search_uart.py
/sd/yuankuang_shuzi/model-297142.kmodel
```

模型输入为 `224 x 224`，类别顺序为：

```python
["1", "3", "2"]
```

上电启动链：

```text
/sd/main.py
  -> MODE_CIRCLE_DIGIT
  -> /sd/yuankuang_shuzi/app.py
  -> digit_search_uart.main()
```

正式算法保持已联调通过的参数：

```text
最近 5 次 SAFE 可靠检测中至少 3 票确认
获胜数字平均置信度至少 0.60
连续 3 帧无 SAFE 检测后清空旧视觉历史
```

K210 不保存起点数字、不比较目标数字，也不决定停车；这些逻辑由 STM32 负责。

圆框数字测试文件已整理到 `/sd/yuankuang_shuzi/test/`，数据采集工具已整理到 `/sd/yuankuang_shuzi/tools/`。

## 2. 当前生效文件

下列文件是目前应当使用和维护的最新版本。

| 功能 | 当前生效文件 | 说明 |
|---|---|---|
| 模式启动器 | `/sd/main.py` | 选择原数字、道路或圆框数字；当前为圆框数字 |
| 公共 UART | `/sd/common/vision_uart.py` | UART 初始化、7 字节组帧、校验和与发送 |
| 公共 UART 测试 | `/sd/common/test_vision_uart.py` | 在 CanMV IDE 中单独测试公共串口模块 |
| 道路配置 | `/sd/config/road_config.py` | LAB 阈值、ROI、十字、停车和发送周期 |
| 数字配置 | `/sd/config/digit_config.py` | 模型、检测、去重、跟踪和 UART 参数 |
| 配置测试 | `/sd/config/test_config.py` | 检查两套配置与数字模型路径 |
| 道路主程序 | `/sd/road_vision/app.py` | 当前道路识别算法 |
| 数字启动器 | `/sd/shuzi_shibie/app.py` | 读取数字配置并执行数字主程序 |
| 数字主程序 | `/sd/shuzi_shibie/projects/medicine_digit/model/digit_detect_stable_293508.py` | 当前真正执行的数字识别算法 |
| 数字模型 | `/sd/shuzi_shibie/projects/medicine_digit/model/model-293508.kmodel` | 当前神经网络模型 |
| 圆框数字入口 | `/sd/yuankuang_shuzi/app.py` | 启动正式圆框数字程序 |
| 圆框数字主程序 | `/sd/yuankuang_shuzi/digit_search_uart.py` | 持续搜索、5 次 3 票、丢失复位和 UART 发送 |
| 圆框数字模型 | `/sd/yuankuang_shuzi/model-297142.kmodel` | 类别 1/2/3 的比赛模型 |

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

圆框数字实时结果命令为：

```text
AA 55 01 DIGIT VALID CONF CHECKSUM
```

```text
0x01  圆框数字实时结果
DIGIT 稳定数字 1/2/3；无稳定结果时为 0
VALID 稳定结果为 1，否则为 0
CONF  平均置信度百分数 0～100
```

圆框数字使用单向接线：

```text
K210 IO8 TX -> STM32 PA3 USART2_RX
K210 GND    <-> STM32 GND
波特率      115200
```

不要在道路或数字程序中重新添加独立的 `UART()`、`fm.register()`、帧头或校验和代码。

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

常用参数：

```text
RED_THRESHOLD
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

### 第三步：圆框数字脱机上电

确保：

```python
RUN_MODE = MODE_CIRCLE_DIGIT
```

停止 IDE 程序，断开 USB 和 K210 电源，等待 2～3 秒后单独给 K210 上电。正常情况下约经过 1.5 秒启动等待和 5 秒相机自动调整，LCD 应显示：

```text
绿色 SAFE 框
TX D:0 V:0 C:0
```

放入圆框数字后，应变为：

```text
TX D:数字 V:1 C:置信度
```

STM32 应从 PA3 持续收到命令 `0x01`。

### 第四步：道路识别（可选回归）

确保：

```python
RUN_MODE = MODE_ROAD
```

复位后应看到：

```text
RUN MODE = road_vision
ROAD CONFIG LOADED
VISION UART READY
TX line_valid= ...
```

### 第五步：原数字识别（可选回归）

临时修改：

```python
RUN_MODE = MODE_DIGIT
```

复位后应看到：

```text
RUN MODE = shuzi_shibie
DIGIT CONFIG LOADED
VISION UART READY
MODEL 293508 READY
UART SNAPSHOT: ...
```

完成可选回归测试后，将 `/sd/main.py` 恢复为：

```python
RUN_MODE = MODE_CIRCLE_DIGIT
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

## 10. 当前建议

- 当前比赛入口为圆框数字模块，不要在比赛前把 `RUN_MODE` 留在回归测试模式。
- 圆框数字正式目录根部只维护 `app.py` 和 `digit_search_uart.py` 两个 Python。
- 模型与 UART 单项问题分别使用 `/sd/yuankuang_shuzi/test/` 中的脚本排查。
- 数据采集代码位于 `/sd/yuankuang_shuzi/tools/`，不会参与上电启动。
- STM32 负责保存起点数字、比较后续数字和决定停车；不要把停车状态机加入 K210 正式程序。
- 当前阶段以本说明中“当前生效文件”表格为准，不要根据修改时间盲目判断版本。
