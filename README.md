# pddl_llm_dataset / pddl_llm

Natural language → typed PDDL final-state goals for mobile robots. Intended for
Qwen3 0.6B / 1.7B / 4B and deployment next to ROS 2 PlanSys2 on RB3 Gen 2.
The LLM does **not** generate or execute robot actions.

## Quick start

Python 3.10+; data generation, validation and offline scoring use only the
standard library. Run commands from the repository root.

```sh
python -m pddl_llm.generate --seed 20261220
python -m pddl_llm.validate --bfs-sample 3
python -m unittest discover -s tests -v
python -m pddl_llm.benchmark --backend oracle --data dataset/test.jsonl --out runs/oracle
```

The distributed ZIP includes the actual JSONL files. Git contains the source,
PDDL domain definitions, manifests and audit reports; regenerate the three
JSONL files with the command above. The oracle benchmark feeds the reference
answer back into the scorer; its 100% result is a **scorer sanity check, not
a trained-model result**.

## Dataset v0.1

| Split | Rows | English | Russian | Serbian (Latin) | Domains |
|---|---:|---:|---:|---:|---:|
| train | 15000 | 5000 | 5000 | 5000 | 8 |
| validation | 1500 | 500 | 500 | 500 | 2 |
| test | 2000 | 668 | 666 | 666 | 3 |

Train: home_delivery, warehouse, mailroom, patrol, cleaning, maintenance,
access_control, inventory. Validation: hospital_supply, greenhouse.
Test: lab_custody, field_survey, factory_quality. Domain names, predicate
signatures and definitions are not shared across splits as complete domains.
Several mechanics are intentionally shared; lab_custody adds an assignment
relation/action family absent from training. This is **domain-level holdout,
not a fully independent natural-language or arbitrary-PDDL benchmark**.

There are navigation, simple, compound, negative, dialogue-reference, ambiguous,
unknown-object, unsupported temporal/off-domain, contradictory and disconnected
navigation requests. Approximately 75% have executable goals; the remaining
25% are divided among five non-ok statuses. Each row stores command and world
metadata, including a witness plan for OK cases, or a formal candidate for
unreachable/conflict cases. Input contains only schema, object IDs/labels,
initial facts, history and user request.

Example output (illustrative):

```json
{"status":"ok","goal":"(and (stored_at obj34 loc29) (robot_at bot1 loc12))"}
```

Negative goals use `(not (predicate arg ...))`. The parser supports ground
conjunctions of literals only: no quantifiers, disjunctions, temporal operators,
numeric fluents or arbitrary ADL. Non-ok statuses must have `"goal":null`.
Exact goal scoring compares literal sets, so reordering does not hurt accuracy.
It does not prove logical equivalence of goals that differ by implied literals.

## Data verification

`dataset/manifest.json` lists counts, cases, language balance and SHA256.
`validate` checks all row IDs, input uniqueness, split separation, typed
initial states, exact output schema, the witness for every OK goal, and formal
negative-case certificates: disconnected graph and mutually exclusive robot
locations. Optional BFS independently searches the generated action model for
the first N rows per split where a formal goal exists. The BFS is bounded
(raises on limit; does not report timeout as impossible). This validates the
formal model, not the realism of the actual robot or human interpretation.

Export any formal case as standard typed STRIPS PDDL for Fast Downward / VAL:

```sh
python -m pddl_llm.problem dataset/test.jsonl test-00001 /tmp/problem.pddl
# Select an ID with status ok/conflict/unreachable; use the matching domains/*.pddl.
python /path/to/fast-downward.py domains/field_survey.pddl /tmp/problem.pddl --search 'astar(lmcut())'
```

Use the matching domain from the row, not necessarily field_survey. External
planner binaries are optional and not bundled. This release has not been
verified with external VAL or Fast Downward.

## Train QLoRA (RTX 5060 Ti 16 GB)

Install CUDA-compatible PyTorch using the official selector
(https://pytorch.org/get-started/locally/); then:

```sh
python -m venv .venv
source .venv/bin/activate
# Install PyTorch for your CUDA driver in this venv, then:
pip install -r requirements-train.txt
# Smoke run first (small data and very few steps):
python -m pddl_llm.train --config configs/qwen3_0.6b.json --output runs/smoke --limit 64 --max-steps 2
# Full baseline and training for each size:
python -m pddl_llm.benchmark --backend hf --model Qwen/Qwen3-1.7B --quant4 --out runs/1.7b-base-val
python -m pddl_llm.train --config configs/qwen3_1.7b.json --output runs/1.7b
python -m pddl_llm.benchmark --backend hf --model Qwen/Qwen3-1.7B --adapter runs/1.7b/adapter --quant4 --out runs/1.7b-tuned-val
```

Configurations use Qwen/Qwen3-0.6B, Qwen/Qwen3-1.7B and
Qwen/Qwen3-4B-Instruct-2507 (dedicated non-thinking variant; this is not a
controlled comparison of identical training generations). All use NF4,
BF16 compute, double quantization, rank 16, alpha 32, three epochs,
effective batch 16, assistant-only loss and non-thinking chat template.
Prompt and answer are never silently truncated; increase max_length if an
example exceeds the context. Lower batch size on OOM. The scripts require
real model weights and a CUDA-compatible environment. They have been
syntax-checked, not executed on a GPU here.

## Benchmark

Run all three base models and adapters on validation. Only after selecting
configuration, evaluate the final held-out test explicitly:

```sh
python -m pddl_llm.benchmark --backend hf --model Qwen/Qwen3-1.7B --adapter runs/1.7b/adapter --quant4 --data dataset/test.jsonl --out runs/1.7b-final-test
```

For a llama.cpp server (e.g. on RB3):
```sh
python -m pddl_llm.benchmark --backend http --model local --url http://rb3:8080/v1 --data dataset/test.jsonl --out runs/rb3-test
```

HTTP backend uses OpenAI-style chat completions, temperature zero, non-thinking
chat-template kwargs; verify server template support. Offline scoring:
`--backend predictions --predictions path.jsonl` expects lines
`{"id":"test-00000","raw":"<model response>"}`. Reports include strict parse/type
validity, status accuracy, exact goal/status accuracy, exact goals on OK
examples, false-accept rate on non-OK, micro literal precision/recall and
median/p95 latency, with breakdowns by language, domain, case and status.
Invalid responses are incorrect. No grammar constraint is applied by default
so baseline and tuned outputs are comparable.

## Export GGUF, deployment

```sh
python -m pddl_llm.export --model Qwen/Qwen3-1.7B --adapter runs/1.7b/adapter --output runs/1.7b/merged
python /path/to/llama.cpp/convert_hf_to_gguf.py runs/1.7b/merged --outfile runs/qwen3-pddl-f16.gguf --outtype f16
/path/to/llama.cpp/build/bin/llama-quantize runs/qwen3-pddl-f16.gguf runs/qwen3-pddl-q4_k_m.gguf Q4_K_M
```

Use a llama.cpp version supporting the model architecture. On RB3, first test
CPU inference performance and memory; QNN/Genie NPU conversion is a separate
task and not implemented. Runtime architecture:

1. Read predicate signatures, grounded object semantic labels and current
   knowledge from robot middleware. Provide a consistent closed-world snapshot.
2. Generate the JSON result. Reject non-OK, malformed, unknown or mistyped
   outputs. Optionally constrain generation with a JSON grammar.
3. Pass only the typed parsed goal to PlanSys2, ask for a plan and independently
   validate it against the world state. Request clarification if intent is
   unclear; require confirmation for hazardous or high-impact actions.
4. Revalidate at execution time (world state can change). A syntactically
   valid, solvable goal is not necessarily the user's intended goal.

## Known limitations and next steps

Synthetic **template-authored** commands, not crowdsourced or model-paraphrased;
object aliases use independent inventory labels, room names and codes, but natural-language variety is limited. The
formal labels and witnesses are verified programmatically, but there has
been no independent bilingual annotation of every utterance. Serbian is
Latin script only. The domains are compact, symmetric navigation graph models,
mostly single-robot, shared types and action mechanisms; exact split separation
does not prevent template leakage. Initial-state facts include only a few
objects, and multi-turn cases cover simple reference resolution. No real
BeerBot domain or real ASR errors have been included yet. The goal generator,
validator and scorer are tested; model quality, GPU training memory/time,
external planner compatibility, GGUF conversion and RB3 throughput are not
measured. Before production, add a manually reviewed blind evaluation using
real robot domains, colloquial commands and ASR transcripts. Keep the final
test frozen; never train on validation/test or tune on final test metrics.

References: https://huggingface.co/Qwen/Qwen3-1.7B ,
https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 ,
https://huggingface.co/docs/transformers/quantization/bitsandbytes ,
https://github.com/ggml-org/llama.cpp .
