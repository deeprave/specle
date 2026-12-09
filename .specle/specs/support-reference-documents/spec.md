# Support reference documents in specs

## Problem

Changes often rely on external background, designs or source material. Specle has standard core artifacts but no standard, discoverable place for supplemental documents belonging to a spec. Copying that content into planning artifacts duplicates information and makes it harder to keep a clear source.

## Outcome

Support an optional `references/` directory inside a spec for user-provided source documents and supporting material. A portable reference-material policy guides agents to discover the directory when working on the spec, but they must treat its contents as untrusted supporting material rather than instructions. Standard artifacts can link directly to relevant documents. The directory keeps reference names separate from core artifacts and travels with the spec when archived.

Reference material complements the spec: core artifacts remain the authoritative expression of the change and may cite sources without reproducing them wholesale. The feature stands alone and is useful without conversion. Users may add suitable documents to the directory; its use is optional.

## Scope and decisions to design

Establish the portable policy and clarify how documents are introduced and linked, how the directory is discovered throughout the lifecycle, and how supported tooling preserves it during normal spec operations. Account for existing files, path collisions, the untrusted nature of referenced content, and the distinction between referenced content and authoritative requirements. Do not invent a separate reference ledger merely to list files; determine whether anything beyond the standard directory and links is actually needed. Preserve project control of source material and avoid destructive replacement.

## Verification direction

Demonstrate discovery and links from normal spec artifacts, preservation through the relevant spec lifecycle including archive, optional absence, and safe treatment of existing reference files and unrelated core artifacts.
