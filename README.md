# pddl_llm_dataset / pddl_llm

Natural language → typed PDDL final-state goals for configurable robots. Intended for
Qwen3 0.6B / 1.7B / 4B and deployment next to ROS 2 PlanSys2 on RB3 Gen 2.
The LLM does **not** generate or execute robot actions.


## Runtime extension: grounded group service (0.8)

A small **synthetic** supplement (1,200 train / 120 validation / 240 test)
uses the staged semantic context overlay and the existing Qwen chat format.
It covers natural Russian and English group requests for empty cups and tea,
individual requests, count conflicts, questions, unresolved group membership,
and absent goal capability. The corpus also contrasts a cup **of tea** with
an empty cup, group count with individual cup IDs, and explicitly grounded
table references. Predicate names and IDs vary; groups of 2–6
are represented. An unrelated group is present, so group scope is not equivalent
to every observed person. Identical requests in worlds with/without a tray
have identical final goals: PlanSys2 chooses transport resources, not the LLM.

The goal predicates are **virtual translator-only goals**. The current
tea group reference is lowered to individual recipient goals against one
verified semantic snapshot. Empty-cup group goals similarly require a
deterministic typed assignment of eligible distinct cups to current recipient
surfaces and locations. The cup-group overlay is new training vocabulary, not a
claim that the live translator/gateway implements it. Reject unresolved,
changed or inconsistent group context, unknown/mixed macros, insufficient
inventory and ungroundable goals before dispatch. NONE means no dispatch;
clarification is handled by the surrounding robot system. These templates
are not executable action domains or sensor inference.

Generate the supplement, preserving your existing exact v0.7 runtime data
(replay is recommended; do not train only on 0.8):

```sh
python -m pddl_llm.group_service --base-runtime runtime-v07/dataset/runtime --out runtime-v08
```

The input directory is never overwritten. Output contains merged
train/validation/test.jsonl and separate group_*.jsonl plus
group_manifest.json. Use the configuration actually tested in your last run
(2048 token context, batch 4, accumulation 4, QLoRA rank 16, alpha 32,
2 epochs, gradient checkpointing as appropriate; original v0.7 adapter
experiment.json records these settings). Reuse your working CUDA environment
and override. For reproducibility adjust a copy of your configuration:

```sh
python - <<'PYCFG'
import json
from pathlib import Path
p=Path("configs/qwen3_1.7b_runtime.json")
c=json.loads(p.read_text())
c.update(max_length=2048,batch_size=4,gradient_accumulation=4)
Path("configs/qwen3_1.7b_runtime_v08.local.json").write_text(json.dumps(c,indent=2))
PYCFG
python -m pddl_llm.train --config configs/qwen3_1.7b_runtime_v08.local.json \
  --data runtime-v08 --output runs/qwen3_1.7b_runtime_v08
```

This retrains a fresh adapter from the base model; it does not resume an
existing checkpoint. Keep the base revision and tokenizer unchanged. Benchmark
the newly trained adapter on group_test.jsonl, the existing v0.7 evaluation
files, and the independent hand-authored dataset/group_service_control.jsonl plus
dataset/group_service_table_scope_control.jsonl (not added to the training
splits). Table-scope controls explicitly relate the speaker group to the
current table; the original exploratory controls do not all have this binding. Training on this control set
would invalidate its held-out metric. Do not claim trained-model accuracy
from the static corpus audit.

## Runtime extension: morphology-independent goal translation (0.7)

The runtime corpus now supplements existing mobile-robot and planning-domain data
with 7,800 examples (6,000 train, 600 validation, 1,200 test) generated from
capability projection schemas across 14 robot configurations: wheeled, tracked,
mobile and stationary manipulators (one, two and three effectors), humanoid,
quadruped with/without a dedicated arm, hexapod, floor cleaner, civil survey
rover and surface inspection platform. This is a representative set of
configurations, **not a claim of coverage of every physical robot**.

- Russian, English and Serbian, with local aliases, randomized identifiers,
  object order, and three distinct predicate/type schemas including reordered
  arguments. The test set uses new vocabulary, distinct sentence templates
  and a stationary multi-arm configuration absent from train/validation.
- Commands include ordinary navigation vs explicit running, posture changes,
  sitting, grasping specified effectors, placement and delivery, door opening
  with a specified limb, inspection, cleaning and docking. Compound requests
  use final-state conjunctions; a conjunction by itself does not encode an
  action ordering. Actual task planning remains the planner's responsibility.
- 25% of new examples are unsupported requests or non-task questions. Capability
  is derived from the exposed goal predicates and typed objects. Examples are
  not labeled from hidden sensor facts. The support limb and grasping arm can
  have different types; internal predicates such as `carry_ready` and
  `supported_by` are distractors, not replacements for requested final states.
- The historical `nl_prompt` capture can return a secondary clarification
  request (word-number selection) instead of the main goal prompt. Runtime
  export now rejects such mismatches and records them in `report.json`, rather
  than training on inconsistent targets. The original JSON corpus stays intact.

Build the actual Robot Planner prompt generator (pinned revision
`b95439b1c80e40316ba98f3e5d0d11020232aeb4` of
[robot_planner](https://github.com/ARDev1161/robot_planner)) and materialize
the corpus from sources:

```sh
git clone https://github.com/ARDev1161/robot_planner.git /tmp/robot_planner-prompt
git -C /tmp/robot_planner-prompt checkout --detach b95439b1c80e40316ba98f3e5d0d11020232aeb4
sh scripts/build_nl_prompt.sh /tmp/robot_planner-prompt
python -m pddl_llm.generate
python -m pddl_llm.runtime --nl-prompt build/nl_prompt \
  --robot-domain /tmp/robot_planner-prompt/pddl/domain.pddl
```

### CUDA 13.2 / bitsandbytes on RTX 5060 Ti (verified)

Reuse the Python environment that was used for training. On the tested Manjaro
system it is `../.venv-train` relative to the dataset checkout. PyTorch
`2.16.0+cu132` reports CUDA 13.2; bitsandbytes `0.49.2` ships a CUDA 13.0
binary but no `libbitsandbytes_cuda132.so`. If that binary is missing, check
that `libbitsandbytes_cuda130.so` exists, then select it explicitly before
loading the model:

```sh
source ../.venv-train/bin/activate
python -c 'import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())'
ls "$VIRTUAL_ENV"/lib/python3.12/site-packages/bitsandbytes/libbitsandbytes_cuda*.so
export BNB_CUDA_VERSION=130
python -m bitsandbytes
```

The last command returned `SUCCESS!` on the RTX 5060 Ti (compute capability
12.0). Keep the override in the same terminal when starting training. Do not
set it blindly on other installations: select a compatible installed binary,
or leave it unset if the matching CUDA library is present. No PyTorch reinstall
is needed for this verified setup. See the [bitsandbytes CUDA override guide](https://huggingface.co/docs/bitsandbytes/main/nonpytorchcuda).

The combined files remain at `dataset/runtime/{train,validation,test}.jsonl`,
including existing valid data (recommended for replay to avoid forgetting).
The supplemental files are separately available under `dataset/runtime/morphology/`
with per-row morphology, language, intent and schema-variant metadata. Set
`--morphology-rows 0` to produce only the previous runtime families, with the
prompt-mismatch filter retained. Counts and SHA-256 checksums are recorded in
`dataset/morphology_manifest.json`. All examples use the existing
`(and <facts>)` / `NONE` chat format, zero-shot; they do not require changing
the Qwen tokenizer/chat template or adopting another output protocol.

The new evaluation tool checks typed atoms against the advertised schema,
ignores fact ordering, and reports exact goals, invalid outputs, wrong goals,
false accepts and false rejects separately per language/morphology/intent.
Use model predictions in JSONL as `{"id": "...", "answer": "(and ...)" }`:

```sh
python -m pddl_llm.runtime_benchmark \
  --data dataset/runtime/morphology/test.jsonl \
  --predictions predictions.jsonl --out runs/morphology-test.json
```

For corpus validation instead of inference, pass `--gold-audit` and optionally
`--tokenizer /path/to/Qwen3-1.7B --max-length 1024` (uses the actual training
encoder). Gold audit is a consistency check, **not model accuracy**. Evaluate
held-out commands and legacy runtime data after fine-tuning. Keep typed grammar
and semantic admission at runtime; a well-typed but unintended goal must not
be executed. Unknown/ambiguous entities, cancellation, live capability
availability, safety checks and plan feasibility require the surrounding
robot middleware; the flat grammar cannot express every dialogue decision.

The generated PDDL schemas are synthetic goal-vocabulary fixtures, not
executable robot motion domains. No action trajectories, robot-specific weights
or private physical robot data are included.

## Версия 0.6: фразы из чата BeerBot

1440 строк train (480 на язык) взяты из реальных сообщений оператора роботу
(22.12.2026), на которых перевод фразы в цель ошибался (`pddl_llm/chat.py`):

- `chat_question` → `unsupported`: вопросы о роботе или карте, где названо место,
  но задачи нет: «Что сейчас находится в X?», «Какие зоны соседние с X?»,
  «Сколько заряда в батарее?», «Где ты находишься и какие зоны соседние?»;
- `chat_alias` → `ok`: метки зон на карте английские или короткие (`wc`,
  `openspace`, `meeting room`, `charger`…), а оператор пишет обычное слово в
  падеже: «Езжай к туалетам», «Поезжай в переговорку», «Вернись на зарядку»;
- `chat_everyday` → `unknown_object`: обычная вещь, которой нет в мире: «Найди
  ключи в X», «Принеси мой зонт в X».

Примерно треть таких строк пишет метки без «ёлочек». Обрывки фраз («Ну туда»)
не добавлены: здесь `clarify` — это выбор из двух кандидатов, а у обрывка их нет.
Эти строки заменяют равномерно часть обычных строк train (single, compound,
navigation, negative, landmark, already теряют по ~20%), а случайный поток не
сдвигается, поэтому validation и test совпадают с 0.5 байт в байт.

## Версия 0.5 и сравнение аугментаций

[Инструкция на русском](TRAIN_RU.md). При переходе с 0.4 заново запустите генератор.
The first 21,000 training rows match v0.4. We append 1,500 groups of six
(base, rewording, shuffled facts and schema, ID renaming, changed grounding,
blocked path). This adds 9,000 rows. Rewording is template based. Entity
renaming updates facts, witnesses and goals. In the blocked cup case, the only
verified empty cup is inaccessible. The model should not substitute another cup.

The 180 generated stress examples contain 30 separate groups with held-out
phrases and seeds in known domains. This is a diagnostic of consistency,
not an independent real-world benchmark. Only complete groups count toward
group_exact, and every response in a group must be correct. Validation and
test still measure held-out domains. Use the stress set for diagnostics only.

## Qwen3-1.7B on a 16 GB NVIDIA GPU (0.5)

In a fresh Python 3.11 or 3.12 venv install a CUDA-enabled PyTorch build
compatible with your card and driver (https://pytorch.org/get-started/locally/).
Then run from this directory:

```sh
python -m pip install -r requirements-train.txt
bash run.sh smoke
bash run.sh train
# Only once the configuration has been selected:
bash run.sh final
```

If upgrading a prior checkout, regenerate with `python -m pddl_llm.generate`
before starting. The ZIP already includes the expanded corpus. Smoke checks
BF16, trains two steps and reloads the adapter. Train runs base and tuned
NF4 inference on validation and two small diagnostic sets. Final evaluates
both models on the frozen test set. Use RUN_DIR=runs/another-name for a
separate experiment. Reports and raw predictions are under runs/q17.
For a fair hardware comparison measure latency again after GGUF conversion.

Start at batch 2, accumulation 8, LR 1e-4, rank 16 and two epochs.
On OOM try 1 x 16. Monitor exact goal accuracy, false accepts and unnecessary
questions together. Compare against a one-epoch run if validation worsens.
The best validation loss checkpoint is reloaded. Loss alone does not measure
goal correctness. This configuration has not been tested on a GPU here.

The original 15k rows remain at the front of train. Full training uses
Trainer's shuffled sampler. A prefix-only --limit run misses all added rows.
New rows cover docking (2,412), exact colour, correction, missing or blocked
objects (2,388), and multi-object or return goals (1,200). The docking model
assumes instantaneous abstract actions, no battery drain and a single dock.
PDDL validation cannot measure actual autonomy. The 33 hand-authored probe
rows check the added distinctions in known domains. Keep these and the 36
controls out of training. The separate validation and test files are unchanged
from v0.3. Sources for model formatting and quantization:
https://huggingface.co/Qwen/Qwen3-1.7B and
https://huggingface.co/docs/peft/developer_guides/quantization .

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

## Dataset v0.5

| Split | Rows | English | Russian | Serbian (Latin) | Domains |
|---|---:|---:|---:|---:|---:|
| train | 30000 | 10000 | 10000 | 10000 | 10 |
| validation | 1500 | 500 | 500 | 500 | 2 |
| test | 2000 | 667 | 667 | 666 | 3 |

Train: home_delivery, warehouse, mailroom, patrol, cleaning, maintenance,
access_control, inventory, mapping, docking. Validation: hospital_supply, greenhouse.
Test: lab_custody, field_survey, factory_quality. Domain names, predicate
signatures and definitions are not shared across splits as complete domains.
Several mechanics are intentionally shared; lab_custody adds an assignment
relation/action family absent from training. This is **domain-level holdout,
not a fully independent natural-language or arbitrary-PDDL benchmark**.

There are navigation, simple, compound, negative, dialogue-reference, ambiguous,
unknown-object, unsupported temporal/off-domain, contradictory and disconnected
navigation requests. Approximately 78% have executable goals; the remaining
22% are divided among six non-ok statuses. Each row stores command and world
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
python /path/to/fast-downward.py /tmp/problem.pddl.domain.pddl /tmp/problem.pddl --search 'astar(lmcut())'
```

Use the emitted companion domain because some examples rename predicates. External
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
python -m pddl_llm.train --config configs/qwen3_1.7b.json --output runs/smoke --limit 64 --max-steps 2
# Full baseline and training for each size:
python -m pddl_llm.benchmark --backend hf --model Qwen/Qwen3-1.7B --quant4 --out runs/1.7b-base-val
python -m pddl_llm.train --config configs/qwen3_1.7b.json --output runs/1.7b
python -m pddl_llm.benchmark --backend hf --model Qwen/Qwen3-1.7B --adapter runs/1.7b/adapter --quant4 --out runs/1.7b-tuned-val
```

Configurations use Qwen/Qwen3-0.6B, Qwen/Qwen3-1.7B and
Qwen/Qwen3-4B-Instruct-2507 (dedicated non-thinking variant; this is not a
controlled comparison of identical training generations). All use NF4,
BF16 compute, double quantization, rank 16, alpha 32, two epochs for 0.6B and 1.7B and three for 4B,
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

## Deterministic decisions and minimal clarification (0.3)

The model proposes a task. The caller owns the verified world snapshot, explicit
constraints, cancellation state, dialogue history and the set of admissible goals.
Never derive that set from a single unverified answer. Use policy.gate with a
collection of parsed literal sets and policy.cup_decision for a grounded cup
request. Neither invokes ROS. The caller must supply explicit filters, remember
the previously delivered ID, recheck observations and pass the result to the
real planner. The generic gate checks admissibility and bounded feasibility.
It does not infer arbitrary language constraints or guarantee LLM accuracy.

* Unspecified preferences are optional. A generic cup request uses the nearest
  verified empty cup with a feasible delivery path. Distance counts graph hops
  from the robot, ties use lexical object ID. Explicit constraints restrict
  candidates before ranking. No matching cup, unknown requester or no feasible
  plan triggers one question. A timeout triggers a planner retry, never a claim
  of impossibility. A correction excludes the prior cup and keeps the recipient.
* Only clarify adds slot and choices to the normal JSON schema. Example:
  `{"status":"clarify","goal":null,"slot":"destination","choices":["l1","l2"]}`.
  The renderer asks one short question in the user's language. A fully resolved
  trusted goal overrides a needless clarification. For the same pending question
  pass pending=True to wait instead of repeating it. Clear pending on new facts,
  a different blocker or a new task. cancelled clears the task. Other failures
  use one localized explanation and question. Never execute a null goal.
* The train split includes 450 cup deliveries and 450 corresponding corrections.
  Dialogue IDs link alternative turns and direct contrasts, not a chronological
  transcript. Only input is fed to the model. Clarify rate and unnecessary_clarify_on_ok
  measure proposed questions, before the policy. Exact clarification scoring
  includes the requested slot and ordered choices. The oracle only tests scoring.
* Supported clarification slots are limited to two candidates or map mode.
  The user-facing renderer is deterministic. A full voice dialogue loop and a
  production semantic-map adapter are still external responsibilities.

## Dataset checks inherited from 0.2

The three standard splits contain 33,500 rows. **dataset/control.jsonl** adds
36 hand-authored checks outside those splits, including held-out mapping
phrases. Run them separately with
`python -m pddl_llm.benchmark --backend hf --model Qwen/Qwen3-1.7B --data dataset/control.jsonl --out runs/control`.
The controls reuse known domains. They measure phrasing transfer, not new domains.

* Dataset audit replays the source seed, checks goal entities against labels
  and dialogue corrections, and resolves landmark locations from typed facts.
  Unknown objects come from the same label generator as real objects.
* 864 deliberately satisfied goals in the three splits use the case `already`.
  All other OK rows require action. The negative-navigation goal leaves the
  choice of destination to the planner.
* Per-row aliases randomize robot position and target predicate names.
  Use domain_for(row) and the problem exporter with the companion domain.
* No shared complete request after case folding and replacing quoted labels.
  This criterion allows repeated subphrases and shared grammar. Reproducibility
  is tested with different PYTHONHASHSEED values on Python 3.12.
* The speech noise flag means a synthetic hesitation and punctuation/case
  variation. It does not model full ASR error distributions.
* The validator detects tampering and some grounding errors. Replaying a
  template cannot independently establish what a human intended. The scripts
  have not been trained on real utterances, integrated with ROS or tested on hardware.

## Mapping contract

The train split reserves 1,200 examples for mapping (408 build, 408 rebuild,
204 unsupported and 180 dialogue turns). The domain uses one new job per invocation. The robot
starts at its current pose without a list of rooms. Build requires both
covered and saved, allowing reuse of an existing map. Rebuild adds fresh,
so only start-empty can satisfy it, even with a verified old map on disk.
Examples in this dataset use synthetic job IDs. Generate unique IDs at runtime.

For a confirmed rebuild, call require_mapping_goal before dispatch. Never
infer the confirmed operation solely from the model's proposed predicates.
An executor must start a new empty SLAM session without importing the previous
pose graph, occupancy grid or observations. Keep the prior version separate.
Explore reachable frontiers with Nav2, check localization, coverage and
unresolved passages. A timeout, blocked passage, sensor failure, cancellation
or a single empty frontier result cannot establish completion. If access is
uncertain, report partial progress and ask for assistance. No planner can
prove the absence of hidden rooms from finite sensor observations.

Only commit a verified new version after full coverage. Keep a rollback copy.
The completion_allowed function checks an executor evidence record. It does
not implement SLAM, frontier detection, map storage or the PlanSys2 action
server. The landmark examples use synthetic object-to-zone observations.
Live semantic_map integration is outside this dataset. Rebuild downstream
zones and object observations for the new map revision before reusing them.

References: https://huggingface.co/Qwen/Qwen3-1.7B ,
https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 ,
https://huggingface.co/docs/transformers/quantization/bitsandbytes ,
https://github.com/ggml-org/llama.cpp .
