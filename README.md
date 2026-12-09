# ai-tool-sandbox

Run agent-generated Python snippets inside ephemeral Docker containers with CPU, memory, process, and filesystem restrictions and networking disabled by default.

Built in Python for local AI, LLM, and RAG engineering workflows—designed to run offline with deterministic tests and zero paid API dependencies.

## Problem

Tools that execute model-generated code on the host expose credentials, files, and the network. This package wraps Docker with a narrow, auditable command builder and structured results.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Run a snippet:

```bash
ai-tool-sandbox snippet.py --timeout 5 --json
```

3. Inspect limits before execution in Python:

```python
from ai_tool_sandbox import SandboxOptions, build_command

print(build_command("/tmp/work", SandboxOptions(memory="128m", cpus=0.5)))
```

## Architecture

`core.py` validates `SandboxOptions`, builds one `docker run` command with `--network none`, `--read-only`, `--cap-drop ALL`, memory/CPU/PID limits, a read-only `/work` mount, and a bounded `/tmp`. `DockerSandbox` writes the snippet to a temporary directory and normalizes timeouts into `SandboxResult` values.

## Usage

```python
from ai_tool_sandbox import DockerSandbox, SandboxOptions

result = DockerSandbox(SandboxOptions(timeout=5)).run_code("print(2 + 3)")
print(result.stdout)
print(result.exit_code)
```

CLI flags: `--image`, `--memory`, `--cpus`, `--timeout`, `--network {none,bridge,host}`, `--pids-limit`, `--allow-writable-root`, and `--json`. The process exit code mirrors the container exit code.

## License

Apache-2.0. See [LICENSE](LICENSE).
