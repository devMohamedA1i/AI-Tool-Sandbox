"""Run untrusted Python snippets in ephemeral, network-disabled Docker containers."""

from __future__ import annotations

import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-/:@]{0,255}$")


@dataclass(frozen=True, slots=True)
class SandboxOptions:
    image: str = "python:3.12-slim"
    memory: str = "256m"
    cpus: float = 1.0
    timeout: float = 10.0
    network: str = "none"
    pids_limit: int = 64
    read_only: bool = True

    def validate(self):
        if not NAME_RE.match(self.image):
            raise ValueError(f"invalid image name: {self.image}")
        if self.cpus <= 0:
            raise ValueError("cpus must be positive")
        if self.timeout <= 0:
            raise ValueError("timeout must be positive")
        if self.pids_limit < 1:
            raise ValueError("pids_limit must be positive")
        if self.network not in {"none", "bridge", "host"}:
            raise ValueError("network must be none, bridge, or host")
        return self


@dataclass(frozen=True, slots=True)
class SandboxResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False
    command: tuple[str, ...] = ()

    def to_dict(self):
        return {
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "timed_out": self.timed_out,
            "command": list(self.command),
        }


def build_command(workdir, options: SandboxOptions, argv=None):
    options.validate()
    argv = list(argv or ["python", "snippet.py"])
    cmd = [
        "docker",
        "run",
        "--rm",
        "--network",
        options.network,
        "--memory",
        options.memory,
        "--cpus",
        str(options.cpus),
        "--pids-limit",
        str(options.pids_limit),
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
    ]
    if options.read_only:
        cmd.append("--read-only")
    cmd += [
        "--tmpfs",
        "/tmp:size=64m,mode=1777",
        "-v",
        f"{workdir}:/work:ro",
        "-w",
        "/work",
        options.image,
        *argv,
    ]
    return cmd


class DockerSandbox:
    def __init__(self, options=None, runner=None):
        self.options = (options or SandboxOptions()).validate()
        self.runner = runner or subprocess.run

    def run_code(self, code, argv=None):
        with tempfile.TemporaryDirectory(prefix="tool-sandbox-") as td:
            Path(td, "snippet.py").write_text(code, encoding="utf-8")
            cmd = build_command(td, self.options, argv)
            try:
                p = self.runner(
                    cmd, capture_output=True, text=True, timeout=self.options.timeout, check=False
                )
                return SandboxResult(p.returncode, p.stdout, p.stderr, False, tuple(cmd))
            except subprocess.TimeoutExpired as e:
                return SandboxResult(124, e.stdout or "", e.stderr or "timeout", True, tuple(cmd))

    def run_file(self, path, argv=()):
        code = Path(path).read_text(encoding="utf-8")
        return self.run_code(code, ["python", "snippet.py", *argv])
