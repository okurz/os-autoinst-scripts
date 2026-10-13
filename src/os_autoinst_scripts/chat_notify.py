# Copyright SUSE LLC
"""Send notification messages to Matrix rooms."""

from __future__ import annotations

from typing import Annotated

import httpx
import typer

app = typer.Typer()


def _handle_response(response: httpx.Response) -> None:
    data = response.json() if "application/json" in response.headers.get("content-type", "") else {}
    if not response.is_success or "errcode" in data:
        error_detail = data.get("error") or response.text or f"HTTP {response.status_code}"
        typer.secho(f"[!] Error sending message: {error_detail}", err=True, fg=typer.colors.RED)
        raise typer.Exit(1)
    typer.secho("[+] Message sent!", fg=typer.colors.GREEN)


def send_message(server_url: str, message_body: str, access_token: str, room_id: str) -> None:
    headers = {"Authorization": f"Bearer {access_token}"}
    url = f"https://{server_url}/_matrix/client/r0/rooms/{room_id}/send/m.room.message"
    payload = {
        "msgtype": "m.text",
        "body": message_body,
        "formatted_body": message_body,
        "format": "org.matrix.custom.html",
    }
    try:
        response = httpx.post(url, headers=headers, json=payload, timeout=30.0)
    except httpx.RequestError as e:
        typer.secho(f"[!] Network error sending message: {e}", err=True, fg=typer.colors.RED)
        raise typer.Exit(1) from e
    _handle_response(response)


@app.command()
def main(
    server_url: Annotated[str, typer.Argument(help="Matrix server domain")],
    message_body: Annotated[str, typer.Argument(help="Message body (HTML formatted)")],
    access_token: Annotated[str, typer.Argument(help="Matrix access token")],
    room_id: Annotated[str, typer.Argument(help="Matrix room ID")],
) -> None:
    send_message(server_url, message_body, access_token, room_id)


if __name__ == "__main__":
    app()
