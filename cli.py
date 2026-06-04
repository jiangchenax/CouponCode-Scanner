import argparse
from pathlib import Path

from core import export_results, list_images, process_image_file


def main():
    parser = argparse.ArgumentParser(description="Windows OCR + Enhanced QR batch extractor")
    parser.add_argument("--input", "-i", required=True, help="Input image folder or image file")
    parser.add_argument("--output", "-o", default="result.xlsx", help="Output path: .xlsx or .csv")
    parser.add_argument("--mode", choices=["coupon", "qr"], default="coupon", help="coupon = OCR title + QR, qr = QR only")
    args = parser.parse_args()

    images = list_images(Path(args.input))
    if not images:
        print(f"No image files found: {args.input}")
        return

    rows = []
    print(f"Found {len(images)} image(s).")
    for idx, image_path in enumerate(images, 1):
        print(f"[{idx}/{len(images)}] {image_path.name}")
        rows.extend(process_image_file(image_path, mode=args.mode))

    saved_path = export_results(rows, Path(args.output))
    print(f"Done: {saved_path}")


if __name__ == "__main__":
    main()
