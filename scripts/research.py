from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT / "docs" / "research_log.md"
ID_PATTERN = re.compile(r"(EXP|SETUP|DEC|DATA)-(\d{4})")
HEADING_PATTERN = re.compile(r"^###\s+((?:EXP|SETUP|DEC|DATA)-\d{4})\b(.*)$", re.MULTILINE)


def now_jst() -> str:
    return dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def read_log() -> str:
    return LOG_PATH.read_text(encoding="utf-8")


def write_log(text: str) -> None:
    LOG_PATH.write_text(text, encoding="utf-8", newline="\n")


def next_id(kind: str) -> str:
    highest = 0
    for match in ID_PATTERN.finditer(read_log()):
        if match.group(1) == kind:
            highest = max(highest, int(match.group(2)))
    return f"{kind}-{highest + 1:04d}"


def bullet_block(label: str, value: str | None) -> list[str]:
    lines = [f"- {label}:"]
    if value:
        for line in value.splitlines():
            lines.append(f"  - {line}" if line.strip() else "  -")
    else:
        lines.append("  - Not specified.")
    return lines


def append_entry(entry_id: str, title: str, fields: list[tuple[str, str | None]]) -> None:
    text = read_log().rstrip()
    lines = ["", "---", "", f"### {entry_id} - {title}", ""]
    for label, value in fields:
        lines.extend(bullet_block(label, value))
    write_log(text + "\n".join(lines) + "\n")


def entry_span(text: str, entry_id: str) -> tuple[int, int]:
    matches = list(HEADING_PATTERN.finditer(text))
    for index, match in enumerate(matches):
        if match.group(1) == entry_id:
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            return match.start(), end
    raise SystemExit(f"Entry not found in {LOG_PATH}: {entry_id}")


def append_to_entry(entry_id: str, lines: list[str]) -> None:
    text = read_log()
    start, end = entry_span(text, entry_id)
    entry = text[start:end].rstrip()
    addition = "\n" + "\n".join(lines).rstrip() + "\n"
    write_log(text[:start] + entry + addition + text[end:])


def normalize_command(command: list[str]) -> list[str]:
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        raise SystemExit("A command is required after --")
    return command


def cmd_next_id(args: argparse.Namespace) -> int:
    print(next_id(args.kind))
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    entry_id = args.entry_id or next_id(args.kind)
    append_entry(
        entry_id,
        args.title,
        [
            ("Date", args.date or now_jst()),
            ("Status", "planned"),
            ("Purpose", args.purpose),
            ("Hypothesis", args.hypothesis),
            ("Model", args.model),
            ("Dataset version", args.dataset),
            ("Conditions", args.conditions),
            ("Parameters", args.parameters),
            ("Command or script", args.command_text),
            ("Intended outputs", args.outputs),
        ],
    )
    print(entry_id)
    return 0


def cmd_complete(args: argparse.Namespace) -> int:
    status = "completed" if args.status == "success" else args.status
    lines = [
        "",
        f"#### Completion update - {now_jst()}",
        "",
        *bullet_block("Completion time", now_jst()),
        *bullet_block("Status", status),
        *bullet_block("Output paths", args.outputs),
        *bullet_block("Runtime", args.runtime),
        *bullet_block("Resource usage", args.resources),
        *bullet_block("Errors", args.errors or "None."),
        *bullet_block("Summary results", args.summary),
        *bullet_block("Deviations", args.deviations or "None."),
        *bullet_block("Next decision", args.next_decision),
    ]
    append_to_entry(args.entry_id, lines)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    command = normalize_command(args.command)
    entry_id = args.entry_id or next_id("EXP")
    command_text = " ".join(command)

    if args.outputs:
        for output in args.outputs.splitlines():
            output = output.strip().strip("`")
            if output and not output.startswith("Not specified"):
                output_path = ROOT / output
                target_dir = output_path if output_path.suffix == "" else output_path.parent
                target_dir.mkdir(parents=True, exist_ok=True)

    append_entry(
        entry_id,
        args.title,
        [
            ("Date", now_jst()),
            ("Status", "planned"),
            ("Purpose", args.purpose),
            ("Hypothesis", args.hypothesis),
            ("Model", args.model),
            ("Dataset version", args.dataset),
            ("Conditions", args.conditions),
            ("Parameters", args.parameters),
            ("Command or script", f"`{command_text}`"),
            ("Intended outputs", args.outputs),
        ],
    )

    start = time.perf_counter()
    print(f"planned {entry_id}")
    print(command_text)
    completed = subprocess.run(command, cwd=ROOT)
    elapsed = time.perf_counter() - start

    status = "completed" if completed.returncode == 0 else "failed"
    lines = [
        "",
        f"#### Completion update - {now_jst()}",
        "",
        *bullet_block("Completion time", now_jst()),
        *bullet_block("Status", status),
        *bullet_block("Executed command", f"`{command_text}`"),
        *bullet_block("Output paths", args.outputs),
        *bullet_block("Runtime", f"{elapsed:.1f} seconds."),
        *bullet_block("Resource usage", args.resources),
        *bullet_block("Errors", "None." if completed.returncode == 0 else f"Process exited with code {completed.returncode}."),
        *bullet_block("Summary results", args.summary),
        *bullet_block("Deviations", args.deviations or "None."),
        *bullet_block("Next decision", args.next_decision),
    ]
    append_to_entry(entry_id, lines)
    print(f"{entry_id} {status}")
    return completed.returncode


def cmd_audit(args: argparse.Namespace) -> int:
    text = read_log()
    issues: list[str] = []
    for match in HEADING_PATTERN.finditer(text):
        entry_id = match.group(1)
        start, end = entry_span(text, entry_id)
        entry = text[start:end]
        planned = re.search(r"- Status:\s*\n\s*-\s*planned\b", entry)
        completed = re.search(r"- Status:\s*\n\s*-\s*(completed|failed|interrupted)\b", entry)
        if planned and not completed:
            issues.append(f"{entry_id}{match.group(2).rstrip()} is still planned")

    if issues:
        print("Open planned entries:")
        for issue in issues:
            print(f"- {issue}")
        return 1 if args.strict else 0

    print("No open planned entries found.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Codex helper for research logging and experiment runs.")
    sub = parser.add_subparsers(dest="command_name", required=True)

    p_next = sub.add_parser("next-id")
    p_next.add_argument("--kind", choices=["EXP", "SETUP", "DEC", "DATA"], default="EXP")
    p_next.set_defaults(func=cmd_next_id)

    p_plan = sub.add_parser("plan")
    p_plan.add_argument("--kind", choices=["EXP", "SETUP", "DEC", "DATA"], default="EXP")
    p_plan.add_argument("--entry-id")
    p_plan.add_argument("--title", required=True)
    p_plan.add_argument("--date")
    p_plan.add_argument("--purpose", required=True)
    p_plan.add_argument("--hypothesis")
    p_plan.add_argument("--model")
    p_plan.add_argument("--dataset")
    p_plan.add_argument("--conditions")
    p_plan.add_argument("--parameters")
    p_plan.add_argument("--command-text")
    p_plan.add_argument("--outputs")
    p_plan.set_defaults(func=cmd_plan)

    p_complete = sub.add_parser("complete")
    p_complete.add_argument("--entry-id", required=True)
    p_complete.add_argument("--status", choices=["success", "failed", "interrupted", "completed"], required=True)
    p_complete.add_argument("--outputs")
    p_complete.add_argument("--runtime")
    p_complete.add_argument("--resources")
    p_complete.add_argument("--errors")
    p_complete.add_argument("--summary")
    p_complete.add_argument("--deviations")
    p_complete.add_argument("--next-decision")
    p_complete.set_defaults(func=cmd_complete)

    p_run = sub.add_parser("run")
    p_run.add_argument("--entry-id")
    p_run.add_argument("--title", required=True)
    p_run.add_argument("--purpose", required=True)
    p_run.add_argument("--hypothesis")
    p_run.add_argument("--model")
    p_run.add_argument("--dataset")
    p_run.add_argument("--conditions")
    p_run.add_argument("--parameters")
    p_run.add_argument("--outputs")
    p_run.add_argument("--resources")
    p_run.add_argument("--summary")
    p_run.add_argument("--deviations")
    p_run.add_argument("--next-decision")
    p_run.add_argument("command", nargs=argparse.REMAINDER)
    p_run.set_defaults(func=cmd_run)

    p_audit = sub.add_parser("audit")
    p_audit.add_argument("--strict", action="store_true")
    p_audit.set_defaults(func=cmd_audit)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
