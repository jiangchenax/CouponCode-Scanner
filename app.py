import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except Exception:
    DND_FILES = None
    TkinterDnD = None

from core import IMAGE_EXTS, export_results, list_images, process_image_file, windows_ocr_available


APP_TITLE = "优惠券二维码识别工具 - Windows OCR + 增强二维码"


def format_selected_paths(paths):
    paths = [Path(p) for p in paths]
    if not paths:
        return ""
    if len(paths) == 1:
        return str(paths[0])
    return f"已选择 {len(paths)} 个图片文件"


def is_image_file(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in IMAGE_EXTS


def collect_images_from_selection(paths):
    """
    支持：
    1. 多张图片
    2. 单张图片
    3. 单个文件夹

    不支持多个文件夹混选，避免输出顺序和用户预期不一致。
    """
    normalized = [Path(p) for p in paths if str(p).strip()]
    if not normalized:
        return []

    dirs = [p for p in normalized if p.is_dir()]
    files = [p for p in normalized if p.is_file()]

    if dirs and files:
        raise ValueError("请不要混合选择文件夹和图片。可以选择多张图片，或拖入一个文件夹。")

    if len(dirs) > 1:
        raise ValueError("当前仅支持拖入一个文件夹。")

    if len(dirs) == 1:
        return list_images(dirs[0])

    images = [p for p in files if p.suffix.lower() in IMAGE_EXTS]
    return images


class CouponApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1180x720")
        self.root.minsize(1050, 650)

        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar(value=str(Path.cwd() / "outputs" / "result.xlsx"))
        self.mode = tk.StringVar(value="coupon")

        self.selected_paths = []
        self.rows = []
        self.processing = False

        self._style()
        self._build()
        self._enable_dnd()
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
            text="支持多选图片、拖拽多个图片、拖拽单个文件夹；二维码识别结果可复制。",
            style="Sub.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        card = ttk.LabelFrame(outer, text=" 识别设置 ", padding=14)
        card.pack(fill="x", pady=16)

        row1 = ttk.Frame(card)
        row1.pack(fill="x", pady=4)
        ttk.Label(row1, text="图片路径", width=12).pack(side="left")
        ttk.Entry(row1, textvariable=self.input_path).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(row1, text="选择文件夹", command=self.choose_folder).pack(side="left", padx=(0, 6))
        ttk.Button(row1, text="选择图片", command=self.choose_files).pack(side="left")

        row_drop = ttk.Frame(card)
        row_drop.pack(fill="x", pady=(8, 4))
        ttk.Label(row_drop, text="拖拽上传", width=12).pack(side="left")

        self.drop_box = tk.Label(
            row_drop,
            text="把多张图片拖到这里，或拖入一个文件夹",
            height=3,
            anchor="center",
            relief="groove",
            bg="#f7f7f7",
            fg="#555555",
            font=("Microsoft YaHei", 10),
        )
        self.drop_box.pack(side="left", fill="x", expand=True, padx=8)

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
        ttk.Button(actions, text="复制选中二维码原文", command=self.copy_selected_qr_raw).pack(side="left", padx=(0, 10))
        ttk.Button(actions, text="复制选中行", command=self.copy_selected_row).pack(side="left", padx=(0, 10))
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

        columns = ("file", "amount", "qr_raw", "digits", "engine", "variant", "status")
        self.tree = ttk.Treeview(result_frame, columns=columns, show="headings")

        self.tree.heading("file", text="文件名")
        self.tree.heading("amount", text="金额")
        self.tree.heading("qr_raw", text="二维码原始内容")
        self.tree.heading("digits", text="二维码数字")
        self.tree.heading("engine", text="二维码引擎")
        self.tree.heading("variant", text="预处理")
        self.tree.heading("status", text="状态")

        self.tree.column("file", width=220)
        self.tree.column("amount", width=80, anchor="center")
        self.tree.column("qr_raw", width=360)
        self.tree.column("digits", width=160)
        self.tree.column("engine", width=120)
        self.tree.column("variant", width=120)
        self.tree.column("status", width=180)

        self.tree.pack(side="left", fill="both", expand=True)

        scroll_y = ttk.Scrollbar(result_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)
        scroll_y.pack(side="right", fill="y")

        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="复制二维码原始内容", command=self.copy_selected_qr_raw)
        self.menu.add_command(label="复制二维码数字", command=self.copy_selected_qr_digits)
        self.menu.add_command(label="复制整行", command=self.copy_selected_row)

        self.tree.bind("<Button-3>", self.show_context_menu)
        self.tree.bind("<Double-1>", lambda _e: self.copy_selected_qr_raw())

        log_frame = ttk.LabelFrame(outer, text=" 日志 ", padding=8)
        log_frame.pack(fill="x", pady=(12, 0))
        self.log_box = tk.Text(log_frame, height=6, font=("Consolas", 9))
        self.log_box.pack(fill="x")

    def _enable_dnd(self):
        if DND_FILES is None:
            self.drop_box.config(text="拖拽功能未启用：请安装 tkinterdnd2 后重新运行")
            return

        try:
            self.drop_box.drop_target_register(DND_FILES)
            self.drop_box.dnd_bind("<<Drop>>", self.on_drop)
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind("<<Drop>>", self.on_drop)
        except Exception as e:
            self.drop_box.config(text=f"拖拽功能初始化失败：{e}")

    def _check_ocr(self):
        if windows_ocr_available():
            self.ocr_var.set("Windows OCR：可用")
        else:
            self.ocr_var.set("Windows OCR：不可用，请检查 Windows OCR 语言包")

    def log(self, msg: str):
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.root.update_idletasks()

    def set_selected_paths(self, paths):
        paths = [Path(p) for p in paths if str(p).strip()]
        if not paths:
            return

        images = collect_images_from_selection(paths)
        if not images:
            messagebox.showwarning("提示", "没有找到支持的图片文件。")
            return

        self.selected_paths = paths
        self.input_path.set(format_selected_paths(paths))
        self.total_var.set(f"图片：{len(images)}")
        self.log(f"已选择 {len(images)} 张图片。")

    def choose_folder(self):
        path = filedialog.askdirectory(title="选择图片文件夹")
        if path:
            self.set_selected_paths([path])

    def choose_files(self):
        paths = filedialog.askopenfilenames(
            title="选择图片，可多选",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff"), ("All files", "*.*")],
        )
        if paths:
            self.set_selected_paths(paths)

    def on_drop(self, event):
        try:
            paths = self.root.tk.splitlist(event.data)
            self.set_selected_paths(paths)
        except Exception as e:
            messagebox.showerror("拖拽失败", str(e))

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

    def show_context_menu(self, event):
        item_id = self.tree.identify_row(event.y)
        if item_id:
            self.tree.selection_set(item_id)
            self.menu.tk_popup(event.x_root, event.y_root)

    def get_selected_values(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择一行结果。")
            return None

        item = selected[0]
        values = self.tree.item(item, "values")
        if not values:
            return None

        return values

    def copy_to_clipboard(self, text: str):
        self.root.clipboard_clear()
        self.root.clipboard_append(text or "")
        self.root.update()
        self.log("已复制到剪贴板。")

    def copy_selected_qr_raw(self):
        values = self.get_selected_values()
        if not values:
            return
        qr_raw = values[2]
        self.copy_to_clipboard(qr_raw)

    def copy_selected_qr_digits(self):
        values = self.get_selected_values()
        if not values:
            return
        digits = values[3]
        self.copy_to_clipboard(digits)

    def copy_selected_row(self):
        values = self.get_selected_values()
        if not values:
            return

        headers = ["文件名", "金额", "二维码原始内容", "二维码数字", "二维码引擎", "预处理", "状态"]
        text = "\n".join(f"{k}: {v}" for k, v in zip(headers, values))
        self.copy_to_clipboard(text)

    def start(self):
        if self.processing:
            return

        output_value = self.output_path.get().strip()
        if not self.selected_paths:
            messagebox.showwarning("提示", "请先选择图片文件夹、选择多张图片，或拖拽图片/文件夹。")
            return
        if not output_value:
            messagebox.showwarning("提示", "请选择 Excel 保存位置。")
            return

        thread = threading.Thread(target=self._run, args=(output_value, self.mode.get()), daemon=True)
        thread.start()

    def _run(self, output_value: str, mode: str):
        self.processing = True
        self.start_btn.config(state="disabled")
        self.clear()

        try:
            images = collect_images_from_selection(self.selected_paths)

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
                        row.get("二维码原始内容", ""),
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
    if TkinterDnD is not None:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()

    CouponApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
