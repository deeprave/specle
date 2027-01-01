"""Names and locations of Specle records within a workspace."""

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

import anyio

from specle.file_writing import update_locked_text


class ControlDirectoryError(ValueError):
    """The shared control directory cannot be resolved from this worktree."""


async def project_name(workspace: Path) -> str:
    """Use the main checkout's name for all worktrees of a repository."""
    try:
        result = await anyio.run_process(
            ["git", "-C", str(workspace), "worktree", "list", "--porcelain", "-z"],
            check=False,
        )
    except FileNotFoundError as error:
        git_entry = anyio.Path(workspace) / ".git"
        if await git_entry.exists() or await git_entry.is_symlink():
            raise ControlDirectoryError(
                "cannot inspect Git worktree without Git"
            ) from error
        return workspace.name
    if result.returncode == 0:
        first = result.stdout.split(b"\0", 1)[0].decode()
        if first.startswith("worktree "):
            return Path(first.removeprefix("worktree ")).name
    git_entry = anyio.Path(workspace) / ".git"
    if await git_entry.exists() or await git_entry.is_symlink():
        detail = (
            result.stderr.decode(errors="replace").strip()
            or "invalid Git worktree output"
        )
        raise ControlDirectoryError(f"cannot inspect Git worktree: {detail}")
    return workspace.name


async def ensure_control_ignores(root: Path) -> None:
    """Preserve user rules while ignoring local control-plane data."""
    ignore = anyio.Path(root) / ".gitignore"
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

    def update(existing: str) -> str | None:
        present = set(existing.splitlines())
        missing = [rule for rule in required if rule not in present]
        if "/*.json" in present or "*.json" in present:
            missing = [rule for rule in missing if rule != "/context.json"]
        if "*.json" in present:
            missing = [rule for rule in missing if rule != ".*.json"]
        return "\n".join(missing) + "\n" + existing if missing else None

    await update_locked_text(ignore, update)


class CollectionName(StrEnum):
    CHANGES = "changes"
    ARCHIVE = "archive"
    CAPABILITY = "capability"


class ArtifactName(StrEnum):
    PAUSED = ".paused.json"
    STATUS = "status.json"
    STORY = "story.md"
    REQUIREMENTS = "requirements.md"
    ACCEPTANCE = "acceptance.md"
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
    changes: Path = field(init=False)
    archive: Path = field(init=False)
    capability: Path = field(init=False)
    current_change: Path = field(init=False)
    current_sidecars: Path = field(init=False)
    context: Path = field(init=False)

    def __post_init__(self) -> None:
        local = self.workspace / ".specle"
        root = self.control_root or local
        object.__setattr__(self, "root", root)
        object.__setattr__(self, "changes", root / CollectionName.CHANGES)
        object.__setattr__(self, "archive", root / CollectionName.ARCHIVE)
        object.__setattr__(self, "capability", root / CollectionName.CAPABILITY)
        object.__setattr__(self, "current_change", local / "current-change")
        object.__setattr__(self, "current_sidecars", local / "current-sidecars")
        object.__setattr__(self, "context", root / "context.json")

    @classmethod
    async def resolve(
        cls, workspace: Path, *, require_control: bool = True
    ) -> "SpeclePaths":
        """Resolve a worktree's control directory and its local selectors."""
        local = anyio.Path(workspace)

        async def binding(base: anyio.Path) -> Path | None:
            file = base / ".specle" / "specle.dir"
            try:
                value = (await file.read_text()).strip()
            except FileNotFoundError:
                if await file.is_symlink():
                    raise ControlDirectoryError(
                        f"control directory binding is a dangling symlink: {file}"
                    ) from None
                return None
            if not value:
                return None
            candidate = anyio.Path(value)
            if not candidate.is_absolute():
                candidate = base / candidate
            candidate = await candidate.resolve()
            if require_control and not await candidate.is_dir():
                raise ControlDirectoryError(
                    f"control directory is unavailable: {candidate}"
                )
            return Path(candidate)

        control = await binding(local)
        if control is None:
            try:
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
            except FileNotFoundError as error:
                git_entry = local / ".git"
                if await git_entry.exists() or await git_entry.is_symlink():
                    raise ControlDirectoryError(
                        "cannot resolve Git worktree without Git"
                    ) from error
                return cls(workspace, workspace / ".specle")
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
                git_entry = local / ".git"
                if await git_entry.exists() or await git_entry.is_symlink():
                    raise ControlDirectoryError("cannot resolve Git worktree metadata")
                control = workspace / ".specle"
        return cls(workspace, control)

    def collection(self, archived: bool) -> Path:
        return self.archive if archived else self.changes
