# ruff: noqa: B018
# Public reader and enum values used dynamically through iteration.
from specle.change_state import resolve_change
from specle.paths import ArtifactName
from specle.spec_record import SpecRecordCache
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
ManagedSkill.SPECS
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
ManagedSkill.SYNCSPECS
ManagedSkill.TRACK
ManagedSkill.TRIAGE

# Public enum members and classification methods are used through parsed values.
ArtifactName.SPEC
ArtifactName.REQUIREMENTS
ArtifactName.FINDINGS
ArtifactName.OUTCOME
ChangeStatus.BUILDING
ChangeStatus.is_preparation
ChangeKind.is_sidecar
ManagedSkill.ACTIVATE
ManagedSkill.BUILD
ManagedSkill.VERIFY
ManagedSkill.CONVERT_SDD
ManagedSkill.PAUSE_SPEC

# Public cache interface for invalidation after external writes.
SpecRecordCache.invalidate
