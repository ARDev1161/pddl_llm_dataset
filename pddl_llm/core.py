"""Typed, grounded STRIPS subset: conjunctions and negative goal literals."""
import re
from dataclasses import dataclass
from itertools import product
from collections import deque
import json
from pathlib import Path

Atom = tuple[str, ...]
Literal = tuple[bool, Atom]
STATUSES = {"ok", "cancelled", "clarify", "unknown_object", "unsupported", "conflict", "unreachable"}
SYSTEM = """Translate the user's request into a final-state PDDL goal, not a plan.
Return a JSON object with status and goal. Only clarify adds slot and choices.
For clarify, choose one blocking slot (target, destination, recipient, map_mode)
and list two matching IDs in lexical order, or ["build","rebuild"] for map_mode.
Do not ask about optional preferences. Respect explicit choices and corrections.
When either listed choice is acceptable choose the first. A generic request for
a cup means any reachable verified empty cup delivered to the user's location.
Use requester_at for the destination. Prefer the closest empty cup by graph
distance from the robot, breaking ties by ID. A correction requesting another
cup excludes the previous one. A specific personal cup requires identification.
A repeated ambiguous reply remains clarify. Cancellation means cancelled.
Status is one of ok, cancelled, clarify
(ambiguous or missing required information), unknown_object (explicit missing object),
unsupported (outside the domain or requires temporal/conditional behavior), conflict
(mutually incompatible requested conditions), unreachable (goal known to be impossible
in the given world). For ok, goal is a string '(and ...)' containing ground literals;
negative literals use '(not (predicate ...))'. Otherwise goal is null.
For mapping, require covered and saved for the current job. A rebuild also requires fresh. Never infer fresh solely from lack of a prior map.
Use only declared predicates and object IDs, not display labels. Resolve labels and
dialogue history. Do not add conditions merely because they are necessary intermediate
steps. Interpret the initial state under the closed-world assumption. Do not invent
a destination or object. Predicate meanings are provided in English. Each robot occupies exactly one location;
robots can move only along listed directed adjacent links. A carried/stored item has at
most one location, and an assigned sample has at most one recipient."""
def atom(a): return "(" + " ".join(a) + ")"
def goal_text(lits):
    return "(and " + " ".join(atom(a) if pos else "(not " + atom(a) + ")" for pos,a in lits) + ")"
def parse_goal(s, predicates, objects):
    if not isinstance(s,str): raise ValueError("goal must be string")
    tokens = re.findall(r"[()]|[^\s()]+", s.lower())
    def expr(i):
        if i >= len(tokens) or tokens[i] != "(": raise ValueError("expected (")
        out=[]; i+=1
        while i < len(tokens) and tokens[i] != ")":
            if tokens[i]=="(": child,i=expr(i); out.append(child)
            else: out.append(tokens[i]); i+=1
        if i>=len(tokens): raise ValueError("unclosed expression")
        return out,i+1
    tree,end=expr(0)
    if end!=len(tokens) or not tree or tree[0]!="and" or len(tree)<2: raise ValueError("expected nonempty and")
    result=set()
    for entry in tree[1:]:
        if not isinstance(entry,list) or not entry: raise ValueError("literal")
        pos=entry[0]!="not"
        if not pos:
            if len(entry)!=2 or not isinstance(entry[1],list): raise ValueError("not")
            entry=entry[1]
        if not entry or any(not isinstance(x,str) for x in entry): raise ValueError("ground atom")
        p,*args=entry
        if p not in predicates: raise ValueError("unknown predicate "+p)
        types=predicates[p]["types"]
        if len(args)!=len(types): raise ValueError("arity")
        if any(a not in objects or objects[a]["type"]!=t for a,t in zip(args,types)): raise ValueError("object/type")
        result.add((pos,tuple(entry)))
    if any((not p,a) in result for p,a in result): raise ValueError("contradictory literals")
    return frozenset(result)
def parse_output(text,predicates,objects):
    obj=json.loads(text)
    if not isinstance(obj,dict) or obj.get("status") not in STATUSES: raise ValueError("output schema")
    if obj["status"]=="clarify":
        from .dialogue import question
        if set(obj)!={"status","goal","slot","choices"} or obj["goal"] is not None: raise ValueError("clarification schema")
        if not isinstance(obj["choices"],list) or not all(isinstance(x,str) for x in obj["choices"]): raise ValueError("choices")
        if obj["slot"]=="map_mode" and "fresh" not in predicates: raise ValueError("not mapping")
        question(obj["slot"],obj["choices"],objects,"en")
        return "clarify",None
    if set(obj)!={"status","goal"}: raise ValueError("output schema")
    if obj["status"]=="ok": return obj["status"],parse_goal(obj["goal"],predicates,objects)
    if obj["goal"] is not None: raise ValueError("non-ok requires null")
    return obj["status"],None
def holds(state,lits): return all((a in state)==p for p,a in lits)
@dataclass(frozen=True)
class Action:
    name:str
    params:tuple
    pre:tuple
    effects:tuple
    def ground(self,args,objects):
        if len(args)!=len(self.params) or any(objects.get(a,{}).get("type")!=t for a,(_,t) in zip(args,self.params)):
            raise ValueError("action type")
        env=dict(zip((v for v,t in self.params),args))
        def sub(lits): return tuple((p,tuple(env.get(v,v) for v in a)) for p,a in lits)
        return sub(self.pre),sub(self.effects)
def apply(state,pre,effects):
    if not holds(state,pre): raise ValueError("inapplicable action")
    return (state-{a for p,a in effects if not p}) | {a for p,a in effects if p}
def replay(domain,objects,initial,plan):
    state=frozenset(map(tuple,initial)); actions={a.name:a for a in domain.actions}
    for name,*args in plan:
        pre,eff=actions[name].ground(args,objects)
        state=apply(state,pre,eff)
    return state
def solve(domain,objects,initial,goal,limit=100000):
    """Complete BFS if exhausted; None means proven unreachable, timeout raises."""
    grounded=[]
    bytype={t:[o for o,v in objects.items() if v["type"]==t] for t in domain.types}
    for a in domain.actions:
        for args in product(*(bytype[t] for _,t in a.params)):
            pre,eff=a.ground(args,objects)
            grounded.append(((a.name,*args),pre,eff))
    initial=frozenset(map(tuple,initial))
    q=deque([(initial,[])]); seen={initial}
    while q:
        state,plan=q.popleft()
        if holds(state,goal): return plan
        for action,pre,eff in grounded:
            if not holds(state,pre): continue
            nxt=apply(state,pre,eff)
            if nxt not in seen:
                if len(seen)>=limit: raise TimeoutError("state limit")
                seen.add(nxt); q.append((nxt,plan+[action]))
    return None
def read_jsonl(path):
    with open(path,encoding="utf-8") as f:
        for line in f:
            if line.strip(): yield json.loads(line)
def write_jsonl(path,rows):
    with open(path,"w",encoding="utf-8") as f:
        for row in rows: f.write(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n")
def messages(row,answer=False):
    if "messages" in row:  # runtime format (pddl_llm.runtime): chat built by robot_planner nl_goal
        return row["messages"] if answer else row["messages"][:-1]
    result=[{"role":"system","content":SYSTEM},{"role":"user","content":row["input"]}]
    if answer: result.append({"role":"assistant","content":json.dumps(row["output"],ensure_ascii=False,separators=(",",":"))})
    return result
