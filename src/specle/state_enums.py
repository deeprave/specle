"""Authoritative names for change states, kinds and packaged skills."""

from enum import StrEnum, auto
from typing import Self


class SpecleValue(StrEnum):
    """A string value with non-raising conversion."""

    @classmethod
    def from_string(cls, value: str) -> Self | None:
        for member in cls:
            if member == value:
                return member
        return None


class ReviewDecision(SpecleValue):
    ACCEPT = auto()
    DECLINE = auto()
    DEFER = auto()
    VARY = auto()
    SKIP = auto()
    DUPLICATE = auto()

    def is_no_action(self) -> bool:
        return self in {self.DECLINE, self.DEFER, self.SKIP, self.DUPLICATE}

    def is_followup(self) -> bool:
        return self in {self.ACCEPT, self.VARY}


class ReviewReadiness(SpecleValue):
    NONE = auto()
    READY = auto()
    BLOCKED = auto()


class ChangeReportStatus(SpecleValue):
    INVALID = auto()
    DUPLICATE = auto()


class ChangeReportAction(SpecleValue):
    RECONCILE = auto()


class ChangeStatus(SpecleValue):
    DEFINED = auto()
    ESTIMATED = auto()
    DESIGNED = auto()
    PLANNED = auto()
    DISTILLED = auto()
    SPIKING = auto()
    PAUSED = auto()
    BUILDING = auto()
    VERIFIED = auto()
    APPROVED = auto()
    COMMITTED = auto()
    REVIEW_FINDINGS = "review-findings"
    TRIAGED = auto()
    COMPLETE = auto()
    CANCELLED = auto()

    def is_terminal(self) -> bool:
        return self in TERMINAL_STATUSES

    def is_preparation(self) -> bool:
        return self in PREPARATION_STATUSES


TERMINAL_STATUSES = frozenset((ChangeStatus.COMPLETE, ChangeStatus.CANCELLED))
PREPARATION_STATUSES = frozenset(
    (
        ChangeStatus.DEFINED,
        ChangeStatus.ESTIMATED,
        ChangeStatus.DESIGNED,
        ChangeStatus.PLANNED,
        ChangeStatus.DISTILLED,
    )
)


class ChangeKind(SpecleValue):
    FEATURE = auto()
    TOOLING = auto()
    CHORE = auto()
    BUGFIX = auto()
    REFACTOR = auto()
    SPIKE = auto()
    DOCS = auto()
    RELEASE = auto()

    def is_sidecar(self) -> bool:
        return self in SIDECAR_KINDS

    def is_workflow_kind(self) -> bool:
        return self in WORKFLOW_KINDS


SIDECAR_KINDS = frozenset((ChangeKind.BUGFIX, ChangeKind.REFACTOR, ChangeKind.DOCS))
SELECTED_CHANGE_KINDS = frozenset(
    (
        ChangeKind.FEATURE,
        ChangeKind.TOOLING,
        ChangeKind.CHORE,
        ChangeKind.RELEASE,
    )
)
WORKFLOW_KINDS = frozenset((*SELECTED_CHANGE_KINDS, ChangeKind.SPIKE, *SIDECAR_KINDS))


class ManagedSkill(SpecleValue):
    ACTIVATE = auto()
    ANALYSE = auto()
    BUILD = auto()
    CANCEL = auto()
    LIST = auto()
    COMMIT = auto()
    COMPLETE = auto()
    CONVERT = auto()
    DEFINE = auto()
    DESIGN = auto()
    DISTIL = auto()
    ESTIMATE = auto()
    EXPLAIN = auto()
    INDIE_REVIEW = "indie-review"
    ONBOARD = auto()
    PAUSE = auto()
    RESOLVE = auto()
    REVIEW = auto()
    REVISE = auto()
    SESSION = auto()
    SPECLE = auto()
    STATUS = auto()
    SUMMARY = auto()
    SYNC = auto()
    TASKS = auto()
    TRACK = auto()
    TRIAGE = auto()
    VERIFY = auto()
