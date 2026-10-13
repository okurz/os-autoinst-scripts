# Copyright SUSE LLC
"""Tests for chat_notify."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import httpx
import pytest
from typer.testing import CliRunner

from os_autoinst_scripts.chat_notify import app

if TYPE_CHECKING:
    from pytest_mock import MockerFixture

runner = CliRunner()
CLI_ARGS = ["example.com", "Hello from test!", "test_token", "test_room"]


def test_send_message_success(mocker: MockerFixture) -> None:
    mock_post = mocker.patch("httpx.post")
    mock_post.return_value = MagicMock(
        is_success=True,
        headers={"content-type": "application/json"},
        json=lambda: {"event_id": "$12345"},
    )
    result = runner.invoke(app, CLI_ARGS)
    assert result.exit_code == 0
    assert "[+] Message sent!" in result.stdout
    mock_post.assert_called_once_with(
        "https://example.com/_matrix/client/r0/rooms/test_room/send/m.room.message",
        headers={"Authorization": "Bearer test_token"},
        json={
            "msgtype": "m.text",
            "body": "Hello from test!",
            "formatted_body": "Hello from test!",
            "format": "org.matrix.custom.html",
        },
        timeout=30.0,
    )


@pytest.mark.parametrize(
    ("mock_response", "expected_err"),
    [
        (
            MagicMock(
                is_success=True,
                headers={"content-type": "application/json"},
                json=lambda: {"errcode": "M_UNKNOWN", "error": "Unknown error"},
            ),
            "Unknown error",
        ),
        (
            MagicMock(
                is_success=False,
                status_code=403,
                headers={"content-type": "application/json"},
                json=lambda: {"errcode": "M_FORBIDDEN", "error": "Forbidden access"},
            ),
            "Forbidden access",
        ),
        (
            MagicMock(
                is_success=False,
                status_code=502,
                headers={"content-type": "text/plain"},
                text="Bad Gateway",
                json=dict,
            ),
            "Bad Gateway",
        ),
    ],
)
def test_send_message_errors(mocker: MockerFixture, mock_response: MagicMock, expected_err: str) -> None:
    mocker.patch("httpx.post", return_value=mock_response)
    result = runner.invoke(app, CLI_ARGS)
    assert result.exit_code == 1
    assert expected_err in result.stderr


def test_send_message_network_error(mocker: MockerFixture) -> None:
    mocker.patch(
        "httpx.post",
        side_effect=httpx.RequestError("Network unreachable", request=httpx.Request("POST", "http://example.com")),
    )
    result = runner.invoke(app, CLI_ARGS)
    assert result.exit_code == 1
    assert "Network unreachable" in result.stderr
