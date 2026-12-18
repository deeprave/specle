"""Names and locations of Specle records within a workspace."""

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

import anyio

from specle.file_writing import replace_text


class ControlDirectoryError(ValueError):
    """The shared control directory cannot be resolved from this worktree."""


async def ensure_control_ignores(root: Path) -> None:
    """Preserve user rules while ignoring local control-plane data."""
    ignore = anyio.Path(root) / ".gitignore"
    try:
        existing = await ignore.read_text()
    except FileNotFoundError:
        existing = ""
    required = (
        "*.lock",
        "*.tmp",
        ".*.json",
        "/context.json",
        "/sessions/",
        "/specle.dir",
        "/current-change",
        "/current-sidecars",
    )
    present = set(existing.splitlines())
    missing = [rule for rule in required if rule not in present]
    if "/*.json" in present or "*.json" in present:
        missing = [rule for rule in missing if rule != "/context.json"]
    if "*.json" in present:
        missing = [rule for rule in missing if rule != ".*.json"]
    if missing:
        await replace_text(ignore, "\n".join(missing) + "\n" + existing)


class ArtifactName(StrEnum):
    PAUSED = ".paused.json"
    STATUS = "status.json"
    SPEC = "spec.md"
    REQUIREMENTS = "requirements.md"
    ESTIMATE = "estimate.md"
    DESIGN = "design.md"
    CAPABILITIES = "capabilities.md"
    TASKS = "tasks.md"
    FINDINGS = "findings.json"
    OUTCOME = "outcome.md"
    REVIEW_FINDINGS = "review-findings.json"


@dataclass(frozen=True, slots=True)
class SpeclePaths:
    """Locations computed once from the workspace's Specle root."""

    workspace: Path
    control_root: Path | None = None
    root: Path = field(init=False)
    specs: Path = field(init=False)
    archive: Path = field(init=False)
    capability: Path = field(init=False)
    current_change: Path = field(init=False)
    current_sidecars: Path = field(init=False)
    context: Path = field(init=False)

    def __post_init__(self) -> None:
        local = self.workspace / ".specle"
        root = self.control_root or local
        object.__setattr__(self, "root", root)
        object.__setattr__(self, "specs", root / "specs")
        object.__setattr__(self, "archive", root / "archive")
        object.__setattr__(self, "capability", root / "capability")
        object.__setattr__(self, "current_change", local / "current-change")
        object.__setattr__(self, "current_sidecars", local / "current-sidecars")
        object.__setattr__(self, "context", root / "context.json")

    @classmethod
    async def resolve(cls, workspace: Path) -> "SpeclePaths":
        """Resolve a worktree's control directory and its local selectors."""
        local = anyio.Path(workspace)

        async def binding(base: anyio.Path) -> Path | None:
            try:
                value = (await (base / ".specle" / "specle.dir").read_text()).strip()
            except FileNotFoundError:
                return None
            if not value:
                raise ValueError("control directory binding is empty")
            candidate = anyio.Path(value)
            if not candidate.is_absolute():
                candidate = base / candidate
            return Path(await candidate.resolve())

        control = await binding(local)
        if control is None:
            result = await anyio.run_process(
                [
                    "git",
                    "-C",
                    str(workspace),
                    "rev-parse",
                    "--git-dir",
                    "--git-common-dir",
                    "--show-toplevel",
                ],
                check=False,
            )
            if result.returncode == 0:
                git_dir, common_dir, toplevel = result.stdout.decode().splitlines()
                git_directory = anyio.Path(git_dir)
                if not git_directory.is_absolute():
                    git_directory = local / git_directory
                git_directory = await git_directory.resolve()
                common = anyio.Path(common_dir)
                if not common.is_absolute():
                    common = local / common
                common = await common.resolve()
                if git_directory == common:
                    root_worktree = anyio.Path(toplevel)
                elif common.name == ".git":
                    root_worktree = common.parent
                else:
                    raise ControlDirectoryError(
                        "cannot locate the main worktree; set .specle/specle.dir "
                        "to the shared control directory"
                    )
                control = await binding(root_worktree)
                if control is None:
                    control = Path(root_worktree / ".specle")
            else:
                control = workspace / ".specle"
        return cls(workspace, control)

    def collection(self, archived: bool) -> Path:
        return self.archive if archived else self.specs
