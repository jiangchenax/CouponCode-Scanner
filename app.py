import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from core import export_results, list_images, process_image_file, windows_ocr_available


APP_TITLE = "优惠券二维码识别工具 - Windows OCR + 增强二维码"


class CouponApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("980x680")
        self.root.minsize(900, 620)

        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar(value=str(Path.cwd() / "outputs" / "result.xlsx"))
        self.mode = tk.StringVar(value="coupon")

        self.rows = []
        self.processing = False

        self._style()
        self._build()
        self._check_ocr()

    def _style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Title.TLabel", font=("Microsoft YaHei", 18, "bold"))
        style.configure("Sub.TLabel", font=("Microsoft YaHei", 10))
        style.configure("TButton", font=("Microsoft YaHei", 10), padding=6)
        style.configure("Accent.TButton", font=("Microsoft YaHei", 11, "bold"), padding=8)
        style.configure("TLabel", font=("Microsoft YaHei", 10))
        style.configure("Treeview.Heading", font=("Microsoft YaHei", 10, "bold"))
        style.configure("Treeview", font=("Microsoft YaHei", 9), rowheight=26)

    def _build(self):
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x")

        ttk.Label(header, text="优惠券二维码识别工具", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="文字识别使用 Windows 自带 OCR；二维码使用 OpenCV 多重预处理 + zxing-cpp 兜底。",
            style="Sub.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        card = ttk.LabelFrame(outer, text=" 识别设置 ", padding=14)
        card.pack(fill="x", pady=16)

        row1 = ttk.Frame(card)
        row1.pack(fill="x", pady=4)
        ttk.Label(row1, text="图片路径", width=12).pack(side="left")
        ttk.Entry(row1, textvariable=self.input_path).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(row1, text="选择文件夹", command=self.choose_folder).pack(side="left", padx=(0, 6))
        ttk.Button(row1, text="选择单图", command=self.choose_file).pack(side="left")

        row2 = ttk.Frame(card)
        row2.pack(fill="x", pady=4)
        ttk.Label(row2, text="导出结果", width=12).pack(side="left")
        ttk.Entry(row2, textvariable=self.output_path).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(row2, text="保存位置", command=self.choose_output).pack(side="left")

        row3 = ttk.Frame(card)
        row3.pack(fill="x", pady=(12, 4))
        ttk.Label(row3, text="识别模式", width=12).pack(side="left")
        ttk.Radiobutton(row3, text="金额标题 + 二维码", variable=self.mode, value="coupon").pack(side="left", padx=8)
        ttk.Radiobutton(row3, text="只识别二维码", variable=self.mode, value="qr").pack(side="left", padx=8)

        actions = ttk.Frame(card)
        actions.pack(fill="x", pady=(10, 0))
        self.start_btn = ttk.Button(actions, text="开始识别", style="Accent.TButton", command=self.start)
        self.start_btn.pack(side="left")
        ttk.Button(actions, text="打开结果目录", command=self.open_output_dir).pack(side="left", padx=10)
        ttk.Button(actions, text="清空结果", command=self.clear).pack(side="left")

        stats = ttk.Frame(outer)
        stats.pack(fill="x")
        self.total_var = tk.StringVar(value="图片：0")
        self.success_var = tk.StringVar(value="成功：0")
        self.warn_var = tk.StringVar(value="待检查：0")
        self.ocr_var = tk.StringVar(value="Windows OCR：检测中")
        for var in [self.total_var, self.success_var, self.warn_var, self.ocr_var]:
            ttk.Label(stats, textvariable=var).pack(side="left", padx=(0, 24))

        self.progress = ttk.Progressbar(outer, mode="determinate")
        self.progress.pack(fill="x", pady=(10, 12))

        result_frame = ttk.LabelFrame(outer, text=" 识别结果预览 ", padding=8)
        result_frame.pack(fill="both", expand=True)

        columns = ("file", "amount", "digits", "engine", "variant", "status")
        self.tree = ttk.Treeview(result_frame, columns=columns, show="headings")
        self.tree.heading("file", text="文件名")
        self.tree.heading("amount", text="金额")
        self.tree.heading("digits", text="二维码数字")
        self.tree.heading("engine", text="二维码引擎")
        self.tree.heading("variant", text="预处理")
        self.tree.heading("status", text="状态")
        self.tree.column("file", width=240)
        self.tree.column("amount", width=80, anchor="center")
        self.tree.column("digits", width=160)
        self.tree.column("engine", width=130)
        self.tree.column("variant", width=120)
        self.tree.column("status", width=180)
        self.tree.pack(side="left", fill="both", expand=True)

        scroll = ttk.Scrollbar(result_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")

        log_frame = ttk.LabelFrame(outer, text=" 日志 ", padding=8)
        log_frame.pack(fill="x", pady=(12, 0))
        self.log_box = tk.Text(log_frame, height=6, font=("Consolas", 9))
        self.log_box.pack(fill="x")

    def _check_ocr(self):
        if windows_ocr_available():
            self.ocr_var.set("Windows OCR：可用")
        else:
            self.ocr_var.set("Windows OCR：不可用，请检查 Windows OCR 语言包")

    def log(self, msg: str):
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.root.update_idletasks()

    def choose_folder(self):
        path = filedialog.askdirectory(title="选择图片文件夹")
        if path:
            self.input_path.set(path)

    def choose_file(self):
        path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff"), ("All files", "*.*")],
        )
        if path:
            self.input_path.set(path)

    def choose_output(self):
        path = filedialog.asksaveasfilename(
            title="选择保存位置",
            defaultextension=".xlsx",
            filetypes=[("Excel file", "*.xlsx"), ("CSV file", "*.csv")],
        )
        if path:
            self.output_path.set(path)

    def clear(self):
        self.rows = []
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.log_box.delete("1.0", "end")
        self.progress["value"] = 0
        self.total_var.set("图片：0")
        self.success_var.set("成功：0")
        self.warn_var.set("待检查：0")

    def open_output_dir(self):
        import os
        path = Path(self.output_path.get()).parent
        path.mkdir(parents=True, exist_ok=True)
        os.startfile(str(path))

    def start(self):
        if self.processing:
            return
        input_value = self.input_path.get().strip()
        output_value = self.output_path.get().strip()
        if not input_value:
            messagebox.showwarning("提示", "请先选择图片文件夹或单张图片。")
            return
        if not output_value:
            messagebox.showwarning("提示", "请选择 Excel 保存位置。")
            return
        thread = threading.Thread(target=self._run, args=(input_value, output_value, self.mode.get()), daemon=True)
        thread.start()

    def _run(self, input_value: str, output_value: str, mode: str):
        self.processing = True
        self.start_btn.config(state="disabled")
        self.clear()
        try:
            images = list_images(Path(input_value))
            if not images:
                messagebox.showwarning("提示", "没有找到支持的图片文件。")
                return

            self.total_var.set(f"图片：{len(images)}")
            self.progress["maximum"] = len(images)
            self.log(f"Found {len(images)} image(s).")
            self.log(f"Mode: {mode}")

            all_rows = []
            success = 0
            warn = 0

            for idx, image_path in enumerate(images, 1):
                self.log(f"[{idx}/{len(images)}] Processing: {image_path.name}")
                rows = process_image_file(image_path, mode=mode)
                all_rows.extend(rows)

                for row in rows:
                    if row.get("状态") == "成功":
                        success += 1
                    else:
                        warn += 1
                    self.tree.insert("", "end", values=(
                        row.get("文件名", ""),
                        row.get("标题金额", ""),
                        row.get("二维码数字", ""),
                        row.get("二维码引擎", ""),
                        row.get("二维码预处理", ""),
                        row.get("状态", ""),
                    ))

                self.progress["value"] = idx
                self.success_var.set(f"成功：{success}")
                self.warn_var.set(f"待检查：{warn}")
                self.root.update_idletasks()

            saved_path = export_results(all_rows, Path(output_value))
            self.rows = all_rows
            self.output_path.set(str(saved_path))
            self.log(f"Done. Exported to: {saved_path}")
            messagebox.showinfo("完成", f"识别完成！\n结果已导出：\n{saved_path}")
        except Exception as e:
            self.log(f"ERROR: {e}")
            messagebox.showerror("错误", str(e))
        finally:
            self.processing = False
            self.start_btn.config(state="normal")


def main():
    root = tk.Tk()
    CouponApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
