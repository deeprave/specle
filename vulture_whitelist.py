# ruff: noqa: B018
# Public reader and enum values used dynamically through iteration.
from specle.change_record import ChangeRecordCache
from specle.change_state import resolve_change
from specle.paths import ArtifactName
from specle.state_enums import ChangeKind, ChangeStatus, ManagedSkill

resolve_change
ChangeKind.DOCS
ChangeKind.RELEASE
ChangeStatus.SPIKING
ChangeStatus.REVIEW_FINDINGS
ChangeStatus.TRIAGED
ManagedSkill.ANALYSE
ManagedSkill.COMMIT
ManagedSkill.CANCEL
ManagedSkill.LIST
ManagedSkill.DISTIL
ManagedSkill.DEFINE
ManagedSkill.EXPLAIN
ManagedSkill.ONBOARD
ManagedSkill.REVISE
ManagedSkill.SESSION
ManagedSkill.RESOLVE
ManagedSkill.REVIEW
ManagedSkill.STATUS
ManagedSkill.SUMMARY
ManagedSkill.SYNC
ManagedSkill.TRACK
ManagedSkill.TRIAGE

# Public enum members and classification methods are used through parsed values.
ArtifactName.STORY
ArtifactName.REQUIREMENTS
ArtifactName.FINDINGS
ArtifactName.OUTCOME
ChangeStatus.BUILDING
ChangeStatus.is_preparation
ChangeKind.is_sidecar
ManagedSkill.ACTIVATE
ManagedSkill.BUILD
ManagedSkill.VERIFY
ManagedSkill.CONVERT
ManagedSkill.PAUSE

# Public cache interface for invalidation after external writes.
ChangeRecordCache.invalidate
