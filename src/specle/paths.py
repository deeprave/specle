"""Names and locations of Specle records within a workspace."""

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path


class ArtifactName(StrEnum):
    PAUSED = ".paused.json"
    CANCELLED_PAUSE = ".cancelled-pause.json"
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
    root: Path = field(init=False)
    specs: Path = field(init=False)
    archive: Path = field(init=False)
    capability: Path = field(init=False)
    current_change: Path = field(init=False)
    current_sidecars: Path = field(init=False)
    context: Path = field(init=False)

    def __post_init__(self) -> None:
        root = self.workspace / ".specle"
        object.__setattr__(self, "root", root)
        object.__setattr__(self, "specs", root / "specs")
        object.__setattr__(self, "archive", root / "archive")
        object.__setattr__(self, "capability", root / "capability")
        object.__setattr__(self, "current_change", root / "current-change")
        object.__setattr__(self, "current_sidecars", root / "current-sidecars")
        object.__setattr__(self, "context", root / "context.json")

    def collection(self, archived: bool) -> Path:
        return self.archive if archived else self.specs
