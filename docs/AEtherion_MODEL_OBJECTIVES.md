# Brute Genius: model configuration objectives

Brute Genius uses the exhaustive Cartesian enumerator. This module adds deterministic, categorical scoring for Aetherion model configurations; it does not discover models or claim benchmark measurements.

## Registered objectives

- `max_text_rendering_fidelity`
- `min_vram_max_quality`
- `max_editing_consistency`
- `broadest_task_coverage`
- `fastest_inference`
- `max_structural_control`

Each score is a heuristic in the 0–1 range. Invalid model/task/quant/runtime/hardware tuples score -1000. The explanation API returns the individual constraint violations. FLUX.1 Kontext [dev] license acknowledgment is surfaced as a gate, not hidden in a technical score.

## Example axes

Use these exact axis names for the model objective functions:

```python
space = {
    "Model_Family": ["Ming-0.2-Design", "FLUX.1-Kontext", "Qwen-Image-Edit",
                     "Z-Image-Turbo", "SDXL", "Real-ESRGAN",
                     "Wan-2.1-1.3B", "Shap-E"],
    "Task_Adapter": ["txt2img", "img2img", "inpaint", "controlnet",
                     "upscale", "video", "3d"],
    "Quantization": ["BF16", "FP8", "INT8", "GGUF-Q8_0", "GGUF-Q6_K",
                     "GGUF-Q4_K_M", "GGUF-Q2_K", "W6A8", "W4A8", "FP4"],
    "Runtime": ["Diffusers", "ComfyUI", "ComfyUI-GGUF", "TensorRT",
                "llama.cpp", "OpenVINO"],
    "Hardware_Tier": ["CPU-only", "GPU-6GB", "GPU-8GB", "GPU-12GB",
                      "GPU-16GB", "GPU-24GB", "GPU-40GB+"],
}
```

The catalog intentionally includes `ComfyUI` as a runtime axis value because multiple supported candidates use it. The original five-axis space contains 8 × 7 × 10 × 6 × 7 = 23,520 combinations after adding that runtime. Brute Genius' existing hard cap is 1,000,000,000 combinations.

## Safety and interpretation

The current Brute Genius planner's cost estimator is a heuristic (100,000 combinations per node-minute), and its default provider is a simulated provider with a mock balance. A plan estimate is not a real cloud quote. Do not use the RunPod provider for model benchmarking until remote scoring dispatch is implemented; its `run_command` method is currently unimplemented.

The VRAM floors in `model_objectives.py` are planning heuristics only. In particular, Ming GGUF Q4/Q2 values are candidates, not verified minimums. W6A8 and GGUF are distinct formats and must not be conflated. W4A8 is included as an explicit candidate axis value but is not enabled for a model/runtime pair until a compatible artifact and quality evidence are registered. FP4 TensorRT requires checking the actual GPU architecture; a VRAM tier label is insufficient.

The MCP results tool now returns `constraint_violations` alongside each score and combination. A score of -1000 indicates an invalid technical tuple; license acknowledgment requirements are surfaced separately and remain a deployment gate.


## Checked-in search-space configuration

The enumerated axes, six objective names, expected Cartesian count (23,520), and a conservative per-objective planning ceiling are checked in at `configs/aetherion_model_search_space.json`. The config is a ready-to-submit parameter-space definition; it is not a plan result. Call `brute_genius_plan` separately for each objective and inspect its estimate before any launch. The current server defaults to a mock provider, so its estimate must not be represented as a real cloud quote.
