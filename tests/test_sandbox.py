import subprocess

import pytest

from ai_tool_sandbox import DockerSandbox, SandboxOptions, build_command
from ai_tool_sandbox.cli import main


class Completed:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def test_command_hardening():
    cmd = build_command("/tmp/work", SandboxOptions())
    assert cmd[:2] == ["docker", "run"] and "none" in cmd
    assert "--cap-drop" in cmd and "ALL" in cmd
    assert "--read-only" in cmd and "256m" in cmd


def test_validation():
    with pytest.raises(ValueError):
        SandboxOptions(cpus=0).validate()
    with pytest.raises(ValueError):
        SandboxOptions(image="bad image").validate()


def test_run_code_fake_runner(tmp_path, monkeypatch):
    seen = {}

    def fake(cmd, **kw):
        seen["cmd"] = cmd
        seen["kw"] = kw
        return Completed(0, "ok\n", "")

    r = DockerSandbox(SandboxOptions(timeout=3), runner=fake).run_code("print('x')")
    assert r.stdout == "ok\n" and seen["kw"]["timeout"] == 3
    assert "python:3.12-slim" in seen["cmd"]


def test_timeout_mapping():
    def fake(cmd, **kw):
        raise subprocess.TimeoutExpired(cmd, kw["timeout"])

    r = DockerSandbox(SandboxOptions(timeout=1), runner=fake).run_code("while True: pass")
    assert r.timed_out and r.exit_code == 124


def test_cli_json(monkeypatch, capsys, tmp_path):
    f = tmp_path / "x.py"
    f.write_text("print(1)")

    class Fake:
        def __init__(self, opts):
            pass

        def run_file(self, path):
            from ai_tool_sandbox import SandboxResult

            return SandboxResult(0, "1\n", "", False, ("docker", "run"))

    monkeypatch.setattr("ai_tool_sandbox.cli.DockerSandbox", Fake)
    assert main([str(f), "--json"]) == 0
    assert '"stdout": "1\\n"' in capsys.readouterr().out
