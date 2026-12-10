# SDD conversion

## Requirement: Convert an SDD system safely

Specle provides a managed `convert-sdd <sdd>` skill that guides a user-approved conversion from a supported or unknown specification-driven development system into ordinary flat Specle artifacts. It preserves source ownership, treats source progress as source-reported, and does not establish a competing active specification system.

### Scenario: Convert a supported system

- **WHEN** a user invokes `convert-sdd` with a bundled SDD identifier
- **THEN** the skill uses its offline mapping as a starting point, inspects the actual project, and presents the evidence-backed artifact mapping and required user decisions before writing Specle records

### Scenario: Allocate unfinished source work

- **WHEN** conversion finds source work with unchecked tasks
- **THEN** it maps that work's capability claims into active Specle specs and requirements, rather than treating them as current project capabilities

### Scenario: Import completed source capabilities

- **WHEN** conversion finds completed or archived source work, or work with every available task checked, with capability evidence including consolidated specifications
- **THEN** the user-approved conversion establishes it directly in the new `.specle/capability/` dataset using existing capability-record conventions, rather than treating it as a proposed future capability change

### Scenario: Preserve approved destinations

- **WHEN** conversion writes an approved target artifact
- **THEN** it creates an absent target or appends only to a compatible existing approved target, and asks the user for direction when the allocation is ambiguous or incompatible
