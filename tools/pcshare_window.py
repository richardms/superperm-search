"""A window for pcshare.py: the running jobs, the thread limits and the timed changes.

    pythonw tools/pcshare_window.py

It only edits the shared state. Jobs follow within a few seconds, and closing the window
changes nothing. Python 3.10+, standard library only.
"""
import datetime as dt
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pcshare  # noqa: E402

REFRESH = 2000  # milliseconds
OWNERS = {"All jobs": None, "Claude": "claude", "Codex": "codex"}
NAMES = {v: k for k, v in OWNERS.items()}
SEARCH_PAUSE = Path("D:/Projects/superperm-runs/2026-12-22-takeover/PAUSE-AUTO-RESUME")


def when(moment, now):
    days = (moment.date() - now.date()).days
    day = "today" if days == 0 else "tomorrow" if days == 1 else f"{moment:%A}"
    return f"{day} at {moment:%H:%M}"


class Window:
    def __init__(self, root):
        self.root, self.processors, self.held = root, len(pcshare.processors()), None
        root.title("PC Share  ·  Claude and Codex")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        self.banner = tk.Frame(root, padx=16, pady=12)
        self.banner.grid(row=0, sticky="ew")
        self.banner.columnconfigure(0, weight=1)
        self.heading = tk.Label(self.banner, font=("Segoe UI", 13, "bold"), anchor="w")
        self.heading.grid(row=0, column=0, sticky="ew")
        self.hint = tk.Label(self.banner, anchor="w")
        self.hint.grid(row=1, column=0, sticky="ew")
        self.restart_button = ttk.Button(self.banner, command=self.restart)
        self.restart_button.grid(row=0, column=1, rowspan=2, padx=(12, 0))
        self.jobs(root).grid(row=1, sticky="nsew", padx=12, pady=(10, 4))
        self.limits(root).grid(row=2, sticky="ew", padx=12, pady=4)
        self.schedule(root).grid(row=3, sticky="ew", padx=12, pady=4)
        self.message = ttk.Label(root)
        self.message.grid(row=4, sticky="w", padx=14, pady=(0, 10))
        self.refresh()
        root.update_idletasks()
        root.minsize(max(round(835 * root.winfo_fpixels("1i") / 96), root.winfo_reqwidth()),
                     min(root.winfo_reqheight(), round(root.winfo_screenheight() * .82)))

    def draw_restart(self, data):
        self.restarting = data["restart"]
        bg, fg = ("#ffedcd", "#703b06") if self.restarting else ("#e0eef4", "#103c53")
        self.banner.configure(bg=bg)
        self.heading.configure(text=pcshare.restart_label(data), bg=bg, fg=fg)
        message = ("PC Share will stay on hold after reboot. Restart Windows yourself."
                   if self.restarting else "Prepare for restart stops managed jobs and blocks new starts.")
        self.hint.configure(text=message, bg=bg, fg=fg)
        busy = self.restarting and any(j.get("stop") or j.get("drain") for j in data["jobs"])
        self.restart_button.configure(text="Allow new jobs" if self.restarting else "Prepare for restart",
                                      state="disabled" if busy else "normal")

    def restart(self):
        if self.restarting:
            if messagebox.askyesno("Allow new jobs", "Release the PC Share restart hold? Scheduled jobs can start again. Individual stops and separate pause files remain in effect."):
                self.change(lambda d: pcshare.restart(d, False))
            return
        ordinary = [j["id"] for j in self.current.values()
                    if j.get("running") and not j.get("checkpoint") and not j.get("claimed")]
        prompt = ("Ask checkpoint jobs to save and exit, cancel the queue and block new jobs until you allow them again?\n\n"
                  "Wait for Ready for restart before restarting Windows. External jobs must be stopped by their owners.")
        if ordinary:
            prompt += "\n\nJobs " + ", ".join(map(str, ordinary)) + " cannot checkpoint. Stop them immediately and lose any unsaved work?"
        if messagebox.askyesno("Prepare for restart", prompt, default="no"):
            def prepare(data):
                if any(j["running"] and not j.get("checkpoint") and not j["claimed"]
                       and j["id"] not in ordinary for j in data["jobs"]):
                    raise ValueError("Another ordinary job has started. Please review the list again.")
                pcshare.restart(data, True, stop_ordinary=bool(ordinary))
            self.change(prepare)

    def limits(self, root):
        box = ttk.LabelFrame(root, text="Thread limits", padding=10)
        box.columnconfigure(1, weight=1)
        self.scales, self.numbers = {}, {}
        for row, (label, owner) in enumerate(OWNERS.items()):
            ttk.Label(box, text=label if owner is None else f"{label} at most").grid(row=row, sticky="w", pady=3)
            scale = ttk.Scale(box, from_=0, to=self.processors, command=lambda v, o=owner: self.show(o, v))
            scale.grid(row=row, column=1, sticky="ew", padx=10)
            scale.bind("<ButtonPress-1>", lambda e, o=owner: self.hold(o))
            scale.bind("<ButtonRelease-1>", lambda e, o=owner: self.release(o))
            for key in ("<KeyRelease-Left>", "<KeyRelease-Right>"):
                scale.bind(key, lambda e, o=owner: self.release(o))
            number = ttk.Label(box, width=16)
            number.grid(row=row, column=2)
            self.scales[owner], self.numbers[owner] = scale, number
        self.gpu = tk.BooleanVar()
        ttk.Checkbutton(box, text="Allow new GPU jobs to start", variable=self.gpu,
                        command=lambda: self.change(lambda d: d.update(gpu_on=self.gpu.get()))
                        ).grid(row=3, columnspan=3, sticky="w", pady=(6, 0))
        return box

    def table(self, box, columns, height):
        tree = ttk.Treeview(box, columns=list(columns), show="headings", height=height, selectmode="browse")
        for name, width in columns.items():
            tree.heading(name, text=name, anchor="w")
            tree.column(name, width=round(width * self.root.winfo_fpixels("1i") / 96), anchor="w")
        return tree

    def jobs(self, root):
        box = ttk.LabelFrame(root, text="Jobs", padding=10)
        box.columnconfigure(0, weight=1)
        box.rowconfigure(0, weight=1)
        self.rows, self.consoles = {}, {}
        self.canvas = tk.Canvas(box, highlightthickness=0, borderwidth=0, background="white",
                                height=round(self.root.winfo_fpixels("1i") * 1.9))
        scroll = ttk.Scrollbar(box, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.listing = tk.Frame(self.canvas, bg="white")
        self.listing.columnconfigure(0, weight=1)
        item = self.canvas.create_window(0, 0, window=self.listing, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(item, width=e.width))
        self.listing.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.empty = tk.Label(self.listing, text="No jobs registered", bg="white", fg="#566575", pady=24)
        self.canvas.bind("<MouseWheel>", self.scroll_jobs)
        return box

    def scroll_jobs(self, event):
        if self.listing.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

    def job_row(self, i):
        row = tk.Frame(self.listing, background="white", padx=8, pady=6)
        row.columnconfigure(0, weight=1)
        name = tk.Label(row, bg="white", fg="#182f42", font="TkHeadingFont", anchor="w")
        name.grid(row=0, column=0, sticky="ew")
        detail = tk.Label(row, bg="white", fg="#536575", anchor="w")
        detail.grid(row=1, column=0, sticky="ew")
        status = tk.Label(row, bg="white", padx=10, anchor="e")
        status.grid(row=0, column=1, rowspan=2, sticky="e")
        pause = ttk.Button(row, width=12)
        stop = ttk.Button(row, text="Stop", width=7)
        console = ttk.Button(row, text="Open console", width=14)
        for col, widget in enumerate((pause, stop, console), 2):
            widget.grid(row=0, rowspan=2, column=col, padx=(5, 0))
        for widget in [row, *row.winfo_children()]:
            widget.bind("<MouseWheel>", self.scroll_jobs)
        stop.configure(command=lambda: self.control(i, "stop"))
        console.configure(command=lambda: self.open_console(i))
        return row, name, detail, status, pause, stop, console

    def draw_jobs(self, data, shares):
        self.current = {j["id"]: j for j in data["jobs"] + data["holds"]}
        for i in self.rows.keys() - self.current.keys():
            self.rows.pop(i)[0].destroy()
        if self.current:
            self.empty.grid_remove()
        else:
            note = "\nSuperperm searches are paused separately by PAUSE-AUTO-RESUME." if SEARCH_PAUSE.exists() else ""
            self.empty.configure(text="No jobs registered" + note)
            self.empty.grid(row=0, sticky="ew")
        used = 0
        for index, (i, j) in enumerate(self.current.items()):
            if i not in self.rows:
                self.rows[i] = self.job_row(i)
            row, name, detail, status, pause, stop, console = self.rows[i]
            row.grid(row=index, sticky="ew")
            held = "reason" in j
            active = not held and j["running"] and not j.get("paused")
            n = j["threads"] if j.get("claimed") else (len(shares[i]) or 1) if active else 0
            used += n
            name.configure(text=f"#{i}   {j['name'][:35]}   ·   {NAMES.get(j['owner'], j['owner'])}")
            info = f"{n}/{j['threads']} threads" + ("  ·  GPU" if j["gpu"] else "")
            if not held:
                info += f"  ·  PID {j['pid']}  ·  {j['since']}"
            detail.configure(text=info)
            state = pcshare.job_label(j)
            status.configure(text=state, fg="#087050" if state == "Running" else "#924308")
            can_stop = not (held or j.get("claimed") or j.get("stop") or j.get("drain"))
            available = not data["restart"] and (held or can_stop and j.get("console")
                         and bool(j.get("pause")) == bool(j.get("paused")))
            action = "resume" if held or j.get("paused") else "pause"
            caption = "Allow again" if held else action.title()
            if pause["text"] != caption:
                pause.configure(text=caption, command=lambda job=i, a=action: self.control(job, a))
            pause.configure(state="normal" if available else "disabled")
            stop.configure(state="normal" if can_stop else "disabled")
            console.configure(state="normal" if j.get("console") else "disabled")
        return used

    def open_console(self, i):
        j = self.current.get(i)
        if not j or not j.get("console"):
            return
        key = j["console"]
        if key in self.consoles and self.consoles[key].winfo_exists():
            self.consoles[key].deiconify()
            self.consoles[key].lift()
            return
        top = self.consoles[key] = tk.Toplevel(self.root)
        top.title(f"PC Share · {j['name']} · Live console")
        bar = ttk.Label(top, padding=8)
        bar.pack(fill="x")
        scroll = ttk.Scrollbar(top)
        scroll.pack(side="right", fill="y")
        view = tk.Text(top, bg="#102131", fg="#e9f3fb", selectbackground="#315b83",
                       font="TkFixedFont", width=100, height=26, wrap="char", padx=12, pady=10,
                       state="disabled", yscrollcommand=scroll.set)
        view.pack(fill="both", expand=True)
        scroll.configure(command=view.yview)
        path = pcshare.console_file(j)
        last = None

        def update():
            nonlocal last
            match = next((x for x in self.current.values() if x.get("console") == key), None)
            label = pcshare.job_label(match) if match else "Finished"
            bar.configure(text=label + "   ·   Read-only output   ·   Closing this window leaves the job alone")
            try:
                stat = path.stat()
                stamp = stat.st_mtime_ns, stat.st_size
                if stamp != last:
                    with path.open("rb") as f:
                        f.seek(max(0, stat.st_size - 65536))
                        raw = f.read()
                    try:
                        text = raw.decode("utf-8")
                    except UnicodeError:
                        text = raw.decode("cp1252", errors="replace")
                    position, bottom = view.yview()
                    view.configure(state="normal")
                    view.delete("1.0", "end")
                    view.insert("end", text.replace("\r\n", "\n"))
                    view.configure(state="disabled")
                    view.yview_moveto(1.0 if bottom >= .999 else position)
                    last = stamp
            except OSError:
                bar.configure(text=f"{label}   ·   Waiting for output")
            top.after(900, update)
        update()

    def schedule(self, root):
        box = ttk.LabelFrame(root, text="Timed changes", padding=10)
        box.columnconfigure(0, weight=1)
        self.rule_table = self.table(box, {"Time": 70, "Days": 110, "Applies to": 110, "Threads": 80, "Next": 170}, 4)
        self.rule_table.grid(row=0, sticky="ew")
        line = ttk.Frame(box)
        line.grid(row=1, sticky="ew", pady=(8, 0))
        self.time = ttk.Entry(line, width=7)
        self.time.insert(0, "08:30")
        self.days = ttk.Combobox(line, values=[d.capitalize() for d in pcshare.DAYS], width=11, state="readonly")
        self.who = ttk.Combobox(line, values=list(OWNERS), width=9, state="readonly")
        self.days.current(0)
        self.who.current(0)
        self.threads = ttk.Spinbox(line, from_=0, to=self.processors, width=4)
        self.threads.set(pcshare.DEFAULT_LIMIT)
        for text, widget in (("At", self.time), ("", self.days), ("set", self.who), ("to", self.threads)):
            ttk.Label(line, text=text).pack(side="left", padx=(0, 6))
            widget.pack(side="left", padx=(0, 8))
        ttk.Label(line, text="threads").pack(side="left", padx=(0, 10))
        ttk.Button(line, text="Add", command=self.add).pack(side="left")
        self.remove_button = ttk.Button(line, text="Remove selected", command=self.remove, state="disabled")
        self.remove_button.pack(side="right")
        self.rule_table.bind("<<TreeviewSelect>>", lambda e: self.buttons())
        return box

    def buttons(self):
        self.remove_button["state"] = "normal" if self.rule_table.selection() else "disabled"

    # Limits follow the mouse on screen and are stored when it is released.
    def hold(self, owner):
        self.held = owner or "all"

    def show(self, owner, value):
        n = round(float(value))
        free = owner and n >= round(self.scales[None].get())
        self.numbers[owner]["text"] = "no own limit" if free else f"{n} thread{'s' * (n != 1)}"

    def release(self, owner):
        self.held = None
        n = round(self.scales[owner].get())

        def edit(data):
            if owner and n >= data["limit"]:
                data["caps"].pop(owner, None)
            else:
                pcshare.set_limit(data, n, owner)
        self.change(edit)

    def change(self, edit):
        try:
            with pcshare.state() as data:
                edit(data)
        except (OSError, ValueError) as error:
            messagebox.showerror("PC sharing", f"The change was not saved: {error}")
        self.draw()

    def control(self, i, action):
        j = self.current.get(i)
        if not j:
            return
        if action == "stop":
            warning = ("Save and stop this job? Future launches are blocked until you choose Allow again."
                       if j.get("checkpoint") else "Stop this job? Any unsaved work will be lost.")
            if not messagebox.askyesno(f"Stop {j['name']}", warning, default="no"):
                return
        elif "reason" in j:
            if not messagebox.askyesno(f"Allow {j['name']}", "Remove this hold? The regular launcher can start the job again. Check any interruption or save failure before continuing."):
                return
        self.change(lambda d: pcshare.request(d, i, action))

    def add(self):
        try:
            text, threads = self.time.get(), int(self.threads.get())
            dt.datetime.strptime(text.strip(), "%H:%M")
            if not 0 <= threads <= self.processors:
                raise ValueError
        except ValueError:
            messagebox.showerror("Timed change", f"Give a time such as 08:30 and 0 to {self.processors} threads.")
            return
        self.change(lambda d: pcshare.add_rule(d, text, self.days.get().lower(), threads, OWNERS[self.who.get()]))

    def remove(self):
        gone = [int(i) for i in self.rule_table.selection()]
        self.change(lambda d: d.update(schedule=[x for x in d["schedule"] if x["id"] not in gone]))

    def fill(self, tree, rows):
        """Update the table in place, so that the selection stays."""
        for item in set(tree.get_children()) - set(rows):
            tree.delete(item)
        for place, (item, values) in enumerate(rows.items()):
            if tree.exists(item):
                if [str(v) for v in tree.item(item, "values")] != [str(v) for v in values]:
                    tree.item(item, values=values)
                tree.move(item, "", place)
            else:
                tree.insert("", "end", iid=item, values=values)

    def draw(self):
        now = dt.datetime.now()
        with pcshare.state() as data:
            shares = pcshare.allocate(data, pcshare.processors())
        if self.held is None:
            for owner, scale in self.scales.items():
                value = data["limit"] if owner is None else min(data["caps"].get(owner, data["limit"]), data["limit"])
                scale.set(value)
                self.show(owner, value)
        self.gpu.set(data["gpu_on"])
        self.draw_restart(data)
        used = self.draw_jobs(data, shares)
        due = {x["id"]: pcshare.next_due(x, now) for x in data["schedule"]}
        rules = sorted(data["schedule"], key=lambda x: (x["time"], x["id"]))
        self.fill(self.rule_table, {str(x["id"]): (x["time"], x["days"].capitalize(), NAMES.get(x["owner"], x["owner"]),
                                                  x["threads"], when(due[x["id"]], now)) for x in rules})
        text = f"{used} of {data['limit']} threads in use."
        if rules:
            first = min(rules, key=lambda x: due[x["id"]])
            text += (f" Next change: {NAMES.get(first['owner'], first['owner'])} to {first['threads']}, "
                     f"{when(due[first['id']], now)}.")
        self.message["text"] = text
        self.buttons()

    def refresh(self):
        try:
            self.draw()
        except (OSError, ValueError) as error:
            self.message["text"] = f"Cannot read the shared state: {error}"
        self.root.after(REFRESH, self.refresh)


def main():
    if pcshare.WINDOWS:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text on scaled displays
    root = tk.Tk()
    Window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
