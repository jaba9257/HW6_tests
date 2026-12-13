"""Run the checks in submission order and record their actual exit codes."""

import argparse
import os
import platform
import shlex
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

CHECKS = (
    ("Black", ("black", "--check", "--diff", "--workers", "1", ".")),
    ("Flake8", ("flake8", "src", "--extend-ignore=CCR001")),
    (
        "Когнитивная сложность",
        ("flake8", "src", "--max-cognitive-complexity=7", "--select=CCR001"),
    ),
    (
        "Pyrefly",
        (
            "pyrefly",
            "check",
            "--config",
            "pyrefly.toml",
            "--fallback-python-interpreter-name",
            Path(sys.executable).name,
        ),
    ),
    ("Vulture", ("vulture", "src", "vulture_whitelist.py")),
    ("Bandit", ("bandit", "-r", "src")),
    ("Pytest", ("pytest", "-q")),
)
TOOLS = (
    "black",
    "flake8",
    "flake8-cognitive-complexity",
    "cognitive-complexity",
    "pyrefly",
    "types-requests",
    "vulture",
    "bandit",
    "pytest",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "report", type=Path, nargs="?", default=Path("reports/static-analysis.md")
    )
    args = parser.parse_args()

    packages = ", ".join(f"{tool} {version(tool)}" for tool in TOOLS)
    environment = f"{platform.system()}, Python {platform.python_version()}"
    if os.environ.get("GITHUB_RUN_ID"):
        environment += (
            f", GitHub Actions run {os.environ['GITHUB_RUN_ID']},"
            f" commit {os.environ['GITHUB_SHA']}"
        )

    env = {
        **os.environ,
        "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
        "PYTHONIOENCODING": "utf-8",
        "NO_COLOR": "1",
    }
    results = []
    sections = []
    for name, module_args in CHECKS:
        command = ("-m", *module_args)
        displayed = shlex.join(("python", *command))
        print(f"\n$ {displayed}", flush=True)
        result = subprocess.run(
            (sys.executable, *command),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            env=env,
            check=False,
        )
        output = result.stdout.rstrip() or "(нет вывода)"
        print(output, flush=True)
        print(f"Exit code: {result.returncode}", flush=True)
        results.append((name, result.returncode))
        sections.append(
            f"## {name}\n\n`{displayed}`\n\n"
            f"Код возврата `{result.returncode}`.\n\n"
            f"~~~~text\n{output}\n~~~~\n"
        )

    summary = "\n".join(f"| {name} | {code} |" for name, code in results)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        f"# Статический анализ и тесты\n\n{environment}.\n\n{packages}.\n\n"
        f"| Проверка | Код возврата |\n| --- | ---: |\n{summary}\n\n"
        + "\n".join(sections),
        encoding="utf-8",
    )
    return next((code for _, code in results if code != 0), 0)


if __name__ == "__main__":
    raise SystemExit(main())
