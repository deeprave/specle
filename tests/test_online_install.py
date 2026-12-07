import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parents[1]
INSTALL_SH = PROJECT_ROOT / "install.sh"
INSTALL_PS1 = PROJECT_ROOT / "install.ps1"
BASH_ONLY = pytest.mark.skipif(
    sys.platform == "win32", reason="Bash installer is tested on Linux CI"
)


def _write_executable(path: Path, contents: str) -> None:
    path.write_text(contents)
    path.chmod(0o755)


def _environment(tmp_path: Path, *, include_system_path: bool = True) -> dict[str, str]:
    bin_directory = tmp_path / "bin"
    bin_directory.mkdir()
    environment = os.environ | {
        "HOME": str(tmp_path / "home"),
        "PATH": str(bin_directory),
        "TRACE_FILE": str(tmp_path / "trace"),
        "UV_TOOL_BIN_DIR": str(bin_directory),
    }
    if include_system_path:
        environment["PATH"] += os.pathsep + "/bin:/usr/bin"
    return environment


def _trace(path: Path) -> list[str]:
    return path.read_text().splitlines() if path.exists() else []


@BASH_ONLY
def test_bash_installer_rejects_target_arguments(tmp_path: Path) -> None:
    result = subprocess.run(
        ["bash", str(INSTALL_SH), "project"],
        capture_output=True,
        text=True,
        env=_environment(tmp_path),
        check=False,
    )

    assert result.returncode == 2
    assert "Usage: install.sh" in result.stderr
    assert _trace(tmp_path / "trace") == []


@BASH_ONLY
def test_bash_installer_reuses_uv_and_prints_explicit_next_step(tmp_path: Path) -> None:
    environment = _environment(tmp_path)
    _write_executable(
        tmp_path / "bin" / "uv",
        '#!/bin/sh\nprintf \'uv:%s\\n\' "$*" >> "$TRACE_FILE"\n'
        'if [ "$1 $2 $3" = "tool dir --bin" ]; then\n'
        "    printf '%s\\n' \"$UV_TOOL_BIN_DIR\"\n"
        "fi\n",
    )

    result = subprocess.run(
        ["bash", str(INSTALL_SH)],
        capture_output=True,
        text=True,
        env=environment,
        check=False,
    )

    assert result.returncode == 0
    assert "Using existing uv." in result.stdout
    assert "specle init <target-directory>" in result.stdout
    assert _trace(tmp_path / "trace") == ["uv:tool install specle", "uv:tool dir --bin"]


@BASH_ONLY
def test_bash_installer_bootstraps_uv_then_installs_specle(tmp_path: Path) -> None:
    environment = _environment(tmp_path)
    _write_executable(
        tmp_path / "bin" / "curl",
        """#!/bin/sh
printf 'curl:%s\\n' \"$*\" >> \"$TRACE_FILE\"
cat <<'SCRIPT'
#!/bin/sh
mkdir -p "$HOME/.local/bin"
cat > "$HOME/.local/bin/uv" <<'UV'
#!/bin/sh
printf 'uv:%s\\n' "$*" >> "$TRACE_FILE"
if [ "$1 $2 $3" = "tool dir --bin" ]; then
    printf '%s\\n' "$UV_TOOL_BIN_DIR"
fi
UV
chmod +x "$HOME/.local/bin/uv"
SCRIPT
""",
    )

    result = subprocess.run(
        ["bash", str(INSTALL_SH)],
        capture_output=True,
        text=True,
        env=environment,
        check=False,
    )

    assert result.returncode == 0
    assert "Installing uv through Astral." in result.stdout
    assert "specle init <target-directory>" in result.stdout
    assert _trace(tmp_path / "trace") == [
        "curl:-LsSf https://astral.sh/uv/install.sh",
        "uv:tool install specle",
        "uv:tool dir --bin",
    ]


@BASH_ONLY
def test_bash_installer_propagates_uv_failure_without_next_step(tmp_path: Path) -> None:
    environment = _environment(tmp_path)
    _write_executable(
        tmp_path / "bin" / "uv",
        '#!/bin/sh\nprintf \'uv:%s\\n\' "$*" >> "$TRACE_FILE"\nexit 23\n',
    )

    result = subprocess.run(
        ["bash", str(INSTALL_SH)],
        capture_output=True,
        text=True,
        env=environment,
        check=False,
    )

    assert result.returncode == 23
    assert "specle init <target-directory>" not in result.stdout
    assert _trace(tmp_path / "trace") == ["uv:tool install specle"]


@BASH_ONLY
def test_bash_installer_supports_standard_input_execution(tmp_path: Path) -> None:
    environment = _environment(tmp_path)
    _write_executable(
        tmp_path / "bin" / "uv",
        '#!/bin/sh\nprintf \'uv:%s\\n\' "$*" >> "$TRACE_FILE"\n'
        'if [ "$1 $2 $3" = "tool dir --bin" ]; then\n'
        "    printf '%s\\n' \"$UV_TOOL_BIN_DIR\"\n"
        "fi\n",
    )

    result = subprocess.run(
        ["bash"],
        input=INSTALL_SH.read_text(),
        capture_output=True,
        text=True,
        env=environment,
        check=False,
    )

    assert result.returncode == 0
    assert "specle init <target-directory>" in result.stdout
    assert _trace(tmp_path / "trace") == ["uv:tool install specle", "uv:tool dir --bin"]


@BASH_ONLY
def test_bash_installer_prints_qualified_command_when_tool_bin_is_not_on_path(
    tmp_path: Path,
) -> None:
    environment = _environment(tmp_path)
    tool_bin = tmp_path / "uv-tool-bin"
    environment["UV_TOOL_BIN_DIR"] = str(tool_bin)
    _write_executable(
        tmp_path / "bin" / "uv",
        '#!/bin/sh\nprintf \'uv:%s\\n\' "$*" >> "$TRACE_FILE"\n'
        'if [ "$1 $2 $3" = "tool dir --bin" ]; then\n'
        "    printf '%s\\n' \"$UV_TOOL_BIN_DIR\"\n"
        "fi\n",
    )

    result = subprocess.run(
        ["bash", str(INSTALL_SH)],
        capture_output=True,
        text=True,
        env=environment,
        check=False,
    )

    assert result.returncode == 0
    assert f"Next: {tool_bin}/specle init <target-directory>" in result.stdout
    assert "Configure PATH using your own shell policy" in result.stdout


WINDOWS_ONLY = pytest.mark.skipif(
    sys.platform != "win32", reason="PowerShell installer requires native Windows"
)


def _windows_environment(
    tmp_path: Path, *, include_runner_path: bool = True
) -> dict[str, str]:
    bin_directory = tmp_path / "bin"
    bin_directory.mkdir()
    path_entries = [str(bin_directory)]
    if include_runner_path:
        path_entries.append(os.environ["PATH"])
    else:
        powershell = shutil.which("powershell.exe")
        assert powershell is not None
        system_root = Path(os.environ["SystemRoot"])
        path_entries.extend(
            (
                str(Path(powershell).parent),
                str(system_root / "System32"),
                str(system_root),
            )
        )
    return os.environ | {
        "PATH": os.pathsep.join(path_entries),
        "TRACE_FILE": str(tmp_path / "trace"),
        "UV_INSTALL_DIR": str(tmp_path / "uv-bin"),
        "INSTALL_PS1": str(INSTALL_PS1),
        "UV_TOOL_BIN_DIR": str(bin_directory),
    }


def _write_windows_command(
    path: Path,
    *,
    exit_code: int = 0,
    tool_dir_exit_code: int = 0,
    writes_stderr: bool = False,
) -> None:
    output = ["@echo off"]
    if writes_stderr:
        output.append("echo uv progress 1>&2")
    output.extend(
        [
            'echo uv:%*>> "%TRACE_FILE%"',
            'if "%~1 %~2 %~3"=="tool dir --bin" (',
            "    echo %UV_TOOL_BIN_DIR%",
            f"    exit /b {tool_dir_exit_code}",
            ")",
            f"exit /b {exit_code}",
        ]
    )
    path.write_text("\r\n".join(output) + "\r\n")


def _run_powershell(
    command: list[str], environment: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", *command],
        capture_output=True,
        text=True,
        env=environment,
        check=False,
    )


@WINDOWS_ONLY
def test_powershell_installer_rejects_target_arguments(tmp_path: Path) -> None:
    result = _run_powershell(
        ["-File", str(INSTALL_PS1), "project"], _windows_environment(tmp_path)
    )

    assert result.returncode == 2
    assert "Usage: install.ps1" in result.stderr
    assert _trace(tmp_path / "trace") == []


@WINDOWS_ONLY
def test_powershell_installer_reuses_uv_and_prints_explicit_next_step(
    tmp_path: Path,
) -> None:
    environment = _windows_environment(tmp_path)
    _write_windows_command(tmp_path / "bin" / "uv.cmd", writes_stderr=True)

    result = _run_powershell(["-File", str(INSTALL_PS1)], environment)

    assert result.returncode == 0
    assert "Using existing uv." in result.stdout
    assert "specle init <target-directory>" in result.stdout
    assert "uv progress" in result.stdout + result.stderr
    assert _trace(tmp_path / "trace") == ["uv:tool install specle", "uv:tool dir --bin"]


@WINDOWS_ONLY
def test_powershell_installer_prints_qualified_command_when_tool_bin_is_not_on_path(
    tmp_path: Path,
) -> None:
    environment = _windows_environment(tmp_path)
    tool_bin = tmp_path / "uv-tool-bin"
    environment["UV_TOOL_BIN_DIR"] = str(tool_bin)
    _write_windows_command(tmp_path / "bin" / "uv.cmd")

    result = _run_powershell(["-File", str(INSTALL_PS1)], environment)

    assert result.returncode == 0
    assert f"Next: & '{tool_bin}\\specle.exe' init <target-directory>" in result.stdout
    assert "Configure PATH using your own shell policy" in result.stdout


@WINDOWS_ONLY
def test_powershell_installer_propagates_tool_bin_failure(tmp_path: Path) -> None:
    environment = _windows_environment(tmp_path)
    _write_windows_command(tmp_path / "bin" / "uv.cmd", tool_dir_exit_code=24)

    result = _run_powershell(["-File", str(INSTALL_PS1)], environment)

    assert result.returncode == 24
    assert "Next: " not in result.stdout
    assert _trace(tmp_path / "trace") == ["uv:tool install specle", "uv:tool dir --bin"]


@WINDOWS_ONLY
def test_powershell_installer_bootstraps_uv_then_installs_specle(
    tmp_path: Path,
) -> None:
    environment = _windows_environment(tmp_path, include_runner_path=False)
    environment["UV_TOOL_BIN_DIR"] = environment["UV_INSTALL_DIR"]
    mock_installer = tmp_path / "mock-installer.ps1"
    mock_installer.write_text(
        "New-Item -ItemType Directory -Force -Path $env:UV_INSTALL_DIR | Out-Null\n"
        "@'\n"
        "@echo off\n"
        'echo uv:%*>> "%TRACE_FILE%"\n'
        'if "%~1 %~2 %~3"=="tool dir --bin" echo %UV_TOOL_BIN_DIR%\n'
        "'@ | Set-Content -LiteralPath (Join-Path $env:UV_INSTALL_DIR 'uv.cmd')\n"
    )
    environment["MOCK_INSTALLER"] = str(mock_installer)
    driver = tmp_path / "driver.ps1"
    driver.write_text(
        "function Invoke-RestMethod {\n"
        "    param([string]$Uri)\n"
        '    Add-Content -LiteralPath $env:TRACE_FILE -Value "irm:$Uri"\n'
        "    Get-Content -LiteralPath $env:MOCK_INSTALLER -Raw\n"
        "}\n"
        "$pathBefore = $env:PATH\n"
        "& $env:INSTALL_PS1\n"
        "$installerExitCode = $LASTEXITCODE\n"
        "if ($env:PATH -ne $pathBefore) { exit 97 }\n"
        "exit $installerExitCode\n"
    )

    result = _run_powershell(["-File", str(driver)], environment)

    assert result.returncode == 0
    assert "Installing uv through Astral." in result.stdout
    assert (
        f"Next: & '{environment['UV_INSTALL_DIR']}\\specle.exe' init <target-directory>"
        in result.stdout
    )
    assert "Configure PATH using your own shell policy" in result.stdout
    assert _trace(tmp_path / "trace") == [
        "irm:https://astral.sh/uv/install.ps1",
        "uv:tool install specle",
        "uv:tool dir --bin",
    ]


@WINDOWS_ONLY
def test_powershell_installer_propagates_uv_failure_without_next_step(
    tmp_path: Path,
) -> None:
    environment = _windows_environment(tmp_path)
    _write_windows_command(tmp_path / "bin" / "uv.cmd", exit_code=23)

    result = _run_powershell(["-File", str(INSTALL_PS1)], environment)

    assert result.returncode == 23
    assert "specle init <target-directory>" not in result.stdout
    assert _trace(tmp_path / "trace") == ["uv:tool install specle"]
