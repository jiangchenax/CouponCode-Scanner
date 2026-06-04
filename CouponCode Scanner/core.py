import asyncio
import io
import csv
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from openpyxl import Workbook
from PIL import Image

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


# -----------------------------
# Amount / number extraction
# -----------------------------

def clean_coupon_title(text: str) -> str:
    """
    Clean Windows OCR coupon title text.
    Windows OCR may return Chinese text as separated tokens, e.g.
    "30 元 电 子 代 金 券". For coupon titles, remove all whitespace so
    downstream extraction and Excel output become "30元电子代金券".
    """
    if not text:
        return ""
    s = str(text)
    s = s.replace("\u3000", " ")
    s = re.sub(r"\s+", "", s)
    return s


def extract_amount_from_text(text: str) -> str:
    """Extract coupon amount from OCR text."""
    if not text:
        return ""

    s = clean_coupon_title(text)
    s = s.replace("圆", "元").replace("圓", "元")

    patterns = [
        r"满\d+(?:\.\d+)?减(\d+(?:\.\d+)?)元券",
        r"满\d+(?:\.\d+)?减(\d+(?:\.\d+)?)元",
        r"满\d+(?:\.\d+)?[-_—–](\d+(?:\.\d+)?)券",
        r"\d+(?:\.\d+)?[-_—–](\d+(?:\.\d+)?)券",
        r"(\d+(?:\.\d+)?)元券",
        r"(\d+(?:\.\d+)?)元",
        r"[¥￥](\d+(?:\.\d+)?)",
        r"(\d+(?:\.\d+)?)券",
        r"(\d+(?:\.\d+)?)",
    ]

    for pat in patterns:
        m = re.search(pat, s)
        if m:
            return m.group(1)
    return ""


def extract_digits_from_qr(qr_text: str) -> str:
    """Extract the most likely numeric code from QR text."""
    if not qr_text:
        return ""
    nums = re.findall(r"\d+", str(qr_text))
    if not nums:
        return ""
    return max(nums, key=len)


# -----------------------------
# Image helpers
# -----------------------------

def imread_unicode(path: Path) -> Optional[np.ndarray]:
    """Read images from paths containing Chinese/non-ASCII characters."""
    try:
        data = np.fromfile(str(path), dtype=np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_COLOR)
        return img
    except Exception:
        return None


def ensure_bgr(img: np.ndarray) -> np.ndarray:
    if img is None:
        return img
    if len(img.shape) == 2:
        return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    if img.shape[2] == 4:
        return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    return img


def crop_title_area(image: np.ndarray, qr_box: Optional[np.ndarray] = None) -> np.ndarray:
    """Crop the text area above the QR code. Fallback: top 40%."""
    image = ensure_bgr(image)
    h, w = image.shape[:2]

    if qr_box is not None:
        try:
            pts = np.asarray(qr_box).reshape(-1, 2)
            qr_top = int(max(0, np.min(pts[:, 1])))
            if qr_top > 20:
                # Add a small margin above QR; avoid cutting text too tightly.
                return image[0:qr_top, 0:w]
        except Exception:
            pass

    return image[0:int(h * 0.4), 0:w]


def cv2_to_png_bytes(image: np.ndarray) -> bytes:
    image = ensure_bgr(image)
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    pil = Image.fromarray(rgb)
    buf = io.BytesIO()
    pil.save(buf, format="PNG")
    return buf.getvalue()


def preprocess_title_for_ocr(image: np.ndarray) -> np.ndarray:
    """Light preprocessing for Windows OCR."""
    image = ensure_bgr(image)
    if image is None or image.size == 0:
        return image

    h, w = image.shape[:2]
    if min(h, w) < 80:
        image = cv2.resize(image, None, fx=2.5, fy=2.5, interpolation=cv2.INTER_CUBIC)
    else:
        image = cv2.resize(image, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)

    # Avoid overly aggressive binarization for Windows OCR; use mild sharpening.
    blur = cv2.GaussianBlur(image, (0, 0), 1.0)
    sharp = cv2.addWeighted(image, 1.35, blur, -0.35, 0)
    return sharp


# -----------------------------
# Enhanced QR recognition
# -----------------------------

def normalize_box(box: Any, scale_back: float = 1.0) -> Optional[List[List[float]]]:
    if box is None:
        return None
    try:
        pts = np.asarray(box, dtype=float).reshape(-1, 2)
        if scale_back and scale_back != 1.0:
            pts = pts / scale_back
        return [[float(x), float(y)] for x, y in pts]
    except Exception:
        return None


def make_qr_retry_images(image: np.ndarray) -> List[Tuple[np.ndarray, str, float]]:
    """
    Produce retry images for QR recognition.
    Returns (image, variant_name, scale_back_factor).
    scale_back_factor is used to map detected points back to original coordinates.
    """
    original = ensure_bgr(image)
    if original is None or original.size == 0:
        return []

    variants: List[Tuple[np.ndarray, str, float]] = []
    seen_shapes = set()

    def add(img: np.ndarray, name: str, scale: float = 1.0):
        if img is None or img.size == 0:
            return
        img = ensure_bgr(img)
        key = (name, img.shape[0], img.shape[1])
        if key in seen_shapes:
            return
        seen_shapes.add(key)
        variants.append((img, name, scale))

    add(original, "original", 1.0)

    h, w = original.shape[:2]

    # Resize variants are often the biggest improvement for small QR codes.
    for scale in [1.5, 2.0, 3.0, 4.0]:
        resized = cv2.resize(original, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        add(resized, f"resize_{scale}", scale)

    gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)

    # Otsu threshold.
    _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    add(otsu, "otsu", 1.0)

    # Adaptive thresholds.
    for block, c in [(31, 5), (41, 7), (51, 9)]:
        adaptive = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, block, c
        )
        add(adaptive, f"adaptive_{block}_{c}", 1.0)

    # Sharpen.
    blur = cv2.GaussianBlur(original, (0, 0), 1.0)
    sharp = cv2.addWeighted(original, 1.7, blur, -0.7, 0)
    add(sharp, "sharpen", 1.0)

    # Contrast enhancement.
    lab = cv2.cvtColor(original, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l2 = clahe.apply(l)
    contrast = cv2.cvtColor(cv2.merge([l2, a, b]), cv2.COLOR_LAB2BGR)
    add(contrast, "clahe", 1.0)

    # Light rotations for skewed screenshots.
    for angle in [-10, -7, -5, -3, 3, 5, 7, 10]:
        center = (w // 2, h // 2)
        matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(
            original,
            matrix,
            (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE,
        )
        add(rotated, f"rotate_{angle}", 1.0)

    return variants


def decode_qr_all(image: np.ndarray) -> List[Dict[str, Any]]:
    """Decode all QR/barcodes using OpenCV first, zxing-cpp as fallback."""
    found: List[Dict[str, Any]] = []
    seen = set()

    def add(text: str, box=None, engine: str = "", variant: str = ""):
        if not text:
            return
        text = str(text).strip()
        if not text or text in seen:
            return
        seen.add(text)
        found.append({
            "text": text,
            "box": box,
            "engine": engine,
            "variant": variant,
            "digits": extract_digits_from_qr(text),
        })

    variants = make_qr_retry_images(image)

    # 1) OpenCV detector with retry variants.
    for img, variant, scale in variants:
        detector = cv2.QRCodeDetector()

        try:
            ok, decoded_info, points, _ = detector.detectAndDecodeMulti(img)
            if ok and decoded_info:
                for idx, info in enumerate(decoded_info):
                    if info:
                        box = None
                        if points is not None and len(points) > idx:
                            box = normalize_box(points[idx], scale)
                        add(info, box, "opencv_multi", variant)
        except Exception:
            pass

        try:
            data, points, _ = detector.detectAndDecode(img)
            if data:
                box = None
                if points is not None:
                    try:
                        box = normalize_box(points[0], scale)
                    except Exception:
                        box = normalize_box(points, scale)
                add(data, box, "opencv_single", variant)
        except Exception:
            pass

        # If OpenCV found something, return early for speed.
        if found:
            return found

    # 2) zxing-cpp fallback.
    try:
        import zxingcpp

        for img, variant, _scale in variants:
            rgb = cv2.cvtColor(ensure_bgr(img), cv2.COLOR_BGR2RGB)
            results = zxingcpp.read_barcodes(rgb)
            for r in results:
                text = getattr(r, "text", "")
                fmt = str(getattr(r, "format", ""))
                add(text, None, f"zxingcpp_{fmt}", variant)

            if found:
                return found
    except Exception:
        pass

    return found


def decode_qr_best(image: np.ndarray) -> Tuple[str, Optional[List[List[float]]], str, str]:
    results = decode_qr_all(image)
    if not results:
        return "", None, "", ""
    first = results[0]
    return first.get("text", ""), first.get("box"), first.get("engine", ""), first.get("variant", "")


# -----------------------------
# Windows OCR
# -----------------------------

_windows_ocr_engine_cache = None


def windows_ocr_available() -> bool:
    try:
        from winrt.windows.media.ocr import OcrEngine  # noqa
        return True
    except Exception:
        return False


async def _windows_ocr_png_bytes_async(png_bytes: bytes, lang: str = "zh-Hans") -> Dict[str, Any]:
    from winrt.windows.graphics.imaging import BitmapDecoder
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.globalization import Language
    from winrt.windows.storage.streams import DataWriter, InMemoryRandomAccessStream

    global _windows_ocr_engine_cache

    stream = InMemoryRandomAccessStream()
    writer = DataWriter(stream)
    writer.write_bytes(bytearray(png_bytes))
    await writer.store_async()
    await writer.flush_async()
    writer.detach_stream()
    stream.seek(0)

    decoder = await BitmapDecoder.create_async(stream)
    bitmap = await decoder.get_software_bitmap_async()

    engine = _windows_ocr_engine_cache
    if engine is None:
        try:
            engine = OcrEngine.try_create_from_language(Language(lang))
        except Exception:
            engine = None
        if engine is None:
            engine = OcrEngine.try_create_from_user_profile_languages()
        if engine is None:
            raise RuntimeError("Windows OCR is not available. Please install Chinese OCR language support in Windows settings.")
        _windows_ocr_engine_cache = engine

    result = await engine.recognize_async(bitmap)

    lines = []
    for line in result.lines:
        words = []
        line_text = ""
        try:
            line_text = line.text
        except Exception:
            pass
        for word in line.words:
            try:
                rect = word.bounding_rect
                words.append({
                    "text": word.text,
                    "x": float(rect.x),
                    "y": float(rect.y),
                    "width": float(rect.width),
                    "height": float(rect.height),
                })
            except Exception:
                words.append({"text": getattr(word, "text", "")})
        lines.append({"text": line_text, "words": words})

    full_text = "\n".join([line["text"] for line in lines if line.get("text")])
    return {"text": full_text, "lines": lines}


def windows_ocr_image(image: np.ndarray, lang: str = "zh-Hans") -> Dict[str, Any]:
    if image is None or image.size == 0:
        return {"text": "", "lines": []}
    png_bytes = cv2_to_png_bytes(image)
    return asyncio.run(_windows_ocr_png_bytes_async(png_bytes, lang=lang))


# -----------------------------
# File processing / export
# -----------------------------

def process_image_file(image_path: Path, mode: str = "coupon") -> List[Dict[str, Any]]:
    """
    mode:
    - coupon: OCR title + QR
    - qr: QR only, faster
    """
    image = imread_unicode(image_path)
    if image is None:
        return [{
            "文件名": image_path.name,
            "标题OCR": "",
            "标题OCR原始": "",
            "标题金额": "",
            "二维码原始内容": "",
            "二维码数字": "",
            "二维码引擎": "",
            "二维码预处理": "",
            "状态": "图片读取失败",
        }]

    qr_results = decode_qr_all(image)

    if not qr_results:
        qr_results = [{"text": "", "box": None, "engine": "", "variant": "", "digits": ""}]

    rows: List[Dict[str, Any]] = []

    for qr in qr_results:
        title_text_raw = ""
        title_text = ""
        amount = ""

        if mode != "qr":
            title_area = crop_title_area(image, qr.get("box"))
            title_area = preprocess_title_for_ocr(title_area)
            try:
                ocr_result = windows_ocr_image(title_area)
                title_text_raw = ocr_result.get("text", "")
                title_text = clean_coupon_title(title_text_raw)
            except Exception as e:
                title_text_raw = f"OCR失败：{e}"
                title_text = title_text_raw

            amount = extract_amount_from_text(title_text)

        qr_text = qr.get("text", "") or ""
        qr_digits = qr.get("digits", "") or extract_digits_from_qr(qr_text)

        if mode == "qr":
            status = "成功" if qr_text else "二维码未识别"
        else:
            if amount and qr_digits:
                status = "成功"
            elif not amount and not qr_digits:
                status = "标题金额和二维码数字都未识别"
            elif not amount:
                status = "标题金额未识别"
            else:
                status = "二维码数字未识别"

        rows.append({
            "文件名": image_path.name,
            "标题OCR": title_text,
            "标题OCR原始": title_text_raw,
            "标题金额": amount,
            "二维码原始内容": qr_text,
            "二维码数字": qr_digits,
            "二维码引擎": qr.get("engine", ""),
            "二维码预处理": qr.get("variant", ""),
            "状态": status,
        })

    return rows


def list_images(input_path: Path) -> List[Path]:
    input_path = Path(input_path)
    if input_path.is_file() and input_path.suffix.lower() in IMAGE_EXTS:
        return [input_path]
    if input_path.is_dir():
        return sorted([
            p for p in input_path.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTS
        ])
    return []


EXPORT_HEADERS = [
    "标题OCR",
    "标题金额",
    "二维码原始内容",
    "二维码数字",
    "文件名",
    "标题OCR原始",
    "二维码引擎",
    "二维码预处理",
    "状态",
]


def _safe_output_path(output_file: Path) -> Path:
    """
    If the target file is open in Excel/WPS or locked, save to a timestamped
    alternative path instead of crashing.
    """
    output_file = Path(output_file)
    if not output_file.exists():
        return output_file

    try:
        with open(output_file, "a"):
            pass
        return output_file
    except PermissionError:
        from datetime import datetime
        suffix = datetime.now().strftime("%Y%m%d_%H%M%S")
        return output_file.with_name(f"{output_file.stem}_{suffix}{output_file.suffix}")


def export_xlsx(rows: List[Dict[str, Any]], output_file: Path) -> Path:
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file = _safe_output_path(output_file)

    wb = Workbook()
    ws = wb.active
    ws.title = "识别结果"
    ws.append(EXPORT_HEADERS)

    for row in rows:
        ws.append([row.get(h, "") for h in EXPORT_HEADERS])

    widths = {
        "A": 40,  # 标题OCR
        "B": 12,  # 标题金额
        "C": 56,  # 二维码原始内容
        "D": 24,  # 二维码数字
        "E": 28,  # 文件名
        "F": 40,  # 标题OCR原始
        "G": 20,  # 二维码引擎
        "H": 20,  # 二维码预处理
        "I": 26,  # 状态
    }
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    wb.save(output_file)
    return output_file


def export_csv(rows: List[Dict[str, Any]], output_file: Path) -> Path:
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file = _safe_output_path(output_file)

    # utf-8-sig lets Excel open Chinese CSV without garbled text.
    with open(output_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=EXPORT_HEADERS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({h: row.get(h, "") for h in EXPORT_HEADERS})
    return output_file


def export_results(rows: List[Dict[str, Any]], output_file: Path) -> Path:
    """Export by file extension: .xlsx/.xlsm -> Excel, .csv -> CSV."""
    output_file = Path(output_file)
    suffix = output_file.suffix.lower()
    if suffix == ".csv":
        return export_csv(rows, output_file)
    if suffix in {".xlsx", ".xlsm"}:
        return export_xlsx(rows, output_file)

    # Default to Excel if no/unknown extension.
    if not suffix:
        output_file = output_file.with_suffix(".xlsx")
    return export_xlsx(rows, output_file)
