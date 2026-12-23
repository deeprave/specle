"""Read-only status reporting for a Specle workspace."""

import json
from datetime import datetime
from pathlib import Path

import anyio
from dateutil.parser import parse

from specle.change_record import MISSING_PAUSE_REF, ChangeRecord
from specle.change_state import (
    ChangeStateError,
    read_active_sidecars,
    refresh_record,
)
from specle.lifecycle import (
    Lifecycle,
    load_lifecycle_skills,
    pause_marker_report,
    validate_runtime_records,
)
from specle.paths import SpeclePaths


def _text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return "".join(char if char.isprintable() else " " for char in value)


def _short(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


async def _git(target: Path, *args: str) -> bytes | None:
    try:
        result = await anyio.run_process(
            ["git", "--no-optional-locks", "-C", str(target), *args], check=False
        )
    except OSError:
        return None
    return result.stdout if result.returncode == 0 else None


async def report_status(
    target: Path,
    *,
    markdown: bool = False,
    sections: set[str] | None = None,
    all_sections: bool = False,
    verbose: bool = False,
) -> None:
    """Display current work, local sidecars, Git state and optional context."""
    runtime_diagnostics = await validate_runtime_records(
        target, await load_lifecycle_skills(target)
    )
    snapshot = await ChangeRecord.snapshot(target)
    lifecycle = await Lifecycle.load(target)
    _, names, diagnostics = await read_active_sidecars(target, snapshot)
    records = {record.name: record for record in (*snapshot.active, *snapshot.archived)}
    try:
        selected = _text(
            (await (anyio.Path(SpeclePaths(target).current_change)).read_text()).strip()
        )
    except FileNotFoundError:
        selected = ""
    print("### Current change\n" if markdown else "Current change")
    if not selected:
        print("No change in progress")
    elif selected not in records:
        print(selected)
    else:
        try:
            record = await refresh_record(records[selected])
        except ChangeStateError as error:
            raise SystemExit(str(error)) from error
        action = await record.next_action(lifecycle)
        print(f"`{record.name}`  " if markdown else record.name)
        print(
            f"kind: {_text(((await record.status())[0] or {}).get('kind'))} | status: {_text(((await record.status())[0] or {}).get('status'))} | next: {action or '—'}"
            + ("  " if markdown else "")
        )
        await _dates((await record.status())[0] or {}, markdown=markdown)
    suspended = []
    pause_marker_diagnostics = []
    for record in snapshot.active:
        marker_state = await pause_marker_report(record, runtime_diagnostics)
        if marker_state.suspended:
            suspended.append(record)
        elif marker_state.diagnostic is not None:
            pause_marker_diagnostics.append(marker_state.diagnostic)
    lost_ref_issues = [
        issue
        for issue in snapshot.active_issues
        if issue.diagnostic == MISSING_PAUSE_REF
    ]
    if suspended or lost_ref_issues:
        print("\n### Suspended changes\n" if markdown else "\nSuspended changes")
    for record in suspended:
        print(
            f"`{record.name}`  " if markdown else record.name,
        )
        print("status: suspended | next: activate" + ("  " if markdown else ""))
    for issue in lost_ref_issues:
        print(_text(issue.name))
        print("status: suspended | next: activate")
        print(MISSING_PAUSE_REF)
    for diagnostic in pause_marker_diagnostics:
        print(f"Pause marker diagnostic: {_text(diagnostic)}")
    if names or diagnostics:
        print("\n### Sidecars\n" if markdown else "\nSidecars")
    for name in names:
        try:
            record = await refresh_record(records[name])
        except ChangeStateError as error:
            raise SystemExit(str(error)) from error
        action = await record.next_action(lifecycle)
        print(f"`{name}`  " if markdown else name)
        print(
            f"kind: {_text(((await record.status())[0] or {}).get('kind'))} | status: {_text(((await record.status())[0] or {}).get('status'))} | next: {action or '—'}"
            + ("  " if markdown else "")
        )
        await _dates((await record.status())[0] or {}, markdown=markdown)
    for diagnostic in diagnostics:
        print(_text(diagnostic))
    print("\n### Worktree\n" if markdown else "\nWorktree")
    branch = await _git(target, "symbolic-ref", "--quiet", "--short", "HEAD")
    if branch is None:
        head = await _git(target, "rev-parse", "--verify", "HEAD")
        print("Branch: detached HEAD" if head else "Branch: unavailable")
    else:
        print(
            f"Branch: {_text(branch.decode(errors='replace').strip())}"
            + ("  " if markdown else "")
        )
    raw = await _git(target, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    if raw is None:
        print("Worktree status: unavailable")
    elif not raw:
        print("Clean")
    else:
        counts = dict.fromkeys(
            (
                "modified",
                "added",
                "deleted",
                "renamed",
                "untracked",
                "conflicted",
                "type-changed",
            ),
            0,
        )
        entries = iter(raw.split(b"\0"))
        for entry in entries:
            if not entry:
                continue
            code = entry[:2]
            if code == b"??":
                counts["untracked"] += 1
                continue
            if code in {b"DD", b"AU", b"UD", b"UA", b"DU", b"AA", b"UU"}:
                counts["conflicted"] += 1
                continue
            for marker, label in (
                (b"M", "modified"),
                (b"A", "added"),
                (b"D", "deleted"),
                (b"R", "renamed"),
                (b"T", "type-changed"),
            ):
                if marker in code:
                    counts[label] += 1
            if b"R" in code or b"C" in code:
                next(entries, None)
        print(" | ".join(f"{key}: {value}" for key, value in counts.items()))
    if sections or all_sections:
        await _context(
            target,
            markdown=markdown,
            sections=sections or set(),
            all_sections=all_sections,
            verbose=verbose,
        )


async def _dates(status: dict[str, object], *, markdown: bool) -> None:
    dates = []
    for field in ("created", "activated", "updated", "archived", "cancelled"):
        value = status.get(f"{field}_at")
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            try:
                date = datetime.fromtimestamp(value).astimezone().date().isoformat()
            except (OverflowError, OSError, ValueError):
                continue
            dates.append(f"{field}: {date}")
    if dates:
        print(" | ".join(dates) + ("  " if markdown else ""))


def _date(value: object) -> str:
    text = _text(value)
    if not text:
        return text
    try:
        return parse(text).date().isoformat()
    except (ValueError, OverflowError):
        return text


async def read_context(target: Path) -> dict[str, object]:
    """Read optional context for discovery of section names."""
    try:
        data = json.loads(
            await (anyio.Path((await SpeclePaths.resolve(target)).context)).read_text()
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


async def _context(
    target: Path,
    *,
    markdown: bool,
    sections: set[str],
    all_sections: bool,
    verbose: bool,
) -> None:
    try:
        data = json.loads(
            await (anyio.Path((await SpeclePaths.resolve(target)).context)).read_text()
        )
    except FileNotFoundError:
        return
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        print("\nContext: unavailable")
        return
    if not isinstance(data, dict):
        return
    keys = [key for key in ("milestones", "todos") if key in data]
    keys.extend(key for key in data if key not in {"milestones", "todos"})
    for key in keys:
        if key.startswith("$") or (not all_sections and key not in sections):
            continue
        entries = data[key]
        heading = _short(_text(key), 78)
        print(f"\n### {heading.capitalize()}\n" if markdown else f"\n{heading}")
        if not isinstance(entries, list):
            print(
                entries
                if isinstance(entries, str)
                else json.dumps(entries, ensure_ascii=False, indent=2)
            )
            continue
        previous_date = None
        previous_name = None
        for entry in entries:
            if not isinstance(entry, dict) or not any(
                field in entry
                for field in ("subject", "change", "detail", "date_added")
            ):
                print(json.dumps(entry, ensure_ascii=False, indent=2))
                previous_date = previous_name = None
                continue
            date = _date(entry.get("date_added"))
            name = _text(entry.get("change" if key == "milestones" else "subject"))
            subject = _text(entry.get("subject")) if key == "milestones" else ""
            if date != previous_date:
                if date:
                    print(
                        ("\n" if previous_date is not None else "") + f"**{date}**\n"
                        if markdown
                        else date
                    )
                previous_date = date
                previous_name = None
            if name and name != previous_name:
                if markdown:
                    label = f"`{name}`" if key == "milestones" else name
                    print(f"- {label}")
                else:
                    print(f"  {_short(name, 77)}")
            if subject:
                prefix = (
                    ("  - " if name else "- ")
                    if markdown
                    else ("    " if name else "  ")
                )
                print(prefix + _short(subject, 79 - len(prefix)))
            if verbose:
                prefix = (
                    ("  - " if name else "- ")
                    if markdown
                    else ("    " if name else "  ")
                )
                displayed = {"date_added", "subject"}
                if key == "milestones":
                    displayed.add("change")
                for field, value in entry.items():
                    if field not in displayed:
                        rendered = (
                            value
                            if isinstance(value, str)
                            else json.dumps(value, ensure_ascii=False)
                        )
                        print(f"{prefix}{field}: {rendered}")
            previous_name = name
