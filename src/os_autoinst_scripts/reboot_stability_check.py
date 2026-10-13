#!/usr/bin/python3
# Copyright SUSE LLC
"""The script checks the reboot stability of a list of hosts."""

from __future__ import annotations

import itertools
import time
from typing import TYPE_CHECKING, Annotated

import typer
from sh import ErrorReturnCode, nc, ping, ssh
from tenacity import Retrying, stop_after_delay, wait_fixed

if TYPE_CHECKING:
    from collections.abc import Callable

app = typer.Typer()


def _retry(cmd: Callable, *args: str, boot_timeout: int) -> None:
    Retrying(stop=stop_after_delay(boot_timeout), wait=wait_fixed(1), reraise=True)(cmd, *args)


def check_one_host(  # ruff: ignore[too-many-arguments]
    host: str, run: int, *, boot_timeout: int, ping_count: int, sleep_time: float, dry: bool
) -> None:
    """Check reboot stability for a single host."""
    typer.echo(f"run: {run}, {host}: ping .. ", nl=False)
    _retry(ping, f"-c{ping_count}", host, boot_timeout=boot_timeout)
    typer.echo("ok, ssh .. ", nl=False)
    _retry(nc, "-z", "-w", "1", host, "22", boot_timeout=boot_timeout)
    typer.echo("ok, uptime/reboot: ", nl=False)
    typer.echo(ssh("-o", "ConnectTimeout=10", host, f"uptime && {'echo -n would reboot' if dry else 'sudo reboot'}"))
    time.sleep(sleep_time)


@app.command()
def main(  # ruff: ignore[too-many-arguments, too-many-positional-arguments]
    hosts: Annotated[list[str], typer.Argument(help="List of hosts to check reboot stability for")],
    start: Annotated[int, typer.Option(help="The start run number")] = 1,
    runs: Annotated[int, typer.Option(help="The total number of runs")] = 30,
    boot_timeout: Annotated[int, typer.Option(help="Timeout for boot")] = 600,
    ping_count: Annotated[int, typer.Option(help="Number of pings")] = 30,
    sleep_time: Annotated[float, typer.Option(help="Sleep time between reboots")] = 120,
    dry: Annotated[bool, typer.Option("--dry", help="Only check ping+ssh and simulate reboots")] = False,  # ruff: ignore[boolean-default-value-positional-argument]
) -> None:
    """Check the reboot stability of a list of hosts specified in HOSTS."""
    try:
        for run, host in itertools.product(range(start, runs + 1), hosts):
            check_one_host(host, run, boot_timeout=boot_timeout, ping_count=ping_count, sleep_time=sleep_time, dry=dry)
    except ErrorReturnCode as e:
        typer.secho(f"Failed: {e.stderr.decode('utf-8', 'replace').strip()}. Exiting.", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from e


if __name__ == "__main__":
    app()
