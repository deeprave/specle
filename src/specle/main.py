"""Command-line entry point for Specle."""

from __future__ import annotations

import argparse
import csv
import errno
import json
import math
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, datetime
from importlib.resources import as_file
from io import StringIO
from pathlib import Path
from typing import cast

import anyio
from strictyaml.ruamel import YAML

from specle import __version__
from specle.change_locks import (
    ChangeLockError,
    parse_duration,
    start_holder,
    unlock_holder,
)
from specle.change_record import (
    MISSING_PAUSE_REF,
    ArtifactState,
    is_change_name,
)
from specle.change_state import (
    ChangeIssue,
    ChangeRecord,
    ChangeStateError,
    read_active_sidecars,
    read_active_sidecars_in_order,
    read_change_state,
    resolve_optional_spec,
)
from specle.file_reading import read_regular_text
from specle.file_writing import replace_text
from specle.inventory import (
    DistributionInventory,
    SkillInstallationError,
    SkillMetadataError,
    _apply_staged_changes,
    _temporary_sibling,
    build_skill_index,
    compare_managed_inventories,
    initialise_distribution,
    packaged_distribution_root,
    scan_managed_inventory,
    update_distribution,
)
from specle.lifecycle import (
    Lifecycle,
    LifecycleDiagnostic,
    load_lifecycle_skills,
    pause_marker_report,
    read_runtime_snapshot,
    validate_runtime_records,
)
from specle.markdown import table
from specle.migration_v1 import (
    guidance_plan,
    guidance_to_retire,
    install_claude_link,
    install_guidance,
    pending_records,
)
from specle.paths import (
    ArtifactName,
    CollectionName,
    ControlDirectoryError,
    SpeclePaths,
)
from specle.reconcile import (
    ReconcileError,
    analyse,
    collisions,
    identity,
    keep_active,
    keep_archive,
    rename_active,
    repair_archive_names,
    repair_name,
    repair_status,
    usable_status,
)
from specle.schema_registry import (
    SchemaRegistryError,
    export_schemas,
    validate_instance,
)
from specle.session_registry import (
    SessionRegistryError,
    list_sessions,
    register_session,
    remove_session,
)
from specle.state_enums import (
    SELECTED_CHANGE_KINDS,
    SIDECAR_KINDS,
    ChangeReportAction,
    ChangeReportStatus,
    ChangeStatus,
    ManagedSkill,
)
from specle.status_report import read_context, report_status
from specle.update_models import UpdatePlan


def build_parser() -> argparse.ArgumentParser:
    """Build the synchronous command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="specle",
        description="Manage Specle agent skills.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--version", "-v", action="version", version=f"%(prog)s {__version__}"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("paths", help="Show shared and worktree-local record paths.")
    lock = commands.add_parser(
        "lock", help="Acquire short-term change operation locks."
    )
    lock.add_argument(
        "--timeout", default="30s", help="Acquisition and hold duration in seconds."
    )
    for collection in ("changes", "archive", "capability", "context"):
        lock.add_argument(
            f"--{collection}",
            action="store_true",
            help=f"Lock the {collection} collection exclusively.",
        )
    lock.add_argument("names", nargs="*", help="Changes to lock.")
    unlock = commands.add_parser(
        "unlock", help="Release a change operation lock holder."
    )
    unlock.add_argument("pid", type=int, help="Lock holder PID.")
    initialise = commands.add_parser(
        "init", help="Initialise the shared Specle distribution at a target directory."
    )
    initialise.add_argument(
        "target_directory",
        help="Existing directory that will contain the .agents distribution.",
    )
    initialise.add_argument(
        "--force",
        action="store_true",
        help="Replace existing distribution-managed destinations.",
    )
    update = commands.add_parser(
        "update", help="Update a Specle deployment from the packaged blueprints."
    )
    update.add_argument(
        "target_directory", help="Existing directory containing the Specle deployment."
    )
    status = commands.add_parser(
        "status",
        help="Report current change and worktree status.",
        allow_abbrev=False,
        epilog="Select context sections directly using --<key>, for example --todos.",
    )
    status.add_argument(
        "--markdown", action="store_true", help="Render Markdown source."
    )
    status.add_argument(
        "--all", action="store_true", help="Display all context sections."
    )
    status.add_argument(
        "--verbose", action="store_true", help="Include context entry details."
    )
    change_parser = commands.add_parser(
        "change",
        help="Display current change context or an artifact.",
    )
    artifacts = change_parser.add_mutually_exclusive_group()
    for option in (
        "story",
        "requirements",
        "acceptance",
        "design",
        "capabilities",
        "tasks",
        "status",
    ):
        artifacts.add_argument(
            f"--{option}", dest="artifact", action="store_const", const=option
        )
    artifacts.add_argument(
        "--list", dest="artifact", action="store_const", const="list"
    )
    change_parser.add_argument(
        "name", nargs="?", help="Change name when selecting an artifact."
    )
    capability = commands.add_parser(
        "capability", help="List capability records or display one record."
    )
    capability.add_argument("name", nargs="?", help="Capability name to display.")
    list_parser = commands.add_parser("list", help="List active or archived changes.")
    list_parser.add_argument(
        "--archive", action="store_true", help="List archived changes instead."
    )
    formats = list_parser.add_mutually_exclusive_group()
    formats.add_argument(
        "--json", action="store_true", help="Render machine-readable JSON."
    )
    formats.add_argument("--csv", action="store_true", help="Render CSV output.")
    formats.add_argument(
        "--markdown", action="store_true", help="Render Markdown source."
    )
    list_parser.add_argument(
        "--pretty", action="store_true", help="Indent JSON output with two spaces."
    )
    reconcile = commands.add_parser(
        "reconcile", help="Analyse duplicate change identities."
    )
    reconcile.add_argument("operation", choices=("list", "diagnose"))
    reconcile.add_argument("name", nargs="?", help="Change name to reconcile.")
    remedy = reconcile.add_mutually_exclusive_group()
    remedy.add_argument(
        "--keep-archive",
        action="store_true",
        help="Keep the archive and remove the active copy.",
    )
    remedy.add_argument(
        "--keep-active",
        action="store_true",
        help="Keep the active copy and remove the archive.",
    )
    remedy.add_argument(
        "--rename-active",
        metavar="NAME",
        help="Rename the active change and its references.",
    )
    remedy.add_argument(
        "--repair",
        nargs="?",
        const=True,
        metavar="NAME",
        help="Repair status or name; optionally supply a valid replacement name.",
    )
    registry = commands.add_parser("session", help="Manage local session associations.")
    registry_commands = registry.add_subparsers(dest="registry_command", required=True)
    registry_commands.add_parser("list", help="List recorded session associations.")
    register = registry_commands.add_parser(
        "register", help="Record a session association."
    )
    register.add_argument("--change", dest="spec", required=True)
    for field in ("branch", "worktree", "client", "state"):
        register.add_argument(f"--{field}", required=True)
    register.add_argument("--session-id")
    register.add_argument("--host-id")
    remove = registry_commands.add_parser(
        "remove", help="Remove a recorded association."
    )
    remove.add_argument("--worktree", required=True)
    remove.add_argument("--revision", required=True)
    update.add_argument(
        "--dry-run", action="store_true", help="Report the update plan without writing."
    )
    update.add_argument(
        "--yes",
        action="store_true",
        help="Apply every confirmation-required action in the displayed update plan.",
    )
    update.add_argument(
        "--force",
        action="store_true",
        help="Replace all managed content, including locally modified resources.",
    )
    validate = commands.add_parser(
        "validate",
        help="Validate a Specle target or packaged blueprints.",
    )
    validate.add_argument(
        "target_directory",
        nargs="?",
        help="Existing directory containing the Specle runtime to validate.",
    )
    index = commands.add_parser(
        "index", help="Regenerate an installed Specle skill index."
    )
    index.add_argument("target_directory", help="Existing deployment directory.")
    index.add_argument(
        "--force", action="store_true", help="Regenerate despite lifecycle diagnostics."
    )
    validate.add_argument(
        "--blueprint",
        action="store_true",
        help="Validate the packaged blueprint inventory instead of an installed target.",
    )
    validate.add_argument(
        "--verbose",
        action="store_true",
        help="Report each completed validation area and its summary count.",
    )
    schemas = commands.add_parser(
        "schemas", help="Manage the packaged Specle JSON Schema resources."
    )
    schema_commands = schemas.add_subparsers(dest="schemas_command", required=True)
    export = schema_commands.add_parser(
        "export", help="Export all packaged schemas to a destination directory."
    )
    export.add_argument(
        "destination", help="Directory to create or replace with schemas."
    )
    export.add_argument(
        "--force",
        action="store_true",
        help="Replace an existing schema destination after staging a complete export.",
    )
    return parser


async def main(args: list[str] | None = None) -> None:
    """Run the asynchronous Specle command-line application."""
    if args is None:
        args = sys.argv[1:]
    parser = build_parser()
    parsed, unknown = parser.parse_known_args(args)
    sections: set[str] = set()
    if parsed.command == "status" and unknown:
        context = await read_context(Path.cwd())
        for option in unknown:
            key = option[2:] if option.startswith("--") else ""
            if not key or key not in context or key.startswith("$"):
                parser.error(f"unrecognized arguments: {option}")
            sections.add(key)
    elif unknown:
        parser.error(f"unrecognized arguments: {' '.join(unknown)}")

    if parsed.command == "paths":
        paths = await SpeclePaths.resolve(Path.cwd())
        print(
            json.dumps(
                {
                    "control": str(paths.root),
                    "changes": str(paths.changes),
                    "archive": str(paths.archive),
                    "capability": str(paths.capability),
                    "sessions": str(paths.root / "sessions"),
                    "context": str(paths.context),
                    "current_change": str(paths.current_change),
                    "current_sidecars": str(paths.current_sidecars),
                }
            )
        )
        return

    if parsed.command in {"lock", "unlock"}:
        try:
            if parsed.command == "lock":
                print(
                    await start_holder(
                        Path.cwd(),
                        parsed.names,
                        parse_duration(parsed.timeout),
                        [
                            name
                            for name in (
                                "changes",
                                "archive",
                                "capability",
                                "context",
                            )
                            if getattr(parsed, name)
                        ],
                    )
                )
            else:
                unlock_holder(parsed.pid)
        except (ChangeLockError, OSError) as error:
            raise SystemExit(str(error)) from error
        return

    if parsed.command == "status":
        await _preflight_project(Path.cwd())
        await report_status(
            Path.cwd(),
            markdown=parsed.markdown,
            sections=sections,
            all_sections=parsed.all,
            verbose=parsed.verbose,
        )
        return

    if parsed.command == "session":
        try:
            if parsed.registry_command == "list":
                print(json.dumps({"sessions": await list_sessions(Path.cwd())}))
            elif parsed.registry_command == "register":
                entry = {
                    key: getattr(parsed, key)
                    for key in ("spec", "branch", "worktree", "client", "state")
                }
                if parsed.session_id is not None:
                    entry["session_id"] = parsed.session_id
                if parsed.host_id is not None:
                    entry["host_id"] = parsed.host_id
                await register_session(Path.cwd(), entry)
            else:
                await remove_session(Path.cwd(), parsed.worktree, parsed.revision)
        except (SessionRegistryError, OSError) as error:
            raise SystemExit(str(error)) from error
        return

    if parsed.command in {
        "change",
        "list",
        "reconcile",
        "init",
        "update",
        "index",
    } or (
        parsed.command == "validate"
        and not parsed.blueprint
        and parsed.target_directory
    ):
        target = (
            Path.cwd()
            if parsed.command in {"change", "list", "reconcile"}
            else Path(parsed.target_directory)
        )
        await _preflight_project(target)

    if parsed.command == "reconcile":
        try:
            issues = await collisions(Path.cwd())
            if parsed.operation == "list":
                if (
                    parsed.name
                    or parsed.keep_archive
                    or parsed.keep_active
                    or parsed.rename_active
                    or parsed.repair
                ):
                    raise ReconcileError(
                        "list does not accept a change name or repair action"
                    )
                for issue in issues:
                    print(
                        f"{issue['name']}: "
                        + ", ".join(
                            f"{copy['location']}/{copy['name']}"
                            for copy in issue["copies"]
                        )
                    )
                    if issue["invalid_names"]:
                        print("  invalid name: " + ", ".join(issue["invalid_names"]))
                if not issues:
                    print("No collisions or invalid names.")
                return
            if not parsed.name:
                if len(issues) != 1:
                    raise ReconcileError(
                        "change name required unless exactly one issue exists"
                    )
                if (
                    parsed.rename_active
                    and sum(
                        copy["location"] == "active" for copy in issues[0]["copies"]
                    )
                    > 1
                ):
                    raise ReconcileError(
                        "explicit exact active change name required for multiple active copies"
                    )
                parsed.name = issues[0]["name"]
            issue = next(
                (
                    item
                    for item in issues
                    if identity(item["name"]) == identity(parsed.name)
                ),
                None,
            )
            if (
                parsed.keep_archive
                or parsed.keep_active
                or parsed.rename_active
                or parsed.repair
            ):
                if parsed.keep_archive:
                    removed = await keep_archive(Path.cwd(), parsed.name)
                    print(
                        json.dumps(
                            {
                                "name": parsed.name,
                                "outcome": "archive-retained",
                                "removed_unique_files": removed,
                            }
                        )
                    )
                elif parsed.keep_active:
                    removed = await keep_active(Path.cwd(), parsed.name)
                    print(
                        json.dumps(
                            {
                                "name": parsed.name,
                                "outcome": "active-retained",
                                "removed_unique_files": removed,
                            }
                        )
                    )
                elif parsed.repair:
                    if issue is None:
                        raise ReconcileError("no collision or invalid name found")
                    if len(issue["copies"]) == 1 and issue["invalid_names"]:
                        for message in await repair_name(
                            Path.cwd(),
                            parsed.name,
                            parsed.repair if isinstance(parsed.repair, str) else None,
                        ):
                            print(message)
                    elif len(issue["copies"]) == 2 and {
                        copy["location"] for copy in issue["copies"]
                    } == {"active", "archive"}:
                        report = await analyse(Path.cwd(), parsed.name)
                        active_status, archive_status = (
                            report["active"]["status"],
                            report["archive"]["status"],
                        )
                        if usable_status(active_status) != usable_status(
                            archive_status
                        ):
                            source = await repair_status(Path.cwd(), parsed.name)
                            print(
                                json.dumps(
                                    {
                                        "name": parsed.name,
                                        "outcome": "status-repaired",
                                        "source": source,
                                    }
                                )
                            )
                        elif not usable_status(active_status):
                            print(
                                "Both statuses are unusable; no status repair is possible."
                            )
                        else:
                            print(
                                "Both statuses are usable; no status repair is needed."
                            )
                        if issue["invalid_names"]:
                            print(
                                "Resolve the duplicate before repairing its uppercase name."
                            )
                    else:
                        raise ReconcileError("resolve multiple copies before repair")
                else:
                    warnings = await rename_active(
                        Path.cwd(),
                        parsed.name,
                        parsed.rename_active,
                    )
                    print(
                        json.dumps(
                            {
                                "name": parsed.name,
                                "outcome": "active-renamed",
                                "new_name": parsed.rename_active,
                                "diagnostics": warnings,
                            }
                        )
                    )
                if parsed.keep_active or parsed.keep_archive:
                    survivor_issues = await collisions(Path.cwd())
                    if any(
                        identity(item["name"]) == identity(parsed.name)
                        and len(item["copies"]) == 1
                        and item["copies"][0]["location"] == "active"
                        and item["invalid_names"]
                        for item in survivor_issues
                    ):
                        for message in await repair_name(Path.cwd(), parsed.name):
                            print(message)
                for message in await repair_archive_names(Path.cwd()):
                    print(message)
            else:
                report = await analyse(Path.cwd(), parsed.name)
                if issue and issue["invalid_names"]:
                    if any(
                        copy["location"] == "active"
                        and copy["name"] in issue["invalid_names"]
                        for copy in issue["copies"]
                    ):
                        if len(issue["copies"]) == 1:
                            report["recommendation"] = "repair"
                        report.setdefault("diagnostics", []).append(
                            "invalid active change names require repair"
                        )
                    if any(
                        copy["location"] == "archive"
                        and copy["name"] in issue["invalid_names"]
                        for copy in issue["copies"]
                    ):
                        report.setdefault("diagnostics", []).append(
                            "invalid archive names require repair after resolving duplicates"
                        )
                print(f"{report['name']}: {report['classification']}")
                print(f"Recommended action: {report['recommendation']}")
                if report.get("reason"):
                    print(f"Reason: {report['reason']}")
                if comparison := report.get("comparison"):
                    left_label, right_label = comparison["left"], comparison["right"]
                    print(f"Left: {left_label} ({report[left_label]['path']})")
                    print(f"Right: {right_label} ({report[right_label]['path']})")
                    print("artifact | compared")
                    for artifact in comparison["artifacts"]:
                        print(
                            f"{_safe_report_name(artifact['artifact'])} | {artifact['outcome']}"
                        )
                for copy in report.get("active_copies", []):
                    print(f"active: {copy['path']}")
                for copy in report.get("archive_copies", []):
                    print(f"archive: {copy}")
                for key in ("active_only", "archive_only"):
                    value = report.get("artifacts", {}).get(key, [])
                    recommendation = report["recommendation"]
                    if value and (
                        recommendation not in {"keep-active", "keep-archive"}
                        or (recommendation == "keep-active" and key == "archive_only")
                        or (recommendation == "keep-archive" and key == "active_only")
                    ):
                        print(
                            f"Unique {key.replace('_only', '')} files: {', '.join(value)}"
                        )
                for key in ("diagnostics", "copies"):
                    if report.get(key):
                        print(f"{key}: {json.dumps(report[key])}")
        except (ReconcileError, OSError) as error:
            raise SystemExit(str(error)) from error
        return

    if parsed.command == "change":
        if parsed.artifact is None:
            if parsed.name is None:
                await _show_current_context(Path.cwd())
            else:
                await _show_artifact(
                    Path.cwd(),
                    parsed.name,
                    "story",
                )
        elif parsed.artifact == "list":
            await _show_artifact_list(Path.cwd(), parsed.name)
        else:
            await _show_artifact(Path.cwd(), parsed.name, parsed.artifact)
        return

    if parsed.command == "capability":
        await _show_capability(Path.cwd(), parsed.name)
        return

    if parsed.command == "list":
        if parsed.pretty and not parsed.json:
            parser.error("list --pretty requires --json")
        await _report_changes(
            Path.cwd(),
            archived=parsed.archive,
            as_json=parsed.json,
            as_csv=parsed.csv,
            as_markdown=parsed.markdown,
            pretty=parsed.pretty,
        )
        return

    if parsed.command == "index":
        target = Path(
            await (await anyio.Path(parsed.target_directory).expanduser()).resolve()
        )
        try:
            await _regenerate_index(target, force=parsed.force)
        except (OSError, SkillMetadataError) as error:
            raise SystemExit(str(error)) from error
        print(target / ".agents" / "skills" / ManagedSkill.SPECLE / "index.json")
        return

    if parsed.command == "validate":
        if parsed.blueprint == (parsed.target_directory is not None):
            parser.error(
                "validate requires exactly one of TARGET_DIRECTORY or --blueprint"
            )
        if parsed.blueprint:
            try:
                with as_file(await packaged_distribution_root()) as source_root:
                    inventory = await scan_managed_inventory(source_root, packaged=True)
                    skills = tuple(record.metadata for record in inventory.skills)
                    diagnostics = list(inventory.lifecycle.diagnostics)
                    diagnostics.extend(
                        _diagnostic(message)
                        for message in inventory.package_diagnostics
                    )
                    index = build_skill_index(skills)
                    diagnostics.extend(
                        _diagnostic(f"unmanaged package skill: {path}")
                        for path in inventory.unmanaged_skill_files
                    )
            except SkillMetadataError as error:
                print(_diagnostic(str(error)).message)
                raise SystemExit(1) from error
            try:
                await validate_instance(index)
            except SchemaRegistryError as error:
                diagnostics.append(
                    _diagnostic(f"invalid generated skill index: {error}")
                )
            if diagnostics:
                for diagnostic in diagnostics:
                    print(diagnostic.message)
                raise SystemExit(1)
            if parsed.verbose:
                _report_validation_summary(inventory, index_path=None)
                print("validated mode: blueprint")
            print("validated blueprint")
            return
        await _validate_installed_target(
            Path(parsed.target_directory), verbose=parsed.verbose
        )
        return

    if parsed.command == "update":
        target = Path(
            await (await anyio.Path(parsed.target_directory).expanduser()).resolve()
        )
        if parsed.dry_run:
            paths = await SpeclePaths.resolve(target)
            await _check_update_selectors(paths)
            migration_pending = bool(await pending_records(paths.root))
        else:
            async with _update_guard(target):
                paths = await SpeclePaths.resolve(target)
                migration_pending = bool(await pending_records(paths.root))
        try:
            with as_file(await packaged_distribution_root()) as source_root:
                blueprint = await scan_managed_inventory(source_root, packaged=True)
                if blueprint.package_diagnostics:
                    raise SkillMetadataError(blueprint.package_diagnostics[0])
                if blueprint.lifecycle.diagnostics:
                    raise SkillMetadataError(blueprint.lifecycle.diagnostics[0].message)
                installed = await scan_managed_inventory(
                    target / ".agents",
                    validate_dependencies=False,
                    repair_workflows=parsed.force,
                    update_read=True,
                )
                guidance_installed = _has_migration_guidance(installed)
                plan = await update_distribution(
                    source_root,
                    target,
                    blueprint,
                    installed,
                    force=parsed.force,
                    dry_run=True,
                )
                if migration_pending or guidance_installed:
                    plan = _preserve_migration_guidance(plan)
                if migration_pending:
                    await guidance_plan(source_root / "migration", target)
                    if parsed.dry_run:
                        print("version 1 records require migration guidance")
                _report_update_plan(plan, force=parsed.force, dry_run=parsed.dry_run)
                if parsed.dry_run:
                    print("dry run: no changes made")
                    return
                async with _update_guard(target):
                    paths = await SpeclePaths.resolve(target)
                    migration_pending = bool(await pending_records(paths.root))
                    installed = await scan_managed_inventory(
                        target / ".agents",
                        validate_dependencies=False,
                        repair_workflows=parsed.force,
                        update_read=True,
                    )
                    guidance_installed = _has_migration_guidance(installed)
                    updated_plan = await update_distribution(
                        source_root,
                        target,
                        blueprint,
                        installed,
                        force=parsed.force,
                        dry_run=True,
                    )
                    if migration_pending or guidance_installed:
                        updated_plan = _preserve_migration_guidance(updated_plan)
                    if migration_pending:
                        await guidance_plan(source_root / "migration", target)
                    if updated_plan != plan:
                        print("deployment changed; using the reread update plan")
                        _report_update_plan(updated_plan, force=parsed.force)
                    plan = updated_plan
                    result = await update_distribution(
                        source_root,
                        target,
                        blueprint,
                        installed,
                        plan=plan,
                        force=parsed.force,
                        approve_conflicts=parsed.yes,
                        preserve_migration=migration_pending or guidance_installed,
                    )
                    if result.converged:
                        paths = await SpeclePaths.resolve(target)
                        migration_pending = bool(await pending_records(paths.root))
                        if migration_pending:
                            await install_guidance(source_root / "migration", target)
                            await install_claude_link(target)
                            await _regenerate_index(target, force=False)
        except (SkillInstallationError, SkillMetadataError, ValueError) as error:
            raise SystemExit(str(error)) from error
        if not result.converged:
            if any(action.force_only for action in result.declined):
                print(
                    "update requires --force to replace a newer installed version; no changes made"
                )
            else:
                print(
                    "update requires --yes to apply every confirmation-required action; no changes made"
                )
            raise SystemExit(1)
        applied_actions = parsed.force or bool(result.actions)
        if applied_actions or migration_pending or guidance_installed:
            await _validate_installed_target(target, allow_pending=migration_pending)
        if migration_pending:
            print("version 1 records require migration; use migrate-from-v1")
        if parsed.force or any(
            action.action in {"add", "upgrade", "remove", "replace-skill"}
            for action in plan.actions
        ):
            print("updated deployment")
        return

    if parsed.command == "schemas":
        try:
            destination = await export_schemas(
                Path(parsed.destination), force=parsed.force
            )
        except SchemaRegistryError as error:
            raise SystemExit(str(error)) from error
        print(destination)
        return

    try:
        with as_file(await packaged_distribution_root()) as source_root:
            installed = await initialise_distribution(
                source_root,
                Path(parsed.target_directory),
                force=parsed.force,
                packaged=True,
            )
    except (SkillInstallationError, SkillMetadataError) as error:
        raise SystemExit(str(error)) from error

    for path in installed:
        print(path)


def _diagnostic(message: str) -> LifecycleDiagnostic:
    return LifecycleDiagnostic("invalid-index", message)


async def _show_current_context(target: Path, name: str | None = None) -> None:
    """Display the selected change and registered sidecars without mutation."""
    snapshot = await read_change_state(target, tolerant_archive_dates=True)
    _, sidecars, issues = await read_active_sidecars_in_order(target, snapshot)
    if name is None:
        selected = snapshot.selected_name
    else:
        try:
            selected = (await resolve_optional_spec(target, name)).name
        except ChangeStateError as error:
            raise SystemExit(str(error)) from error
    print(selected or "-")
    for index, sidecar_name in enumerate(sidecars):
        branch = "└" if index == len(sidecars) - 1 else "├"
        print(f"  {branch} {sidecar_name}")
    for issue in (*snapshot.diagnostics, *issues):
        print(f"diagnostic: {issue}")


async def _show_capability(target: Path, name: str | None) -> None:
    """List capability records or display one validated record."""
    capability_directory = anyio.Path((await SpeclePaths.resolve(target)).capability)
    if name is None:
        try:
            entries = [
                entry
                async for entry in capability_directory.iterdir()
                if entry.suffix == ".md"
                and is_change_name(entry.stem)
                and await entry.is_file()
            ]
        except FileNotFoundError:
            return
        except OSError as error:
            raise SystemExit(f"cannot list capabilities: {error}") from error
        for entry in sorted(entries, key=lambda entry: entry.name):
            print(entry.stem)
        return
    if not is_change_name(name):
        raise SystemExit("a valid capability name is required")
    path = capability_directory / f"{name}.md"
    try:
        contents = await read_regular_text(path)
    except FileNotFoundError as error:
        raise SystemExit(f"capability not found: {name}") from error
    except (OSError, UnicodeDecodeError) as error:
        raise SystemExit(f"cannot read capability {name}: {error}") from error
    print(contents, end="")


async def _show_artifact(target: Path, name: str | None, artifact: str) -> None:
    """Display an explicit change artifact without modifying it."""
    try:
        record = await resolve_optional_spec(target, name)
    except ChangeStateError as error:
        raise SystemExit(str(error)) from error
    if artifact == "status":
        diagnostics = await validate_runtime_records(
            target, await load_lifecycle_skills(target)
        )
        record = await resolve_optional_spec(target, name)
        status, diagnostic = await record.status()
        if status is None:
            if diagnostic == MISSING_PAUSE_REF and not record.archived:
                marker, _ = await record.pause_marker()
                yaml = YAML(typ="safe")
                yaml.version = (1, 1)
                output = StringIO()
                yaml.dump(
                    {
                        "suspension": "suspended",
                        "lifecycle_status": (marker or {}).get("lifecycle_status"),
                        "next_action": "activate",
                        "pause_marker_diagnostic": MISSING_PAUSE_REF,
                    },
                    output,
                )
                print(output.getvalue(), end="")
                return
            raise SystemExit(diagnostic or "missing or invalid status")
        output_status = json.loads(json.dumps(status))
        marker_state = await pause_marker_report(record, diagnostics)
        if marker_state.suspended:
            output_status["suspension"] = "suspended"
            output_status["next_action"] = ManagedSkill.ACTIVATE.value
        elif marker_state.diagnostic is not None:
            output_status["pause_marker_diagnostic"] = marker_state.diagnostic
        yaml = YAML(typ="safe")
        yaml.version = (1, 1)
        output = StringIO()
        yaml.dump(output_status, output)
        print(output.getvalue(), end="")
        return
    artifact_name = {
        "story": ArtifactName.STORY,
        "requirements": ArtifactName.REQUIREMENTS,
        "acceptance": ArtifactName.ACCEPTANCE,
        "design": ArtifactName.DESIGN,
        "capabilities": ArtifactName.CAPABILITIES,
        "tasks": ArtifactName.TASKS,
    }[artifact]
    result = await record.artifact(artifact_name)
    if result.state == ArtifactState.MISSING:
        raise SystemExit(f"{record.name} has no artifact: {artifact_name}")
    if result.state == ArtifactState.UNREADABLE:
        raise SystemExit(f"cannot read artifact {artifact_name}: {result.diagnostic}")
    print(result.content or "", end="")


async def _show_artifact_list(target: Path, name: str | None) -> None:
    """List the readable standard artifacts available for one change."""
    try:
        record = await resolve_optional_spec(target, name)
    except ChangeStateError as error:
        raise SystemExit(str(error)) from error
    filenames: list[str] = []
    for artifact in (
        ArtifactName.STORY,
        ArtifactName.REQUIREMENTS,
        ArtifactName.ACCEPTANCE,
        ArtifactName.ESTIMATE,
        ArtifactName.DESIGN,
        ArtifactName.CAPABILITIES,
        ArtifactName.TASKS,
        ArtifactName.STATUS,
    ):
        if artifact == ArtifactName.STATUS:
            if (await record.status())[0] is not None:
                filenames.append(str(artifact))
            continue
        result = await record.artifact(artifact)
        if result.state not in {ArtifactState.MISSING, ArtifactState.UNREADABLE}:
            filenames.append(str(artifact))
    print(f"{record.name} has:")
    for filename in filenames:
        print(f"  {filename}")


async def _report_changes(
    target: Path,
    *,
    archived: bool,
    as_json: bool,
    as_csv: bool,
    as_markdown: bool = False,
    pretty: bool = False,
) -> None:
    """Render one read-only deterministic view of durable change records."""
    runtime_diagnostics = await validate_runtime_records(
        target, await load_lifecycle_skills(target)
    )
    snapshot = await ChangeRecord.snapshot(
        target, tolerant_archive_dates=True, listing=True
    )
    lifecycle = await Lifecycle.load(target)
    has_registry, active_sidecars, sidecar_diagnostics = await read_active_sidecars(
        target, snapshot
    )
    for diagnostic in snapshot.diagnostics:
        if "current-change" in diagnostic and (
            "unreadable selector" in diagnostic
            or "expected one stable change name" in diagnostic
        ):
            raise SystemExit("invalid or unreadable selector")
    records = snapshot.archived if archived else snapshot.active
    issues = snapshot.archived_issues if archived else snapshot.active_issues
    known_sidecars: dict[str, object] = {}
    sidecars_by_parent: dict[str, list[str]] = {}
    for sidecar in (*snapshot.active, *snapshot.archived):
        sidecar_status = (await sidecar.status())[0] or {}
        if sidecar_status.get("kind") not in SIDECAR_KINDS:
            continue
        known_sidecars[sidecar.name] = sidecar_status["kind"]
        sidecar_relationships = sidecar_status.get("relationships", [])
        if not isinstance(sidecar_relationships, list):
            continue
        for relationship in sidecar_relationships:
            if not isinstance(relationship, dict):
                continue
            parent_name = relationship.get("change")
            if (
                isinstance(parent_name, str)
                and relationship.get("type") == "origin"
                and relationship.get("delivery") == "with-related-change"
            ):
                sidecars_by_parent.setdefault(parent_name, []).append(sidecar.name)
    rows = []
    for record in records:
        timestamp, date, diagnostic = await _report_timestamp(record, archived=archived)
        uppercase = record.name != record.name.lower()
        status = (await record.status())[0] or {}
        recorded_dependencies = status.get("dependencies", [])
        dependencies = (
            list(recorded_dependencies)
            if isinstance(recorded_dependencies, list)
            else []
        )
        if status.get("kind") in SELECTED_CHANGE_KINDS:
            relationships = status.get("relationships", [])
            for relationship in (
                relationships if isinstance(relationships, list) else []
            ):
                if not isinstance(relationship, dict):
                    continue
                name = relationship.get("change")
                if (
                    isinstance(name, str)
                    and relationship.get("delivery") == "with-related-change"
                    and relationship.get("type") == known_sidecars.get(name)
                    and _safe_report_name(name) not in dependencies
                ):
                    dependencies.append(_safe_report_name(name))
            for name in sidecars_by_parent.get(record.name, []):
                if _safe_report_name(name) not in dependencies:
                    dependencies.append(_safe_report_name(name))
            if not archived and record.name == snapshot.selected_name:
                for name in active_sidecars:
                    if name not in dependencies:
                        dependencies.append(name)
        marker_state = await pause_marker_report(record, runtime_diagnostics)
        rows.append(
            {
                "name": _safe_report_name(record.name),
                "kind": status.get("kind"),
                "status": ChangeReportStatus.INVALID
                if uppercase
                else "suspended"
                if marker_state.suspended
                else status.get("status"),
                "dependencies": dependencies,
                "timestamp": timestamp,
                "date": date,
                "next_action": ChangeReportAction.RECONCILE
                if uppercase
                else (
                    ManagedSkill.ACTIVATE.value
                    if marker_state.suspended
                    else None
                    if marker_state.present
                    else await record.next_action(lifecycle)
                ),
                "diagnostic": "uppercase change name requires reconciliation"
                if uppercase
                else (
                    _static_diagnostic(diagnostic)
                    if diagnostic
                    else marker_state.diagnostic
                ),
            }
        )
    groups: dict[str, list[tuple[str, Path]]] = {}
    for item in (
        *snapshot.active,
        *snapshot.archived,
        *snapshot.active_issues,
        *snapshot.archived_issues,
    ):
        groups.setdefault(item.name, []).append((item.name, item.directory))
    rows.extend(_issue_row(issue) for issue in issues)
    for group in groups.values():
        if len(group) < 2 or not any(
            path.parent.name == CollectionName.CHANGES for _, path in group
        ):
            continue
        names = {name for name, _ in group}
        matched = [row for row in rows if row["name"] in names]
        if not matched:
            continue
        representative = matched[0].copy()
        representative.update(
            status=ChangeReportStatus.DUPLICATE,
            next_action=ChangeReportAction.RECONCILE,
            diagnostic="duplicate locations: "
            + ", ".join(str(path) for _, path in group),
        )
        rows = [row for row in rows if row["name"] not in names]
        rows.append(representative)
    rows.sort(key=lambda row: str(row["name"]))
    include_diagnostics = any(row["diagnostic"] is not None for row in rows)
    if as_json:
        json_rows = [
            {
                key: value
                for key, value in row.items()
                if key != "date" and (key != "diagnostic" or value is not None)
            }
            for row in rows
        ]
        result: dict[str, object] = {
            "collection": "archive" if archived else "active",
            "changes": json_rows,
        }
        if has_registry:
            result["active_sidecars"] = active_sidecars
            result["sidecar_diagnostics"] = sidecar_diagnostics
        print(
            json.dumps(
                result,
                indent=2 if pretty else None,
                allow_nan=False,
            )
        )
        return
    for diagnostic in sidecar_diagnostics:
        print(diagnostic, file=sys.stderr)
    if as_csv:
        writer = csv.writer(sys.stdout, lineterminator="\r\n")
        headers = ["name", "date", "kind", "status", "dependencies", "next_action"]
        if has_registry:
            headers.append("local_active")
        if include_diagnostics:
            headers.append("diagnostic")
        writer.writerow(headers)
        for row in rows:
            values = [
                row["name"],
                row["date"] or "",
                row["kind"],
                row["status"],
                _format_dependencies(row["dependencies"], empty=""),
                row["next_action"] or "",
            ]
            if has_registry:
                values.append("yes" if row["name"] in active_sidecars else "")
            if include_diagnostics:
                values.append(row["diagnostic"] or "")
            writer.writerow(values)
        return
    if not rows and not as_markdown:
        print("no archived changes" if archived else "no active changes")
        return
    headers = ["name", "date", "kind", "status", "dependencies", "next_action"]
    if has_registry:
        headers.append("local_active")
    if include_diagnostics:
        headers.append("diagnostic")
    rendered_rows = []
    for row in rows:
        dependencies = _format_dependencies(row["dependencies"], empty="—")
        next_action = row["next_action"] or "—"
        values = [
            row["name"],
            row["date"] or "—",
            row["kind"] or "—",
            row["status"] or "—",
            dependencies,
            next_action,
        ]
        if has_registry:
            values.append("yes" if row["name"] in active_sidecars else "—")
        if include_diagnostics:
            diagnostic = row["diagnostic"]
            values.append(
                diagnostic
                if row["status"] == ChangeReportStatus.DUPLICATE
                else _static_diagnostic(diagnostic)
                if diagnostic
                else ""
            )
        rendered_rows.append(values)
    if as_markdown:
        print(await table(headers, rendered_rows))
    else:
        print("\t".join(headers))
        for values in rendered_rows:
            print("\t".join(str(value) for value in values))


def _has_migration_guidance(inventory: DistributionInventory) -> bool:
    return any(
        item.metadata.name == "migrate-from-v1" for item in inventory.skills
    ) or any(
        item.path == Path("policies/migration-from-v1.md")
        for item in inventory.resources
    )


def _preserve_migration_guidance(plan: UpdatePlan) -> UpdatePlan:
    """Keep temporary guidance in place while records still need conversion."""
    paths = {
        Path("skills/migrate-from-v1"),
        Path("policies/migration-from-v1.md"),
    }
    return replace(plan, actions=tuple(a for a in plan.actions if a.path not in paths))


@asynccontextmanager
async def _update_guard(target: Path) -> AsyncGenerator[None]:
    """Protect the target worktree's selectors while checking or updating."""
    if not await anyio.Path(target).is_dir():
        raise SystemExit(f"target directory must be an existing directory: {target}")
    paths = await SpeclePaths.resolve(target)
    await _check_update_selectors(paths)
    collection = anyio.Path(paths.changes)
    await collection.mkdir(parents=True, exist_ok=True)
    async with _operation_holder(target, ["changes"]):
        await _check_update_selectors(paths)
        yield


@asynccontextmanager
async def _operation_holder(
    target: Path, collections: list[str]
) -> AsyncGenerator[None]:
    """Hold bounded operation locks without changing runtime ignore rules."""
    try:
        pid = await start_holder(target, [], 300, collections, skip_ignores=True)
    except (ChangeLockError, OSError) as error:
        raise SystemExit(str(error)) from error
    try:
        yield
    finally:
        active_error = sys.exc_info()[0] is not None
        try:
            unlock_holder(pid)
        except ChangeLockError as error:
            if not active_error:
                raise SystemExit(str(error)) from error
            print(str(error), file=sys.stderr)


async def _check_update_selectors(paths: SpeclePaths) -> None:
    for selector in (paths.current_change, paths.current_sidecars):
        try:
            contents = await read_regular_text(anyio.Path(selector))
        except FileNotFoundError:
            continue
        except (OSError, UnicodeDecodeError) as error:
            raise SystemExit(f"cannot read {selector}: {error}") from error
        if contents.strip():
            raise SystemExit(
                f"cannot update while work is active ({selector}); "
                "complete or pause the selected work first"
            )


async def _preflight_project(target: Path) -> None:
    root = await anyio.Path(target).expanduser()
    paths = await SpeclePaths.resolve(Path(root))
    for candidate in (
        anyio.Path(paths.changes),
        anyio.Path(paths.archive),
        root / ".agents",
        root / ".agents" / "skills",
    ):
        if (
            await candidate.exists() or await candidate.is_symlink()
        ) and not await candidate.is_dir():
            raise SystemExit(f"{candidate}: expected a directory")


def _static_diagnostic(value: object) -> str:
    """Return a stable text-report cause without embedded source data."""
    message = str(value)
    for reason in (
        "uppercase change name requires reconciliation",
        "unsupported kind",
        "unsupported status",
        "invalid dependencies",
        "malformed JSON",
        "unreadable JSON",
        "invalid contract",
        "invalid created_at",
        "missing",
        "expected a JSON object",
    ):
        if reason in message:
            return reason
    return "invalid change record"


async def _report_timestamp(
    record: ChangeRecord, *, archived: bool
) -> tuple[int | float | None, str | None, str | None]:
    """Validate one report timestamp before emitting output in any format."""
    field = "created_at"
    optional = False
    if archived:
        status = ((await record.status())[0] or {}).get("status")
        status = ChangeStatus.from_string(status) if isinstance(status, str) else None
        if status is None or not status.is_terminal():
            return None, None, None
        field = (
            "cancelled_at"
            if ((await record.status())[0] or {}).get("status")
            == ChangeStatus.CANCELLED
            else "archived_at"
        )
        optional = True
    timestamp = ((await record.status())[0] or {}).get(field)
    if timestamp is None and optional:
        return None, None, None
    if not isinstance(timestamp, (int, float)) or isinstance(timestamp, bool):
        return None, None, None if optional else _timestamp_diagnostic(record, field)
    try:
        finite = math.isfinite(timestamp)
    except OverflowError:
        finite = False
    if not finite:
        return None, None, None if optional else _timestamp_diagnostic(record, field)
    assert isinstance(timestamp, (int, float)) and not isinstance(timestamp, bool)
    try:
        return (
            timestamp,
            datetime.fromtimestamp(timestamp, UTC).date().isoformat(),
            None,
        )
    except (OverflowError, OSError, ValueError):
        return None, None, None if optional else _timestamp_diagnostic(record, field)


def _timestamp_diagnostic(record: ChangeRecord, field: str) -> str:
    return f"{record.directory / 'status.json'}: invalid {field}"


def _safe_report_name(name: str) -> str:
    """Keep all names visible without emitting terminal control characters."""
    return "".join(
        c if c.isprintable() else c.encode("unicode_escape").decode("ascii")
        for c in name
    )


def _issue_row(issue: ChangeIssue) -> dict[str, object]:
    """Render a discoverable malformed record without making it look valid."""
    lost_ref = issue.diagnostic == MISSING_PAUSE_REF and not issue.archived
    return {
        "name": _safe_report_name(issue.name),
        "kind": issue.kind if lost_ref else None,
        "status": "suspended" if lost_ref else None,
        "dependencies": [],
        "timestamp": None,
        "date": None,
        "next_action": "activate" if lost_ref else None,
        "diagnostic": MISSING_PAUSE_REF
        if lost_ref
        else _static_diagnostic(issue.diagnostic),
    }


def _format_dependencies(value: object, *, empty: str) -> str:
    """Render the schema-validated dependencies field in one output format."""
    if not isinstance(value, list) or not value:
        return empty
    return ",".join(str(item) for item in value)


async def _regenerate_index(target: Path, *, force: bool = False) -> None:
    """Atomically replace only an existing deployment's generated skill index."""
    inventory = await scan_managed_inventory(target / ".agents")
    if inventory.lifecycle.diagnostics:
        for diagnostic in inventory.lifecycle.diagnostics:
            print(diagnostic.message, file=sys.stderr)
        if not force:
            raise SkillMetadataError("lifecycle diagnostics prevent index regeneration")
    if not any(
        record.metadata.name == ManagedSkill.SPECLE for record in inventory.skills
    ):
        raise SkillMetadataError(
            "the installed managed skill inventory has no valid 'specle' skill"
        )
    destination = anyio.Path(
        target / ".agents" / "skills" / ManagedSkill.SPECLE / "index.json"
    )
    if not await destination.parent.is_dir():
        raise SkillMetadataError(
            f"installed skill index directory is unavailable: {destination.parent}"
        )
    if await destination.is_dir():
        raise SkillMetadataError(
            f"installed skill index destination is a directory: {destination}"
        )
    await replace_text(
        destination,
        json.dumps(
            build_skill_index(tuple(record.metadata for record in inventory.skills)),
            indent=2,
        )
        + "\n",
        mode=0o644,
    )


async def _validate_installed_target(
    target: Path, *, verbose: bool = False, allow_pending: bool = False
) -> None:
    """Validate one installed target without re-entering the CLI dispatcher."""
    resolved_target = Path(await (await anyio.Path(target).expanduser()).resolve())
    diagnostics: list[LifecycleDiagnostic] = []
    paths = await SpeclePaths.resolve(resolved_target)
    pending = await pending_records(paths.root)
    runtime = None
    with as_file(await packaged_distribution_root()) as source_root:
        try:
            blueprint = await scan_managed_inventory(source_root, packaged=True)
            installed = await scan_managed_inventory(resolved_target / ".agents")
        except SkillMetadataError as error:
            diagnostics.append(_diagnostic(str(error)))
            skills = ()
        else:
            skills = tuple(record.metadata for record in installed.skills)
            diagnostics.extend(installed.lifecycle.diagnostics)
            diagnostics.extend(
                _diagnostic(message) for message in blueprint.package_diagnostics
            )
            comparable = replace(
                installed,
                skills=tuple(
                    item
                    for item in installed.skills
                    if item.metadata.name != "migrate-from-v1"
                ),
                resources=tuple(
                    item
                    for item in installed.resources
                    if item.path != Path("policies/migration-from-v1.md")
                ),
            )
            diagnostics.extend(
                _diagnostic(message)
                for message in compare_managed_inventories(blueprint, comparable)
            )
            if not pending:
                runtime = await read_runtime_snapshot(resolved_target)
                diagnostics.extend(
                    await validate_runtime_records(resolved_target, skills, runtime)
                )
    index_path = (
        resolved_target / ".agents" / "skills" / ManagedSkill.SPECLE / "index.json"
    )
    try:
        index = await _read_index(index_path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        diagnostics.append(
            _diagnostic(f"invalid generated skill index: {index_path}: {error}")
        )
    else:
        expected_index = build_skill_index(skills)
        if index != expected_index:
            diagnostics.append(
                _diagnostic(f"invalid generated skill index: {index_path}")
            )
        else:
            try:
                await validate_instance(index)
            except SchemaRegistryError as error:
                diagnostics.append(
                    _diagnostic(f"invalid generated skill index: {index_path}: {error}")
                )
    if diagnostics:
        for diagnostic in diagnostics:
            print(diagnostic.message)
        raise SystemExit(1)
    if pending:
        for record in pending:
            print(f"migration required: {record}")
        if not allow_pending:
            raise SystemExit(1)
        return
    try:
        guide = anyio.Path(resolved_target / ".agents/skills/migrate-from-v1/SKILL.md")
        policy = anyio.Path(resolved_target / ".agents/policies/migration-from-v1.md")
        marker = guide.parent / ".claude-link-created"
        if await guide.exists() or await policy.exists() or await marker.exists():
            async with _operation_holder(resolved_target, ["archive", "changes"]):
                remaining = await pending_records(paths.root)
                if remaining:
                    for record in remaining:
                        print(f"migration required: {record}")
                    raise SystemExit(1)
                reread_installed = await scan_managed_inventory(
                    resolved_target / ".agents"
                )
                if reread_installed != installed:
                    raise SystemExit("guidance changed during validation; run it again")
                runtime = await read_runtime_snapshot(resolved_target)
                runtime_diagnostics = await validate_runtime_records(
                    resolved_target, skills, runtime
                )
                if runtime_diagnostics:
                    for diagnostic in runtime_diagnostics:
                        print(diagnostic.message)
                    raise SystemExit(1)
                with as_file(await packaged_distribution_root()) as source_root:
                    removals = await guidance_to_retire(
                        source_root / "migration", resolved_target
                    )
                if removals:
                    remaining_skills = tuple(
                        item for item in skills if item.name != "migrate-from-v1"
                    )
                    index_file = anyio.Path(index_path)
                    staged_index = _temporary_sibling(index_file)
                    try:
                        await staged_index.write_text(
                            json.dumps(build_skill_index(remaining_skills), indent=2)
                            + "\n"
                        )
                        await staged_index.chmod(0o644)
                        with anyio.CancelScope(shield=True):
                            await _apply_staged_changes(
                                [(staged_index, index_file)], list(removals)
                            )
                    finally:
                        with anyio.CancelScope(shield=True):
                            await staged_index.unlink(missing_ok=True)
                    try:
                        await guide.parent.rmdir()
                    except FileNotFoundError:
                        pass
                    except OSError as error:
                        if error.errno not in {errno.ENOTEMPTY, errno.EEXIST}:
                            raise
                    print("retired migration guidance")
    except (OSError, ValueError, SkillMetadataError) as error:
        raise SystemExit(str(error)) from error
    if verbose:
        _report_validation_summary(installed, index_path=index_path)
        assert runtime is not None
        selected = runtime.state.selected_name or "none"
        print(f"validated active changes: {len(runtime.state.active)}")
        print(f"validated archived changes: {len(runtime.state.archived)}")
        print(f"validated local selection: {selected}")
    print(f"validated {resolved_target}")


async def _read_index(path: Path) -> dict[str, object]:
    """Read generated JSON for installed-target validation."""
    return cast(
        dict[str, object], json.loads(await read_regular_text(anyio.Path(path)))
    )


def _report_validation_summary(
    inventory: DistributionInventory, *, index_path: Path | None
) -> None:
    """Print stable verbose summaries shared by validation modes."""
    print(f"validated managed skills: {len(inventory.skills)}")
    print(
        "validated lifecycle graph: "
        f"{len(inventory.lifecycle.statuses)} statuses, "
        f"{len(inventory.lifecycle.terminal)} terminal"
    )
    if index_path is None:
        print("validated generated skill index model")
    else:
        print(f"validated skill index: {index_path}")


def _report_update_plan(
    plan: UpdatePlan, *, force: bool, dry_run: bool = False
) -> None:
    """Render the stable, user-facing update plan without exposing implementation types."""
    actions = plan.actions
    if actions:
        for action in actions:
            prefix = (
                "force required "
                if action.force_only and not force
                else "confirm "
                if action.requires_confirmation and not force
                else ""
            )
            print(f"{prefix}{action.action}: {action.path}")
    else:
        print("deployment is already current")
    for guidance in plan.project_guidance:
        print(f"project: {guidance}")
    if force:
        if dry_run:
            print("force: normal update confirmations would be bypassed")
        else:
            print("force: normal update confirmations were bypassed")


def run() -> None:
    """Run the application using AnyIO's default asyncio runtime."""
    try:
        anyio.run(main)
    except ControlDirectoryError as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    run()
