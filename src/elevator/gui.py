"""Tk desktop entry point for running and inspecting saved elevator scenarios."""

import argparse
import multiprocessing as mp
import tkinter as tk
from pathlib import Path
from queue import Empty
from time import monotonic
from tkinter import filedialog, ttk

from .export import ROOT
from .model import Phase
from .replay import Replay
from .scenario import POLICIES
from .worker import work


BACKGROUND = "#f3f5f5"
INK = "#17343b"
SHAFT = "#112f38"
ACCENT = "#54d7ad"
PHASE = {Phase.IDLE: "停靠 · 门闭", Phase.MOVING: "运行 · 门闭", Phase.OPENING: "开门中",
         Phase.ALIGHTING: "下客 · 门开", Phase.READY: "门开 · 名单锁定", Phase.BOARDING: "上客 · 门开",
         Phase.EXITING: "拒载退出 · 门开", Phase.DWELL: "停留 · 门开", Phase.CLOSING: "关门中"}
EVENT = {"registered": "登记", "assigned": "分配", "departed": "离站", "arrived": "到站",
         "boarded": "登梯完成", "completed": "下客完成", "rejected": "拒载",
         "rejected_exit_complete": "退出完成", "released": "释放预约", "standby_selected": "待机目标",
         "recovery_eligible": "取得恢复资格", "recovery_assigned": "独占接客", "lunch_switch": "午间切换",
         "opening": "开始开门", "opened": "开门完成", "closing": "开始关门", "closed": "关门完成",
         "alighting": "开始下客", "boarding": "开始登梯", "boarding_list_locked": "锁定名单",
         "dwelling": "开门停留", "rejected_exiting": "拒载退出中"}


class Application:
    def __init__(self, root, path, policy="N", output=Path("outputs")):
        self.root = root
        self.path = Path(path)
        self.output = Path(output).resolve()
        self.policy = tk.StringVar(root, policy)
        self.filename = tk.StringVar(root, self.path.name)
        self.speed = tk.StringVar(root, "1")
        self.status = tk.StringVar(root, "选择场景和策略后执行。")
        self.clock = tk.StringVar(root, "0.0 s")
        self.population = tk.StringVar(root, "候梯  0     在车  0     已下客  0")
        self.outcome = tk.StringVar(root, "尚未运行")
        self.time_value = tk.DoubleVar(root)
        self.process = self.replies = self.commands = self.replay = None
        self.playing = self.busy = False
        self.last_wall = monotonic()
        self.last_export = None
        self.after_id = None
        self.log_cursor = None
        self.last_grid = None
        self._build()
        self._controls()
        self._render()
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.after_id = root.after(25, self._tick)

    def _build(self):
        root = self.root
        root.title("电梯仿真 · 运行与回放")
        root.geometry("1110x730")
        root.minsize(850, 600)
        root.configure(background=BACKGROUND)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("Microsoft YaHei UI", 10), background=BACKGROUND, foreground=INK)
        style.configure("TButton", padding=(9, 5))
        style.configure("Run.TButton", background="#165c55", foreground="white")
        style.map("Run.TButton", background=[("active", "#247568"), ("disabled", "#788986")])
        style.configure("Treeview", rowheight=25, background="#ffffff", fieldbackground="#ffffff")
        style.configure("Treeview.Heading", background="#dce6e5")
        page = ttk.Frame(root, padding=(18, 12))
        page.pack(fill="both", expand=True)
        title = ttk.Frame(page)
        title.pack(fill="x")
        ttk.Label(title, text="电梯运行回放", font=("Microsoft YaHei UI", 19, "bold")).pack(side="left")
        ttk.Label(title, textvariable=self.clock, font=("Consolas", 22, "bold")).pack(side="right")
        toolbar = ttk.Frame(page, padding=(0, 10))
        toolbar.pack(fill="x")
        # Only the filename may shrink. Keep every action at its requested width.
        toolbar.columnconfigure(1, weight=1)
        self.browse = ttk.Button(toolbar, text="选择场景…", command=self.choose)
        self.file_label = ttk.Label(toolbar, textvariable=self.filename, width=1, anchor="w")
        self.browse.grid(row=0, column=0)
        self.file_label.grid(row=0, column=1, sticky="ew", padx=8)
        ttk.Label(toolbar, text="策略").grid(row=0, column=2, padx=(12, 4))
        self.selector = ttk.Combobox(toolbar, textvariable=self.policy, values=tuple(POLICIES),
                                     width=4, state="readonly")
        self.selector.grid(row=0, column=3)
        self.selector.bind("<<ComboboxSelected>>", lambda _: self.invalidate())
        self.run_button = ttk.Button(toolbar, text="执行", style="Run.TButton", command=self.start)
        self.run_button.grid(row=0, column=4, padx=8)
        self.batch_button = ttk.Button(toolbar, text="批量运行 N / F / T", command=lambda: self.start(True))
        self.batch_button.grid(row=0, column=5)
        self.export_button = ttk.Button(toolbar, text="导出本次运行", command=self.export)
        self.export_button.grid(row=0, column=6, padx=(8, 0))
        body = ttk.Frame(page)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(body, background=SHAFT, highlightthickness=0, width=320, height=280)
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.canvas.bind("<Configure>", lambda _: self._draw_shafts())
        panel = ttk.Frame(body)
        panel.grid(row=0, column=1, sticky="nsew")
        ttk.Label(panel, textvariable=self.population, font=("Microsoft YaHei UI", 12, "bold")).pack(anchor="w")
        table = ttk.Frame(panel)
        table.pack(fill="x", pady=(9, 12))
        self.table = ttk.Treeview(table, columns=("car", "floor", "phase", "count", "load"),
                                  show="headings", height=6, selectmode="none")
        for key, heading, width in zip(self.table["columns"], ("车", "楼层 / 方向", "状态", "人数", "称重 kg"),
                                       (35, 77, 108, 42, 69), strict=True):
            self.table.heading(key, text=heading)
            self.table.column(key, width=width, minwidth=30, anchor="center")
        scrollbar = ttk.Scrollbar(table, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.table.pack(fill="x", expand=True)
        ttk.Label(panel, text="事件记录", font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w")
        self.log = tk.Listbox(panel, height=3, borderwidth=0, highlightthickness=0,
                              font=("Microsoft YaHei UI", 9), background="#ffffff", foreground=INK,
                              activestyle="none", selectbackground="#cceae0")
        self.log.pack(fill="both", expand=True, pady=(5, 8))
        ttk.Label(panel, textvariable=self.outcome, justify="left").pack(anchor="w")
        self.scale = ttk.Scale(page, from_=0, to=1, variable=self.time_value, command=self.scrub)
        self.scale.pack(fill="x", pady=(12, 5))
        transport = ttk.Frame(page)
        transport.pack(fill="x")
        self.play_button = ttk.Button(transport, text="继续", command=self.toggle)
        self.play_button.pack(side="left")
        self.rewind_button = ttk.Button(transport, text="重播", command=self.restart)
        self.rewind_button.pack(side="left", padx=5)
        self.step_button = ttk.Button(transport, text="下一时刻", command=self.step_frame)
        self.step_button.pack(side="left")
        self.endpoint = ttk.Button(transport, text="服务终点", command=self.service_end)
        self.endpoint.pack(side="left", padx=5)
        ttk.Label(transport, text="回放倍速").pack(side="left", padx=(12, 4))
        self.speed_box = ttk.Combobox(transport, values=("0.5", "1", "4", "16", "64"),
                                      textvariable=self.speed, state="readonly", width=5)
        self.speed_box.pack(side="left")
        self.speed_box.bind("<<ComboboxSelected>>", lambda _: self._set_speed())
        self.factor = float(self.speed.get())
        ttk.Label(page, textvariable=self.status, wraplength=820).pack(fill="x", pady=(6, 0))

    def _controls(self):
        available = self.replay is not None
        for widget in (self.play_button, self.rewind_button, self.step_button, self.endpoint, self.scale):
            widget.state(["!disabled" if available else "disabled"])
        for widget in (self.run_button, self.batch_button, self.browse):
            widget.state(["disabled" if self.busy else "!disabled"])
        self.selector.configure(state="disabled" if self.busy else "readonly")
        self.export_button.state(["!disabled" if available and not self.busy and self.process else "disabled"])
        self.play_button.configure(text="暂停" if self.playing else "继续")

    def _release_worker(self):
        if self.process is None:
            return
        self.commands.put(None)
        self.process.join(timeout=0.2)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join()
        self.process.close()
        for channel in (self.commands, self.replies):
            channel.close()
            channel.cancel_join_thread()
        self.process = self.replies = self.commands = None

    def invalidate(self):
        self._release_worker()
        self.playing = self.busy = False
        self.replay = self.log_cursor = self.last_export = None
        self.outcome.set("尚未运行")
        self.status.set("选择场景和策略后执行。")
        self._controls()
        self._render()

    def choose(self):
        filename = filedialog.askopenfilename(title="选择场景 JSON", initialdir=self.path.parent,
                                              filetypes=[("场景 JSON", "*.json")])
        if filename:
            self.invalidate()
            self.path = Path(filename)
            self.filename.set(self.path.name)
            self.status.set(f"已选择场景　{self.path.name}")

    def start(self, batch=False):
        if self.busy:
            return
        self.invalidate()
        ctx = mp.get_context("spawn")
        self.replies, self.commands = ctx.Queue(), ctx.Queue()
        self.process = ctx.Process(target=work, args=(self.path, self.policy.get(), batch, self.output,
                                                       self.replies, self.commands), daemon=True)
        self.process.start()
        self.busy = True
        self.status.set("正在校验场景和乘客文件…")
        self._controls()

    def _receive(self):
        while self.replies is not None:
            try:
                kind, value = self.replies.get_nowait()
            except Empty:
                if self.process.exitcode is not None:
                    self.status.set(f"工作进程意外结束（{self.process.exitcode}）。可重新执行。")
                    self._release_worker()
                    self.busy = False
                    self._controls()
                break
            if kind == "ready":
                name, run = value
                self.replay = Replay(run)
                self.scale.configure(to=max(0.001, run.trace_end_s))
                self.busy = False
                self.playing = run.trace_end_s > 0
                self.last_wall = monotonic()
                message = f"{name} · {run.policy}　回放已就绪"
                if self.last_export:
                    message += f"　批量结果已写入 {self.output}"
                self.status.set(message)
                self._controls()
                self._render()
            elif kind in ("exported", "batch_export"):
                self.last_export = Path(value)
                self.status.set(f"已导出至 {value}")
                if kind == "exported":
                    self.busy = False
                    self._controls()
            elif kind in ("error", "export_error"):
                self.status.set(f"运行失败：{value}" if kind == "error" else f"导出失败：{value}")
                if kind == "error":
                    self._release_worker()
                self.busy = False
                self._controls()
            else:
                self.status.set(value)

    def export(self):
        if self.replay and not self.busy and self.commands:
            self.busy = True
            self.commands.put(str(self.output))
            self.status.set("正在导出本次计算的完整记录…")
            self._controls()

    def _advance(self):
        wall = monotonic()
        if self.playing:
            self.replay.seek(self.replay.now + (wall - self.last_wall) * self.factor)
            if self.replay.now >= self.replay.run.trace_end_s:
                self.playing = False
                self._controls()
        self.last_wall = wall

    def _set_speed(self):
        self._advance()
        self.factor = float(self.speed.get())
        self._render()

    def _tick(self):
        self._receive()
        if self.playing:
            self._advance()
            self._render()
        self.after_id = self.root.after(35, self._tick)

    def toggle(self):
        if not self.replay:
            return
        was_playing = self.playing
        self._advance()
        if not was_playing and self.replay.now >= self.replay.run.trace_end_s:
            self.replay.seek(0)
        self.playing = not was_playing
        self._controls()
        self._render()

    def restart(self):
        self.scrub(0)
        self.toggle()

    def scrub(self, value):
        if self.replay:
            self.playing = False
            self.replay.seek(float(value))
            self._controls()
            self._render()

    def service_end(self):
        self.scrub(self.replay.run.service_state.now)

    def step_frame(self):
        events = self.replay.run.events
        at = events[self.replay.cursor].time if self.replay.cursor < len(events) else self.replay.run.trace_end_s
        self.scrub(at)

    def _render(self):
        rp = self.replay
        now = rp.now if rp else 0
        self.time_value.set(now)
        self.clock.set(f"{now:,.2f} s")
        count = len(rp.cars) if rp else 6
        waiting, onboard, done = (rp.queues.total(), sum(c.onboard for c in rp.cars), rp.completed) if rp else (0, 0, 0)
        self.population.set(f"候梯  {waiting}     在车  {onboard}     已下客  {done}")
        if len(self.table.get_children()) != count:
            self.table.delete(*self.table.get_children())
            for i in range(count):
                self.table.insert("", "end", iid=str(i))
        for i in range(count):
            values = (i + 1, "1.0", PHASE[Phase.IDLE], 0, "0")
            if rp:
                c = rp.cars[i]
                arrow = "" if c.target is None else (" ↑" if c.target > c.floor else " ↓")
                values = (i + 1, f"{c.position(rp.settings, now):.1f}{arrow}", PHASE[c.phase],
                          c.onboard, f"{c.load_kg:g}")
            self.table.item(str(i), values=values)
        if rp:
            run = rp.run
            def mark(at):
                return f"{at:g} s" if at is not None else "—"
            terminal = "全员下客时刻" if run.status == "complete" else "截止 · 服务未完成"
            self.outcome.set(f"运行结果  ·  {terminal}  {mark(run.service_state.now)}\n"
                             f"最后空车抵达待机层  {mark(run.last_standby_arrival_s)}\n"
                             f"日历清空  {mark(run.calendar_empty_s)}")
        self._show_events()
        self._draw_shafts()

    def _show_events(self):
        rp = self.replay
        if rp is None:
            self.log.delete(0, "end")
            return
        if rp.cursor == self.log_cursor:
            return
        self.log_cursor = rp.cursor
        self.log.delete(0, "end")
        for e in rp.run.events[max(0, rp.cursor - 35):rp.cursor]:
            car = f"C{e.car_id} " if e.car_id is not None else ""
            who = f" P{e.passenger_id}" if e.passenger_id is not None else ""
            where = f" · {e.floor} 层" if e.floor is not None else ""
            if e.kind == "registered":
                j = rp.people[e.passenger_id]
                where = f" · {j.origin} → {j.destination} 层"
            elif e.target_floor is not None:
                where = f" · {e.floor} → {e.target_floor} 层"
            self.log.insert("end", f"{e.time:7.2f}   {car}{EVENT.get(e.kind, e.kind)}{who}{where}")
        self.log.see("end")

    def _draw_shafts(self):
        canvas = self.canvas
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if min(width, height) < 10:
            return
        rp = self.replay
        floors, cars = (rp.settings.floors, len(rp.cars)) if rp else (19, 6)
        top, bottom = 39, height - 28
        left, right = 74, width - 14
        lane = (right - left) / cars
        def y(floor):
            return bottom - (floor - 1) * (bottom - top) / (floors - 1)
        grid = (width, height, floors, cars)
        if self.last_grid != grid:
            canvas.delete("all")
            self.last_grid = grid
            canvas.create_text(22, 15, text="层", fill="#a9c4c8")
            canvas.create_text(52, 15, text="候梯", fill="#a9c4c8")
            for i in range(cars):
                x = left + lane * (i + 0.5)
                canvas.create_rectangle(x - lane * .30, top - 8, x + lane * .30, bottom + 10,
                                        fill="#193e47", outline="")
                canvas.create_text(x, 15, text=f"C{i + 1}", fill="#e5f5f1", font=("Consolas", 11, "bold"))
            stride = max(1, (floors - 1) // max(1, (bottom - top) // 18) + 1) if floors > 20 else 1
            for floor in sorted({1, floors, *range(1, floors + 1, stride)}):
                canvas.create_line(left - 3, y(floor), right, y(floor), fill="#31535a")
                canvas.create_text(22, y(floor), text=str(floor), fill="#c0d3d5", font=("Consolas", 9))
        canvas.delete("live")
        if rp:
            for floor, n in rp.queues.items():
                if n:
                    canvas.create_text(52, y(floor), text=str(n), fill="#ffd585", tags="live")
        for i in range(cars):
            c = rp.cars[i] if rp else None
            pos = c.position(rp.settings, rp.now) if c else 1
            x, level = left + lane * (i + .5), y(pos)
            half = min(23, lane * .34)
            color = "#ffd585" if c and c.phase == Phase.EXITING else ACCENT if c and c.onboard else "#b8cdd2"
            canvas.create_rectangle(x - half, level - 7, x + half, level + 7, fill=color,
                                    outline="", tags="live")
            canvas.create_line(x, level - 6, x, level + 6, fill=SHAFT, tags="live")

    def close(self):
        if self.after_id:
            self.root.after_cancel(self.after_id)
        self._release_worker()
        self.root.destroy()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", type=Path, default=ROOT / "configs/short-journey.json")
    parser.add_argument("--policy", choices=POLICIES, default="N")
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    args = parser.parse_args(argv)
    root = tk.Tk()
    Application(root, args.scenario, args.policy, args.output)
    root.mainloop()


if __name__ == "__main__":
    mp.freeze_support()
    main()
