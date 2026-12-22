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

Plus synthetic rows for the robot's own domain (robot_planner pddl/domain.pddl: zones,
visits, video, people), which the generated domains do not cover.

  python -m pddl_llm.runtime --nl-prompt /path/to/nl_prompt \\
      --robot-domain /path/to/robot_planner/pddl/domain.pddl --out dataset/runtime
"""
import argparse, json, random, subprocess
from collections import Counter
from pathlib import Path
from .core import read_jsonl, write_jsonl
from .domains import domain_for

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


# Robot domain: zones as a real map names them (English labels or Russian names), people.
ZONES_EN = ["kitchen", "office", "lobby", "wc", "openspace", "meeting room", "small hall", "corridor",
            "entrance", "storage", "lab", "charger", "server room", "reception"]
ZONES_RU = ["кухня", "офис", "холл", "туалет", "опенспейс", "переговорка", "коридор", "вход", "склад",
            "лаборатория", "зарядка", "серверная", "ресепшн", "столовая"]
PEOPLE = ["Иван", "Мария", "Пётр", "Анна", "Олег", "Ольга", "Алексей", "Дарья"]
ROBOT_TEMPLATES = [  # (Russian command, goal) with {a}, {b} zones, {p}, {q} people
    ("Поезжай в {a}", "(and (at R A))"), ("Едь в {a}", "(and (at R A))"), ("Отправляйся в {a}", "(and (at R A))"),
    ("Вернись в {a}", "(and (at R A))"), ("Доедь до {a}", "(and (at R A))"), ("Двигай в {a}", "(and (at R A))"),
    ("Посети {a}", "(and (visited A))"), ("Осмотри {a}", "(and (visited A))"), ("Проверь {a}", "(and (visited A))"),
    ("Посети {a} и {b}", "(and (visited A) (visited B))"), ("Объезди {a} и {b}", "(and (visited A) (visited B))"),
    ("Проверь {a}, потом езжай в {b}", "(and (visited A) (at R B))"),
    ("Осмотри {a} и вернись в {b}", "(and (visited A) (at R B))"),
    ("Наблюдай за обстановкой", "(and (video_active R))"), ("Включи видеонаблюдение", "(and (video_active R))"),
    ("Включи видеонаблюдение и езжай в {a}", "(and (video_active R) (at R A))"),
    ("Найди {p}", "(and (found R P))"), ("Разыщи {p} и {q}", "(and (found R P) (found R Q))"),
    ("Следуй за {p}", "(and (following R P))"), ("Сопровождай {p}", "(and (following R P))"),
    ("Расскажи анекдот", None), ("Привет", None), ("Который час?", None), ("Сколько заряда в батарее?", None),
    ("Какие зоны есть?", None), ("Где ты?", None), ("Что ты умеешь?", None), ("Какая сегодня погода?", None),
    ("Спасибо, ты молодец", None), ("Что находится в {a}?", None), ("Какие зоны рядом с {a}?", None),
    ("42 это ответ на главный вопрос жизни", None),
]


def robot_rows(domain_text, n, seed):
    rng = random.Random(seed)
    for i in range(n):
        names = rng.sample(ZONES_EN if rng.random() < .6 else ZONES_RU, rng.randint(3, 7))
        objects = [["robot", "robot", "робот"]] + [[f"zone_{rng.randint(1, 40)}_{j}", "location", z]
                                                   for j, z in enumerate(names)]
        people = rng.sample(PEOPLE, rng.randint(0, 3))
        objects += [[f"person_{j}", "person", p] for j, p in enumerate(people)]
        cmd, goal = rng.choice([t for t in ROBOT_TEMPLATES if people or "{p}" not in t[0]])
        a, b = rng.sample(objects[1:1 + len(names)], 2)
        p, q = (rng.sample(objects[1 + len(names):], 2) if len(people) > 1 else
                [objects[-1], objects[-1]] if people else [None, None])
        text = cmd.format(a=a[2], b=b[2], p=p[2] if p else "", q=q[2] if q else "")
        if goal:
            goal = (goal.replace("R", "robot").replace("A", a[0]).replace("B", b[0])
                    .replace("P", p[0] if p else "").replace("Q", q[0] if q else ""))
        yield {"domain": domain_text, "objects": objects, "command": text, "goal": goal, "language": "ru"}, f"robot-{i:05}"


def convert(jobs, nl_prompt):
    """jobs: [(id, world dict)] -> [(id, result dict)] through one nl_prompt process."""
    stdin = "".join(json.dumps(w, ensure_ascii=False) + "\n" for _, w in jobs)
    out = subprocess.run([nl_prompt], input=stdin, capture_output=True, text=True, check=True).stdout.splitlines()
    assert len(out) == len(jobs), "nl_prompt lost lines"
    return [(rid, json.loads(line)) for (rid, _), line in zip(jobs, out)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--nl-prompt", required=True, help="robot_planner nl_prompt binary")
    p.add_argument("--robot-domain", required=True, help="robot_planner pddl/domain.pddl")
    p.add_argument("--data", default="dataset")
    p.add_argument("--out", default="dataset/runtime")
    p.add_argument("--robot-rows", type=int, default=3000, help="synthetic robot-domain rows in train")
    a = p.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    report = {}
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
            jobs += [(rid, w) for w, rid in robot_rows(Path(a.robot_domain).read_text(), a.robot_rows, 20261222)]
        rows, failed = [], Counter()
        for rid, res in convert(jobs, a.nl_prompt):
            if res["ok"]:
                msgs = res["messages"]
                # nl_goal's qwen3 template appends /no_think to the last user turn; Qwen's own
                # template (training) adds the same empty think block, so the texts then match.
                msgs[-2]["content"] += " /no_think"
                rows.append({"id": rid, "messages": msgs})
            else:
                failed[res["why"].split(":")[0]] += 1
        write_jsonl(out / f"{split}.jsonl", rows)
        none = sum(r["messages"][-1]["content"] == "NONE" for r in rows)
        report[split] = {"rows": len(rows), "none": none, "skipped_cases": dict(skipped), "failed": dict(failed)}
        print(split, json.dumps(report[split], ensure_ascii=False))
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
