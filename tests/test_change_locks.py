"""Cross-process tests for the public spec operation-lock interface."""

import sys
from pathlib import Path

import anyio
import pytest


@pytest.mark.anyio
@pytest.mark.parametrize("collection", ["archive", "capability", "changes"])
async def test_collection_lock_creates_missing_requested_directory(
    tmp_path: Path, collection: str
) -> None:
    root = anyio.Path(tmp_path) / ".specle"
    await root.mkdir()
    command = [sys.executable, "-m", "specle.main"]
    acquired = await anyio.run_process(
        [*command, "lock", f"--{collection}"], cwd=tmp_path
    )
    try:
        assert await (root / collection / ".lock").exists()
    finally:
        await anyio.run_process(
            [*command, "unlock", acquired.stdout.decode().strip()], cwd=tmp_path
        )


@pytest.mark.anyio
async def test_internal_holder_module_has_normal_help(tmp_path: Path) -> None:
    result = await anyio.run_process(
        [sys.executable, "-m", "specle.lock_holder", "--help"], cwd=tmp_path
    )
    assert "usage:" in result.stdout.decode().lower()
    assert "timeout" in result.stdout.decode().lower()


@pytest.mark.anyio
async def test_collection_cleanup_precedes_a_new_spec_holder(tmp_path: Path) -> None:
    specs = anyio.Path(tmp_path) / ".specle" / "changes"
    await specs.mkdir(parents=True)
    old_lock = specs / "alpha.lock"
    await old_lock.touch()
    command = [sys.executable, "-m", "specle.main"]
    held = await anyio.run_process([*command, "lock", "--changes"], cwd=tmp_path)
    held_pid = held.stdout.decode().strip()
    waiter = await anyio.open_process([*command, "lock", "alpha"], cwd=tmp_path)
    released = False
    try:
        await anyio.sleep(0.3)
        assert waiter.returncode is None
        await old_lock.unlink()
        await anyio.run_process([*command, "unlock", held_pid], cwd=tmp_path)
        released = True
        assert waiter.stdout is not None
        with anyio.fail_after(10):
            pid = (await waiter.stdout.receive()).decode().strip()
            assert await waiter.wait() == 0
        assert await old_lock.exists()
        await anyio.run_process([*command, "unlock", pid], cwd=tmp_path)
    finally:
        if not released:
            await anyio.run_process(
                [*command, "unlock", held_pid], cwd=tmp_path, check=False
            )
        if waiter.returncode is None:
            waiter.terminate()
            await waiter.wait()


@pytest.mark.anyio
async def test_collection_locks_use_fixed_order(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path) / ".specle"
    for name in ("changes", "archive", "capability"):
        await (root / name).mkdir(parents=True)
    command = [sys.executable, "-m", "specle.main"]
    held = await anyio.run_process([*command, "lock", "--changes"], cwd=tmp_path)
    held_pid = held.stdout.decode().strip()
    waiter = await anyio.open_process(
        [*command, "lock", "--changes", "--capability", "--archive"], cwd=tmp_path
    )
    competitors = []
    released = False
    try:
        with anyio.fail_after(10):
            while not await (root / "capability" / ".lock").exists():
                await anyio.sleep(0.02)
        assert await (root / "archive" / ".lock").exists()
        assert waiter.returncode is None
        await anyio.sleep(0.2)
        for collection in ("archive", "capability"):
            competitors.append(
                await anyio.open_process(
                    [*command, "lock", "--timeout", "10s", f"--{collection}"],
                    cwd=tmp_path,
                )
            )
        await anyio.sleep(0.3)
        assert all(process.returncode is None for process in competitors)
        await anyio.run_process([*command, "unlock", held_pid], cwd=tmp_path)
        released = True
        assert waiter.stdout is not None
        with anyio.fail_after(10):
            pid = (await waiter.stdout.receive()).decode().strip()
            assert await waiter.wait() == 0
        await anyio.run_process([*command, "unlock", pid], cwd=tmp_path)
        for process in competitors:
            assert process.stdout is not None
            with anyio.fail_after(10):
                competitor_pid = (await process.stdout.receive()).decode().strip()
                assert await process.wait() == 0
            await anyio.run_process([*command, "unlock", competitor_pid], cwd=tmp_path)
    finally:
        if not released:
            await anyio.run_process(
                [*command, "unlock", held_pid], cwd=tmp_path, check=False
            )
        if waiter.returncode is None:
            waiter.terminate()
            await waiter.wait()
        for process in competitors:
            if process.returncode is None:
                process.terminate()
                await process.wait()


@pytest.mark.anyio
async def test_exclusive_collection_blocks_individual_spec(tmp_path: Path) -> None:
    specs = anyio.Path(tmp_path) / ".specle" / "changes"
    await specs.mkdir(parents=True)
    command = [sys.executable, "-m", "specle.main"]
    first = await anyio.run_process([*command, "lock", "--changes"], cwd=tmp_path)
    first_pid = first.stdout.decode().strip()
    waiter = await anyio.open_process([*command, "lock", "alpha"], cwd=tmp_path)
    first_released = False
    try:
        await anyio.sleep(0.3)
        assert waiter.returncode is None
        await anyio.run_process([*command, "unlock", first_pid], cwd=tmp_path)
        first_released = True
        assert waiter.stdout is not None
        with anyio.fail_after(10):
            acquired = (await waiter.stdout.receive()).decode().strip()
            assert await waiter.wait() == 0
        await anyio.run_process([*command, "unlock", acquired], cwd=tmp_path)
    finally:
        if not first_released:
            await anyio.run_process(
                [*command, "unlock", first_pid], cwd=tmp_path, check=False
            )
        if waiter.returncode is None:
            waiter.terminate()
            await waiter.wait()


@pytest.mark.anyio
async def test_collection_lock_waits_for_individual_holders(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path)
    for name in ("changes", "archive", "capability"):
        await (root / ".specle" / name).mkdir(parents=True)
    command = [sys.executable, "-m", "specle.main"]
    first = await anyio.run_process([*command, "lock", "alpha"], cwd=tmp_path)
    second = await anyio.run_process([*command, "lock", "beta"], cwd=tmp_path)
    pids = [first.stdout.decode().strip(), second.stdout.decode().strip()]
    waiter = await anyio.open_process(
        [*command, "lock", "--changes", "--archive", "--capability"], cwd=tmp_path
    )
    try:
        await anyio.sleep(0.3)
        assert waiter.returncode is None
        for pid in pids:
            await anyio.run_process([*command, "unlock", pid], cwd=tmp_path)
        pids.clear()
        assert waiter.stdout is not None
        with anyio.fail_after(10):
            acquired = (await waiter.stdout.receive()).decode().strip()
            assert await waiter.wait() == 0
        await anyio.run_process([*command, "unlock", acquired], cwd=tmp_path)
        for name in ("changes", "archive", "capability"):
            assert await (root / ".specle" / name / ".lock").exists()
    finally:
        for pid in pids:
            await anyio.run_process(
                [*command, "unlock", pid], cwd=tmp_path, check=False
            )
        if waiter.returncode is None:
            waiter.terminate()
            await waiter.wait()


@pytest.mark.anyio
async def test_lock_holds_until_unlocked_and_stable_file_remains(
    tmp_path: Path,
) -> None:
    root = anyio.Path(tmp_path)
    await (root / ".specle" / "changes" / "example").mkdir(parents=True)
    command = [sys.executable, "-m", "specle.main"]
    acquired = await anyio.run_process(
        [*command, "lock", "--timeout", "10s", "example"], cwd=tmp_path
    )
    pid = acquired.stdout.decode().strip()
    assert pid.isdecimal()
    lock_file = root / ".specle" / "changes" / "example.lock"
    assert await lock_file.exists()
    first_released = False
    try:
        await anyio.run_process([*command, "unlock", pid], cwd=tmp_path)
        first_released = True
        reacquired = await anyio.run_process(
            [*command, "lock", "--timeout", "10s", "example"], cwd=tmp_path
        )
        second_pid = reacquired.stdout.decode().strip()
        assert second_pid.isdecimal()
        await anyio.run_process([*command, "unlock", second_pid], cwd=tmp_path)
        assert await lock_file.exists()
    finally:
        if not first_released:
            await anyio.run_process(
                [*command, "unlock", pid], cwd=tmp_path, check=False
            )


@pytest.mark.anyio
async def test_contended_multispec_lock_waits_and_reacquires(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path)
    await (root / ".specle" / "changes").mkdir(parents=True)
    command = [sys.executable, "-m", "specle.main"]
    first = await anyio.run_process(
        [*command, "lock", "--timeout", "10s", "alpha"], cwd=tmp_path
    )
    first_pid = first.stdout.decode().strip()
    waiting = await anyio.open_process(
        [*command, "lock", "--timeout", "10s", "beta", "alpha"], cwd=tmp_path
    )
    first_released = False
    try:
        await anyio.sleep(0.3)
        assert waiting.returncode is None
        await anyio.run_process([*command, "unlock", first_pid], cwd=tmp_path)
        first_released = True
        assert waiting.stdout is not None
        with anyio.fail_after(5):
            result = await waiting.stdout.receive()
            assert await waiting.wait() == 0
        second_pid = result.decode().strip()
        assert second_pid.isdecimal()
        await anyio.run_process([*command, "unlock", second_pid], cwd=tmp_path)
        assert await (root / ".specle" / "changes" / "alpha.lock").exists()
        assert await (root / ".specle" / "changes" / "beta.lock").exists()
    finally:
        if not first_released:
            await anyio.run_process(
                [*command, "unlock", first_pid], cwd=tmp_path, check=False
            )
        if waiting.returncode is None:
            waiting.terminate()
            await waiting.wait()


@pytest.mark.anyio
async def test_holder_expires_and_a_waiter_acquires(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path)
    await (root / ".specle" / "changes").mkdir(parents=True)
    command = [sys.executable, "-m", "specle.main"]
    first = await anyio.run_process(
        [*command, "lock", "--timeout", "5s", "example"], cwd=tmp_path
    )
    first_pid = first.stdout.decode().strip()
    second = await anyio.open_process(
        [*command, "lock", "--timeout", "10s", "example"], cwd=tmp_path
    )
    try:
        assert first_pid.isdecimal()
        await anyio.sleep(0.3)
        assert second.returncode is None
        assert second.stdout is not None
        with anyio.fail_after(10):
            second_pid = (await second.stdout.receive()).decode().strip()
            assert await second.wait() == 0
        assert second_pid.isdecimal()
        await anyio.run_process([*command, "unlock", second_pid], cwd=tmp_path)
    finally:
        if second.returncode is None:
            second.terminate()
            await second.wait()
            await anyio.run_process(
                [*command, "unlock", first_pid], cwd=tmp_path, check=False
            )


@pytest.mark.anyio
async def test_multispec_acquisition_uses_lexical_order(tmp_path: Path) -> None:
    root = anyio.Path(tmp_path)
    specs = root / ".specle" / "changes"
    await specs.mkdir(parents=True)
    command = [sys.executable, "-m", "specle.main"]
    first = await anyio.run_process(
        [*command, "lock", "--timeout", "10s", "beta"], cwd=tmp_path
    )
    first_pid = first.stdout.decode().strip()
    waiter = await anyio.open_process(
        [*command, "lock", "--timeout", "10s", "beta", "alpha"], cwd=tmp_path
    )
    first_released = False
    try:
        with anyio.fail_after(5):
            while not await (specs / "alpha.lock").exists():
                await anyio.sleep(0.02)
        await anyio.run_process([*command, "unlock", first_pid], cwd=tmp_path)
        first_released = True
        assert waiter.stdout is not None
        with anyio.fail_after(5):
            result = await waiter.stdout.receive()
            assert await waiter.wait() == 0
        await anyio.run_process(
            [*command, "unlock", result.decode().strip()], cwd=tmp_path
        )
    finally:
        if not first_released:
            await anyio.run_process(
                [*command, "unlock", first_pid], cwd=tmp_path, check=False
            )
        if waiter.returncode is None:
            waiter.terminate()
            await waiter.wait()
