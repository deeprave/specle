import json
from importlib.metadata import version
from pathlib import Path

import anyio
import pytest

from specle.main import main


def test_status_selects_context_keys(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    context = tmp_path / ".specle" / "context.json"
    context.parent.mkdir()
    context.write_text(
        json.dumps(
            {
                "todos": [{"subject": "Todo example"}],
                "notes": "Custom note",
                "ideas": [{"subject": "Idea example"}],
            }
        )
    )

    anyio.run(main, ["status"])
    output = capsys.readouterr().out
    assert "Worktree" in output
    assert "Todo example" not in output and "Custom note" not in output

    anyio.run(main, ["status", "--todos", "--notes"])
    output = capsys.readouterr().out
    assert "Todo example" in output and "Custom note" in output
    assert "Idea example" not in output

    anyio.run(main, ["status", "--all", "--markdown"])
    output = capsys.readouterr().out
    assert all(
        value in output for value in ("Todo example", "Custom note", "Idea example")
    )

    with pytest.raises(SystemExit) as result:
        anyio.run(main, ["status", "--typo"])
    assert result.value.code == 2
    assert "unrecognized arguments: --typo" in capsys.readouterr().err


def test_status_missing_or_malformed_context(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    monkeypatch.chdir(tmp_path)
    anyio.run(main, ["status", "--all"])
    assert "Worktree" in capsys.readouterr().out

    context = tmp_path / ".specle" / "context.json"
    context.parent.mkdir()
    context.write_text("not JSON")
    anyio.run(main, ["status", "--all"])
    output = capsys.readouterr().out
    assert "Worktree" in output and "Context: unavailable" in output


def test_status_renders_arbitrary_json_section(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    monkeypatch.chdir(tmp_path)
    context = tmp_path / ".specle" / "context.json"
    context.parent.mkdir()
    context.write_text(json.dumps({"custom": {"next": ["review", "deliver"]}}))
    anyio.run(main, ["status", "--custom", "--markdown"])
    output = capsys.readouterr().out
    assert "### Custom" in output
    assert "review" in output and "deliver" in output


def test_status_verbose_includes_structured_details_and_custom_fields(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    monkeypatch.chdir(tmp_path)
    context = tmp_path / ".specle" / "context.json"
    context.parent.mkdir()
    context.write_text(
        json.dumps(
            {
                "notes": [
                    {
                        "date_added": "2026-12-09",
                        "subject": "Deploy",
                        "detail": {"owner": "Alex"},
                        "steps": ["backup", "restart"],
                    }
                ]
            }
        )
    )
    anyio.run(main, ["status", "--notes"])
    output = capsys.readouterr().out
    assert "Deploy" in output and "2026-12-09" in output
    assert "Alex" not in output and "backup" not in output

    anyio.run(main, ["status", "--all", "--verbose", "--markdown"])
    output = capsys.readouterr().out
    assert all(
        value in output
        for value in ("Deploy", "detail", "Alex", "steps", "backup", "restart")
    )


def test_mixed_entries_remain_concise_and_truncation_is_visible(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    monkeypatch.chdir(tmp_path)
    context = tmp_path / ".specle" / "context.json"
    context.parent.mkdir()
    context.write_text(
        json.dumps(
            {
                "notes": [
                    {"subject": "x" * 100, "detail": "hidden detail"},
                    {"steps": ["restart"]},
                ]
            }
        )
    )
    anyio.run(main, ["status", "--notes"])
    output = capsys.readouterr().out
    assert "hidden detail" not in output
    assert "restart" in output
    assert "…" in output
    anyio.run(main, ["status", "--notes", "--verbose"])
    assert "hidden detail" in capsys.readouterr().out


@pytest.mark.parametrize("option", ["--version", "-v"])
def test_cli_reports_installed_version(option: str, capsys) -> None:
    with pytest.raises(SystemExit) as result:
        anyio.run(main, [option])
    assert result.value.code == 0
    assert version("specle") in capsys.readouterr().out
