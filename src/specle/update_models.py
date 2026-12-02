"""Shared immutable records for deployment updates."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

UpdateActionKind = Literal["add", "upgrade", "remove", "replace", "replace-skill"]


@dataclass(frozen=True, slots=True)
class UpdateAction:
    """One selected managed-content action for a version-aware update."""

    action: UpdateActionKind
    path: Path
    requires_confirmation: bool = False
    force_only: bool = False


@dataclass(frozen=True, slots=True)
class UpdatePlan:
    """The non-mutating result of comparing a deployment to blueprint versions."""

    actions: tuple[UpdateAction, ...]
    project_guidance: tuple[str, ...]
    declined: tuple[UpdateAction, ...] = ()

    @property
    def converged(self) -> bool:
        """Whether every planned managed-content action was accepted or unnecessary."""
        return not self.declined
