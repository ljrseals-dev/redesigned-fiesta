"""Strict gate and measured-metric scorer for canonical evidence records.

Brute Genius remains a Cartesian parameter optimizer. This module does not
discover models and never treats estimated/simulated records as benchmark data.
"""
from __future__ import annotations

from typing import Any

MODEL_ALIASES = {
    "ming-design-02-gguf": "Ming-0.2-Design",
    "ming-design": "Ming-0.2-Design",
    "flux-kontext-dev": "FLUX.1-Kontext",
    "qwen-edit-2511": "Qwen-Image-Edit",
    "z-image-turbo": "Z-Image-Turbo",
    "sdxl": "SDXL",
    "real-esrgan": "Real-ESRGAN",
    "wan-2.1-1.3b": "Wan-2.1-1.3B",
    "shap-e": "Shap-E",
}

TASK_ALIASES = {
    "txt2img": "txt2img", "img2img": "img2img", "instruction-edit": "img2img",
    "text-edit": "img2img", "reference-edit": "img2img", "inpaint": "inpaint",
    "controlnet": "controlnet", "upscale": "upscale", "video": "video",
    "3d-text": "3d", "3d-image": "3d",
}


def tuple_key(record: dict[str, Any]) -> tuple[str, str, str, str, str]:
    model_id = record.get("model", {}).get("id")
    model = MODEL_ALIASES.get(str(model_id), str(model_id))
    task = TASK_ALIASES.get(str(record.get("task")), str(record.get("task")))
    artifact = record.get("artifact", {})
    runtime = record.get("runtime", {}).get("name")
    hardware = record.get("hardware", {}).get("tier")
    quant = artifact.get("quantization")
    return model, task, str(quant), str(runtime), str(hardware)


def combo_key(combo: dict[str, Any]) -> tuple[str, str, str, str, str]:
    """Return the exact optimizer tuple key for a Cartesian combination."""
    return (
        str(combo.get("Model_Family")), str(combo.get("Task_Adapter")),
        str(combo.get("Quantization")), str(combo.get("Runtime")),
        str(combo.get("Hardware_Tier")),
    )


def is_measured_evidence(record: dict[str, Any]) -> bool:
    provenance = record.get("provenance", {})
    metrics = record.get("metrics", {})
    if not isinstance(provenance, dict) or not isinstance(metrics, dict):
        return False
    if not isinstance(record.get("model"), dict) or not isinstance(record.get("artifact"), dict):
        return False
    if not isinstance(record.get("runtime"), dict) or not isinstance(record.get("hardware"), dict):
        return False
    return (
        record.get("schema_version") == 1
        and record.get("status") == "benchmarked"
        and provenance.get("measurement_kind") == "measured"
        and bool(provenance.get("benchmark_run_id"))
        and isinstance(metrics.get("samples"), int)
        and metrics["samples"] >= 1
    )


def index_benchmarked_records(records: list[dict[str, Any]]) -> dict[tuple[str, str, str, str, str], dict[str, Any]]:
    """Index only measured records; duplicate tuple identities are rejected."""
    index: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
    for record in records:
        if not is_measured_evidence(record):
            continue
        key = tuple_key(record)
        if any(value in {"None", ""} for value in key):
            raise ValueError("evidence record is missing one or more optimizer tuple fields")
        if key in index:
            raise ValueError(f"duplicate benchmark evidence for optimizer tuple: {key}")
        index[key] = record
    return index


OBJECTIVE_METRICS = {
    "max_text_rendering_fidelity": ("ocr_cer", "min"),
    "min_vram_max_quality": ("clip_score", "max"),
    "max_editing_consistency": ("lpips_unedited_region", "min"),
    "broadest_task_coverage": ("task_coverage", "max"),
    "fastest_inference": ("latency_ms_median", "min"),
    "max_structural_control": ("mask_iou", "max"),
}


def measured_score(record: dict[str, Any], objective: str) -> float:
    """Return a sortable score from the measured objective metric only."""
    if not is_measured_evidence(record):
        raise ValueError("only measured benchmark evidence may be scored")
    if objective not in OBJECTIVE_METRICS:
        raise KeyError(f"unknown evidence objective: {objective}")
    metric, direction = OBJECTIVE_METRICS[objective]
    if objective == "min_vram_max_quality":
        metrics = record.get("metrics", {})
        memory = metrics.get("peak_vram_gb")
        if memory is None:
            memory = metrics.get("peak_ram_gb")
        if "clip_score" not in metrics or memory is None:
            raise ValueError("benchmark record requires clip_score and peak_vram_gb or peak_ram_gb")
        if float(memory) <= 0:
            raise ValueError("measured peak memory must be greater than zero")
        return float(metrics["clip_score"]) / float(memory)
    if metric not in record.get("metrics", {}):
        raise ValueError(f"benchmark record is missing objective metric {metric!r}")
    value = float(record["metrics"][metric])
    if direction == "min":
        return -value
    return value
