import tkinter as tk
from tkinter import ttk, messagebox
import math, random, time

WIDTH = 900
HEIGHT = 600
DRONE_R = 10
STEP = 3
UPDATE_MS = 80
SWARM_SIZE = 5
PRESET_COUNT = 20
MARGIN = 20

WAVE_MAX_RANGE = 80         
WAVE_SPEED = 7              
WAVE_SPAWN_INTERVAL = 6     
WAVE_THICKNESS = 8          
WAVE_SPAN_DEG = 240         
WAVE_SAMPLE_STEP_DEG = 8    

BG_HEX = "#f7fbff"          
WAVE_BLUE = (59, 130, 246)  
SENSITIVE_OUTLINE = "#ff4d4f"

class AntiDroneApp:
    def __init__(self, root):
        self.root = root
        root.title("Anti-Drone GUI")
        root.configure(padx=0, pady=0)
        root.grid_columnconfigure(0, weight=1)
        root.grid_columnconfigure(1, weight=0)
        root.grid_rowconfigure(0, weight=1)
        root.grid_rowconfigure(1, weight=0)

        self.sensitive = {'cx': 650, 'cy': 240, 'r': 110}
        self.jam_distance = 30
        self.mode_var = tk.StringVar(value="single")
        self.preset_used = set()
        self.tick = 0
        self.base_station = {'x': 500, 'y': 300}
        self.base_waves = []

        self.path = [(150, 120), (300, 200), (520, 180), (760, 260), (820, 450)]

        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=BG_HEX, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)

        self._build_control_panel()
        self._create_single_drone()
        self.preset_points = self._generate_preset_points(PRESET_COUNT)
        self._build_live_panel()

        self.canvas.tag_bind("drone", "<ButtonPress-1>", self._start_drag)
        self.canvas.tag_bind("drone", "<B1-Motion>", self._drag)
        self.canvas.tag_bind("drone", "<ButtonRelease-1>", self._end_drag)
        root.bind("<Key>", self._on_key)

        self.dragging = False
        self._draw_all()
        self._update_live_panel()
        self._loop()

    def _write_log(self, msg):
        ts = time.strftime("[%H:%M:%S] ")
        try:
            self.log_text.insert('end', ts + msg + "\n")
            self.log_text.see('end')
        except Exception:
            print(ts + msg)

    def _create_single_drone(self):
        self.drones = [{
            'id': 1,
            'x': 80.0, 'y': 100.0,
            'r': DRONE_R,
            'frozen': False,
            'current_target': None,
            'following_path': False,
            'path_index': 0,
            'jam_cooldown': 0,
            'last_redirect': None,
            'next_target': None,
            'waves': [],
            'wave_spawn_counter': 0,
            'rad_angle': 0.0,
            'last_pos': (80.0, 100.0),
            'beam_active': False,
        }]
        

    def _create_swarm(self, swarm_count=None):
        if swarm_count is None:
            swarm_count = SWARM_SIZE
        self.drones = []
        for i in range(swarm_count):
            x0 = 100 + i * 18
            y0 = 100
            self.drones.append({
                'id': i + 1,
                'x': x0, 'y': y0,
                'r': DRONE_R,
                'frozen': False,
                'current_target': None,
                'following_path': False,
                'path_index': 0,
                'jam_cooldown': 0,
                'last_redirect': None,
                'next_target': None,
                'waves': [],
                'wave_spawn_counter': random.randint(0, WAVE_SPAWN_INTERVAL-1),
                'rad_angle': 0.0,
                'last_pos': (x0, y0),
                'beam_active': False,
            })
            

    def _draw_base_station(self):
        x, y = self.base_station['x'], self.base_station['y']
    
        self.canvas.create_rectangle(x-8, y-12, x+8, y+12, fill="black")
    
        self.canvas.create_oval(x-3, y-18, x+3, y-12, fill="black")

        self.canvas.create_text(x+15, y, text="Base", anchor='w')

    def _draw_base_waves(self):
        bx, by = self.base_station['x'], self.base_station['y']

    # ✅ if no waves → do nothing (prevents crash)
        if not self.base_waves:
            return

        for w in self.base_waves:
            r = w.get('radius', 0)
            dx = w.get('dx')
            dy = w.get('dy')

        # ✅ safety check
            if dx is None or dy is None:
                continue

            angle = math.atan2(dy, dx)

            x0 = bx - r
            y0 = by - r
            x1 = bx + r
            y1 = by + r

            fade = max(0.0, 1.0 - (r / 200))
            color = self._blend_color(BG_HEX, (160, 32, 240), fade)

        
            self.canvas.create_arc(
                x0, y0, x1, y1,
                start=math.degrees(angle) - 25,
                extent=50,
                style='arc',
                width=2 + int(3 * fade),
                outline=color
            )

    def _switch_mode(self):
        if self.mode_var.get() == "single":
            self._create_single_drone()
            self._write_log("Switched to Single Drone Mode")
        else:
            dialog = tk.Toplevel(self.root)
            dialog.title("Swarm Configuration")
            dialog.geometry("300x150")
            dialog.transient(self.root)
            dialog.grab_set()
            
            tk.Label(dialog, text="Enter number of drones for swarm:", font=("Arial", 10)).pack(pady=10)
            entry = ttk.Entry(dialog, width=10, font=("Arial", 12))
            entry.pack(pady=5)
            entry.insert(0, str(SWARM_SIZE))  
            entry.focus()
            
            result = {'count': None}
            
            def confirm():
                try:
                    count = int(entry.get())
                    if count <= 0:
                        messagebox.showerror("Invalid Input", "Number of drones must be greater than 0")
                        return
                    if count > 150:
                        messagebox.showwarning("Warning", "Large swarms (>150) may affect performance")
                    result['count'] = count
                    dialog.destroy()
                except ValueError:
                    messagebox.showerror("Invalid Input", "Please enter a valid integer")
            
            def cancel():
                self.mode_var.set("single")
                dialog.destroy()
            
            button_frame = ttk.Frame(dialog)
            button_frame.pack(pady=10)
            ttk.Button(button_frame, text="Confirm", command=confirm).pack(side='left', padx=5)
            ttk.Button(button_frame, text="Cancel", command=cancel).pack(side='left', padx=5)
            
            dialog.wait_window()
            
            if result['count'] is not None:
                self._create_swarm(result['count'])
                self._write_log(f"Switched to Swarm Mode ({result['count']} drones)")
            else:
                return
        self.preset_used.clear()
        self._draw_all()
        self._update_live_panel()

    def _generate_preset_points(self, n):
        pts = []
        safe_radius = self.sensitive['r'] + self.jam_distance + 15
        def inside_sensitive(x, y):
            return math.hypot(x - self.sensitive['cx'], y - self.sensitive['cy']) <= safe_radius
        while len(pts) < n:
            x = random.randint(MARGIN, WIDTH - MARGIN)
            y = random.randint(MARGIN, HEIGHT - MARGIN)
            if inside_sensitive(x, y): continue
            pts.append((x, y))
        return pts

    def _build_control_panel(self):
        frame = ttk.Frame(self.root)
        frame.grid(row=0, column=1, rowspan=2, sticky="nsew")
        frame.grid_propagate(False)
        frame.configure(width=340)

        mode_box = ttk.LabelFrame(frame, text="Mode")
        mode_box.grid(row=0, column=0, sticky="ew")
        ttk.Radiobutton(mode_box, text="Single Drone", variable=self.mode_var, value="single",
                        command=self._switch_mode).pack(anchor='w')
        ttk.Radiobutton(mode_box, text="Swarm", variable=self.mode_var, value="swarm",
                        command=self._switch_mode).pack(anchor='w')

        path_box = ttk.LabelFrame(frame, text="Path Controls")
        path_box.grid(row=1, column=0, sticky="ew")
        ttk.Button(path_box, text="Start Path", command=self._start_path).pack(fill='x')
        ttk.Button(path_box, text="Stop Path", command=self._stop_path).pack(fill='x')

        action_box = ttk.LabelFrame(frame, text="Drone Actions")
        action_box.grid(row=2, column=0, sticky="ew")
        ttk.Button(action_box, text="Reset Drones", command=self._reset_drones).pack(fill='x')
        ttk.Button(action_box, text="Unfreeze All", command=self._unfreeze_all).pack(fill='x')

        sens_box = ttk.LabelFrame(frame, text="Sensitive Area")
        sens_box.grid(row=3, column=0, sticky="ew")
        ttk.Label(sens_box, text="CX").grid(row=0, column=0)
        self.cx_var = tk.IntVar(value=self.sensitive['cx'])
        ttk.Entry(sens_box, textvariable=self.cx_var, width=8).grid(row=0, column=1)
        ttk.Label(sens_box, text="CY").grid(row=1, column=0)
        self.cy_var = tk.IntVar(value=self.sensitive['cy'])
        ttk.Entry(sens_box, textvariable=self.cy_var, width=8).grid(row=1, column=1)
        ttk.Label(sens_box, text="Radius").grid(row=2, column=0)
        self.cr_var = tk.IntVar(value=self.sensitive['r'])
        ttk.Entry(sens_box, textvariable=self.cr_var, width=8).grid(row=2, column=1)
        ttk.Label(sens_box, text="Jam").grid(row=3, column=0)
        self.jam_var = tk.IntVar(value=self.jam_distance)
        ttk.Entry(sens_box, textvariable=self.jam_var, width=8).grid(row=3, column=1)
        ttk.Button(sens_box, text="Apply Circle", command=self._apply_circle).grid(row=4, column=0, columnspan=2, sticky='ew')

        log_box = ttk.LabelFrame(frame, text="Events Log")
        log_box.grid(row=4, column=0, sticky="nsew")
        frame.grid_rowconfigure(4, weight=1)
        self.log_text = tk.Text(log_box, width=40, height=25, wrap='word')
        self.log_text.pack(side='left', fill='both', expand=True)
        scroll = ttk.Scrollbar(log_box, orient='vertical', command=self.log_text.yview)
        scroll.pack(side='right', fill='y')
        self.log_text.configure(yscrollcommand=scroll.set)
        self._write_log("Ready. Controls on the right. Live positions below canvas.")

    def _build_live_panel(self):
        self.live_container = tk.Frame(self.root)
        self.live_container.grid(row=1, column=0, sticky="nsew")
        self.live_listbox = tk.Listbox(self.live_container, height=6, activestyle='none')
        self.live_listbox.pack(side='left', fill='both', expand=True)
        live_scroll = ttk.Scrollbar(self.live_container, orient='vertical', command=self.live_listbox.yview)
        live_scroll.pack(side='right', fill='y')
        self.live_listbox.configure(yscrollcommand=live_scroll.set)
        self._update_live_panel()

    def _update_live_panel(self):
        self.live_listbox.delete(0, 'end')
        self.live_listbox.insert('end', "LIVE DRONE POSITIONS:")
        self.live_listbox.insert('end', "----------------------")
        for d in self.drones:
            self.live_listbox.insert('end', f"Drone {d['id']}: X={int(d['x'])}  Y={int(d['y'])}")
        self.live_listbox.see('end')

    def _draw_all(self):
        self.canvas.delete("all")
        self._draw_grid()
        self._draw_axes()
        self._draw_sensitive()
        self._draw_path()
        self._draw_preset_markers()
        self._draw_drones()
        self._draw_base_station()
        self._draw_base_waves()

    def _draw_grid(self):
        for x in range(0, WIDTH, 40):
            self.canvas.create_line(x, 0, x, HEIGHT, fill="#e6edf3")
        for y in range(0, HEIGHT, 40):
            self.canvas.create_line(0, y, WIDTH, y, fill="#e6edf3")

    def _draw_axes(self):
        self.canvas.create_line(30, HEIGHT - 30, WIDTH, HEIGHT - 30, width=2)
        self.canvas.create_line(30, HEIGHT - 30, 30, 0, width=2)
        self.canvas.create_text(70, HEIGHT - 50, text="X-axis", anchor='w')
        self.canvas.create_text(50, HEIGHT - 100, text="Y-axis", anchor='w')

    def _draw_sensitive(self):
        cx, cy, r = self.sensitive['cx'], self.sensitive['cy'], self.sensitive['r']
        steps = 30
        for i in range(steps):
            frac = i / max(1, steps - 1)
            rr = int(r * (1 - 0.08 * frac))
            green_blue = int(40 + frac * 160)
            fill = f"#{255:02x}{green_blue:02x}{green_blue:02x}"
            self.canvas.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill=fill, outline="")
        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=SENSITIVE_OUTLINE, width=3)
        jr = r + self.jam_distance
        self.canvas.create_oval(cx - jr, cy - jr, cx + jr, cy + jr, outline="#888", dash=(4, 4))

    def _draw_preset_markers(self):
        for i, (x, y) in enumerate(self.preset_points):
            is_highlighted = any(d.get('last_redirect') == i for d in self.drones)
            if is_highlighted:
                self.canvas.create_oval(x - 8, y - 8, x + 8, y + 8, fill="#22ff22", outline="#00cc00", width=2)
            else:
                self.canvas.create_oval(x - 3, y - 3, x + 3, y + 3, outline="#88aa88", fill="#e6ffea")

    def _draw_path(self):
        for i in range(len(self.path) - 1):
            x0, y0 = self.path[i]; x1, y1 = self.path[i+1]
            self.canvas.create_line(x0, y0, x1, y1, dash=(3,5), width=2)
        for (x, y) in self.path:
            self.canvas.create_oval(x - 5, y - 5, x + 5, y + 5, fill="#0ea5a4")

    def _draw_drones(self):
        for d in self.drones:
            self._draw_rf_beam(d)   # ✅ ADD THIS LINE
            self._draw_waves(d)

            col = "#ff4d4f" if d['frozen'] else "#2563eb"
            self.canvas.create_oval(
                d['x'] - d['r'], d['y'] - d['r'],
                d['x'] + d['r'], d['y'] + d['r'],
                fill=col, outline="black", tags="drone"
            )
            self.canvas.create_text(d['x'] + 16, d['y'], text=f"D{d['id']}", anchor='w')

    def _draw_waves(self, d):
        cx, cy = d['x'], d['y']
        span = math.radians(WAVE_SPAN_DEG)
        half = span / 2.0
        angle = d.get('rad_angle', 0.0)

        for w in d['waves']:
            r = w['radius']
            fade = max(0.0, 1.0 - (r / WAVE_MAX_RANGE))
            color = self._blend_color(BG_HEX, WAVE_BLUE, fade)
            x0, y0 = cx - r, cy - r; x1, y1 = cx + r, cy + r
            start_deg = math.degrees(angle - half)
            width = max(1, int(3 * (0.5 + fade)))
            self.canvas.create_arc(x0, y0, x1, y1, start=start_deg, extent=WAVE_SPAN_DEG,
                                   style='arc', width=width, outline=color)
            self.canvas.create_arc(x0 - WAVE_THICKNESS*0.14, y0 - WAVE_THICKNESS*0.14,
                                   x1 - WAVE_THICKNESS*0.14, y1 - WAVE_THICKNESS*0.14,
                                   start=start_deg, extent=WAVE_SPAN_DEG, style='arc', width=1, outline=color)
            if w.get('hit'):
                _, ex, ey = w['hit']
                self.canvas.create_oval(ex - 3, ey - 3, ex + 3, ey + 3, fill="#ff2222", outline="")

    def _blend_color(self, bg_hex, fg_rgb, alpha):
        alpha = max(0.0, min(1.0, alpha))
        bg_hex = bg_hex.lstrip('#')
        bg_r = int(bg_hex[0:2], 16); bg_g = int(bg_hex[2:4], 16); bg_b = int(bg_hex[4:6], 16)
        fr, fg, fb = fg_rgb
        r = int(bg_r * (1 - alpha) + fr * alpha)
        g = int(bg_g * (1 - alpha) + fg * alpha)
        b = int(bg_b * (1 - alpha) + fb * alpha)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _wave_hits_sensitive(self, d):
        cx_s = self.sensitive['cx']; cy_s = self.sensitive['cy']; r_s = self.sensitive['r']
        origin_x = d['x']; origin_y = d['y']
        angle = d.get('rad_angle', 0.0)
        span = math.radians(WAVE_SPAN_DEG)
        half = span / 2.0
        step = math.radians(WAVE_SAMPLE_STEP_DEG)

        for w in d['waves']:
            r = w['radius']
            a = angle - half
            while a <= angle + half + 1e-6:
                ex = origin_x + r * math.cos(a)
                ey = origin_y + r * math.sin(a)
                if self._line_intersects_circle(origin_x, origin_y, ex, ey, cx_s, cy_s, r_s):
                    w['hit'] = (a, ex, ey)  
                    return True
                a += step
        return False

    def _line_intersects_circle(self, x1, y1, x2, y2, cx, cy, r):
        x1 -= cx; y1 -= cy; x2 -= cx; y2 -= cy
        dx, dy = x2 - x1, y2 - y1
        a = dx*dx + dy*dy
        if a == 0:
            return (x1*x1 + y1*y1) <= r*r
        b = 2*(x1*dx + y1*dy)
        c = x1*x1 + y1*y1 - r*r
        disc = b*b - 4*a*c
        if disc < 0: return False
        sqrt_disc = math.sqrt(disc)
        t1 = (-b - sqrt_disc) / (2*a)
        t2 = (-b + sqrt_disc) / (2*a)
        return (0 <= t1 <= 1) or (0 <= t2 <= 1)

    def _compute_tangent_points(self, px, py, cx, cy, r):
        dx, dy = px - cx, py - cy
        L = math.hypot(dx, dy)
        if L <= r + 1e-6: return []
        theta = math.atan2(dy, dx)
        alpha = math.acos(min(1.0, r / L))
        t1 = theta + alpha; t2 = theta - alpha
        return [(cx + r * math.cos(t1), cy + r * math.sin(t1)),
                (cx + r * math.cos(t2), cy + r * math.sin(t2))]

    def _is_jammed(self, d):
        dx = d['x'] - self.sensitive['cx']; dy = d['y'] - self.sensitive['cy']
        return math.hypot(dx, dy) <= (self.sensitive['r'] + self.jam_distance)

    def _handle_jam(self, d):
        d['jam_cooldown'] = 15
        d['frozen'] = True
        d['beam_active'] = True
        self._write_log(f"Drone {d['id']} jammed at ({int(d['x'])},{int(d['y'])})")

        cx, cy, r = self.sensitive['cx'], self.sensitive['cy'], self.sensitive['r']
        jam_safe_r = r + self.jam_distance

        safe_presets = []
        for i, (px, py) in enumerate(self.preset_points):
            dist = math.hypot(px - cx, py - cy)
            if dist > jam_safe_r:
                if not self._line_intersects_circle(d['x'], d['y'], px, py, cx, cy, jam_safe_r):
                    safe_presets.append((i, (px, py)))

        if safe_presets:
            chosen = None
            for s in safe_presets:
                idx, pt = s
                if idx not in self.preset_used:
                    chosen = s
                    break
            if not chosen:
                chosen = random.choice(safe_presets)
            idx, target = chosen
        else:
            idx = random.randrange(len(self.preset_points))
            target = self.preset_points[idx]

        self.preset_used.add(idx)
        d['last_redirect'] = idx

        forbidden_r = r
        dist_to_center = math.hypot(d['x'] - cx, d['y'] - cy)
        if dist_to_center <= forbidden_r:
            if dist_to_center == 0:
                d['x'] = cx + forbidden_r + 5; d['y'] = cy
            else:
                dx = (d['x'] - cx) / dist_to_center; dy = (d['y'] - cy) / dist_to_center
                d['x'] = cx + dx * (forbidden_r + 5); d['y'] = cy + dy * (forbidden_r + 5)
            self._write_log(f"Drone {d['id']} nudged outside sensitive area")

        d['following_path'] = False
        d['next_target'] = None
        if self._line_intersects_circle(d['x'], d['y'], target[0], target[1], cx, cy, forbidden_r):
            tangents = self._compute_tangent_points(d['x'], d['y'], cx, cy, forbidden_r + 2)
            if tangents:
                chosen_tangent = min(tangents,
                                     key=lambda t: math.hypot(t[0]-d['x'], t[1]-d['y']) +
                                                   math.hypot(t[0]-target[0], t[1]-target[1]))
                d['current_target'] = chosen_tangent
                d['next_target'] = target
            else:
                d['current_target'] = target
        else:
            d['current_target'] = target
        d['frozen'] = False
        self._write_log(f"Drone {d['id']} safely redirected → Preset {idx} = {target}")
        # Create wave from base station to drone
        dx = d['x'] - self.base_station['x']
        dy = d['y'] - self.base_station['y']

        dist = math.hypot(dx, dy)

        if dist != 0:
            dx /= dist
            dy /= dist
        else:
            dx, dy = 1, 0   # fallback direction (avoid crash)

        self.base_waves.append({
            'radius': 10,
            'dx': dx,
            'dy': dy
        })

    def _goto(self, d, target):
        dx, dy = target[0] - d['x'], target[1] - d['y']
        dist = math.hypot(dx, dy)
        if dist < 1.5:
            d['x'], d['y'] = target
            return True
        d['x'] += (dx / dist) * STEP
        d['y'] += (dy / dist) * STEP
        return False

    def _start_path(self):
        for d in self.drones:
            d['following_path'] = True
            d['path_index'] = 0
            d['current_target'] = self.path[0]
        self._write_log("Path started")

    def _stop_path(self):
        for d in self.drones:
            d['following_path'] = False
            d['current_target'] = None
        self._write_log("Path stopped")

    def _start_drag(self, event):
        if self.mode_var.get() != "single": return
        d = self.drones[0]
        if d['frozen']: return
        self.dragging = True
        self.drag_offset = (event.x - d['x'], event.y - d['y'])

    def _drag(self, event):
        if not self.dragging: return
        d = self.drones[0]
        d['x'] = event.x - self.drag_offset[0]; d['y'] = event.y - self.drag_offset[1]
        self._draw_all(); self._update_live_panel()

    def _end_drag(self, event):
        self.dragging = False

    def _on_key(self, event):
        if self.mode_var.get() != "single": return
        d = self.drones[0]
        if d['frozen']: return
        k = event.keysym
        if k == "Up": d['y'] -= STEP
        elif k == "Down": d['y'] += STEP
        elif k == "Left": d['x'] -= STEP
        elif k == "Right": d['x'] += STEP
        self._draw_all(); self._update_live_panel()

    def _apply_circle(self):
        try:
            cx, cy, r = int(self.cx_var.get()), int(self.cy_var.get()), int(self.cr_var.get())
            if r <= 0: raise ValueError("Radius must be > 0")
            self.sensitive.update({'cx': cx, 'cy': cy, 'r': r})
            self.jam_distance = int(self.jam_var.get())
            self.preset_points = self._generate_preset_points(PRESET_COUNT)
            self.preset_used.clear()
            for d in self.drones: d['last_redirect'] = None
            self._write_log(f"Updated sensitive area → ({cx},{cy}), r={r}, jam={self.jam_distance}")
            self._draw_all()
        except Exception as e:
            messagebox.showerror("Invalid values", str(e))

    def _reset_drones(self):
        if self.mode_var.get() == "single": self._create_single_drone()
        else: self._create_swarm()
        self.preset_used.clear()
        self._write_log("Drones reset")
        self._draw_all(); self._update_live_panel()

    def _unfreeze_all(self):
        for d in self.drones: d['frozen'] = False
        self._write_log("All drones unfrozen")
        self._draw_all()

    def _draw_rf_beam(self, d):
        if not d.get('beam_active'):
            return

        bx, by = self.base_station['x'], self.base_station['y']
        dx, dy = d['x'], d['y']

    # main beam
        self.canvas.create_line(
            bx, by, dx, dy,
            fill="#a020f0",   # purple RF
            width=3
        )

    # glow effect (parallel lines)
        self.canvas.create_line(bx+1, by+1, dx+1, dy+1, fill="#d8b4fe", width=1)
        self.canvas.create_line(bx-1, by-1, dx-1, dy-1, fill="#d8b4fe", width=1)

    # pulse effect (moving dots)
        steps = 6
        for i in range(steps):
            t = (self.tick + i * 5) % 60 / 60.0
            px = bx + (dx - bx) * t
            py = by + (dy - by) * t

            self.canvas.create_oval(
                px - 2, py - 2, px + 2, py + 2,
                fill="#ff00ff", outline=""
            )

    def _loop(self):
        try:
            self.jam_distance = int(self.jam_var.get())
        except Exception:
            pass

        self.tick += 1

        for d in self.drones:
            if d.get('jam_cooldown', 0) > 0:
                d['jam_cooldown'] -= 1
            if d.get('jam_cooldown', 0) == 0:
                d['beam_active'] = False

            last_x, last_y = d.get('last_pos', (d['x'], d['y']))
            dx_move = d['x'] - last_x
            dy_move = d['y'] - last_y
            move_dist = math.hypot(dx_move, dy_move)
            moving = move_dist > 0.5 and not d.get('frozen', False)

            d['last_pos'] = (d['x'], d['y'])

            d['wave_spawn_counter'] = d.get('wave_spawn_counter', 0) + (1 if moving else 0)
            if moving and d['wave_spawn_counter'] >= WAVE_SPAWN_INTERVAL:
                d['wave_spawn_counter'] = 0
                d['waves'].append({'radius': 6, 'age': 0, 'hit': None})

            new_waves = []
            for w in d['waves']:
                w['radius'] += WAVE_SPEED
                w['age'] += 1
                if w['radius'] <= WAVE_MAX_RANGE + 10:
                    new_waves.append(w)
            d['waves'] = new_waves

            if moving:
                if d.get('current_target'):
                    tx, ty = d['current_target']
                    d['rad_angle'] = math.atan2(ty - d['y'], tx - d['x'])
                else:
                    d['rad_angle'] = math.atan2(dy_move, dx_move)
            else:
                if d.get('current_target'):
                    tx, ty = d['current_target']
                    d['rad_angle'] = math.atan2(ty - d['y'], tx - d['x'])

            if d.get('current_target') and not d.get('frozen'):
                arrived = self._goto(d, d['current_target'])
                if arrived:
                    if d.get('next_target'):
                        d['current_target'] = d['next_target']; d['next_target'] = None
                    elif d.get('following_path'):
                        d['path_index'] += 1
                        if d['path_index'] < len(self.path):
                            d['current_target'] = self.path[d['path_index']]
                        else:
                            d['following_path'] = False
                    else:
                        d['current_target'] = None
            else:
                if d.get('following_path') and d.get('current_target') is None:
                    if d.get('path_index', 0) < len(self.path):
                        d['current_target'] = self.path[d['path_index']]

            if d.get('jam_cooldown', 0) == 0 and not d.get('frozen'):
                if self._wave_hits_sensitive(d) or self._is_jammed(d):
                    self._handle_jam(d)

        self._draw_all()
        self._update_live_panel()
        self.root.after(UPDATE_MS, self._loop)
        new_base_waves = []
        for w in self.base_waves:
            w['radius'] += 10
            if w['radius'] < 200:
                new_base_waves.append(w)

        self.base_waves = new_base_waves

if __name__ == "__main__":
    root = tk.Tk()
    app = AntiDroneApp(root)
    root.mainloop()