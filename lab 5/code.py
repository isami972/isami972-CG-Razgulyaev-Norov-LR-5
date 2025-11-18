import tkinter as tk
from tkinter import filedialog, messagebox
import math
import os
from PIL import Image, ImageDraw, ImageTk

# --- Функции для конвертации цветов (из практикума) ---

def rgb_to_hsv(r, g, b):
    """ Конвертирует RGB (0-255) в HSV (H: 0-360, S: 0-1, V: 0-1) """
    r, g, b = r / 255.0, g / 255.0, b / 255.0
    mx = max(r, g, b)
    mn = min(r, g, b)
    df = mx - mn
    if mx == mn:
        h = 0
    elif mx == r:
        h = (60 * ((g - b) / df) + 360) % 360
    elif mx == g:
        h = (60 * ((b - r) / df) + 120) % 360
    elif mx == b:
        h = (60 * ((r - g) / df) + 240) % 360
    if mx == 0:
        s = 0
    else:
        s = df / mx
    v = mx
    return h, s, v

def hsv_to_rgb(h, s, v):
    """ Конвертирует HSV (H: 0-360, S: 0-1, V: 0-1) в RGB (0-255) """
    if s == 0.0:
        return int(v * 255), int(v * 255), int(v * 255)
    i = int(h / 60.0) % 6
    f = (h / 60.0) - i
    p = v * (1.0 - s)
    q = v * (1.0 - s * f)
    t = v * (1.0 - s * (1.0 - f))
    if i == 0: r, g, b = v, t, p
    elif i == 1: r, g, b = q, v, p
    elif i == 2: r, g, b = p, v, t
    elif i == 3: r, g, b = p, q, v
    elif i == 4: r, g, b = t, p, v
    else: r, g, b = v, p, q
    return int(r * 255), int(g * 255), int(b * 255)


class PixelwiseApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная работа №5 - Вариант 16")
        self.root.geometry("1200x800")

        self.image_a = None
        self.image_b = None
        self.image_transform_result = None
        self.image_blend_result = None

        self.create_widgets()

    def create_widgets(self):
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        frames = {}
        titles = ["Изображение A", "Результат преобразования", "Изображение B", "Результат наложения"]
        for i, title in enumerate(titles):
            frame = tk.LabelFrame(main_frame, text=title, padx=5, pady=5)
            frame.grid(row=i//2, column=i%2, sticky="nsew", padx=5, pady=5)
            main_frame.grid_rowconfigure(i//2, weight=1)
            main_frame.grid_columnconfigure(i%2, weight=1)
            frames[title] = frame

        self.canvas_a = tk.Canvas(frames["Изображение A"], bg="lightgray")
        self.canvas_a.pack(fill=tk.BOTH, expand=True)
        self.canvas_tr = tk.Canvas(frames["Результат преобразования"], bg="lightgray")
        self.canvas_tr.pack(fill=tk.BOTH, expand=True)
        self.canvas_b = tk.Canvas(frames["Изображение B"], bg="lightgray")
        self.canvas_b.pack(fill=tk.BOTH, expand=True)
        self.canvas_br = tk.Canvas(frames["Результат наложения"], bg="lightgray")
        self.canvas_br.pack(fill=tk.BOTH, expand=True)

        btn_frame = tk.Frame(self.root)
        btn_frame.pack(fill=tk.X, padx=10, pady=5)

        tk.Label(btn_frame, text="Порог насыщенности (0.0-1.0):").pack(side=tk.LEFT, padx=(10,0))
        self.saturation_threshold_var = tk.StringVar(value="0.5")
        tk.Entry(btn_frame, textvariable=self.saturation_threshold_var, width=5).pack(side=tk.LEFT, padx=(0,10))

        tk.Button(btn_frame, text="Загрузить A", command=self.load_image_a).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Загрузить B", command=self.load_image_b).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Преобразовать", command=self.apply_transformation).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Наложить", command=self.apply_blending).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Сохранить", command=self.save_results).pack(side=tk.RIGHT, padx=5)

    def _load_image(self, target_image_attr, target_canvas):
        file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.bmp")])
        if not file_path: return
        image = Image.open(file_path).convert("RGB")
        setattr(self, target_image_attr, image)
        self._display_image(image, target_canvas)

    def _display_image(self, image, canvas):
        canvas.delete("all")
        w, h = image.size
        max_size = 350
        if w > max_size or h > max_size:
            ratio = min(max_size/w, max_size/h)
            new_w, new_h = int(w * ratio), int(h * ratio)
            display_image = image.resize((new_w, new_h), Image.ANTIALIAS)
        else:
            display_image = image
        photo = ImageTk.PhotoImage(display_image)
        canvas.create_image(0, 0, anchor=tk.NW, image=photo)
        canvas.image = photo

    def load_image_a(self): self._load_image("image_a", self.canvas_a)
    def load_image_b(self): self._load_image("image_b", self.canvas_b)

    def apply_transformation(self):
        if not self.image_a:
            messagebox.showerror("Ошибка", "Сначала загрузите Изображение A!")
            return
        try:
            threshold = float(self.saturation_threshold_var.get())
            if not (0.0 <= threshold <= 1.0): raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Порог насыщенности должен быть числом от 0.0 до 1.0!")
            return

        source_image = self.image_a.copy()
        result_image = Image.new('RGB', source_image.size)

        width, height = source_image.size
        for x in range(width):
            for y in range(height):
                r, g, b = source_image.getpixel((x, y))
                h, s, v = rgb_to_hsv(r, g, b)

                # Бинаризация по насыщенности
                if s > threshold:
                    new_pixel = (255, 255, 255) # Белый
                else:
                    new_pixel = (0, 0, 0) # Черный

                result_image.putpixel((x, y), new_pixel)

        self.image_transform_result = result_image
        self._display_image(self.image_transform_result, self.canvas_tr)
        messagebox.showinfo("Готово", "Преобразование выполнено.")

    def apply_blending(self):
        if not self.image_a or not self.image_b:
            messagebox.showerror("Ошибка", "Загрузите оба изображения (A и B)!")
            return

        img1 = self.image_a.copy() # Base
        img2 = self.image_b.copy() # Blend

        img2 = img2.resize(img1.size)
        result_image = Image.new('RGB', img1.size)

        width, height = img1.size
        for x in range(width):
            for y in range(height):
                r1, g1, b1 = img1.getpixel((x, y))
                r2, g2, b2 = img2.getpixel((x, y))

                # Режим наложения "Линейный свет" (Linear Light)
                new_channels = []
                for c1, c2 in [(r1, r2), (g1, g2), (b1, b2)]:
                    # Если яркость накладываемого слоя < 50%, применяем "Линейный затемнитель"
                    if c2 < 128:
                        res = c1 + c2 - 255
                    # Иначе применяем "Линейный осветлитель"
                    else:
                        res = c1 + (2 * (c2 - 128))

                    # Ограничиваем значения диапазоном 0-255
                    res = max(0, min(255, res))
                    new_channels.append(res)

                result_image.putpixel((x, y), tuple(new_channels))

        self.image_blend_result = result_image
        self._display_image(self.image_blend_result, self.canvas_br)
        messagebox.showinfo("Готово", "Наложение выполнено.")

    def save_results(self):
        if not self.image_transform_result and not self.image_blend_result:
            messagebox.showwarning("Предупреждение", "Нет результатов для сохранения!")
            return
        folder_path = filedialog.askdirectory()
        if not folder_path: return
        try:
            if self.image_transform_result:
                self.image_transform_result.save(os.path.join(folder_path, "transform_result.png"))
            if self.image_blend_result:
                self.image_blend_result.save(os.path.join(folder_path, "blend_result.png"))
            messagebox.showinfo("Успех", f"Результаты сохранены в: {folder_path}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = PixelwiseApp(root)
    root.mainloop()