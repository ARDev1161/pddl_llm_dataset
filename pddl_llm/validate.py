"""Audit dataset integrity; positive witnesses and negative reachability proofs."""
import argparse, hashlib, json
from collections import Counter
from pathlib import Path
from .core import read_jsonl,parse_goal,parse_output,replay,holds,solve,atom
from .domains import DOMAINS,domain_for
from .generate import COUNTS,signature
from .audit import verify_source, verify_links

def check(row, exhaustive=False):
    verify_source(row)
    d=domain_for(row); objects=row["objects"]; initial=row["initial"]
    for a in initial: parse_goal("(and "+atom(a)+")",d.predicates,objects)
    status,goal=parse_output(json.dumps(row["output"]),d.predicates,objects)
    verify_links(row,d,status,goal)
    if status=="ok":
        if row["witness"] is None or not holds(replay(d,objects,initial,row["witness"]),goal):
            raise ValueError("invalid witness")
        if exhaustive and solve(d,objects,initial,goal) is None: raise ValueError("BFS disagrees")
    elif status in ("unreachable","conflict"):
        candidate=parse_goal(row["candidate_goal"],d.predicates,objects)
        ats=[a for p,a in candidate if p and a[0]==d.at]
        if row["case"] in ("extra_blocked","aug_blocked","probe_blocked"):
            if solve(d,objects,initial,candidate) is not None: raise ValueError("reachable item")
        elif status=="conflict":
            # Initial and all moves maintain exactly one at(r,*) per robot.
            if len(ats)!=2 or ats[0][1]!=ats[1][1] or ats[0][2]==ats[1][2]: raise ValueError("no conflict proof")
        else:
            if len(ats)!=1: raise ValueError("invalid reachability query")
            _,r,dest=ats[0]; starts=[a[2] for a in initial if a[:2]==[d.at,r] or tuple(a[:2])==(d.at,r)]
            seen=set(starts)
            while True:
                nxt=seen|{b for p,a,b in (a for a in initial if a[0]=="adjacent") if a in seen}
                if nxt==seen: break
                seen=nxt
            if dest in seen: raise ValueError("reachable destination")
        if exhaustive and solve(d,objects,initial,candidate) is not None: raise ValueError("BFS disagrees")
    elif row["witness"] is not None: raise ValueError("non-ok witness")
    return status

def validate(root, exhaustive_sample=0):
    root=Path(root); manifest=json.loads((root/"dataset/manifest.json").read_text())
    counts={}; ids=set(); inputs=set(); domains=set(); report={}
    earlier=set()
    for split,count in COUNTS.items():
        path=root/"dataset"/f"{split}.jsonl"
        assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest["splits"][split]["sha256"]
        phrases=set(); extras=Counter()
        stats=Counter(); ds=set(); langs=Counter(); cases=Counter()
        for i,row in enumerate(read_jsonl(path)):
            if row["id"] in ids or row["input"] in inputs: raise ValueError("duplicate row/input")
            if DOMAINS[row["domain"]].split!=split: raise ValueError("domain leakage")
            ids.add(row["id"]); inputs.add(row["input"]); ds.add(row["domain"]); langs[row["lang"]]+=1; cases[row["case"]]+=1
            phrases.add(signature(row["request"]))
            extras["aliased"]+=bool(row.get("aliases"))
            extras["disfluency"]+=bool(row.get("speech_noise"))
            extras["empty_plan"]+=row["witness"]==[]
            try: stats[check(row, i<exhaustive_sample)]+=1
            except Exception as exc: raise ValueError(row["id"]) from exc
        assert sum(stats.values())==count and not domains&ds
        assert dict(stats)==manifest["splits"][split]["status"]
        assert dict(langs)==manifest["splits"][split]["languages"]
        assert dict(cases)==manifest["splits"][split]["cases"]
        if earlier & phrases: raise ValueError("shared request template")
        earlier.update(phrases)
        domains|=ds; report[split]={"templates":len(phrases),"extras":dict(extras),"count":count,"status":dict(stats),"langs":dict(langs),"domains":sorted(ds)}
    for d in DOMAINS.values(): assert (root/"domains"/f"{d.name}.pddl").read_text()==d.pddl()
    from .augment import check_groups
    stress=list(read_jsonl(root/"dataset/stress.jsonl"))
    for row in stress:
        if row["input"] in inputs: raise ValueError("stress leakage")
        inputs.add(row["input"])
        check(row)
    if check_groups(stress)!=30: raise ValueError("stress size")
    if check_groups(read_jsonl(root/"dataset/train.jsonl"))!=1500: raise ValueError("train groups")
    return report
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",default=".");p.add_argument("--bfs-sample",type=int,default=0);a=p.parse_args()
    print(json.dumps(validate(a.root,a.bfs_sample),indent=2))
if __name__=="__main__":main()
