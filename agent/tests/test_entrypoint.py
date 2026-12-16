"""predict.py stays the one obvious entry point: it re-exports the package API."""

from __future__ import annotations

import predict

from explaining_markets import llm, pipeline


def test_entry_point_re_exports_the_package_api() -> None:
    assert predict.predict is pipeline.predict
    assert predict.predict_with_trace is pipeline.predict_with_trace
    assert predict.SYSTEM_PROMPT is llm.SYSTEM_PROMPT
    assert set(predict.__all__) == {"SYSTEM_PROMPT", "predict", "predict_with_trace"}
