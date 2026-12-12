# Evidence-gated optimization

Brute Genius remains an exhaustive Cartesian parameter-space optimizer, not a model discovery crawler.

`evidence_gate.py` provides the canonical schema-v1 ingestion boundary:
- indexes only records with `status=benchmarked`, `measurement_kind=measured`, a benchmark run ID, and at least one sample;
- normalizes Aetherion model/task identifiers into the current search-space labels;
- rejects duplicate measured records for the same model/task/quantization/runtime/hardware tuple;
- derives objective scores from measured metrics, not capability-registry heuristics.

Objective metric mappings:
- text fidelity: lower OCR character error rate;
- VRAM/quality: higher CLIP score (memory is retained as a separate constraint/reporting field);
- editing consistency: lower LPIPS in untouched regions;
- task coverage: higher `task_coverage`;
- inference speed: lower median latency;
- structural control: higher mask IoU.

**Server integration:** `brute_genius_plan` now requires measured schema-v1 evidence records for all six Aetherion objectives. It intersects the full Cartesian space with exact measured tuples before estimating cost and planning. `brute_genius_launch` scores only eligible tuples from their measured objective metric; result rows retain the evidence record ID and benchmark run ID. Generic non-Aetherion objectives preserve their existing behavior. The current provider remains simulated, so plan-cost estimates and execution infrastructure are not a production cloud quote or remote accelerator run.
