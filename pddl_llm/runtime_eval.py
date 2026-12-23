"""Exact-goal accuracy of a model (optionally + LoRA adapter) on runtime-format rows.

Rows are what pddl_llm.runtime writes (chat built by robot_planner nl_goal); the answer is
compared as a set of atoms (order and case ignored) or NONE. Greedy, no grammar (nl_goal
adds one on the robot), so this is a lower bound for well-formedness.

  python -m pddl_llm.runtime_eval --model ../Qwen3-1.7B [--adapter runs/x/adapter] \\
      --data dataset/runtime/validation.jsonl [--limit 200] --out runs/eval.json
"""
import argparse, json, re, time
from collections import Counter
from pathlib import Path


def atoms(text):
    text = text.strip()
    if text.upper() == "NONE":
        return "NONE"
    return frozenset(re.sub(r"\s+", " ", a.lower()) for a in re.findall(r"\([^()]+\)", text))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--adapter")
    p.add_argument("--data", required=True)
    p.add_argument("--limit", type=int)
    p.add_argument("--out")
    a = p.parse_args()
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.model)
    model = AutoModelForCausalLM.from_pretrained(a.model, torch_dtype=torch.bfloat16, device_map={"": 0})
    if a.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, a.adapter)
    model.eval()
    rows = [json.loads(l) for l in open(a.data)][: a.limit or None]
    ok, by_kind, results, t0 = 0, Counter(), [], time.time()
    for r in rows:
        msgs = r["messages"]
        prompt = tok.apply_chat_template(msgs[:-1], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        ids = tok(prompt, return_tensors="pt", add_special_tokens=False).to(0)
        with torch.no_grad():
            out = model.generate(**ids, max_new_tokens=80, do_sample=False, pad_token_id=tok.eos_token_id)
        text = tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()
        want = msgs[-1]["content"]
        good = atoms(text) == atoms(want)
        kind = "none" if want == "NONE" else "goal"
        ok += good; by_kind[(kind, good)] += 1
        results.append({"id": r["id"], "want": want, "got": text, "ok": good})
    n = len(rows)
    summary = {"model": a.model, "adapter": a.adapter, "data": a.data, "rows": n, "exact": ok / n,
               "goal_rows": by_kind[("goal", True)] + by_kind[("goal", False)],
               "goal_exact": by_kind[("goal", True)] / max(1, by_kind[("goal", True)] + by_kind[("goal", False)]),
               "none_exact": by_kind[("none", True)] / max(1, by_kind[("none", True)] + by_kind[("none", False)]),
               "seconds": round(time.time() - t0, 1)}
    print(json.dumps(summary, ensure_ascii=False))
    if a.out:
        Path(a.out).write_text(json.dumps({"summary": summary, "results": results}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
