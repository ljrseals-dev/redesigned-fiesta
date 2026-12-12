"""Deterministic categorical objectives for model/runtime configuration search.

Scores are heuristic prioritization weights, not benchmark results. Invalid
model/task/quant/runtime tuples are penalized and explained to the caller.
"""
from __future__ import annotations

from typing import Any

OBJECTIVE_NAMES = (
    "max_text_rendering_fidelity",
    "min_vram_max_quality",
    "max_editing_consistency",
    "broadest_task_coverage",
    "fastest_inference",
    "max_structural_control",
)

# Candidate compatibility declarations. VRAM floors are planning heuristics,
# not vendor guarantees; all combinations still require local benchmarks.
MODELS = {
    "Ming-0.2-Design": {
        "tasks": {"txt2img"}, "license": "MIT",
        "quant_runtime": {
            "BF16": {"Diffusers", "ComfyUI"},
            "GGUF-Q8_0": {"ComfyUI-GGUF"}, "GGUF-Q6_K": {"ComfyUI-GGUF"},
            "GGUF-Q4_K_M": {"ComfyUI-GGUF"}, "GGUF-Q2_K": {"ComfyUI-GGUF"},
            "W6A8": {"ComfyUI-GGUF"},
        },
        "vram": {"BF16": 80, "GGUF-Q8_0": 12, "GGUF-Q6_K": 10,
                 "GGUF-Q4_K_M": 8, "GGUF-Q2_K": 6, "W6A8": 8},
        "text": 1.0, "edit": 0.35, "coverage": 1, "speed": 0.45, "control": 0.1,
    },
    "FLUX.1-Kontext": {
        "tasks": {"img2img"}, "license": "non-commercial-dev",
        "quant_runtime": {
            "BF16": {"Diffusers", "ComfyUI"}, "FP8": {"Diffusers", "ComfyUI", "TensorRT"},
            "FP4": {"TensorRT"},
        },
        "vram": {"BF16": 24, "FP8": 16, "FP4": 8},
        "text": 0.9, "edit": 1.0, "coverage": 2, "speed": 0.8, "control": 0.35,
    },
    "Qwen-Image-Edit": {
        "tasks": {"img2img"}, "license": "Apache-2.0",
        "quant_runtime": {
            "BF16": {"Diffusers", "ComfyUI"}, "FP8": {"Diffusers", "ComfyUI"},
            "INT8": {"Diffusers", "ComfyUI"},
        },
        "vram": {"BF16": 48, "FP8": 24, "INT8": 16},
        "text": 1.0, "edit": 1.0, "coverage": 2, "speed": 0.45, "control": 0.2,
    },
    "Z-Image-Turbo": {
        "tasks": {"txt2img", "controlnet"}, "license": "Apache-2.0",
        "quant_runtime": {"BF16": {"Diffusers", "ComfyUI"}, "FP8": {"Diffusers", "ComfyUI"}},
        "vram": {"BF16": 16, "FP8": 8},
        "text": 0.7, "edit": 0.3, "coverage": 2, "speed": 1.0, "control": 0.85,
    },
    "SDXL": {
        "tasks": {"txt2img", "img2img", "inpaint", "controlnet"}, "license": "OpenRAIL++",
        "quant_runtime": {
            "BF16": {"Diffusers", "ComfyUI"}, "FP8": {"Diffusers", "ComfyUI"},
            "INT8": {"Diffusers", "ComfyUI"},
        },
        "vram": {"BF16": 12, "FP8": 8, "INT8": 8},
        "text": 0.55, "edit": 0.55, "coverage": 4, "speed": 0.65, "control": 1.0,
    },
    "Real-ESRGAN": {
        "tasks": {"upscale"}, "license": "BSD-3-Clause",
        "quant_runtime": {"INT8": {"OpenVINO"}},
        "vram": {"INT8": 0},
        "text": 0.0, "edit": 0.0, "coverage": 1, "speed": 0.95, "control": 0.0,
    },
    "Wan-2.1-1.3B": {
        "tasks": {"video"}, "license": "Apache-2.0",
        "quant_runtime": {"BF16": {"Diffusers", "ComfyUI"}, "FP8": {"Diffusers", "ComfyUI"}},
        "vram": {"BF16": 16, "FP8": 12},
        "text": 0.15, "edit": 0.2, "coverage": 1, "speed": 0.35, "control": 0.1,
    },
    "Shap-E": {
        "tasks": {"3d"}, "license": "MIT",
        "quant_runtime": {"BF16": {"Diffusers"}, "INT8": {"Diffusers"}},
        "vram": {"BF16": 12, "INT8": 8},
        "text": 0.0, "edit": 0.0, "coverage": 1, "speed": 0.55, "control": 0.0,
    },
}
HARDWARE_VRAM = {
    "CPU-only": 0, "GPU-6GB": 6, "GPU-8GB": 8, "GPU-12GB": 12,
    "GPU-16GB": 16, "GPU-24GB": 24, "GPU-40GB+": 40,
}


def explain(combo: dict[str, Any]) -> list[str]:
    model_name = combo.get("Model_Family")
    task = combo.get("Task_Adapter")
    quant = combo.get("Quantization")
    runtime = combo.get("Runtime")
    tier = combo.get("Hardware_Tier")
    violations: list[str] = []
    model = MODELS.get(model_name)
    if model is None:
        return [f"unknown model family: {model_name!r}"]
    if task not in model["tasks"]:
        violations.append(f"{model_name} does not declare task {task!r}")
    runtimes = model["quant_runtime"].get(quant)
    if runtimes is None:
        violations.append(f"{model_name} does not declare quantization {quant!r}")
    elif runtime not in runtimes:
        violations.append(f"{quant} is not declared for runtime {runtime!r}")
    if tier not in HARDWARE_VRAM:
        violations.append(f"unknown hardware tier: {tier!r}")
    elif quant in model["vram"]:
        required = model["vram"][quant]
        available = HARDWARE_VRAM[tier]
        if available < required:
            violations.append(f"heuristic VRAM floor {required} GiB exceeds {tier} ({available} GiB)")
    if quant == "FP4" and runtime == "TensorRT" and tier not in {"GPU-40GB+"}:
        # The known FLUX FP4 TensorRT reference is Blackwell-specific; a tier
        # label alone cannot prove the GPU architecture.
        violations.append("FP4 TensorRT requires a verified compatible GPU architecture (e.g. Blackwell)")
    if model["license"] == "non-commercial-dev":
        violations.append("license acknowledgment required: FLUX.1 Kontext [dev] non-commercial terms")
    return violations


def score(combo: dict[str, Any], objective: str) -> float:
    model = MODELS.get(combo.get("Model_Family"))
    if model is None:
        return -1000.0
    violations = explain(combo)
    # License is surfaced as a gate/violation but does not make a technical
    # configuration disappear from rankings; other invalid tuples are rejected.
    hard = [v for v in violations if not v.startswith("license acknowledgment")]
    if hard:
        return -1000.0
    task = combo.get("Task_Adapter")
    quant = combo.get("Quantization")
    tier = combo.get("Hardware_Tier")
    precision = {"BF16": 1.0, "FP8": 0.82, "INT8": 0.72, "W6A8": 0.76,
                 "GGUF-Q8_0": 0.92, "GGUF-Q6_K": 0.87, "GGUF-Q4_K_M": 0.76,
                 "GGUF-Q2_K": 0.55, "FP4": 0.62}.get(quant, 0.0)
    objective_key = {
        "max_text_rendering_fidelity": "text",
        "min_vram_max_quality": "speed",
        "max_editing_consistency": "edit",
        "broadest_task_coverage": "coverage",
        "fastest_inference": "speed",
        "max_structural_control": "control",
    }.get(objective)
    if objective_key is None:
        raise KeyError(f"Unknown model objective: {objective}")
    base = float(model[objective_key])
    if objective == "max_text_rendering_fidelity":
        base = 0.72 * base + 0.28 * precision
    elif objective == "min_vram_max_quality":
        # Reward quality per resource: precision discounts degradation and lower floors score better.
        floor = model["vram"].get(quant, 80)
        quality = max(float(model["text"]), float(model["edit"]), float(model["control"]))
        base = 0.55 * quality * precision + 0.45 * (1.0 - min(floor, 80) / 80)
    elif objective == "max_editing_consistency":
        base = 0.85 * base + 0.15 * precision
    elif objective == "broadest_task_coverage":
        base = min(base / 4.0, 1.0)
    elif objective == "fastest_inference":
        base = 0.65 * base + 0.35 * (1.0 - min(model["vram"].get(quant, 80), 80) / 80)
    elif objective == "max_structural_control":
        base = 0.9 * base + 0.1 * precision
    # Small deterministic preference for hardware that has headroom, without
    # claiming measured speedups.
    available = HARDWARE_VRAM.get(tier, 0)
    required = model["vram"].get(quant, 80)
    headroom = max(0.0, min(available / max(required, 1), 2.0) - 1.0) / 2.0
    return round(max(0.0, min(1.0, base + 0.02 * headroom)), 6)


def objective_fn(name: str):
    return lambda combo: score(combo, name)


def score_with_explanation(combo: dict[str, Any], objective: str) -> dict[str, Any]:
    return {"score": score(combo, objective), "constraint_violations": explain(combo)}
