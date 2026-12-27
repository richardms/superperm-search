"""Host-only smoke tests using temporary scheduler state and disposable sleepers."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent  # next to the tool when installed, tests/ in the repository
sys.path.insert(0, str(HERE if (HERE / "pcshare.py").exists() else HERE.parent / "tools"))
import pcshare as pc  # noqa: E402

# Use an ordinary process for a simulated GPU turn. No device libraries are loaded.
COOPERATIVE = """
from pathlib import Path
import os,time
flag = Path(os.environ['PCSHARE_REQUEST'])
print("ready", flush=True)
while not flag.exists(): time.sleep(.025)
time.sleep(.1)
print("saved", flush=True)
"""
FAILING = COOPERATIVE.replace('print("saved", flush=True)', "raise SystemExit(3)")
ORDINARY = """
import os,time
print('worker',os.getpid(),flush=True)
while True:
    print('tick',flush=True)
    time.sleep(.04)
"""


class Controls(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        changes = patch.multiple(pc, HOME=self.home, POLL=.05)
        changes.start()
        self.addCleanup(changes.stop)
        self.env = dict(os.environ, PCSHARE_DIR=str(self.home), PCSHARE_POLL="0.05")
        self.tool = [sys.executable, "-B", pc.__file__]
        with pc.state() as d:
            d["limit"] = 2

    def start(self, name="sample", worker=COOPERATIVE, gpu=False, owner="codex"):
        args = [*self.tool, "run", "--owner", owner, "--threads", "1", "--name", name]
        if worker != ORDINARY:
            args.append("--checkpoint")
        if gpu:
            args.append("--gpu")
        p = subprocess.Popen([*args, "--", sys.executable, "-B", "-c", worker], env=self.env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        def clean():
            if p.poll() is None:
                p.kill()
            p.wait(5)
            p.stdout.close()
        self.addCleanup(clean)
        return p

    def wait(self, predicate):
        end = time.monotonic() + 6
        while time.monotonic() < end:
            with pc.state() as data:
                if predicate(data):
                    return data
            time.sleep(.05)
        self.fail(f"Timeout. Last state {data}")

    def log(self, i=1):
        p = pc.console_file({"console": i})
        return p.read_bytes() if p.exists() else b""

    def worker(self):
        """The process id of an ordinary worker that has begun."""
        self.wait(lambda d: b"tick" in self.log())
        return int(self.log().split(b"worker ")[1].split()[0])

    def gone(self, pid):
        end = time.monotonic() + 6
        while pc.started(pid) is not None:
            self.assertLess(time.monotonic(), end, "the worker is still there")
            time.sleep(.05)

    def action(self, i, action):
        with pc.state() as d:
            pc.request(d, i, action)

    def test_checkpoint_pause_resume_stop(self):
        p = self.start()
        self.wait(lambda d: b"ready" in self.log())
        self.action(1, "pause")
        paused = self.wait(lambda d: d["jobs"][0]["paused"])
        self.assertTrue(b"saved" in self.log())
        self.assertEqual(pc.allocate(paused, 4)[1], [])
        self.action(1, "resume")
        self.wait(lambda d: self.log().count(b"ready") == 2)
        self.action(1, "stop")
        self.assertEqual(p.wait(5), 0)
        self.assertEqual(self.log().splitlines().count(b"saved"), 2)
        with pc.state() as d:
            self.assertIn("Stopped", pc.blocked(d, "codex", "sample"))
            self.assertFalse(pc.blocked(d, "claude", "sample"))
        self.assertEqual(self.start().wait(5), 4)
        self.action(1, "resume")
        with pc.state() as d:
            self.assertFalse(pc.blocked(d, "codex", "sample"))

    def test_ordinary_pause_freezes_tree(self):
        p = self.start(worker=ORDINARY)
        self.wait(lambda d: self.log().count(b"tick") >= 2)
        self.action(1, "pause")
        self.wait(lambda d: d["jobs"][0]["paused"])
        time.sleep(.2)
        n = self.log().count(b"tick")
        time.sleep(.35)
        self.assertEqual(n, self.log().count(b"tick"))
        self.action(1, "resume")
        self.wait(lambda d: self.log().count(b"tick") > n)
        self.action(1, "stop")
        self.assertEqual(p.wait(5), 1)

    def test_paused_job_is_not_started_twice(self):
        p = self.start(worker=ORDINARY)
        self.worker()
        with pc.state() as d:
            self.assertFalse(pc.blocked(d, "codex", "sample"))
            pc.request(d, 1, "pause")
            self.assertIn("job 1", pc.blocked(d, "Codex", "sample"))  # at once
            self.assertFalse(pc.blocked(d, "claude", "sample"))
        self.wait(lambda d: d["jobs"][0]["paused"])
        self.assertEqual(self.start(worker=ORDINARY).wait(5), 4)
        self.action(1, "resume")
        self.wait(lambda d: not d["jobs"][0]["paused"] and not pc.blocked(d, "codex", "sample"))
        self.action(1, "stop")
        self.assertEqual(p.wait(5), 1)

    def held(self, reason):
        """The hold is in the file, spoils the restart signal, and blocks a new start until released."""
        with pc.state() as d:
            self.assertEqual([h["reason"] for h in d["holds"]], [reason])
            self.assertFalse(d["jobs"])
            self.assertIn("check interrupted jobs", pc.restart_label(d))
            pc.restart(d, False)
        self.assertEqual(self.start().wait(5), 4)
        self.action(1, "resume")
        p = self.start()
        self.wait(lambda d: b"ready" in self.log(2))
        self.action(2, "stop")
        self.assertEqual(p.wait(5), 0)

    def test_failed_save_leaves_a_hold(self):
        p = self.start(worker=FAILING)
        self.wait(lambda d: b"ready" in self.log())
        with pc.state() as d:
            pc.restart(d, True)
        self.assertEqual(p.wait(5), 3)
        self.held("Save failed")

    def test_killed_wrapper_leaves_a_hold(self):
        p = self.start()
        self.wait(lambda d: b"ready" in self.log())
        p.kill()
        p.wait(5)
        with pc.state() as d:
            pc.restart(d, True)
        self.held("Interrupted")

    def test_paused_ordinary_job_can_be_stopped(self):
        p = self.start(worker=ORDINARY)
        pid = self.worker()
        self.action(1, "pause")
        self.wait(lambda d: d["jobs"][0]["paused"])
        self.action(1, "stop")
        self.assertEqual(p.wait(5), 1)
        self.gone(pid)

    def test_paused_ordinary_job_ends_with_its_wrapper(self):
        p = self.start(worker=ORDINARY)
        pid = self.worker()
        self.action(1, "pause")
        self.wait(lambda d: d["jobs"][0]["paused"])
        p.kill()
        self.gone(pid)
        self.wait(lambda d: not d["jobs"])

    def test_look_from_a_sandbox_does_not_end_jobs(self):
        def look():  # as if no process of the others could be seen
            with patch.object(pc, "started", lambda pid: None), pc.state() as d:
                self.assertFalse(d["jobs"])
                return d["holds"]
        p = self.start(worker=ORDINARY)
        self.worker()
        self.assertFalse(look())
        self.wait(lambda d: [j["id"] for j in d["jobs"]] == [1])
        n = self.log().count(b"tick")
        self.wait(lambda d: self.log().count(b"tick") > n)
        self.action(1, "stop")
        self.assertEqual(p.wait(5), 1)
        q = self.start()
        self.wait(lambda d: b"ready" in self.log(2))
        self.assertTrue(look())  # it seems interrupted
        self.wait(lambda d: [j["id"] for j in d["jobs"]] == [2] and not d["holds"])
        self.action(2, "pause")
        self.wait(lambda d: d["jobs"][0]["paused"] and b"saved" in self.log(2))
        self.action(2, "stop")
        self.assertEqual(q.wait(5), 0)

    def test_gpu_pause_yields_and_requeues(self):
        p = self.start(gpu=True)
        self.wait(lambda d: b"ready" in self.log())
        q = self.start(name="peer", owner="claude", gpu=True)
        self.wait(lambda d: b"waiting" in self.log(2))
        self.action(1, "pause")
        self.wait(lambda d: b"ready" in self.log(2))
        self.action(3, "resume")
        self.assertEqual(self.log().count(b"ready"), 1)
        self.action(2, "stop")
        self.assertEqual(q.wait(5), 0)
        self.wait(lambda d: self.log().count(b"ready") == 2)
        self.action(3, "stop")
        self.assertEqual(p.wait(5), 0)

    def test_restart_drains_preserves_settings_and_rejects_starts(self):
        p = self.start(gpu=True)
        self.wait(lambda d: b"ready" in self.log())
        q = self.start(name="queued", gpu=True)
        self.wait(lambda d: b"waiting" in self.log(2))
        with pc.state() as d:
            pc.restart(d, True)
            self.assertIn("Preparing", pc.restart_label(d))
        self.assertEqual(self.start(name="late").wait(5), 4)
        self.assertEqual(p.wait(5), 0)
        self.assertEqual(q.wait(5), 0)
        self.assertIn(b"saved", self.log())
        self.assertNotIn(b"ready", self.log(2))
        with pc.state() as d:
            self.assertIn("Ready for restart", pc.restart_label(d))
            self.assertTrue(d["gpu_on"])
            self.assertEqual(d["limit"], 2)
            pc.restart(d, False)
            self.assertFalse(d["holds"])

    def test_does_not_control_claims(self):
        with pc.state() as d:
            i = pc.add(d, "claude", 1, "external", os.getpid(), True, False)
            for action in ("pause", "stop"):
                with self.assertRaises(ValueError):
                    pc.request(d, i, action)
            pc.restart(d, True)
            self.assertFalse(d["jobs"][0]["stop"])
            self.assertIn("external", pc.restart_label(d))

    def test_gui_controls(self):
        try:
            import tkinter as tk
        except ImportError:
            self.skipTest("Python without tkinter")
        import pcshare_window as gui
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        root.withdraw()
        self.addCleanup(root.destroy)
        with pc.state() as d:
            i = pc.add(d, "codex", 1, "demo", os.getpid(), False, False)
            d["jobs"][0].update(console=i, running=True, checkpoint=True)
        pc.Output({"console": i}).append(b"sample output\n")
        win = gui.Window(root)
        root.update_idletasks()
        _, _, _, _, pause, stop, console = win.rows[i]
        with patch.object(tk.Toplevel, "deiconify", lambda self: None):
            console.invoke()
            win.consoles[i].withdraw()
        root.update_idletasks()
        self.assertTrue(any(isinstance(w, tk.Text) and "sample output" in w.get("1.0", "end")
                            for w in win.consoles[i].winfo_children()))
        pause.invoke()
        with pc.state() as d:
            self.assertTrue(d["jobs"][0]["pause"])
            d["jobs"][0].update(paused=True, running=False)
        win.draw()
        self.assertEqual(pause["text"], "Resume")
        pause.invoke()
        with patch.object(gui.messagebox, "askyesno", return_value=True):
            stop.invoke()
            win.restart_button.invoke()
        with pc.state() as d:
            self.assertTrue(d["jobs"][0]["stop"])
            self.assertTrue(d["restart"])


if __name__ == "__main__":
    unittest.main()
