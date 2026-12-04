"""SANCAK Yarı Otonom Sürü Kontrol arayüzü (Tkinter).

Başlat -> Gazebo + 3 SITL açılır, bağlanılır, sürü hazırlanır. Loglar sağdaki büyük pencerede akar.
"""
import logging
import queue
import re
import threading
import tkinter as tk
from tkinter import ttk

from .. import commands, config
from ..drone import Drone
from ..formations import FORMATIONS
from ..input.joystick import JoystickInput
from ..input.keyboard import KeyboardInput
from ..logs import setup_logging
from ..sim.launcher import SimLauncher
from ..swarm import Swarm

log = logging.getLogger("sancak.gui")

# ---- renk paleti (yumuşak / açık tema)
BG, PANEL, PANEL2 = "#f4f1ec", "#ffffff", "#ebe7df"
FG, DIM, ACC = "#3b4150", "#8c919c", "#5a7fb8"
GREEN, RED, AMBER = "#3f9d6c", "#d0594f", "#d59a2e"
LOG_BG = "#fcfbf9"
BORDER = "#e4dfd5"
MONO = "DejaVu Sans Mono"
UI = "DejaVu Sans"


class App:
    def __init__(self):
        self.log_q = queue.Queue()
        setup_logging(self.log_q)
        self.swarm = None
        self.drones = []
        self.launcher = SimLauncher()
        self.joystick = None
        self.log_size = 12

        self.root = tk.Tk()
        self.root.title("SANCAK — Yarı Otonom Sürü Kontrol")
        self.root.geometry("1440x860")
        self.root.minsize(1100, 700)
        self.root.configure(bg=BG)
        self._style()
        self._build()
        self.keyboard = KeyboardInput(self.root, lambda: self.swarm, lambda: self.kb_on.get())
        self.root.after(100, self._poll_logs)
        self.root.after(500, self._poll_status)
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        log.info("Hazır. 'Başlat' ile simülasyonu açın.")

    # ------------------------------------------------------------------ stil
    def _style(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=FG, font=(UI, 10))
        s.configure("TFrame", background=BG)
        s.configure("Card.TFrame", background=PANEL, bordercolor=BORDER, lightcolor=BORDER,
                    darkcolor=BORDER, borderwidth=1, relief="solid")
        s.configure("TLabel", background=BG, foreground=FG)
        s.configure("Card.TLabel", background=PANEL, foreground=FG)
        s.configure("Dim.TLabel", background=PANEL, foreground=DIM, font=(UI, 9))
        s.configure("Title.TLabel", background=BG, foreground=FG, font=(UI, 15, "bold"))
        s.configure("Sub.TLabel", background=BG, foreground=DIM, font=(UI, 9))
        s.configure("Sec.TLabel", background=PANEL, foreground=DIM, font=(UI, 9, "bold"))
        s.configure("TCheckbutton", background=PANEL, foreground=FG)
        s.map("TCheckbutton", background=[("active", PANEL)])
        s.configure("TRadiobutton", background=PANEL, foreground=FG, font=(UI, 10))
        s.map("TRadiobutton", background=[("active", PANEL)], foreground=[("active", ACC)])
        s.configure("TEntry", fieldbackground="#f6f3ee", foreground=FG, insertcolor=FG,
                    bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER)
        s.configure("TScrollbar", background=PANEL2, troughcolor=BG, arrowcolor=DIM,
                    bordercolor=BG, lightcolor=PANEL2, darkcolor=PANEL2)

        def btn(name, bg, hover, fg):
            s.configure(name, background=bg, foreground=fg, font=(UI, 10), padding=(10, 8),
                        borderwidth=0, focusthickness=0, bordercolor=bg, lightcolor=bg, darkcolor=bg)
            s.map(name, background=[("active", hover), ("disabled", "#eeebe5")],
                  foreground=[("disabled", "#b5b8bf")])

        btn("TButton", PANEL2, "#e0dbd0", FG)
        btn("Go.TButton", "#d3ead9", "#c3e1cc", "#2e6a47")
        btn("Stop.TButton", "#f4d9d5", "#eec6c1", "#9a3d36")
        btn("Acc.TButton", "#d9e4f6", "#c7d7f0", "#36558f")
        btn("Warn.TButton", "#f6e8c8", "#f0dcae", "#8a5c14")

    # ------------------------------------------------------------------ yerleşim
    def _card(self, parent, title):
        outer = ttk.Frame(parent, style="Card.TFrame", padding=(12, 8, 12, 10))
        outer.pack(fill="x", pady=5)
        ttk.Label(outer, text=title, style="Sec.TLabel").pack(anchor="w", pady=(0, 6))
        return outer

    def _build(self):
        head = ttk.Frame(self.root, padding=(16, 12, 16, 4))
        head.pack(fill="x")
        ttk.Label(head, text="Sancak  ·  Sürü Kontrol", style="Title.TLabel").pack(side="left")
        ttk.Label(head, text="Görev 2 · Yarı otonom",
                  style="Sub.TLabel").pack(side="left", padx=14, pady=(6, 0))
        self.state_lbl = tk.Label(head, text="● Bağlı değil", bg=BG, fg=DIM, font=(UI, 10))
        self.state_lbl.pack(side="right")

        body = ttk.Frame(self.root, padding=(12, 4, 12, 12))
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body, width=340)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)
        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)

        # --- Simülasyon
        c = self._card(left, "Simülasyon")
        self.auto = tk.BooleanVar(value=True)
        ttk.Checkbutton(c, text="Gazebo + SITL'i otomatik başlat", variable=self.auto).pack(anchor="w", pady=(0, 6))
        row = ttk.Frame(c, style="Card.TFrame"); row.pack(fill="x")
        self.btn_start = ttk.Button(row, text="Başlat", style="Go.TButton", command=self.start)
        self.btn_start.pack(side="left", expand=True, fill="x", padx=(0, 3))
        ttk.Button(row, text="Durdur", style="Stop.TButton", command=self.stop).pack(
            side="left", expand=True, fill="x", padx=(3, 0))

        # --- Uçuş
        c = self._card(left, "Uçuş")
        row = ttk.Frame(c, style="Card.TFrame"); row.pack(fill="x")
        ttk.Button(row, text="Kalkış (T)", style="Acc.TButton",
                   command=lambda: self.cmd("takeoff")).pack(side="left", expand=True, fill="x", padx=(0, 3))
        ttk.Button(row, text="İniş (L)", style="Acc.TButton",
                   command=lambda: self.cmd("land")).pack(side="left", expand=True, fill="x", padx=(3, 0))
        ttk.Button(c, text="Dur / Hover (Space)", style="Warn.TButton",
                   command=lambda: self.cmd("hover")).pack(fill="x", pady=(6, 0))

        # --- Formasyon
        c = self._card(left, "Formasyon (1 / 2 / 3)")
        self.form_var = tk.StringVar(value=config.DEFAULT_FORMATION)
        row = ttk.Frame(c, style="Card.TFrame"); row.pack(fill="x")
        for k, fm in FORMATIONS.items():
            ttk.Radiobutton(row, text=fm.label, value=k, variable=self.form_var,
                            command=lambda k=k: self.cmd("formation", name=k)).pack(side="left", padx=(0, 14))

        # --- Manevralar
        c = self._card(left, "Tek tuş manevralar")
        row = ttk.Frame(c, style="Card.TFrame"); row.pack(fill="x")
        for n, t in (("pitch", "Pitch (Z)"), ("roll", "Roll (X)"), ("yaw", "Yaw (C)")):
            ttk.Button(row, text=t, command=lambda n=n: self.cmd(n)).pack(
                side="left", expand=True, fill="x", padx=2)
        self.mode_lbl = tk.Label(c, text="Mod: MOVE", bg=PANEL, fg=ACC, font=(UI, 10, "bold"), anchor="w")
        self.mode_lbl.pack(fill="x", pady=(8, 2))
        self.att_lbl = tk.Label(c, text="", bg=PANEL, fg=DIM, font=(MONO, 9), anchor="w")
        self.att_lbl.pack(fill="x")
        ttk.Button(c, text="Mod değiştir (M)", command=lambda: self.cmd("mode")).pack(fill="x", pady=(6, 0))

        # --- İrtifa
        c = self._card(left, "İrtifa")
        row = ttk.Frame(c, style="Card.TFrame"); row.pack(fill="x")
        self.alt_var = tk.StringVar(value="15")
        ttk.Entry(row, textvariable=self.alt_var, width=6, font=(UI, 11)).pack(side="left")
        ttk.Label(row, text="m", style="Card.TLabel").pack(side="left", padx=6)
        ttk.Button(row, text="Git", command=self._alt).pack(side="left", expand=True, fill="x")

        # --- Kumanda
        c = self._card(left, "Kumanda")
        self.kb_on = tk.BooleanVar(value=True)
        ttk.Checkbutton(c, text="Klavye aktif", variable=self.kb_on).pack(anchor="w")
        ttk.Label(c, text="W/S ileri-geri   A/D sol-sağ\nR/F yüksel-alçal   Q/E yaw",
                  style="Dim.TLabel", justify="left").pack(anchor="w", pady=(4, 0))

        # --- İHA durumu
        c = self._card(left, "İHA durumu")
        self.status = []
        for i in range(config.NUM_DRONES):
            l = tk.Label(c, text=f"drone{i + 1}   —", bg=PANEL, fg=DIM, font=(MONO, 9), anchor="w")
            l.pack(fill="x", pady=1)
            self.status.append(l)

        # --- LOG (sağ, büyük)
        top = ttk.Frame(right)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Log", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="Temizle", command=self._clear_log).pack(side="right")
        ttk.Button(top, text="A+", width=4, command=lambda: self._font(+1)).pack(side="right", padx=4)
        ttk.Button(top, text="A−", width=4, command=lambda: self._font(-1)).pack(side="right")

        pane = ttk.PanedWindow(right, orient="vertical")
        pane.pack(fill="both", expand=True)

        box = ttk.Frame(pane)
        pane.add(box, weight=3)
        self.text = tk.Text(box, bg=LOG_BG, fg=FG, insertbackground=FG, relief="flat", bd=0,
                            padx=12, pady=10, font=(MONO, self.log_size), state="disabled",
                            wrap="word", spacing1=2, spacing3=2, highlightthickness=1,
                            highlightbackground=BORDER, highlightcolor=BORDER)
        sb = ttk.Scrollbar(box, command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self._tags(self.text)

        # --- İHA başına kısa log panelleri (Drone 1 / 2 / 3)
        dwrap = ttk.Frame(pane)
        pane.add(dwrap, weight=2)
        dwrap.rowconfigure(0, weight=1)
        self.dpanels = []
        for i in range(config.NUM_DRONES):
            dwrap.columnconfigure(i, weight=1, uniform="drone")
            card = ttk.Frame(dwrap, style="Card.TFrame", padding=(8, 6, 8, 8))
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 4, 0), pady=(8, 0))
            hdr = ttk.Frame(card, style="Card.TFrame")
            hdr.pack(fill="x", pady=(0, 4))
            ttk.Label(hdr, text=f"Drone {i + 1}", style="Sec.TLabel").pack(side="left")
            chip = tk.Label(hdr, text="● bağlı değil", bg=PANEL, fg=DIM, font=(UI, 9))
            chip.pack(side="right")
            tb = ttk.Frame(card, style="Card.TFrame")
            tb.pack(fill="both", expand=True)
            t = tk.Text(tb, bg=LOG_BG, fg=FG, relief="flat", bd=0, padx=6, pady=4, width=10, height=7,
                        font=(MONO, self.log_size - 2), state="disabled", wrap="word",
                        spacing1=1, spacing3=1, highlightthickness=1,
                        highlightbackground=BORDER, highlightcolor=BORDER)
            tsb = ttk.Scrollbar(tb, command=t.yview)
            t.configure(yscrollcommand=tsb.set)
            tsb.pack(side="right", fill="y")
            t.pack(side="left", fill="both", expand=True)
            self._tags(t)
            self.dpanels.append((t, chip))

    # ------------------------------------------------------------------ log
    def _tags(self, w):
        w.tag_configure("time", foreground="#b4b0a7")
        w.tag_configure("info", foreground="#4a5060")
        w.tag_configure("ok", foreground="#2f8f5b")
        w.tag_configure("drone", foreground="#3a7ca5")
        w.tag_configure("cmd", foreground="#7a5fb5")
        w.tag_configure("pos", foreground="#7d8392")
        w.tag_configure("warn", foreground="#b9770e")
        w.tag_configure("err", foreground="#c0392b", font=(MONO, self.log_size, "bold"))

    def _font(self, d):
        self.log_size = max(8, min(26, self.log_size + d))
        self.text.configure(font=(MONO, self.log_size))
        self.text.tag_configure("err", font=(MONO, self.log_size, "bold"))
        for t, _ in self.dpanels:
            t.configure(font=(MONO, self.log_size - 2))
            t.tag_configure("err", font=(MONO, self.log_size - 2, "bold"))

    def _clear_log(self):
        for w in [self.text] + [t for t, _ in self.dpanels]:
            w.configure(state="normal")
            w.delete("1.0", "end")
            w.configure(state="disabled")

    def _dwrite(self, i, stamp, text, tag):
        t = self.dpanels[i][0]
        t.configure(state="normal")
        t.insert("end", stamp + " ", "time")
        t.insert("end", text + "\n", tag)
        if int(t.index("end-1c").split(".")[0]) > 400:      # panel şişmesin
            t.delete("1.0", "60.0")
        t.see("end")
        t.configure(state="disabled")

    def _poll_drone_logs(self):
        for i, d in enumerate(self.drones[:len(self.dpanels)]):
            try:
                for _ in range(100):
                    stamp, text, tag = d.events.get_nowait()
                    self._dwrite(i, stamp, text, tag)
            except queue.Empty:
                pass

    def _write(self, rec):
        msg = rec.getMessage().replace("[sancak.", "[")
        m = re.match(r"(\d\d:\d\d:\d\d)\s+(.*)", msg, re.S)
        stamp, rest = (m.group(1), m.group(2)) if m else ("", msg)
        if rec.levelno >= logging.ERROR:
            tag = "err"
        elif rec.levelno >= logging.WARNING:
            tag = "warn"
        elif "[drone" in rest and "[drone." not in rest:
            tag = "drone"
        elif any(w in rest for w in ("HAZIR", "tamam", "bağlandı", "Kalkış tamam", "disarm oldu")):
            tag = "ok"
        elif "[cmd" in rest:
            tag = "cmd"
        else:
            tag = "info"
        self.text.configure(state="normal")
        if stamp:
            self.text.insert("end", stamp + "  ", "time")
        self.text.insert("end", rest + "\n", tag)
        self.text.see("end")
        self.text.configure(state="disabled")

    # ------------------------------------------------------------------ eylemler
    def cmd(self, command, /, **kw):
        commands.dispatch(self.swarm, command, **kw)
        self.root.focus_set()

    def _alt(self):
        try:
            self.cmd("altitude", alt=float(self.alt_var.get()))
        except ValueError:
            log.warning("Geçersiz irtifa")

    def start(self):
        self.btn_start.state(["disabled"])
        self._set_state("Başlatılıyor...", AMBER)
        threading.Thread(target=self._start_job, daemon=True).start()

    def _set_state(self, text, color):
        self.root.after(0, lambda: self.state_lbl.configure(text="● " + text, fg=color))

    def _start_job(self):
        try:
            if self.auto.get():
                self.launcher.start()
            self.drones = [Drone(i) for i in range(config.NUM_DRONES)]
            for d in self.drones:
                d.connect()
            log.info("GPS/EKF konumu bekleniyor...")
            for d in self.drones:
                if not d.wait_fix():
                    raise TimeoutError(f"{d.name}: GPS konumu gelmedi")
            log.info("Ön-arm kontrolleri (EKF/IMU) bekleniyor...")
            for d in self.drones:
                if not d.wait_ready():
                    raise TimeoutError(
                        f"{d.name}: arm'a hazır olmadı (gps_fix={d.gps_fix}). Yukarıdaki "
                        f"[{d.name}] mesajlarına ve logs/gazebo.log'a bakın; "
                        "SITL muhtemelen Gazebo'dan fizik verisi alamıyor")
            for d, ne in zip(self.drones, config.SPAWN_NE):
                d.calibrate(ne)
            self.swarm = Swarm(self.drones)
            self.swarm.start()
            self.joystick = JoystickInput(lambda: self.swarm)
            self.joystick.start()
            self._set_state("Hazır", GREEN)
            log.info("SİSTEM HAZIR — 'Kalkış' (T) ile başlayın.")
        except Exception as e:
            log.error("Başlatma hatası: %s", e)
            self._set_state("Hata", RED)
            self.root.after(0, lambda: self.btn_start.state(["!disabled"]))

    def stop(self):
        if self.swarm:
            self.swarm.stop()
        if self.joystick:
            self.joystick.stop()
        for d in self.drones:
            d.close()
        self.swarm, self.drones = None, []
        threading.Thread(target=self.launcher.stop, daemon=True).start()
        self.btn_start.state(["!disabled"])
        self._set_state("Bağlı değil", DIM)
        log.info("Durduruldu.")

    def _close(self):
        self.stop()
        self.root.after(300, self.root.destroy)

    # ------------------------------------------------------------------ periyodik
    def _poll_logs(self):
        try:
            for _ in range(200):
                self._write(self.log_q.get_nowait())
        except queue.Empty:
            pass
        self._poll_drone_logs()
        self.root.after(100, self._poll_logs)

    def _poll_status(self):
        for i, d in enumerate(self.drones[:len(self.dpanels)]):
            chip = self.dpanels[i][1]
            if d.conn is None:
                chip.configure(text="● bağlı değil", fg=DIM)
            elif d.armed:
                chip.configure(text=f"● ARM · {d.mode}", fg=GREEN)
            else:
                chip.configure(text=f"● DISARM · {d.mode}", fg=AMBER if d.ready else DIM)
        for d, lbl in zip(self.drones, self.status):
            n, e, a = d.pos()
            lbl.configure(
                text=f"{d.name}  {d.mode[:9]:<9} {'ARM  ' if d.armed else 'DISARM'}"
                     f"\n   alt {a:5.1f} m   N {n:7.1f}   E {e:7.1f}",
                fg=GREEN if d.armed else FG)
        if self.swarm:
            s = self.swarm.snapshot()
            self.mode_lbl.configure(text=f"Mod: {s.mode}   Form: {s.formation}")
            if self.form_var.get() != s.formation:      # klavye (1/2/3) ile değişince radyo düğmesi de güncellensin
                self.form_var.set(s.formation)
            self.att_lbl.configure(
                text=f"yaw {s.yaw / config.DEG % 360:4.0f}°  pitch {s.pitch / config.DEG:4.0f}°  "
                     f"roll {s.roll / config.DEG:4.0f}°  alt {s.alt:4.1f} m")
        self.root.after(500, self._poll_status)

    def run(self):
        self.root.mainloop()
