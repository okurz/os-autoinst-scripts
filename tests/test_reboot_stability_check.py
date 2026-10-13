# Copyright SUSE LLC
"""Tests for reboot_stability_check."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest
from sh import ErrorReturnCode_1
from typer.testing import CliRunner

from os_autoinst_scripts.reboot_stability_check import app

if TYPE_CHECKING:
    from pytest_mock import MockerFixture

runner = CliRunner()


def test_check_one_host_success(mocker: MockerFixture) -> None:
    mock_ping = mocker.patch("os_autoinst_scripts.reboot_stability_check.ping", return_value=MagicMock())
    mock_nc = mocker.patch("os_autoinst_scripts.reboot_stability_check.nc", return_value=MagicMock())
    mock_ssh = mocker.patch("os_autoinst_scripts.reboot_stability_check.ssh", return_value=MagicMock())
    mock_sleep = mocker.patch("time.sleep")

    result = runner.invoke(app, ["somehost", "--runs", "1"])

    assert result.exit_code == 0
    assert "run: 1, somehost: ping .. ok, ssh .. ok, uptime/reboot: " in result.stdout
    assert mock_ping.call_count > 0
    assert mock_nc.call_count > 0
    assert mock_ssh.call_count > 0
    assert mock_sleep.call_count > 0


@pytest.mark.parametrize("target_fn", ["ping", "nc", "ssh"])
def test_check_one_host_failure(mocker: MockerFixture, target_fn: str) -> None:
    for fn in ("ping", "nc", "ssh"):
        mocker.patch(f"os_autoinst_scripts.reboot_stability_check.{fn}", return_value=MagicMock())
    mocker.patch("time.sleep")
    mocker.patch(
        f"os_autoinst_scripts.reboot_stability_check.{target_fn}",
        side_effect=ErrorReturnCode_1("cmd", b"", b"connection refused"),
    )

    result = runner.invoke(app, ["somehost", "--runs", "1", "--boot-timeout", "1"])

    assert result.exit_code == 1
    assert "Failed: connection refused. Exiting." in result.stderr
