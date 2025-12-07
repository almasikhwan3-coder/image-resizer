import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import scrolledtext
from PIL import Image, ImageTk

SUPPORTED_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff")


class ImageResizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Image Resizer")
        self.root.geometry("500x900")
        self.root.resizable(False, False)

        # state
        self.input_mode = tk.StringVar(value="file")  # "file" or "folder"
        self.image_path = None        # single file path
        self.folder_path = None       # input folder path
        self.output_folder = None     # custom output folder
        self.image = None
        self.original_size = None

        # running state
        self.is_running = False
        self.stop_requested = False

        self._build_ui()

    # ---------------- UI -----------------
    def _build_ui(self):
        # ==== Mode input ====
        mode_frame = tk.LabelFrame(self.root, text="1. Pilih Mode Input", padx=10, pady=5)
        mode_frame.pack(fill="x", padx=10, pady=(10, 5))

        rb_file = tk.Radiobutton(
            mode_frame, text="Single Image", variable=self.input_mode, value="file",
            command=self._update_input_mode
        )
        rb_file.grid(row=0, column=0, sticky="w")

        rb_folder = tk.Radiobutton(
            mode_frame, text="Folder of Images (batch)", variable=self.input_mode, value="folder",
            command=self._update_input_mode
        )
        rb_folder.grid(row=0, column=1, sticky="w", padx=(20, 0))

        # ==== Pilih file / folder ====
        input_frame = tk.LabelFrame(self.root, text="2. Pilih File / Folder", padx=10, pady=10)
        input_frame.pack(fill="x", padx=10, pady=5)

        # single file
        self.file_btn = tk.Button(input_frame, text="Browse Image...", width=16, command=self.load_single_image)
        self.file_btn.grid(row=0, column=0, sticky="w")

        self.file_label = tk.Label(input_frame, text="Belum ada file dipilih", anchor="w")
        self.file_label.grid(row=0, column=1, sticky="w", padx=(8, 0))

        # folder
        self.folder_btn = tk.Button(input_frame, text="Browse Folder...", width=16, command=self.select_folder)
        self.folder_btn.grid(row=1, column=0, sticky="w", pady=(6, 0))

        self.folder_label = tk.Label(input_frame, text="Belum ada folder dipilih", anchor="w")
        self.folder_label.grid(row=1, column=1, sticky="w", padx=(8, 0), pady=(6, 0))

        # info ukuran
        self.size_label = tk.Label(self.root, text="Ukuran asli: -")
        self.size_label.pack(fill="x", padx=10, pady=(2, 5), anchor="w")

        # ==== Mode Resize ====
        mode_frame2 = tk.LabelFrame(self.root, text="3. Pengaturan Resize", padx=10, pady=8)
        mode_frame2.pack(fill="x", padx=10, pady=5)

        self.mode_var = tk.StringVar(value="pixels")
        rb_pixels = tk.Radiobutton(mode_frame2, text="By Pixels (Width / Height)", variable=self.mode_var,
                                   value="pixels", command=self._update_resize_mode)
        rb_pixels.grid(row=0, column=0, sticky="w")

        rb_scale = tk.Radiobutton(mode_frame2, text="By Scale (kali ukuran)", variable=self.mode_var,
                                  value="scale", command=self._update_resize_mode)
        rb_scale.grid(row=0, column=1, sticky="w", padx=(20, 0))

        # input pixel
        px_frame = tk.Frame(mode_frame2)
        px_frame.grid(row=1, column=0, columnspan=2, pady=(8, 0), sticky="w")

        tk.Label(px_frame, text="Width (px):").grid(row=0, column=0, sticky="e")
        self.width_entry = tk.Entry(px_frame, width=8)
        self.width_entry.grid(row=0, column=1, padx=(5, 15))

        tk.Label(px_frame, text="Height (px):").grid(row=0, column=2, sticky="e")
        self.height_entry = tk.Entry(px_frame, width=8)
        self.height_entry.grid(row=0, column=3, padx=5)

        self.keep_ratio_var = tk.BooleanVar(value=True)
        keep_cb = tk.Checkbutton(px_frame, text="Keep aspect ratio", variable=self.keep_ratio_var)
        keep_cb.grid(row=0, column=4, padx=(10, 0))

        tk.Label(px_frame, text="(Biarkan salah satu kosong untuk hitung otomatis)").grid(
            row=1, column=0, columnspan=5, sticky="w", pady=(3, 0)
        )

        # input scale
        scale_frame = tk.Frame(mode_frame2)
        scale_frame.grid(row=2, column=0, columnspan=2, pady=(10, 0), sticky="w")

        tk.Label(scale_frame, text="Scale factor (contoh: 0.5, 2, 3):").grid(row=0, column=0, sticky="w")
        self.scale_entry = tk.Entry(scale_frame, width=10)
        self.scale_entry.grid(row=0, column=1, padx=(5, 0))

        # ==== Output Folder & Format ====
        output_frame = tk.LabelFrame(self.root, text="4. Output", padx=10, pady=8)
        output_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(output_frame, text="Output folder:").grid(row=0, column=0, sticky="e")
        self.output_label = tk.Label(output_frame, text="(default: [input]/resized)", anchor="w")
        self.output_label.grid(row=0, column=1, sticky="w", padx=(5, 0))

        out_btn = tk.Button(output_frame, text="Browse...", command=self.select_output_folder, width=10)
        out_btn.grid(row=0, column=2, padx=(10, 0))

        tk.Label(output_frame, text="Format output:").grid(row=1, column=0, sticky="e", pady=(8, 0))
        self.format_var = tk.StringVar(value="AUTO")
        fmt_menu = tk.OptionMenu(output_frame, self.format_var, "AUTO", "JPEG", "PNG")
        fmt_menu.grid(row=1, column=1, sticky="w", padx=(5, 0), pady=(5, 0))

        self.preview_var = tk.BooleanVar(value=False)
        preview_cb = tk.Checkbutton(output_frame, text="Tampilkan preview (single image saja)",
                                    variable=self.preview_var)
        preview_cb.grid(row=1, column=2, sticky="w", padx=(10, 0))

        # ==== Tombol Aksi ====
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(fill="x", padx=10, pady=5)

        self.start_btn = tk.Button(btn_frame, text="Start", command=self.start_resize, width=12)
        self.start_btn.pack(side="left")

        self.stop_btn = tk.Button(btn_frame, text="Stop", command=self.stop_resize, width=12, state="disabled")
        self.stop_btn.pack(side="left", padx=(10, 0))

        quit_btn = tk.Button(btn_frame, text="Keluar", command=self.root.quit, width=10)
        quit_btn.pack(side="right")

        # preview
        self.preview_label = tk.Label(self.root)
        self.preview_label.pack(padx=10, pady=(0, 5))

        # ==== Log ====
        log_frame = tk.LabelFrame(self.root, text="Log", padx=5, pady=5)
        log_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.log_text = scrolledtext.ScrolledText(log_frame, height=50, state="disabled")
        self.log_text.pack(fill="both", expand=True)

        self._update_input_mode()
        self._update_resize_mode()
        self._log("Aplikasi siap.\n")

    # ------------- Helper UI -------------
    def _update_input_mode(self):
        mode = self.input_mode.get()
        if mode == "folder":
            self.size_label.config(text="Ukuran asli: (akan dihitung per file)")
        elif self.image is None:
            self.size_label.config(text="Ukuran asli: -")

    def _update_resize_mode(self):
        if self.mode_var.get() == "pixels":
            self.width_entry.config(state="normal")
            self.height_entry.config(state="normal")
            self.scale_entry.config(state="disabled")
        else:
            self.width_entry.config(state="disabled")
            self.height_entry.config(state="disabled")
            self.scale_entry.config(state="normal")

    def _set_running(self, running: bool):
        # dipanggil dari thread utama via after
        self.is_running = running
        if running:
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
        else:
            self.start_btn.config(state="normal")
            self.stop_btn.config(state="disabled")

    def _log(self, msg: str):
        # aman dipanggil dari thread mana pun
        def _append():
            self.log_text.config(state="normal")
            self.log_text.insert(tk.END, msg)
            self.log_text.see(tk.END)
            self.log_text.config(state="disabled")
        self.root.after(0, _append)

    # ------------- Input selection -------------
    def load_single_image(self):
        filetypes = [
            ("Image files", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff"),
            ("All files", "*.*"),
        ]
        path = filedialog.askopenfilename(title="Pilih gambar", filetypes=filetypes)
        if not path:
            return
        try:
            img = Image.open(path)
        except Exception as e:
            messagebox.showerror("Error", f"Gagal membuka gambar:\n{e}")
            return

        self.input_mode.set("file")
        self.image = img
        self.original_size = img.size
        self.image_path = path
        self.file_label.config(text=os.path.basename(path))
        self.folder_path = None  # clear

        self.size_label.config(text=f"Ukuran asli: {img.size[0]} x {img.size[1]} px")
        self.preview_label.config(image="")
        self.preview_label.image = None
        self._log(f"File dipilih: {path}\n")

    def select_folder(self):
        path = filedialog.askdirectory(title="Pilih folder berisi gambar")
        if not path:
            return

        self.input_mode.set("folder")
        self.folder_path = path
        self.folder_label.config(text=path)
        self.image_path = None
        self.image = None
        self.original_size = None
        self.size_label.config(text="Ukuran asli: (akan dihitung per file)")
        self.preview_label.config(image="")
        self.preview_label.image = None
        self._log(f"Folder input dipilih: {path}\n")

    def select_output_folder(self):
        path = filedialog.askdirectory(title="Pilih output folder")
        if not path:
            return
        self.output_folder = path
        self.output_label.config(text=path)
        self._log(f"Output folder di-set ke: {path}\n")

    # ------------- Hitung ukuran baru -------------
    def compute_new_size_pixels(self, orig_size):
        orig_w, orig_h = orig_size
        w_text = self.width_entry.get().strip()
        h_text = self.height_entry.get().strip()

        if not w_text and not h_text:
            raise ValueError("Isi minimal salah satu: Width atau Height.")

        new_w = None
        new_h = None

        if w_text:
            new_w = int(w_text)
        if h_text:
            new_h = int(h_text)

        if self.keep_ratio_var.get():
            if new_w and not new_h:
                ratio = new_w / orig_w
                new_h = int(orig_h * ratio)
            elif new_h and not new_w:
                ratio = new_h / orig_h
                new_w = int(orig_w * ratio)
        else:
            if new_w is None:
                new_w = orig_w
            if new_h is None:
                new_h = orig_h

        if new_w <= 0 or new_h <= 0:
            raise ValueError("Width dan Height harus > 0.")

        return new_w, new_h

    def compute_new_size_scale(self, orig_size):
        factor_text = self.scale_entry.get().strip()
        if not factor_text:
            raise ValueError("Isi nilai scale factor (misal 0.5, 2, 3).")

        try:
            factor = float(factor_text)
        except ValueError:
            raise ValueError("Scale factor harus berupa angka, misal 0.5 atau 2.")

        if factor <= 0:
            raise ValueError("Scale factor harus > 0.")

        orig_w, orig_h = orig_size
        new_w = int(orig_w * factor)
        new_h = int(orig_h * factor)

        if new_w <= 0 or new_h <= 0:
            raise ValueError("Ukuran baru tidak valid. Coba scale factor lain.")

        return new_w, new_h

    # ------------- Start / Stop / Worker -------------
    def start_resize(self):
        if self.is_running:
            return

        # validasi input & siapkan list file + output dir (di main thread)
        if self.input_mode.get() == "file" and not self.image_path:
            messagebox.showwarning("Info", "Pilih gambar terlebih dahulu.")
            return
        if self.input_mode.get() == "folder" and not self.folder_path:
            messagebox.showwarning("Info", "Pilih folder input terlebih dahulu.")
            return

        if self.input_mode.get() == "file":
            files = [self.image_path]
            base_input_dir = os.path.dirname(self.image_path)
        else:
            base_input_dir = self.folder_path
            files = [
                os.path.join(self.folder_path, f)
                for f in os.listdir(self.folder_path)
                if os.path.splitext(f.lower())[1] in SUPPORTED_EXT
            ]

        if not files:
            messagebox.showwarning("Info", "Tidak ada file gambar yang ditemukan.")
            return

        # tentukan output folder
        if self.output_folder:
            out_dir = self.output_folder
        else:
            out_dir = os.path.join(base_input_dir, "resized")
        os.makedirs(out_dir, exist_ok=True)

        self.stop_requested = False
        self._set_running(True)
        self._log(f"Mulai proses resize {len(files)} file...\n")
        self._log(f"Output folder: {out_dir}\n")

        # jalankan worker di thread terpisah
        t = threading.Thread(
            target=self._resize_worker,
            args=(files, out_dir, self.input_mode.get(), self.preview_var.get()),
            daemon=True,
        )
        t.start()

    def stop_resize(self):
        if not self.is_running:
            return
        self.stop_requested = True
        self._log("Stop diminta oleh user...\n")

    def _resize_worker(self, files, out_dir, mode, with_preview):
        success = 0
        preview_img = None

        for idx, path in enumerate(files, start=1):
            if self.stop_requested:
                self._log("Proses dihentikan.\n")
                break

            fname = os.path.basename(path)
            self._log(f"[{idx}/{len(files)}] Memproses: {fname}\n")

            try:
                img = Image.open(path)
            except Exception as e:
                self._log(f"   Gagal membuka file: {e}\n")
                continue

            orig_size = img.size

            try:
                if self.mode_var.get() == "pixels":
                    new_w, new_h = self.compute_new_size_pixels(orig_size)
                else:
                    new_w, new_h = self.compute_new_size_scale(orig_size)
            except Exception as e:
                self._log(f"   Error ukuran: {e}\n")
                continue

            resized = img.resize((new_w, new_h), Image.LANCZOS)

            ext = os.path.splitext(path)[1].lower()
            src_format = img.format or "JPEG"

            out_format = self.format_var.get()
            if out_format == "AUTO":
                if ext in [".jpg", ".jpeg"]:
                    out_format = "JPEG"
                elif ext == ".png":
                    out_format = "PNG"
                else:
                    out_format = src_format

            name_no_ext, _ = os.path.splitext(fname)
            out_ext = ".png" if out_format.upper() == "PNG" else ".jpg"
            out_path = os.path.join(out_dir, f"{name_no_ext}_resized{out_ext}")

            if out_format.upper() == "JPEG" and resized.mode in ("RGBA", "P"):
                resized = resized.convert("RGB")

            try:
                resized.save(out_path, out_format)
                success += 1
                self._log(f"   OK → {out_path} ({new_w}x{new_h})\n")
                if preview_img is None:
                    preview_img = resized
            except Exception as e:
                self._log(f"   Gagal menyimpan: {e}\n")
                continue

        # selesai
        def _finish():
            self._set_running(False)
            if mode == "file" and with_preview and preview_img is not None:
                self._show_preview(preview_img)
            else:
                self.preview_label.config(image="")
                self.preview_label.image = None

            if self.stop_requested:
                msg = f"Proses dihentikan. Berhasil resize {success} dari {len(files)} file."
            else:
                msg = f"Selesai. Berhasil resize {success} dari {len(files)} file."

            self._log(msg + "\n")
            messagebox.showinfo("Info", msg)

        self.root.after(0, _finish)

    def _show_preview(self, img):
        prev = img.copy()
        prev.thumbnail((320, 320))
        tk_img = ImageTk.PhotoImage(prev)
        self.preview_label.config(image=tk_img)
        self.preview_label.image = tk_img


if __name__ == "__main__":
    root = tk.Tk()
    app = ImageResizerApp(root)
    root.mainloop()
