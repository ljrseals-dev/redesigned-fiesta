import pytest

import model_objectives as mo


def combo(model, task, quant, runtime, hardware):
    return {"Model_Family": model, "Task_Adapter": task, "Quantization": quant,
            "Runtime": runtime, "Hardware_Tier": hardware}


def test_all_six_objectives_are_registered_and_score_categorical_values():
    for name in mo.OBJECTIVE_NAMES:
        result = mo.score_with_explanation(
            combo("Ming-0.2-Design", "txt2img", "GGUF-Q4_K_M", "ComfyUI-GGUF", "GPU-8GB"),
            name,
        )
        assert 0.0 <= result["score"] <= 1.0


def test_8gb_text_editing_prefers_qwen_or_ming_candidate_over_invalid_tuple():
    valid = combo("Ming-0.2-Design", "txt2img", "GGUF-Q4_K_M", "ComfyUI-GGUF", "GPU-8GB")
    invalid = combo("Ming-0.2-Design", "video", "GGUF-Q4_K_M", "ComfyUI-GGUF", "GPU-8GB")
    assert mo.score(valid, "max_text_rendering_fidelity") > mo.score(invalid, "max_text_rendering_fidelity")


def test_ming_gguf_cannot_be_scored_with_stock_llama_cpp():
    candidate = combo("Ming-0.2-Design", "txt2img", "GGUF-Q4_K_M", "llama.cpp", "GPU-8GB")
    assert mo.score(candidate, "max_text_rendering_fidelity") == -1000
    assert any("runtime" in x for x in mo.explain(candidate))


def test_flux_context_license_is_exposed_as_gate_not_hidden():
    candidate = combo("FLUX.1-Kontext", "img2img", "FP8", "Diffusers", "GPU-16GB")
    assert any("license acknowledgment" in x for x in mo.explain(candidate))
    assert mo.score(candidate, "max_editing_consistency") >= 0


def test_fp4_requires_tensor_rt_and_architecture_verification():
    candidate = combo("FLUX.1-Kontext", "img2img", "FP4", "TensorRT", "GPU-24GB")
    assert any("Blackwell" in x for x in mo.explain(candidate))


def test_real_esrgan_only_allows_upscale_task():
    candidate = combo("Real-ESRGAN", "txt2img", "INT8", "OpenVINO", "CPU-only")
    assert mo.score(candidate, "fastest_inference") == -1000


def test_objective_names_are_fixed():
    assert len(mo.OBJECTIVE_NAMES) == 6


def test_w4a8_is_explicitly_unverified_until_model_runtime_support_is_registered():
    candidate = combo("Ming-0.2-Design", "txt2img", "W4A8", "ComfyUI-GGUF", "GPU-8GB")
    assert mo.score(candidate, "min_vram_max_quality") == -1000
    assert any("quantization" in item for item in mo.explain(candidate))
