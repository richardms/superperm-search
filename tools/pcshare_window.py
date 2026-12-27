"""A window for pcshare.py: the running jobs, the thread limits and the timed changes.

    pythonw tools/pcshare_window.py

It only edits the shared state. Jobs follow within a few seconds, and closing the window
changes nothing. Python 3.10+, standard library only.
"""
import datetime as dt
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pcshare  # noqa: E402

REFRESH = 2000  # milliseconds
OWNERS = {"All jobs": None, "Claude": "claude", "Codex": "codex"}
NAMES = {v: k for k, v in OWNERS.items()}


def when(moment, now):
    days = (moment.date() - now.date()).days
    day = "today" if days == 0 else "tomorrow" if days == 1 else f"{moment:%A}"
    return f"{day} at {moment:%H:%M}"


class Window:
    def __init__(self, root):
        self.root, self.processors, self.held = root, len(pcshare.processors()), None
        root.title("PC sharing: Claude and Codex")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        self.limits(root).grid(row=0, sticky="ew", padx=12, pady=(12, 6))
        self.jobs(root).grid(row=1, sticky="nsew", padx=12, pady=6)
        self.schedule(root).grid(row=2, sticky="ew", padx=12, pady=6)
        self.message = ttk.Label(root)
        self.message.grid(row=3, sticky="w", padx=14, pady=(0, 10))
        self.refresh()
        root.update_idletasks()
        root.minsize(root.winfo_reqwidth(), root.winfo_reqheight())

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
        self.job_table = self.table(box, {"Agent": 70, "Job": 170, "Threads": 110, "GPU": 50, "State": 220,
                                          "Since": 125, "Process": 70}, 6)
        self.job_table.grid(row=0, sticky="nsew")
        self.stop_button = ttk.Button(box, text="Stop selected job", command=self.stop, state="disabled")
        self.stop_button.grid(row=1, sticky="e", pady=(8, 0))
        self.job_table.bind("<<TreeviewSelect>>", lambda e: self.buttons())
        return box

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
        chosen = self.job_table.selection()
        own = chosen and self.stoppable.get(int(chosen[0]))
        self.stop_button["state"] = "normal" if own else "disabled"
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

    def stop(self):
        chosen = self.job_table.selection()
        if not chosen:
            return
        i, name = int(chosen[0]), self.job_table.set(chosen[0], "Job")
        if messagebox.askyesno("Stop job", f"Stop {name}? Work it has not saved is lost."):
            self.change(lambda d: [j.update(stop=True) for j in d["jobs"] if j["id"] == i and not j["claimed"]])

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
        rows, self.stoppable, used = {}, {}, 0
        for j in data["jobs"]:
            n = j["threads"] if j["claimed"] else (len(shares[j["id"]]) or 1) if j["running"] else 0
            used += n
            text = "stopping" if j["stop"] else "started outside, fixed size" if j["claimed"] else \
                "running" if j["running"] else "waiting for the GPU" if j["gpu"] else "waiting for threads"
            rows[str(j["id"])] = (NAMES.get(j["owner"], j["owner"]), j["name"],
                                  n if j["claimed"] else f"{n} of {j['threads']}", "yes" if j["gpu"] else "",
                                  text, j["since"], j["pid"])
            self.stoppable[j["id"]] = not j["claimed"] and not j["stop"]
        self.fill(self.job_table, rows)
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
