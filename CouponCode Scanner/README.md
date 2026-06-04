# Coupon OCR QR Enhanced

这是一个轻量增强版：

- 文字识别：Windows 系统自带 OCR
- 二维码识别：OpenCV 多重预处理 + zxing-cpp 兜底
- 导出：Excel `.xlsx`

它不使用 PaddleOCR，因此安装体积和环境问题都比 PaddleOCR 版少很多。

## 推荐放置路径

建议解压到短英文路径，例如：

```text
D:\coupon_ocr_windows_qr_enhanced
```

不要直接在压缩包里运行，也尽量不要放在很深的中文路径里。

## 使用方法

1. 双击 `install_windows.bat`
2. 安装完成后双击 `run_windows.bat`
3. 在窗口里选择图片文件夹或单张图片
4. 选择 Excel 保存位置
5. 点击“开始识别”

## 识别模式

### 金额标题 + 二维码

适合优惠券图片：上方是 `10元券 / 15元券 / 满100减15元券`，下方是二维码。

### 只识别二维码

不调用 OCR，只识别二维码，速度更快。

## 二维码增强逻辑

程序会依次尝试：

1. OpenCV 原图识别
2. 放大 1.5x / 2x / 3x / 4x
3. Otsu 二值化
4. 自适应阈值
5. 锐化
6. 对比度增强
7. 轻微旋转
8. zxing-cpp 兜底

## 输出列

- 文件名
- 标题OCR
- 标题金额
- 二维码原始内容
- 二维码数字
- 二维码引擎
- 二维码预处理
- 状态

## Windows OCR 说明

如果标题文字识别失败，但二维码能识别，可能是 Windows OCR 中文语言支持不完整。
可以在 Windows 设置里安装中文语言/OCR 支持。

## 卸载

双击 `uninstall_windows.bat` 可删除项目内的 `.venv`。
也可以直接删除整个项目文件夹。

本工具不会卸载系统 Python，也不会修改系统 PATH。


## OCR 空格清洗说明

Windows OCR 有时会把中文识别成 `30 元 电 子 代 金 券` 这种带空格格式。本版本已自动清洗标题 OCR，Excel 中 `标题OCR` 会输出为 `30元电子代金券`，并额外保留 `标题OCR原始` 方便检查。


## Export formats

The tool now supports both Excel and CSV.

- Excel: choose or enter a path ending with `.xlsx`
- CSV: choose or enter a path ending with `.csv`

Column order is fixed as:

1. 标题OCR
2. 标题金额
3. 二维码原始内容
4. 二维码数字
5. 文件名
6. 标题OCR原始
7. 二维码引擎
8. 二维码预处理
9. 状态

If the target file is open in Excel/WPS, the program will automatically save to a timestamped filename instead of failing.
