"""Dataset rows -> the exact prompt robot_planner's nl_goal gives the model on the robot.

nl_goal (robot_planner, src/nl) does not use this dataset's JSON format: it shows the goal
predicates and the objects with ASCII labels, annotates the command with [=label] and
constrains the answer with a grammar to "(and <facts>)" or "NONE". A model fine-tuned for
the robot must learn that format, so the prompts are built by nl_goal's own code: the
`nl_prompt` tool from robot_planner (build: g++ or colcon, see its source) reads one world
+ command per JSON line and prints the chat messages.

Kept: rows whose answer follows from the command and the object list (nl_goal does not
show initial facts or dialogue history to the model). ok -> the goal in labels,
unsupported (off-domain, questions) -> NONE, unreachable -> the goal anyway (the planner
finds out). Dropped: history/dialogue, clarify/conflict/unknown_object/cancelled (nl_goal
asks or validates itself), init-dependent families (landmark, cups, docking, mapping,
augmentation groups) and goals with negative literals (no "not" in the grammar).

Plus synthetic rows for the robot's own domain (pddl_llm.robot_phrases: zone names in
their cases, synonyms, numbered zones, people, noise, hard negatives), which the generated
domains do not cover; the same in English, Serbian, Polish, Latvian and German plus an
office-service domain with other task types (pddl_llm.robot_phrases_i18n); and robot-only
eval files: robot_eval / robot_eval_i18n (templates never used in training),
robot_eval_newmap (premises never used in training: hospital, hotel) and robot_real
(phrases operators actually typed). Worlds are random premises of several kinds (office,
home, school, warehouse, shop, restaurant, factory, outdoor) with numbered and named
sibling zones and random id schemes, so the model learns to read the object list rather
than one map.

  python -m pddl_llm.runtime --nl-prompt /path/to/nl_prompt \\
      --robot-domain /path/to/robot_planner/pddl/domain.pddl --out dataset/runtime
"""
import argparse, hashlib, itertools, json, subprocess
from collections import Counter
from pathlib import Path
from .core import read_jsonl, write_jsonl
from .domains import domain_for
from . import robot_phrases, robot_phrases_i18n, morphology_runtime

SKIP_CASES = ("landmark", "conflict", "clarify", "resolve", "cancel", "unclear_again", "either", "direct",
              "unknown_object", "chat_everyday")
SKIP_PREFIXES = ("aug_", "probe_", "extra_", "cup_")


def keep(row):
    if row.get("history") or row["domain"] in ("mapping", "docking"):
        return None
    case, status = row["case"], row["output"]["status"]
    if case in SKIP_CASES or case.startswith(SKIP_PREFIXES):
        return None
    if status == "ok":
        return row["output"]["goal"]
    if status == "unsupported":
        return ""  # NONE
    if status == "unreachable":
        return row["candidate_goal"]
    return None


def world(row):
    d = domain_for(row)
    return {"domain": d.pddl(), "objects": [[k, v["type"], v["label"]] for k, v in row["objects"].items()],
            "command": row["request"], "goal": None, "language": "ru" if row["lang"] == "ru" else "en"}


def convert(jobs, nl_prompt):
    """jobs: [(id, world dict)] -> [(id, result dict)] through one nl_prompt process."""
    stdin = "".join(json.dumps(w, ensure_ascii=False) + "\n" for _, w in jobs)
    out = subprocess.run([nl_prompt], input=stdin, capture_output=True, text=True, check=True).stdout.splitlines()
    assert len(out) == len(jobs), "nl_prompt lost lines"
    return [(rid, json.loads(line)) for (rid, _), line in zip(jobs, out)]


def goal_messages(result):
    """Reject nl_prompt captures of its secondary clarification/word-ID call.

    Older nl_prompt builds capture the LAST LLM request. If the mock NONE
    triggers clarification, that request asks for a number, not a PDDL goal.
    Never pair that prompt with a goal as a training target.
    """
    if not result.get("ok"):
        return None
    msgs = result.get("messages", [])
    if ([m.get("role") for m in msgs] != ["system", "user", "assistant"] or
        not msgs[0].get("content", "").startswith("Translate the operator command") or
        "Goal predicates:" not in msgs[0]["content"] or
        "Objects (other names):" not in msgs[0]["content"] or
        not msgs[1].get("content", "").startswith("Command:")):
        return None
    msgs = [dict(m) for m in msgs]
    if not msgs[1]["content"].endswith(" /no_think"):
        msgs[1]["content"] += " /no_think"
    return msgs


def converted_rows(jobs, nl_prompt):
    rows, failed = [], Counter()
    for rid, res in convert(jobs, nl_prompt):
        msgs = goal_messages(res)
        if msgs is not None:
            rows.append({"id": rid, "messages": msgs})
        elif res.get("ok"):
            failed["non-goal clarification prompt"] += 1
        else:
            failed[res.get("why", "unknown error").split(":")[0]] += 1
    return rows, failed


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--nl-prompt", required=True, help="robot_planner nl_prompt binary")
    p.add_argument("--robot-domain", required=True, help="robot_planner pddl/domain.pddl")
    p.add_argument("--data", default="dataset")
    p.add_argument("--out", default="dataset/runtime")
    p.add_argument("--robot-rows", type=int, default=5000, help="Russian robot-domain rows in train")
    p.add_argument("--robot-i18n-rows", type=int, default=3000, help="en/sr/pl/lv/de robot-domain rows in train")
    p.add_argument("--service-rows", type=int, default=2400, help="office-service domain rows in train (6 languages)")
    p.add_argument("--robot-eval-rows", type=int, default=200, help="held-out robot-domain phrasing (eval only)")
    p.add_argument("--morphology-rows", type=int, default=6000,
                   help="capability-grounded supplemental training rows (0 disables)")
    p.add_argument("--morphology-validation-rows", type=int, default=600)
    p.add_argument("--morphology-test-rows", type=int, default=1200)
    a = p.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    robot_domain = Path(a.robot_domain).read_text()
    report = {}
    morphology_keys = set()
    for split in ("train", "validation", "test"):
        jobs, skipped = [], Counter()
        for row in read_jsonl(Path(a.data) / f"{split}.jsonl"):
            goal = keep(row)
            if goal is None:
                skipped[row["case"]] += 1
                continue
            w = world(row); w["goal"] = goal or None
            jobs.append((row["id"], w))
        if split == "train" and a.robot_rows:
            jobs += [(f"robot-{i:05}", w) for w, i in
                     robot_phrases.rows(robot_domain, a.robot_rows, 20261222, robot_phrases.TRAIN)]
            jobs += [(f"robot-{lang}-{i:05}", w) for w, (lang, i) in
                     robot_phrases_i18n.robot_rows(robot_domain, a.robot_i18n_rows, 20261224, robot_phrases_i18n.TRAIN)]
            jobs += [(f"service-{lang}-{i:05}", w) for w, (lang, i) in
                     robot_phrases_i18n.service_rows(a.service_rows, 20261225)]
        rows, failed = converted_rows(jobs, a.nl_prompt)
        if a.morphology_rows:
            count = {"train": a.morphology_rows, "validation": a.morphology_validation_rows,
                     "test": a.morphology_test_rows}[split]
            source = list(morphology_runtime.rows(split, count))
            metadata = {rid: meta for rid, _, meta in source}
            extra, extra_failed = converted_rows([(rid,w) for rid,w,_ in source], a.nl_prompt)
            for row in extra:
                # Training consumes only messages; metadata allows stratified
                # benchmarks and auditing without dumping model-internal state.
                m = metadata[row["id"]]
                row["morphology"] = m["profile"]
                row["lang"] = m["lang"]
                row["intent"] = m["intent"]
                row["schema_variant"] = m["variant"]
            if len(extra) != count:
                raise ValueError(f"morphology {split}: {count-len(extra)} failed to convert: {dict(extra_failed)}")
            keys = {(r["messages"][0]["content"], r["messages"][1]["content"]) for r in extra}
            if len(keys)!=len(extra) or keys & morphology_keys:
                raise ValueError(f"morphology {split}: duplicate or cross-split prompt")
            morphology_keys.update(keys)
            supplemental = out / "morphology"
            supplemental.mkdir(exist_ok=True)
            split_path = supplemental / f"{split}.jsonl"
            write_jsonl(split_path, extra)
            report[f"morphology_{split}"] = {
                "requested": count, "rows":len(extra),
                "sha256":hashlib.sha256(split_path.read_bytes()).hexdigest(),
                "none":sum(r["messages"][-1]["content"]=="NONE" for r in extra),
                "profiles":dict(Counter(r["morphology"] for r in extra)),
                "languages":dict(Counter(r["lang"] for r in extra)),
                "intents":dict(Counter(r["intent"] for r in extra)),
                "failed":dict(extra_failed)}
            rows += extra
        write_jsonl(out / f"{split}.jsonl", rows)
        none = sum(r["messages"][-1]["content"] == "NONE" for r in rows)
        report[split] = {"rows": len(rows), "none": none, "skipped_cases": dict(skipped), "failed": dict(failed)}
        print(split, json.dumps(report[split], ensure_ascii=False))
    # Robot-domain evaluation only: unseen phrasing (EVAL templates) and real operator phrases.
    i18n_eval = ((w, f"{lang}-{i}") for w, (lang, i) in
                 robot_phrases_i18n.robot_rows(robot_domain, 200, 20261226, robot_phrases_i18n.EVAL))
    # Premises never seen in training (hospital, hotel), known phrasing, all six languages.
    newmap = itertools.chain(
        ((w, f"ru-{i}") for w, i in robot_phrases.rows(robot_domain, 100, 20261227, robot_phrases.TRAIN, robot_phrases.HELD_OUT)),
        ((w, f"{lang}-{i}") for w, (lang, i) in robot_phrases_i18n.robot_rows(
            robot_domain, 150, 20261228, robot_phrases_i18n.TRAIN, settings=robot_phrases_i18n.HELD_OUT)))
    for name, gen in (("robot_eval", robot_phrases.rows(robot_domain, a.robot_eval_rows, 20261223, robot_phrases.EVAL)),
                      ("robot_eval_i18n", i18n_eval), ("robot_eval_newmap", newmap),
                      ("robot_real", robot_phrases.real_rows(robot_domain))):
        jobs = [(f"{name}-{i}", w) for w, i in gen]
        rows, failed = converted_rows(jobs, a.nl_prompt)
        write_jsonl(out / f"{name}.jsonl", rows)
        report[name] = {"rows": len(rows), "none": sum(r["messages"][-1]["content"] == "NONE" for r in rows),
                        "failed": dict(failed)}
        print(name, json.dumps(report[name], ensure_ascii=False))
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
