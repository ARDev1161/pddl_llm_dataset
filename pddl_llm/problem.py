import argparse
from pathlib import Path
from .core import read_jsonl,atom
from .domains import DOMAINS,domain_for
def problem(row):
    g=row["output"]["goal"] or row["candidate_goal"]
    if g is None: raise ValueError("no formal goal for this status")
    objects=" ".join(f"{k} - {v['type']}" for k,v in row["objects"].items())
    init=" ".join(atom(a) for a in row["initial"])
    return f"(define (problem {row['id']})\n (:domain {row['domain']})\n (:objects {objects})\n (:init {init})\n (:goal {g})\n)\n"
def main():
    p=argparse.ArgumentParser();p.add_argument("dataset");p.add_argument("id");p.add_argument("output");a=p.parse_args()
    row=next(r for r in read_jsonl(a.dataset) if r["id"]==a.id)
    Path(a.output).write_text(problem(row))
    Path(str(a.output)+".domain.pddl").write_text(domain_for(row).pddl())
if __name__=="__main__":main()
