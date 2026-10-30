# Copyright SUSE LLC
"""Unit tests for tools/llm-investigate-eval."""

from __future__ import annotations

import argparse
import importlib.machinery
import importlib.util
import pathlib
import sys
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pytest_mock import MockerFixture

rootpath = pathlib.Path(__file__).parent.parent.resolve()
loader = importlib.machinery.SourceFileLoader("llm_investigate_eval", f"{rootpath}/tools/llm-investigate-eval")
spec = importlib.util.spec_from_loader(loader.name, loader)
assert spec is not None
llm_investigate_eval = importlib.util.module_from_spec(spec)
sys.modules[loader.name] = llm_investigate_eval
loader.exec_module(llm_investigate_eval)

PASSING_OUTPUT = {
    "6287643": "Classification: Test issue\nBISECT: NO\nRestart: NO",
    "6287595": "Classification: Infrastructure problem\nBISECT: NO\nRestart: YES",
    "6287693": "Classification: Product bug\nBISECT: NO\nRestart: NO",
    "6287875": "Classification: Product bug\nBISECT: YES\nRestart: NO",
    "6286715": "Classification: Product bug\nBISECT: YES\nRestart: NO",
}


@pytest.mark.parametrize(
    ("output", "expected_missing"),
    [
        ("Classification: Test issue\nBISECT: NO\nRestart: NO", []),
        ("Classification: Test issue\nBISECT: YES\nRestart: NO", ["BISECT: NO"]),
        ("Classification: Product bug\nBISECT: NO\nRestart: NO", ["Classification: Test issue"]),
        ("no verdict at all", ["Classification: Test issue", "BISECT: NO", "Restart: NO"]),
    ],
)
def test_unmet_expectations_reports_groups_without_accepted_line(output: str, expected_missing: list[str]) -> None:
    assert llm_investigate_eval.unmet_expectations(output, llm_investigate_eval.JOBS["6287643"]) == expected_missing


def test_unmet_expectations_accepts_either_class_for_needle_job() -> None:
    expectations = llm_investigate_eval.JOBS["6287693"]
    for classification in ("Test issue", "Product bug"):
        output = f"Classification: {classification}\nBISECT: NO\nRestart: NO"
        assert llm_investigate_eval.unmet_expectations(output, expectations) == []


def test_verdict_lines_ignores_analysis_text_and_bisect_url() -> None:
    output = "Likely cause: Restart: maybe\n  #3 BISECT: NO step\nhttp://o3/tests/1\nRestart: NO"
    assert llm_investigate_eval.verdict_lines(output) == ["Restart: NO"]


def test_main_passes_all_jobs_and_exits_zero(mocker: MockerFixture, capsys: pytest.CaptureFixture[str]) -> None:
    mocker.patch.object(llm_investigate_eval, "run_job", side_effect=lambda job, _args: PASSING_OUTPUT[job])

    assert llm_investigate_eval.main([]) == 0

    out = capsys.readouterr().out
    assert "6287595 PASS Classification: Infrastructure problem | BISECT: NO | Restart: YES" in out
    assert "FAIL" not in out


def test_main_exits_one_and_names_missing_expectation(
    mocker: MockerFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    outputs = dict(PASSING_OUTPUT, **{"6287595": "Classification: Product bug\nBISECT: NO\nRestart: NO"})
    mocker.patch.object(llm_investigate_eval, "run_job", side_effect=lambda job, _args: outputs[job])

    assert llm_investigate_eval.main(["6287595", "6287643"]) == 1

    out = capsys.readouterr().out
    assert "6287595 FAIL Classification: Product bug | BISECT: NO | Restart: NO" in out
    assert "  missing: Classification: Infrastructure problem | Restart: YES" in out
    assert "6287643 PASS" in out


def test_main_rejects_job_without_reference_expectation(mocker: MockerFixture) -> None:
    run_job = mocker.patch.object(llm_investigate_eval, "run_job")

    with pytest.raises(SystemExit):
        llm_investigate_eval.main(["6287643", "4242"])

    run_job.assert_not_called()


def test_run_job_passes_endpoint_and_model_to_the_script(mocker: MockerFixture) -> None:
    completed = mocker.Mock(stdout="Restart: NO\n")
    run = mocker.patch.object(llm_investigate_eval.subprocess, "run", return_value=completed)
    args = argparse.Namespace(llm_url="http://o3-llm/v1/chat/completions", llm_model="gemma-4-26B-A4B-it")

    assert llm_investigate_eval.run_job("6287643", args) == "Restart: NO\n"

    cmd = run.call_args.args[0]
    assert cmd[1:] == [
        "6287643",
        "--dry",
        "--force",
        "--llm-url",
        "http://o3-llm/v1/chat/completions",
        "--llm-model",
        "gemma-4-26B-A4B-it",
    ]


def test_run_job_defers_endpoint_and_model_to_the_script_env(mocker: MockerFixture) -> None:
    run = mocker.patch.object(llm_investigate_eval.subprocess, "run", return_value=mocker.Mock(stdout=""))

    llm_investigate_eval.run_job("6286715", argparse.Namespace(llm_url="", llm_model=""))

    assert run.call_args.args[0][1:] == ["6286715", "--dry", "--force"]
