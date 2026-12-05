#!/usr/bin/env python3
"""Run the full static-analysis chain and produce a markdown report."""

from __future__ import annotations

import os
import platform
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = ROOT / "reports"
LOGS_DIR = REPORTS_DIR / "logs"
REPORT_PATH = REPORTS_DIR / "static-analysis.md"


@dataclass(frozen=True)
class Check:
    number: str
    name: str
    command: list[str]
    gate: bool = True
    note: str = ""


def run_command(command: list[str]) -> tuple[int, str]:
    """Run one command and return its exit code together with combined output."""
    try:
        completed = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        return 127, f"Failed to start command: {exc}"
    output = completed.stdout
    if completed.stderr:
        output = f"{output}{completed.stderr}"
    return completed.returncode, output.rstrip()


def tool_version(command: list[str]) -> str:
    exit_code, output = run_command(command)
    if exit_code != 0:
        return "not installed"
    return output.splitlines()[0] if output else "unknown"


def build_checks() -> list[Check]:
    python = sys.executable
    return [
        Check(
            "1",
            "black (форматирование)",
            [python, "-m", "black", "--check", "--diff", "src"],
            note="Проверяется форматирование исходников без изменения файлов.",
        ),
        Check(
            "2",
            "flake8 (стиль и базовые ошибки)",
            [python, "-m", "flake8", "src", "--extend-ignore=CCR001"],
            note="CCR001 исключён здесь и проверяется отдельным шагом 3.",
        ),
        Check(
            "3",
            "flake8-cognitive-complexity",
            [
                python,
                "-m",
                "flake8",
                "src",
                "--select=CCR001",
                "--max-cognitive-complexity=7",
            ],
            note="Порог когнитивной сложности: 7.",
        ),
        Check(
            "4",
            "pyrefly (статическая типизация)",
            [python, "-m", "pyrefly", "check"],
            note="Используется pyrefly.toml из архива.",
        ),
        Check(
            "5",
            "vulture (мёртвый код, src)",
            [python, "-m", "vulture", "src", "vulture_whitelist.py"],
            note="Белый список содержит только публичный API и константы.",
        ),
        Check(
            "6",
            "bandit (уязвимости, src)",
            [python, "-m", "bandit", "-r", "src", "-f", "txt"],
            note="Фильтрация по severity/confidence не применяется.",
        ),
        Check(
            "7",
            "pytest (unit-тесты)",
            [python, "-m", "pytest", "-q"],
            note="Все тесты, включая интеграционный тест с Java-сервером.",
        ),
    ]


def build_extra_checks() -> list[Check]:
    python = sys.executable
    return [
        Check(
            "A1",
            "vulture (tests, анализ ложных срабатываний)",
            [
                python,
                "-m",
                "vulture",
                "tests",
                "--ignore-names",
                "return_value,side_effect,activeSession,server_for_tests",
            ],
            gate=False,
            note=(
                "Игнорируются только динамические имена pytest/mock: "
                "return_value, side_effect, activeSession и fixture "
                "server_for_tests. Реальные неиспользуемые переменные удалены."
            ),
        ),
        Check(
            "A2",
            "bandit (tests, анализ ложных срабатываний)",
            [
                python,
                "-m",
                "bandit",
                "-r",
                "tests",
                "-f",
                "txt",
                "-s",
                "B101,B105,B110,B311,B404,B603,B607",
            ],
            gate=False,
            note=(
                "B101 — assert в pytest; B105 — тестовые пароли-фикстуры; "
                "B110 — best-effort завершение тестового сервера; B311 — "
                "случайные имена тестовых логинов; B404/B603/B607 — запуск "
                "локального доверенного Java-сервера без shell."
            ),
        ),
    ]


def markdown_fence(output: str) -> str:
    if not output:
        return "_Вывод пуст: замечаний нет._"
    return f"````text\n{output}\n````"


def append_section(lines: list[str], check: Check, exit_code: int, output: str) -> None:
    status = "PASS" if exit_code == 0 else "FAIL"
    lines.extend(
        [
            f"## {check.number}. {check.name}",
            "",
            f"- Команда: `{' '.join(check.command)}`",
            f"- Код возврата: `{exit_code}` ({status})",
            f"- Примечание: {check.note}",
            "",
            markdown_fence(output),
            "",
        ]
    )


def write_report(
    checks: list[Check],
    results: list[tuple[Check, int, str]],
    extra_results: list[tuple[Check, int, str]],
) -> bool:
    gate_failed = any(check.gate and exit_code != 0 for check, exit_code, _ in results)
    overall = "FAILED" if gate_failed else "PASSED"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    lines = [
        "# Отчёт статического анализа и unit-тестов",
        "",
        f"- Дата запуска: {now}",
        f"- Итоговый статус: **{overall}**",
        f"- Commit: `{os.getenv('GITHUB_SHA', 'local')}`",
        f"- Run: `{os.getenv('GITHUB_RUN_ID', 'local')}`",
        "",
        "## Окружение",
        "",
        f"- Python: `{sys.version.split()[0]}`",
        f"- Платформа: `{platform.platform()}`",
        f"- black: `{tool_version([sys.executable, '-m', 'black', '--version'])}`",
        f"- flake8: `{tool_version([sys.executable, '-m', 'flake8', '--version'])}`",
        f"- pyrefly: `{tool_version([sys.executable, '-m', 'pyrefly', '--version'])}`",
        f"- vulture: `{tool_version([sys.executable, '-m', 'vulture', '--version'])}`",
        f"- bandit: `{tool_version([sys.executable, '-m', 'bandit', '--version'])}`",
        f"- pytest: `{tool_version([sys.executable, '-m', 'pytest', '--version'])}`",
        "",
        "## Сводка",
        "",
        "| # | Проверка | Код | Статус |",
        "|---|----------|-----|--------|",
    ]
    for check, exit_code, _ in results:
        status = "PASS" if exit_code == 0 else "FAIL"
        lines.append(f"| {check.number} | {check.name} | {exit_code} | {status} |")
    lines.append("")

    for check in checks:
        exit_code, output = next(
            (code, text) for item, code, text in results if item == check
        )
        append_section(lines, check, exit_code, output)

    lines.extend(
        [
            "## Дополнительный анализ tests/",
            "",
            "Эти проверки не входят в обязательную цепочку из шести шагов и "
            "служат для анализа ложных срабатываний на тестовом коде.",
            "",
        ]
    )
    for check, exit_code, output in extra_results:
        append_section(lines, check, exit_code, output)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    summary_path = os.getenv("GITHUB_STEP_SUMMARY")
    if summary_path:
        with Path(summary_path).open("a", encoding="utf-8") as summary:
            summary.write("\n".join(lines))
            summary.write("\n")
    return not gate_failed


def main() -> int:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    checks = build_checks()
    extra_checks = build_extra_checks()

    results: list[tuple[Check, int, str]] = []
    for check in checks:
        print(f"::group::{check.number}. {check.name}", flush=True)
        print(f"$ {' '.join(check.command)}", flush=True)
        exit_code, output = run_command(check.command)
        if output:
            print(output, flush=True)
        print(f"exit code: {exit_code}", flush=True)
        print("::endgroup::", flush=True)
        log_name = f"{check.number.zfill(2)}-{check.name.split()[0]}.txt"
        (LOGS_DIR / log_name).write_text(
            f"$ {' '.join(check.command)}\n\n{output}\n\nexit code: {exit_code}\n",
            encoding="utf-8",
        )
        results.append((check, exit_code, output))

    extra_results: list[tuple[Check, int, str]] = []
    for check in extra_checks:
        print(f"::group::{check.number}. {check.name}", flush=True)
        print(f"$ {' '.join(check.command)}", flush=True)
        exit_code, output = run_command(check.command)
        if output:
            print(output, flush=True)
        print(f"exit code: {exit_code}", flush=True)
        print("::endgroup::", flush=True)
        log_name = f"extra-{check.number}-{check.name.split()[0]}.txt"
        (LOGS_DIR / log_name).write_text(
            f"$ {' '.join(check.command)}\n\n{output}\n\nexit code: {exit_code}\n",
            encoding="utf-8",
        )
        extra_results.append((check, exit_code, output))

    passed = write_report(checks, results, extra_results)
    print(f"Report written to {REPORT_PATH}", flush=True)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
