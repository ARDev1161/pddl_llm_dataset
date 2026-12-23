#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mode=${1:-smoke}
case "${QWEN_SIZE:-1.7b}" in
  1.7b) config=configs/qwen3_1.7b.json; out=${RUN_DIR:-runs/q17};;
  0.6b) config=configs/qwen3_0.6b.json; out=${RUN_DIR:-runs/q06};;
  *) echo "Unsupported QWEN_SIZE" >&2; exit 2;;
esac
model=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["model"])' "$config")
if [[ "$mode" == config ]]; then echo "$model $config $out"; exit 0; fi
if [[ -f "$out/.model" && "$(cat "$out/.model")" != "$model" ]]; then
    echo "Choose a separate RUN_DIR for $model" >&2; exit 2
fi
if [[ ! -s dataset/train.jsonl || ! -s dataset/stress.jsonl ]]; then python -m pddl_llm.generate; fi
mkdir -p "$out"
printf "%s\n" "$model" > "$out/.model"
case "$mode" in
  smoke|train|ablate)
    python -m pddl_llm.validate >/dev/null
    python -m unittest discover -s tests
    python - <<'PY'
import torch,transformers,bitsandbytes,peft
if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
    raise SystemExit("Install the CUDA PyTorch build with BF16 support first")
print(torch.cuda.get_device_name(),torch.__version__,transformers.__version__,peft.__version__,bitsandbytes.__version__)
PY
    ;;
  final) ;;
  *) echo "Usage: bash run06.sh [smoke|train|ablate|final]"; exit 2;;
esac
score() {
    local tag=$1 split=$2
    shift 2
    python -m pddl_llm.benchmark --backend hf --model "$model" --quant4 --data "dataset/$split.jsonl" --out "$out/$tag-$split" "$@"
}
case "$mode" in
  smoke)
    score smoke-base probe --limit 6
    python -m pddl_llm.train --config "$config" --output "$out/smoke" --limit 32 --max-steps 2
    score smoke-tuned probe --limit 6 --adapter "$out/smoke/adapter"
    ;;
  train)
    for split in probe control stress validation; do score base "$split"; done
    python -m pddl_llm.train --config "$config" --output "$out/train"
    for split in probe control stress validation; do score tuned "$split" --adapter "$out/train/adapter"; done
    python - "$out" <<'PY'
import json,sys,pathlib
root=pathlib.Path(sys.argv[1])
for split in ("probe","control","stress","validation"):
    for tag in ("base","tuned"):
        m=json.loads((root/f"{tag}-{split}/report.json").read_text())["metrics"]["overall"]
        print(split,tag,{k:m[k] for k in ("goal_exact_on_ok","exact_accuracy","false_accept_rate","unnecessary_clarify_on_ok","group_exact") if k in m})
PY
    ;;
  ablate)
    # Fixed update budget and identical evaluation cadence for both arms.
    for arm in original augmented; do
      args=()
      if [[ "$arm" == original ]]; then args=(--limit 21000); fi
      python -m pddl_llm.train --config "$config" --output "$out/$arm" --fixed-budget --max-steps "${STEPS:-1000}" "${args[@]}"
      for split in stress validation; do score "$arm" "$split" --adapter "$out/$arm/adapter"; done
    done
    ;;
  final)
    test -f "$out/train/adapter/adapter_config.json"
    score base test
    score tuned test --adapter "$out/train/adapter"
    ;;
esac
