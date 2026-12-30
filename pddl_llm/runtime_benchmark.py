"""Exact, typed goal evaluation for runtime morphology chat JSONL files.

Use --predictions with rows {"id": "...", "answer": "..."} or --gold-audit
to validate the generated targets (not a model benchmark). Flat morphology
fixtures have no type inheritance; do not apply this strict checker to other
schemas with subtype relationships not printed by nl_prompt.
"""
import argparse
from collections import Counter, defaultdict
import json
import re
from pathlib import Path
from .core import parse_goal, read_jsonl

def schema(row):
    system = row["messages"][0]["content"]
    pred_text = system.split("Goal predicates:\n", 1)[1].split("Objects (other names):\n", 1)[0]
    obj_text = system.split("Objects (other names):\n", 1)[1].split("Words marked [=x]", 1)[0]
    preds, objs = {}, {}
    for line in pred_text.splitlines():
        m = re.match(r"^\(\s*([\w-]+)\s*(.*?)\)\s*(?:;.*)?$",line)
        if not m: raise ValueError("predicate declaration")
        key, args = m.groups()
        tokens = args.split()
        if len(tokens)%3 or any(tokens[i+1]!="-" or not tokens[i].startswith("?") for i in range(0,len(tokens),3)):
            raise ValueError("parameter declaration")
        preds[key.lower()]={"types":[tokens[i+2].lower() for i in range(0,len(tokens),3)]}
    for line in obj_text.splitlines():
        m=re.match(r"^(\S+)\s+-\s+(\S+)(?:\s+\(.*\))?$",line)
        if not m:raise ValueError("object declaration")
        key,typ=m.groups()
        if key.lower() in objs:raise ValueError("duplicate object label")
        objs[key.lower()]={"type":typ.lower()}
    if not preds or not objs:raise ValueError("empty schema")
    return preds,objs

def canonical(row, answer):
    if not isinstance(answer,str): raise ValueError("not text")
    answer=answer.strip()
    if answer=="NONE":return None
    p,o=schema(row)
    result=parse_goal(answer,p,o)
    if any(not positive for positive,_ in result):
        raise ValueError("negative goal is unsupported by this runtime grammar")
    return result

def score(row, answer):
    expected=canonical(row,row["messages"][-1]["content"])
    try:actual=canonical(row,answer)
    except (ValueError,KeyError,IndexError):return "invalid"
    if actual==expected:return "exact"
    if expected is None:return "false_accept"
    if actual is None:return "false_reject"
    return "wrong_goal"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",required=True)
    p.add_argument("--out",required=True)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--predictions",help="JSONL with id and answer")
    g.add_argument("--gold-audit",action="store_true")
    p.add_argument("--tokenizer",help="Optional locally available HF tokenizer; verify token budget with exact training encoder")
    p.add_argument("--max-length",type=int,default=1024)
    a=p.parse_args()
    rows=list(read_jsonl(a.data))
    ids=[r["id"] for r in rows]
    if len(ids)!=len(set(ids)):raise ValueError("duplicate input ID")
    if not rows:raise ValueError("empty input")
    pred={}
    if a.predictions:
        for r in read_jsonl(a.predictions):
            if r["id"] in pred:raise ValueError("duplicate prediction ID")
            pred[r["id"]]=r["answer"]
        if set(pred)!=set(ids):raise ValueError("missing or unexpected prediction IDs")
    overall=Counter();groups=defaultdict(Counter);max_tokens=0
    if a.tokenizer:
        from transformers import AutoTokenizer
        from .train import encode
        tokenizer=AutoTokenizer.from_pretrained(a.tokenizer,local_files_only=True,trust_remote_code=False)
    for row in rows:
        answer=row["messages"][-1]["content"] if a.gold_audit else pred[row["id"]]
        result=score(row,answer)
        overall[result]+=1
        for key in ("morphology","lang","intent","schema_variant"):
            groups[f"{key}:{row.get(key,'unknown')}"][result]+=1
        if a.tokenizer:
            max_tokens=max(max_tokens,len(encode(tokenizer,row,a.max_length)["input_ids"]))
    report={"gold_audit_only":a.gold_audit,"rows":len(rows),"outcomes":dict(overall),
            "exact_fraction":overall["exact"]/len(rows),"groups":{k:dict(v) for k,v in sorted(groups.items())}}
    if a.tokenizer:report["max_tokens"]=max_tokens
    Path(a.out).parent.mkdir(parents=True,exist_ok=True)
    Path(a.out).write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="groups"}))
    if a.gold_audit and overall["exact"]!=len(rows):raise SystemExit(1)
if __name__=="__main__":main()
