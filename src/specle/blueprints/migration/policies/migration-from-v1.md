---
specle_managed: true
specle_version: "1.0.0"
---

# Migration from version 1

When `specle update` reports that version 1 records require migration, use `migrate-from-v1` before starting further change work. The migration is agent-led because classification depends on the record's primary intent. It preserves change names and user-owned content, uses operation locks, and can be resumed after interruption. Repair any records it reports, then rerun it and validate. This policy and the temporary skill are retired after validation confirms that no migration remains.
