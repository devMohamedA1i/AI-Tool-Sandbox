"""CLI for ai-tool-sandbox."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import DockerSandbox, SandboxOptions


def build_parser():
    p = argparse.ArgumentParser(
        prog="ai-tool-sandbox",
        description="Run a Python snippet in an ephemeral, network-disabled container.",
    )
    p.add_argument("file", help="Python snippet to run")
    p.add_argument("--image", default="python:3.12-slim")
    p.add_argument("--memory", default="256m", help="Docker memory limit, for example 256m")
    p.add_argument("--cpus", type=float, default=1.0)
    p.add_argument("--timeout", type=float, default=10.0)
    p.add_argument("--network", choices=["none", "bridge", "host"], default="none")
    p.add_argument("--pids-limit", type=int, default=64)
    p.add_argument(
        "--allow-writable-root", action="store_true", help="do not pass Docker --read-only"
    )
    p.add_argument("--json", action="store_true", help="print the result as JSON")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        opts = SandboxOptions(
            args.image,
            args.memory,
            args.cpus,
            args.timeout,
            args.network,
            args.pids_limit,
            not args.allow_writable_root,
        )
        result = DockerSandbox(opts).run_file(Path(args.file))
        if args.json:
            print(json.dumps(result.to_dict(), indent=2))
        else:
            sys.stdout.write(result.stdout)
            sys.stderr.write(result.stderr)
        return result.exit_code
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
