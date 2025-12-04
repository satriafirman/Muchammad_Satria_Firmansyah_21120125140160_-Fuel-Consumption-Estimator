import tkinter as tk
from tkinter import ttk, colorchooser, messagebox
import math

# ===============================================================
#  MODEL PERHITUNGAN KONSUMSI BENSIN
# ===============================================================

def compute_consumption(distance_km: float, speed_kmh: float, road_condition: str, hemat_mode: bool, fuel_price: float):

    base_l_per_100 = 6.0
    optimal_speed = 50.0

    delta = speed_kmh - optimal_speed
    speed_penalty_factor = 1.0 + 0.0009 * (delta ** 2)

    road_multipliers = {
        "pelan": 0.50,
        "Normal": 1.00,
        "Rough": 1.15,
        "Hilly": 1.20
    }
    rc_mul = road_multipliers.get(road_condition, 1.0)

    eco_mul = 0.82 if hemat_mode else 1.0

    l_per_100 = base_l_per_100 * speed_penalty_factor * rc_mul * eco_mul
    liters = (distance_km / 100.0) * l_per_100

    time_hours = distance_km / speed_kmh
    time_minutes = time_hours * 60

    cost = liters * fuel_price

    if hemat_mode:
        rec = "Hemat mode ON. Kecepatan ideal berada pada 45–65 km/h."
    else:
        rec = "Kecepatan dalam rentang efisien." if abs(delta) <= 20 else \
              "Kecepatan terlalu jauh dari ideal 50 km/h."

    return {
        "l_per_100": round(l_per_100, 3),
        "liters": round(liters, 3),
        "time_minutes": round(time_minutes, 1),
        "cost": round(cost, 2),
        "recommendation": rec
    }


# ===============================================================
#  APLIKASI GUI DENGAN SPIDOMETER
# ===============================================================

class FuelApp:
    def __init__(self, root):
        self.root = root
        root.title("Fuel Consumption Simulator + Spidometer")
        root.geometry("500x550")
        root.resizable(True, True)

        # Default theme
        self.bg_color = "#005060"
        self.fg_color = "#E4E4E4"
        self.panel_color = "#000000"
        self.accent_color = "#002c74"

        self._drag_data = {"x": 0, "y": 0}

        self.main = tk.Frame(root, bg=self.bg_color)
        self.main.pack(fill="both", expand=True)

        # HEADER (DRAGGABLE)
        self.header = tk.Frame(self.main, bg=self.panel_color)
        self.header.pack(fill="x", pady=5)

        self.header.bind("<ButtonPress-1>", self.start_move)
        self.header.bind("<B1-Motion>", self.do_move)

        lbl = tk.Label(self.header, text="Fuel Calculator + Spidometer", font=("Segoe UI", 12, "bold"),
                       fg=self.fg_color, bg=self.panel_color)
        lbl.pack(side="left", padx=10)
        lbl.bind("<ButtonPress-1>", self.start_move)
        lbl.bind("<B1-Motion>", self.do_move)

        btn_theme = tk.Button(self.header, text="Theme", command=self.choose_colors,
                              bg=self.accent_color, fg="white", relief="flat")
        btn_theme.pack(side="right", padx=5)

        btn_exit = tk.Button(self.header, text="X", command=self.root.destroy,
                             bg="#8b1313", fg="white", relief="flat")
        btn_exit.pack(side="right", padx=5)

        # ============ INPUT FORM ============
        form = tk.Frame(self.main, bg=self.bg_color)
        form.pack(pady=10)

        tk.Label(form, text="Jarak (km):", fg=self.fg_color, bg=self.bg_color).grid(row=0, column=0, sticky="w")
        tk.Label(form, text="Kecepatan (km/h):", fg=self.fg_color, bg=self.bg_color).grid(row=1, column=0, sticky="w")
        tk.Label(form, text="Kondisi jalan:", fg=self.fg_color, bg=self.bg_color).grid(row=2, column=0, sticky="w")
        tk.Label(form, text="Harga bensin (Rp/L):", fg=self.fg_color, bg=self.bg_color).grid(row=3, column=0, sticky="w")

        self.distance_var = tk.DoubleVar(value=50)
        self.speed_var = tk.DoubleVar(value=60)
        self.road_var = tk.StringVar(value="Normal")
        self.price_var = tk.DoubleVar(value=12000)
        self.hemat_var = tk.BooleanVar(value=False)

        tk.Entry(form, textvariable=self.distance_var).grid(row=0, column=1, pady=4)
        tk.Entry(form, textvariable=self.speed_var).grid(row=1, column=1, pady=4)

        ttk.Combobox(form, textvariable=self.road_var, values=["Smooth","Normal","Rough","Hilly"],
                     state="readonly").grid(row=2, column=1, pady=4)

        tk.Entry(form, textvariable=self.price_var).grid(row=3, column=1, pady=4)

        tk.Checkbutton(form, text="Hemat Mode", variable=self.hemat_var,
                       fg=self.fg_color, bg=self.bg_color,
                       selectcolor=self.bg_color).grid(row=4, columnspan=2, pady=5)

        # BUTTONS
        tk.Button(form, text="Hitung", command=self.calculate,
                  bg=self.accent_color, fg="white").grid(row=5, column=0, pady=5)
        tk.Button(form, text="Reset", command=self.reset_fields,
                  bg="#555", fg="white").grid(row=5, column=1, pady=5)

        # TEXT OUTPUT
        self.output = tk.Text(self.main, height=8, width=45, bg=self.panel_color, fg=self.fg_color)
        self.output.pack(pady=10)

        # PROGRESS
        self.progress = ttk.Progressbar(self.main, mode="determinate", length=400)
        self.progress.pack(pady=5)

        # SPIDOMETER
        self.speed_canvas = tk.Canvas(self.main, bg=self.bg_color, height=200, highlightthickness=0)
        self.speed_canvas.pack(fill="both", expand=True)

        self.root.bind("<Configure>", self.redraw_spidometer)

    # ===============================================================
    #  SPIDOMETER RENDERING
    # ===============================================================

    def redraw_spidometer(self, event=None):
        speed = self.speed_var.get()

        self.speed_canvas.delete("all")
        w = self.speed_canvas.winfo_width()
        h = self.speed_canvas.winfo_height()

        radius = min(w, h) // 2 - 10
        cx, cy = w // 2, h - 10

        # Draw arc semicircle
        self.speed_canvas.create_arc(cx - radius, cy - radius, cx + radius, cy + radius,
                                     start=180, extent=180, style="arc", width=4,
                                     outline=self.fg_color)

        # Draw ticks
        for s in range(0, 181, 20):  
            ang = math.radians(180 + s)
            x1 = cx + radius * math.cos(ang)
            y1 = cy + radius * math.sin(ang)
            x2 = cx + (radius - 15) * math.cos(ang)
            y2 = cy + (radius - 15) * math.sin(ang)
            self.speed_canvas.create_line(x1, y1, x2, y2, fill=self.fg_color, width=2)

        # Needle angle (0–180)
        sp = max(0, min(180, speed))
        ang = math.radians(180 + sp)

        nx = cx + (radius - 20) * math.cos(ang)
        ny = cy + (radius - 20) * math.sin(ang)

        self.speed_canvas.create_line(cx, cy, nx, ny, width=4, fill="red")

        # Speed label
        self.speed_canvas.create_text(cx, cy - radius - 20, text=f"{speed:.0f} km/h",
                                      fill=self.fg_color, font=("Segoe UI", 12, "bold"))

    # ===============================================================
    #  ACTIONS
    # ===============================================================

    def calculate(self):
        try:
            distance = float(self.distance_var.get())
            speed = float(self.speed_var.get())
            road = self.road_var.get()
            price = float(self.price_var.get())
        except:
            messagebox.showerror("Error", "Input tidak valid.")
            return

        hemat = bool(self.hemat_var.get())

        result = compute_consumption(distance, speed, road, hemat, price)

        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, f"Konsumsi: {result['l_per_100']} L/100km\n")
        self.output.insert(tk.END, f"Total bensin: {result['liters']} L\n")
        self.output.insert(tk.END, f"Biaya: Rp {result['cost']:,}\n")
        self.output.insert(tk.END, f"Waktu: {result['time_minutes']} menit\n\n")
        self.output.insert(tk.END, result['recommendation'])

        self.progress["value"] = min(100, (result['liters'] / 50) * 100)

        # Refresh spidometer
        self.redraw_spidometer()

    def reset_fields(self):
        self.distance_var.set(50)
        self.speed_var.set(60)
        self.road_var.set("Normal")
        self.price_var.set(12000)
        self.hemat_var.set(False)

        self.output.delete("1.0", tk.END)
        self.progress["value"] = 0
        self.redraw_spidometer()

    # ===============================================================
    #  DRAGGABLE WINDOW
    # ===============================================================

    def start_move(self, event):
        self._drag_data["x"] = event.x_root - self.root.winfo_x()
        self._drag_data["y"] = event.y_root - self.root.winfo_y()

    def do_move(self, event):
        x = event.x_root - self._drag_data["x"]
        y = event.y_root - self._drag_data["y"]
        self.root.geometry(f"+{x}+{y}")

    # ===============================================================
    #  COLOR THEME
    # ===============================================================

    def choose_colors(self):
        bg = colorchooser.askcolor(title="Background", initialcolor=self.bg_color)[1]
        if not bg: return
        fg = colorchooser.askcolor(title="Text Color", initialcolor=self.fg_color)[1]
        if not fg: return

        self.bg_color = bg
        self.fg_color = fg
        self.apply_colors()

    def apply_colors(self):
        self.main.config(bg=self.bg_color)
        self.header.config(bg=self.panel_color)
        self.output.config(bg=self.panel_color, fg=self.fg_color)
        self.speed_canvas.config(bg=self.bg_color)

        for w in self.header.winfo_children():
            if isinstance(w, tk.Label):
                w.config(fg=self.fg_color, bg=self.panel_color)

        self.redraw_spidometer()


# ===============================================================
#  RUN PROGRAM
# ===============================================================

if __name__ == "__main__":
    root = tk.Tk()
    app = FuelApp(root)
    root.mainloop()
