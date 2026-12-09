import pytest
from src.agents.laya_telemetry_filter import LayaTelemetryFilter

def test_telemetry_filter_milestone():
    filter_engine = LayaTelemetryFilter()
    res = filter_engine.summarize_event("task_complete", "Successfully generated 4 chapters and verified citations in PDF.")
    assert res["importance"] in ["PROGRESS", "MILESTONE"]
    assert len(res["summary"]) > 0

def test_telemetry_filter_suppress_noise():
    filter_engine = LayaTelemetryFilter()
    res = filter_engine.summarize_event("stdout", "DEBUG: fetching chunk index 102/4000 ... OK")
    assert res["importance"] == "NOISE"
