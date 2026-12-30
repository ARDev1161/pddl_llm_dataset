"""Checks beyond plan validity. No general natural language equivalence claim."""
import json
import re
from .generate import from_seed
from .domains import DOMAINS
from .core import holds

def verify_source(row):
    split, idx = row["id"].split("-")
    d = DOMAINS[row["domain"]]
    if d.split != split and not (split=="stress" and row["case"].startswith("probe_")):
        raise ValueError("wrong split")
    expected = from_seed(d, row["lang"], row["source_seed"], int(idx), row["case"])
    # Normalize Python tuples as JSON arrays. Includes text, history, goal and witness.
    if json.dumps(expected,sort_keys=True) != json.dumps(row,sort_keys=True):
        raise ValueError("row differs from its source intent")

def verify_links(row, d, status, goal):
    facts = set(map(tuple,row["initial"]))
    objects = row["objects"]
    case = row["case"]
    if case.startswith(("aug_","probe_")):
        return
    if case.startswith("chat_"):
        if status=="ok" and holds(facts,goal): raise ValueError("empty chat plan")
        return
    if case.startswith("extra_"):
        if status=="ok" and holds(facts,goal): raise ValueError("empty extension plan")
        if case=="extra_blocked":
            from .core import parse_goal
            candidate=parse_goal(row["candidate_goal"],d.predicates,objects)
            _,item,dest=next(iter(candidate))[1]
            source=next(a[2] for a in facts if a[:2]==(d.target,item))
            if source==dest or any(a[0]=="adjacent" and source in a for a in facts):
                raise ValueError("isolated item proof failed")
        return
    if "dialogue_id" in row:
        if status=="ok" and holds(facts,goal): raise ValueError("trivial dialogue goal")
        if case.startswith("cup_"):
            x,y=next(iter(goal))[1][1:]
            if ("empty_cup",x) not in facts or ("requester_at",y) not in facts:
                raise ValueError("unverified cup or wrong user location")
        if case=="clarify" and status!="clarify": raise ValueError("unresolved slot")
        return
    if d.mode=="mapping":
        if status=="ok":
            _,r,j=next(a for a in facts if a[0]=="pending")
            expected={"saved","covered"}
            if case=="rebuild":
                expected.add("fresh")
            if goal!={(True,(p,r,j)) for p in expected}:
                raise ValueError("wrong mapping goal")
        return
    by_label={v["label"].casefold():k for k,v in objects.items()}
    if len(by_label)!=len(objects):
        raise ValueError("ambiguous inventory")
    labels=re.findall(r"«([^»]+)»",row["request"].casefold())
    ids=[by_label.get(label) for label in labels]
    if case=="unknown_object":
        if ids.count(None)!=1:
            raise ValueError("missing-object label is not unique")
        return
    if None in ids:
        raise ValueError("unresolved label")
    if case=="clarify" and len(set(ids))!=2:
        raise ValueError("ambiguous example needs two choices")
    if status!="ok":
        return
    if holds(facts,goal)!=(case=="already"):
        raise ValueError("uncontrolled trivial goal")
    if case=="context":
        refs=re.findall(r"«([^»]+)»",row["history"].casefold())
        ids.insert(0,by_label[refs[-1]])
    if case=="landmark":
        site=d.target if d.mode=="carry" else "sample_site" if d.mode=="assign" else "target_site"
        ids=[next(a[2] for a in facts if a[:2]==(site,ids[0]))]
    mentioned={v for _,a in goal for v in a[1:] if objects[v]["type"]!="robot"}
    if set(ids)!=mentioned:
        raise ValueError("goal entities disagree with request")
    for _,a in goal:
        if a[0]==d.target and len(a)==3:
            # Recipient-first constructions have reversed word order.
            if abs(ids.index(a[1])-ids.index(a[2]))!=1 and ids.count(a[2])==1:
                raise ValueError("destination binding mismatch")
