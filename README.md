# CouponCode Scanner

优惠券图片识别工具。  
支持从优惠券图片中识别标题金额和二维码内容，并导出为 Excel 或 CSV。

本项目采用轻量方案：

- 图形界面：Tkinter
- 标题文字识别：Windows 系统自带 OCR
- 二维码识别：OpenCV 多重预处理 + zxing-cpp 兜底
- 结果导出：Excel `.xlsx` / CSV `.csv`

不使用 PaddleOCR，因此安装体积更小，环境配置也更简单。

---

## 功能特点

- 支持选择单个图片文件
- 支持一次多选多张图片
- 支持选择整个图片文件夹
- 支持拖拽多个图片到窗口
- 支持拖拽单个文件夹到窗口
- 支持两种识别模式：
  - 金额标题 + 二维码
  - 只识别二维码
- 结果预览中显示：
  - 文件名
  - 标题金额
  - 二维码原始内容
  - 二维码数字
  - 二维码识别引擎
  - 二维码预处理方式
  - 识别状态
- 支持复制识别结果：
  - 复制二维码原始内容
  - 复制二维码数字
  - 复制整行结果
- 支持导出 Excel 或 CSV
- 如果目标 Excel 文件正在被打开，程序会自动保存为带时间戳的新文件，避免导出失败

---

## 适用场景

本工具主要适合批量处理优惠券截图，例如：

- 上方是“10元券 / 15元券 / 满100减15元券”等标题
- 下方包含二维码
- 需要批量提取金额和二维码内容
- 需要整理成 Excel 表格

如果只需要识别二维码，可以选择“只识别二维码”模式，速度会更快。

---

## 推荐运行环境

- Windows 10 / Windows 11
- Python 3.10 或以上
- 已安装 Windows OCR 中文语言支持

建议将项目解压到较短的英文路径，例如：

```text
D:\CouponCode-Scanner
````

不建议直接在压缩包内运行，也不建议放在过深或特殊字符较多的路径中。

---

## 安装方法

第一次使用时，双击运行：

```text
install_windows.bat
```

该脚本会创建虚拟环境并安装依赖。

如果需要手动安装，可以在项目目录执行：

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 启动方法

双击运行：

```text
run_windows.bat
```

或在命令行中执行：

```bat
.venv\Scripts\python.exe app.py
```

---

## 使用方法

1. 启动程序。
2. 选择图片来源：

   * 点击“选择文件夹”，选择包含图片的文件夹；
   * 点击“选择图片”，一次选择一张或多张图片；
   * 直接将多张图片拖入窗口；
   * 直接将一个文件夹拖入窗口。
3. 选择导出结果保存位置。
4. 选择识别模式：

   * “金额标题 + 二维码”：识别优惠券标题金额和二维码；
   * “只识别二维码”：只识别二维码内容。
5. 点击“开始识别”。
6. 识别完成后，可在结果预览中查看数据。
7. 可右键结果行复制二维码内容，也可以导出为 Excel 或 CSV。

---

## 支持的图片格式

支持以下常见图片格式：

```text
.jpg
.jpeg
.png
.bmp
.webp
.tif
.tiff
```

---

## 输出字段说明

导出文件中的字段包括：

| 字段      | 说明                    |
| ------- | --------------------- |
| 标题OCR   | 清洗后的标题文字              |
| 标题金额    | 从标题中提取出的金额            |
| 二维码原始内容 | 二维码完整原文               |
| 二维码数字   | 从二维码内容中提取出的主要数字       |
| 文件名     | 原始图片文件名               |
| 标题OCR原始 | Windows OCR 返回的原始标题文字 |
| 二维码引擎   | 使用的二维码识别引擎            |
| 二维码预处理  | 成功识别时使用的图片预处理方式       |
| 状态      | 当前图片的识别状态             |

---

## 二维码识别逻辑

程序会依次尝试多种二维码识别方式：

1. OpenCV 原图识别
2. 图片放大识别
3. Otsu 二值化
4. 自适应阈值
5. 锐化处理
6. 对比度增强
7. 轻微旋转校正
8. zxing-cpp 兜底识别

如果 OpenCV 识别成功，程序会优先使用 OpenCV 的结果。
如果 OpenCV 无法识别，会继续尝试 zxing-cpp。

---

## Windows OCR 说明

标题文字识别依赖 Windows 系统自带 OCR。

如果标题金额识别失败，但二维码可以正常识别，可能是 Windows OCR 中文语言支持不完整。

可以按以下路径检查：

```text
Windows 设置
→ 时间和语言
→ 语言和区域
→ 中文语言包
→ 语言选项
→ 确认 OCR / 手写 / 基本文字识别相关组件已安装
```

---

## 常见问题

### 1. 启动时报错：No module named xxx

说明依赖没有安装完整。

请重新运行：

```text
install_windows.bat
```

或手动执行：

```bat
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

### 2. 拖拽功能不可用

拖拽功能依赖 `tkinterdnd2`。

请确认 `requirements.txt` 中包含：

```text
tkinterdnd2>=0.4.3
```

然后重新安装依赖：

```bat
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

如果拖拽功能仍不可用，可以继续使用“选择图片”或“选择文件夹”按钮，不影响核心识别功能。

---

### 3. Excel 导出失败

如果目标 Excel 文件正在被 Excel 或 WPS 打开，程序无法覆盖写入。

当前版本会自动改存为带时间戳的新文件，例如：

```text
result_20260703_153012.xlsx
```

---

### 4. 二维码能识别，但标题金额识别失败

可能原因：

* 图片中文字太小
* 图片压缩严重
* Windows OCR 中文组件缺失
* 优惠券标题格式不常见

可以尝试：

* 使用更清晰的原图
* 切换到“只识别二维码”模式
* 手动检查导出的“标题OCR原始”字段

---

### 5. 二维码原始内容和二维码数字有什么区别？

“二维码原始内容”是二维码中完整的原文，例如链接、长文本或完整编码。

“二维码数字”是程序从二维码原始内容中提取出的最长数字串，适合优惠券码、核销码等场景。

---

## 卸载方法

双击运行：

```text
uninstall_windows.bat
```

该脚本会删除项目内的 `.venv` 虚拟环境。

也可以直接删除整个项目文件夹。

本工具不会卸载系统 Python，也不会修改系统 PATH。

---

## 项目结构

```text
CouponCode-Scanner
├─ app.py                  # 图形界面入口
├─ core.py                 # OCR、二维码识别、导出逻辑
├─ requirements.txt        # Python 依赖
├─ install_windows.bat     # Windows 安装脚本
├─ run_windows.bat         # Windows 启动脚本
├─ uninstall_windows.bat   # 卸载虚拟环境
└─ outputs/                # 默认导出目录
```

---

## 依赖说明

核心依赖包括：

```text
opencv-python
numpy
Pillow
openpyxl
zxing-cpp
tkinterdnd2
winrt-Windows.Media.Ocr
```

其中：

* `opencv-python` 用于图片处理和二维码识别
* `zxing-cpp` 用作二维码识别兜底
* `openpyxl` 用于导出 Excel
* `tkinterdnd2` 用于拖拽上传
* `winrt-Windows.Media.Ocr` 用于调用 Windows OCR

---

## 注意事项

* 批量处理大量图片时，建议先用少量样本测试效果。
* 图片越清晰，二维码和标题金额识别效果越好。
* 如果只关心二维码内容，建议使用“只识别二维码”模式。
* 如果导出 CSV，建议使用 Excel 或 WPS 打开时选择 UTF-8 编码，避免中文乱码。

````

`requirements.txt` 里不要再保留 `customtkinter`，否则别人安装时会以为还需要美化 UI 依赖。保留这个即可：

```txt
tkinterdnd2>=0.4.3
````
