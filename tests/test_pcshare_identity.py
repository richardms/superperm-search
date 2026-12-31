"""Process-identity failures must not release registrations or reservations.

All Windows replies are simulated; state is confined to pytest's tmp_path.
"""
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from tools import pcshare as pc


def win_api(*, open_ok=True, error=5, exit_ok=True, exit_code=259, times_ok=True):
    def get_exit(handle, code):
        code.value = exit_code
        return exit_ok

    def get_times(handle, creation, *_):
        if times_ok:
            creation.dwHighDateTime, creation.dwLowDateTime = 12, 34
        return times_ok

    kernel = SimpleNamespace(
        OpenProcess=Mock(return_value=123 if open_ok else None),
        GetExitCodeProcess=Mock(side_effect=get_exit),
        GetProcessTimes=Mock(side_effect=get_times),
        CloseHandle=Mock(),
    )
    ctypes = SimpleNamespace(get_last_error=lambda: error, byref=lambda obj: obj)
    wt = SimpleNamespace(DWORD=lambda: SimpleNamespace(value=0),
                         FILETIME=lambda: SimpleNamespace(dwHighDateTime=0, dwLowDateTime=0))
    return kernel, patch.multiple(pc, WINDOWS=True, k32=kernel, ctypes=ctypes, wt=wt, create=True)


@pytest.mark.parametrize("options, call", [
    (dict(open_ok=False, error=5), "OpenProcess error 5"),
    (dict(open_ok=False, error=6), "OpenProcess error 6"),
    (dict(exit_ok=False), "GetExitCodeProcess error 5"),
    (dict(times_ok=False), "GetProcessTimes error 5"),
])
def test_failed_windows_query_is_unknown(options, call):
    kernel, patched = win_api(**options)
    with patched, pytest.raises(pc.ProcessIdentityUnknown, match=call):
        pc.started(100)
    if options.get("open_ok", True):
        kernel.CloseHandle.assert_called_once_with(123)
    else:
        kernel.CloseHandle.assert_not_called()


@pytest.mark.parametrize("options, expected", [
    (dict(open_ok=False, error=87), None),
    (dict(exit_code=0), None),
    ({}, (12 << 32) | 34),
])
def test_windows_query_absent_dead_or_verified(options, expected):
    kernel, patched = win_api(**options)
    with patched:
        assert pc.started(100) == expected
    if options.get("open_ok", True):
        kernel.CloseHandle.assert_called_once_with(123)


@pytest.fixture
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(pc, "HOME", tmp_path)
    with patch.object(pc, "started", lambda pid: pid * 10), pc.state() as data:
        pc.add(data, "codex", 2, "search", 100, True, True)
        pc.add(data, "claude", 1, "queued", 101, False, True)
    return tmp_path


def test_inaccessible_claim_stays_reserved_and_visible(isolated):
    def denied(pid):
        if pid == 100:
            raise pc.ProcessIdentityUnknown("OpenProcess error 5")
        return pid * 10

    with patch.object(pc, "started", denied):
        with pc.state() as data:
            job = data["jobs"][0]
            assert job["started"] == 1000  # not replaced by an unverified identity
            assert pc.job_label(job) == pc.situation(job, {}) == "Process identity unverified · OpenProcess error 5"
            assert len(data["jobs"]) == 2 and not data["holds"]
            assert pc.next_on_gpu(data) is None and pc.allocate(data, 4)[2] == []
            assert "unverified" in pc.blocked(data, "Codex", "search")
            restart_view = pc.restart_label({**data, "restart": True})
            assert "1 process identity unverified" in restart_view
            assert "Ready for restart" not in restart_view
        with pc.state() as data:
            assert data["jobs"][0]["identity_error"] == "OpenProcess error 5"
            assert not data["holds"]
        assert pc.main(["blocked", "--owner", "codex", "--name", "search"]) == 4
        with patch.object(pc, "Confined", side_effect=AssertionError("must not start")) as launch:
            assert pc.main(["run", "--owner", "codex", "--threads", "1", "--name", "search",
                            "--", "never-start"]) == 4
            launch.assert_not_called()
    # A later successful identity query restores normal status.
    with patch.object(pc, "started", lambda pid: pid * 10), pc.state() as data:
        assert "identity_error" not in data["jobs"][0]
        assert not pc.blocked(data, "codex", "search")
        assert pc.next_on_gpu(data) is None
    # A reliably different creation time proves the old registration stale.
    with patch.object(pc, "started", lambda pid: 12345 if pid == 100 else pid * 10), pc.state() as data:
        assert [j["id"] for j in data["jobs"]] == [2]
        assert pc.next_on_gpu(data) == 2


def test_checkpoint_unknown_is_not_an_interruption_until_confirmed(isolated):
    with patch.object(pc, "started", lambda pid: pid * 10), pc.state() as data:
        data["jobs"][0].update(claimed=False, checkpoint=True, running=True)
        data["jobs"] = data["jobs"][:1]
        pc.restart(data, True)
    with patch.object(pc, "started", side_effect=pc.ProcessIdentityUnknown("OpenProcess error 5")), pc.state() as data:
        assert len(data["jobs"]) == 1
        assert not data["holds"] and "Ready for restart" not in pc.restart_label(data)
    with patch.object(pc, "started", return_value=None), pc.state() as data:
        assert not data["jobs"]
        assert [h["reason"] for h in data["holds"]] == ["Interrupted"]
        assert "check interrupted jobs" in pc.restart_label(data)


def test_unknown_waiting_gpu_job_is_not_eligible_and_keeps_turn_blocked(isolated):
    with patch.object(pc, "started", lambda pid: pid * 10), pc.state() as data:
        data["jobs"][0].update(claimed=False, running=False)
    def denied(pid):
        if pid == 100:
            raise pc.ProcessIdentityUnknown("OpenProcess error 5")
        return pid * 10

    with patch.object(pc, "started", denied), pc.state() as data:
        assert not pc.eligible(data, data["jobs"][0])
        assert pc.next_on_gpu(data) is None
        assert pc.allocate(data, 4) == {1: [], 2: []}


def test_cannot_register_unknown_process(isolated):
    with patch.object(pc, "started", side_effect=pc.ProcessIdentityUnknown("OpenProcess error 5")):
        with pc.state() as data:
            with pytest.raises(SystemExit, match="cannot verify process"):
                pc.add(data, "codex", 1, "unknown", 102, True, False)
            assert data["next"] == 3 and len(data["jobs"]) == 2


@pytest.mark.parametrize("error, is_unknown", [(PermissionError("denied"), True), (FileNotFoundError(), False)])
def test_linux_proc_query_failure_distinguishes_access_from_absence(error, is_unknown):
    with patch.object(pc, "WINDOWS", False), patch.object(pc.Path, "read_text", side_effect=error):
        if is_unknown:
            with pytest.raises(pc.ProcessIdentityUnknown, match="denied"):
                pc.started(100)
        else:
            assert pc.started(100) is None
