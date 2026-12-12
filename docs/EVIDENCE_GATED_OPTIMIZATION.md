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

**Integration status:** the evidence-gate module and tests are present in this branch. The existing MCP `brute_genius_plan` / `brute_genius_launch` tool path is not yet switched to require evidence records. Until that server integration is reviewed and merged, do not treat current categorical optimizer results as benchmark-backed rankings. The current provider remains simulated.
