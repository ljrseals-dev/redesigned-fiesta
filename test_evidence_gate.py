import pytest

from evidence_gate import index_benchmarked_records, is_measured_evidence, measured_score, tuple_key

def record(**overrides):
    value = {
        "schema_version": 1, "record_id": "run-000001", "status": "benchmarked",
        "model": {"id": "ming-design-02-gguf"},
        "task": "txt2img",
        "artifact": {"quantization": "GGUF-Q4_K_M"},
        "runtime": {"name": "ComfyUI-GGUF"},
        "hardware": {"tier": "CPU-only"},
        "provenance": {"measurement_kind": "measured", "benchmark_run_id": "local-001"},
        "metrics": {"samples": 3, "ocr_cer": 0.12, "latency_ms_median": 9000},
    }
    value.update(overrides)
    return value

def test_only_measured_records_pass_gate():
    assert is_measured_evidence(record())
    estimated = record(status="catalog_verified")
    assert not is_measured_evidence(estimated)
    assert index_benchmarked_records([estimated]) == {}

def test_optimizer_tuple_normalizes_catalog_model_id():
    key = tuple_key(record())
    assert key == ("Ming-0.2-Design", "txt2img", "GGUF-Q4_K_M", "ComfyUI-GGUF", "CPU-only")

def test_duplicate_tuple_is_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        index_benchmarked_records([record(), record(record_id="run-000002")])

def test_objective_scores_use_measured_metrics_and_direction():
    item = record()
    assert measured_score(item, "max_text_rendering_fidelity") == -0.12
    assert measured_score(item, "fastest_inference") == -9000.0

def test_missing_metric_fails_closed():
    item = record(metrics={"samples": 3})
    with pytest.raises(ValueError, match="ocr_cer"):
        measured_score(item, "max_text_rendering_fidelity")
