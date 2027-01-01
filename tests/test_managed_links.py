"""Native skill discovery links preserve project-owned content."""

import sys
from pathlib import Path

import anyio
import pytest

from specle.managed_links import (
    ManagedLinkError,
    recorded_link_mode,
    refresh_skill_links,
)


async def require_symlink_privilege(tmp_path: Path) -> None:
    target = anyio.Path(tmp_path / "privilege-probe-target")
    link = anyio.Path(tmp_path / "privilege-probe-link")
    await target.mkdir()
    try:
        await link.symlink_to(target, target_is_directory=True)
    except OSError as error:
        if getattr(error, "winerror", None) == 1314:
            pytest.skip("Windows symlink privilege is unavailable")
        raise
    await link.unlink()


@pytest.mark.anyio
async def test_migration_link_refresh_does_not_lock_local_control(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.managed_links as links

    def reject_local_lock(*args: object, **kwargs: object) -> None:
        raise AssertionError("migration must not acquire a local lock")

    monkeypatch.setattr(links, "AsyncFileLock", reject_local_lock)
    await refresh_skill_links(tmp_path, tmp_path / "shared", [], lock_local=False)


@pytest.mark.anyio
async def test_refresh_retires_only_recorded_links_without_removing_targets(
    tmp_path: Path,
) -> None:
    await require_symlink_privilege(tmp_path)
    project = anyio.Path(tmp_path / "project")
    managed = anyio.Path(tmp_path / "shared" / ".agents")
    for name in ("old", "current", "new"):
        await (managed / "skills" / name).mkdir(parents=True)
        await (managed / "skills" / name / "SKILL.md").write_text(name)
    await project.mkdir()

    await refresh_skill_links(Path(project), Path(managed), ["old", "current"])
    await refresh_skill_links(Path(project), Path(managed), ["current", "new"])

    assert not await (project / ".agents" / "skills" / "old").is_symlink()
    assert await (managed / "skills" / "old" / "SKILL.md").read_text() == "old"
    assert await (project / ".agents" / "skills" / "current").is_symlink()
    assert await (project / ".agents" / "skills" / "new").is_symlink()


@pytest.mark.anyio
async def test_refresh_preserves_project_owned_skill(tmp_path: Path) -> None:
    project = anyio.Path(tmp_path / "project")
    managed = anyio.Path(tmp_path / "shared" / ".agents")
    await (managed / "skills" / "status").mkdir(parents=True)
    owned = project / ".agents" / "skills" / "status" / "SKILL.md"
    await owned.parent.mkdir(parents=True)
    await owned.write_text("Mine\n")

    with pytest.raises(ManagedLinkError, match="preserved"):
        await refresh_skill_links(Path(project), Path(managed), ["status"])

    assert await owned.read_text() == "Mine\n"


@pytest.mark.anyio
async def test_partial_junction_refresh_records_junction_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.managed_links as links

    await require_symlink_privilege(tmp_path)
    project = anyio.Path(tmp_path / "project")
    managed = anyio.Path(tmp_path / "shared" / ".agents")
    for name in ("available", "owned"):
        await (managed / "skills" / name).mkdir(parents=True)
    owned = project / ".agents" / "skills" / "owned" / "SKILL.md"
    await owned.parent.mkdir(parents=True)
    await owned.write_text("Mine\n")

    async def create(link: anyio.Path, target: str, *, mode: str) -> None:
        assert mode == "user"
        await link.symlink_to(target, target_is_directory=True)

    monkeypatch.setattr(links, "_create_link", create)
    with pytest.raises(ManagedLinkError, match="preserved"):
        await refresh_skill_links(
            Path(project), Path(managed), ["available", "owned"], mode="user"
        )

    assert await recorded_link_mode(Path(project)) == "user"
    assert await (project / ".agents" / "skills" / "available").is_symlink()


@pytest.mark.anyio
async def test_existing_junctions_refresh_without_conversion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    import specle.managed_links as links

    await require_symlink_privilege(tmp_path)
    project = anyio.Path(tmp_path / "project")
    managed = anyio.Path(tmp_path / "shared" / ".agents")
    for name in ("existing", "new"):
        await (managed / "skills" / name).mkdir(parents=True)
    skills = project / ".agents" / "skills"
    await skills.mkdir(parents=True)
    old = skills / "existing"
    target = str(managed / "skills" / "existing")
    await old.symlink_to(target, target_is_directory=True)
    manifest = project / ".specle" / ".managed-skill-links.json"
    await manifest.parent.mkdir()
    await manifest.write_text(
        json.dumps({"version": 1, "mode": "user", "links": {"existing": target}})
    )
    actual_is_junction = anyio.Path.is_junction

    async def is_junction(path: anyio.Path) -> bool:
        return path == old or await actual_is_junction(path)

    async def create(link: anyio.Path, target: str, *, mode: str) -> None:
        assert mode == "user"
        await link.symlink_to(target, target_is_directory=True)

    monkeypatch.setattr(anyio.Path, "is_junction", is_junction)
    monkeypatch.setattr(links, "_create_link", create)
    await refresh_skill_links(
        Path(project), Path(managed), ["existing", "new"], mode="admin"
    )

    assert await old.is_symlink()
    assert await (skills / "new").is_symlink()
    assert await recorded_link_mode(Path(project)) == "user"


@pytest.mark.anyio
@pytest.mark.skipif(sys.platform != "win32", reason="Windows junction mode")
async def test_windows_junctions_remain_junctions_after_admin_refresh(
    tmp_path: Path,
) -> None:
    project = anyio.Path(tmp_path / "project")
    managed = anyio.Path(tmp_path / "shared" / ".agents")
    for name in ("existing", "new"):
        await (managed / "skills" / name).mkdir(parents=True)
    await project.mkdir()

    await refresh_skill_links(Path(project), Path(managed), ["existing"], mode="user")
    await refresh_skill_links(
        Path(project), Path(managed), ["existing", "new"], mode="admin"
    )

    assert await (project / ".agents" / "skills" / "existing").is_junction()
    assert await (project / ".agents" / "skills" / "new").is_junction()
    assert await recorded_link_mode(Path(project)) == "user"


@pytest.mark.anyio
async def test_invalid_recorded_link_mode_is_reported(tmp_path: Path) -> None:
    manifest = anyio.Path(tmp_path / ".specle" / ".managed-skill-links.json")
    await manifest.parent.mkdir(parents=True)
    await manifest.write_text('{"version": 1, "links": {}, "mode": []}')

    with pytest.raises(ManagedLinkError, match="invalid managed link mode"):
        await recorded_link_mode(tmp_path)


@pytest.mark.anyio
@pytest.mark.parametrize("lock_local", [True, False])
async def test_admin_mode_records_links_created_by_elevated_helper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, lock_local: bool
) -> None:
    import specle.managed_links as links

    await require_symlink_privilege(tmp_path)
    project = anyio.Path(tmp_path / "project")
    managed = anyio.Path(tmp_path / "shared" / ".agents")
    await project.mkdir()
    await (managed / "skills" / "status").mkdir(parents=True)

    async def create_elevated(
        pairs: list[tuple[anyio.Path, str]], control: anyio.Path
    ) -> tuple[list[str], list[str]]:
        for link, target in pairs:
            await link.symlink_to(target, target_is_directory=True)
        return [link.name for link, _ in pairs], []

    monkeypatch.setattr(links, "_create_elevated_links", create_elevated)
    await refresh_skill_links(
        Path(project), Path(managed), ["status"], mode="admin", lock_local=lock_local
    )

    assert await (project / ".agents" / "skills" / "status").is_symlink()
    manifest = await (project / ".specle" / ".managed-skill-links.json").read_text()
    assert '"status"' in manifest


@pytest.mark.anyio
async def test_elevated_helper_reports_created_and_conflicting_links(
    tmp_path: Path,
) -> None:
    import base64
    import json

    from specle.elevated_links import _run

    await require_symlink_privilege(tmp_path)
    target = anyio.Path(tmp_path / "shared" / "status")
    link = anyio.Path(tmp_path / "project" / "status")
    await target.mkdir(parents=True)
    await link.parent.mkdir(parents=True)
    result = tmp_path / "result.json"
    payload = base64.b64encode(
        json.dumps(
            {
                "links": str(link.parent),
                "targets": str(target.parent),
                "names": ["status"],
            }
        ).encode()
    ).decode()

    assert await _run(payload, result) == 0
    assert json.loads(await anyio.Path(result).read_text())["created"] == ["status"]
    assert await link.is_symlink()
    assert await _run(payload, result) == 1
    assert await target.is_dir()


@pytest.mark.anyio
async def test_windows_privilege_failure_explains_both_retries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import specle.managed_links as links

    class MissingPrivilegeError(OSError):
        winerror = 1314

    async def denied(
        self: anyio.Path, target: object, *, target_is_directory: bool = False
    ) -> None:
        raise MissingPrivilegeError("privilege missing")

    monkeypatch.setattr(links.sys, "platform", "win32")
    monkeypatch.setattr(anyio.Path, "symlink_to", denied)
    with pytest.raises(ManagedLinkError) as error:
        await links._create_link(
            anyio.Path(tmp_path / "link"), str(tmp_path / "target"), mode="normal"
        )
    assert "--links --admin" in str(error.value)
    assert "--links --user" in str(error.value)
