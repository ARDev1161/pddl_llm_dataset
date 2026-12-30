"""Deterministic gate for trusted, grounded constraints. No robot side effects."""
from dataclasses import dataclass
from .dialogue import question
from .core import parse_output, solve, holds
from .domains import domain_for

@dataclass(frozen=True)
class Decision:
    action: str
    message: str = ""
    goal: str | None = None

MESSAGES={
    "unknown_object":("I can't find the requested object. Which one did you mean?",
        "Не нахожу указанный объект. Какой ты имеешь в виду?",
        "Ne nalazim traženi predmet. Na koji misliš?"),
    "unreachable":("No plan meets those conditions. What can change?",
        "С этими условиями выполнить задачу не получается. Что можно изменить?",
        "Zadatak nije izvodljiv pod tim uslovima. Šta može da se promeni?"),
    "unsupported":("I can't perform that operation. What should I do instead?",
        "Этого я пока не умею. Что сделать вместо этого?",
        "To još ne umem. Šta da uradim umesto toga?"),
    "conflict":("The conditions conflict. Which one should I keep?",
        "Условия несовместимы. Какое из них оставить?",
        "Uslovi su nespojivi. Koji da zadržim?"),
    "unknown_empty":("I can't verify an empty cup. Where can I find one?",
        "Не знаю, какая из подходящих кружек пустая. Где её найти?",
        "Ne mogu da potvrdim koja je šolja prazna. Gde da je potražim?"),
    "missing_user":("Where should I bring it?", "Куда принести?", "Gde da donesem?"),
    "missing_robot":("I cannot localize myself. Can you help me locate the starting point?",
        "Не могу определить своё положение. Где я сейчас?",
        "Ne mogu da odredim svoj položaj. Gde sam sada?"),
    "mismatch":("I could not match the request. Could you rephrase it?",
        "Не удалось однозначно разобрать команду. Можешь переформулировать?",
        "Nisam razumeo zahtev. Možeš li da ga preformulišeš?"),
}

def ask(reason,lang,pending=False):
    if pending: return Decision("wait")
    return Decision("ask",MESSAGES[reason][("en","ru","sr").index(lang)])

def gate(row,raw,*,allowed_goals,pending=False,cancelled=False):
    """Use caller-confirmed literal sets, never the proposal itself as the allowlist.
    pending=True means the same unresolved request was already queried.
    """
    if cancelled: return Decision("cancel")
    lang=row["lang"]
    d=domain_for(row)
    objects=row["objects"]
    import json
    try:
        status,goal=parse_output(raw,d.predicates,objects)
        if status=="cancelled": return Decision("cancel")
        if status=="clarify" and len(allowed_goals)==1:
            # A trusted, fully resolved task takes precedence over a needless question.
            from .core import goal_text
            raw=json.dumps(dict(status="ok",goal=goal_text(sorted(next(iter(allowed_goals))))))
            status,goal=parse_output(raw,d.predicates,objects)
        if status=="clarify":
            if pending: return Decision("wait")
            obj=json.loads(raw)
            return Decision("ask",question(obj["slot"],obj["choices"],objects,lang))
        if status!="ok": return ask(status,lang,pending)
        if goal not in allowed_goals: return ask("mismatch",lang,pending)
        if holds(set(map(tuple,row["initial"])),goal): return Decision("done")
        plan=solve(d,objects,row["initial"],goal,limit=10000)
        if plan is None: return ask("unreachable",lang,pending)
        return Decision("plan",goal=json.loads(raw)["goal"])
    except TimeoutError:
        return Decision("retry_planner")
    except (ValueError,KeyError,TypeError,RecursionError):
        return Decision("retry_parser")

def cup_decision(d,objects,initial,lang,*,required=None,exclude=None,pending=False):
    """required contains all IDs matching explicit constraints. None means no preference."""
    from .cups import choose_cup
    if required is not None: required=frozenset(required)
    facts=set(map(tuple,initial))
    if sum(a[0]=="requester_at" for a in facts)!=1: return ask("missing_user",lang,pending)
    if sum(a[0]==d.at for a in facts)!=1: return ask("missing_robot",lang,pending)
    candidates={k for k,v in objects.items() if v["type"]=="target"}-{exclude}
    if required is not None: candidates.intersection_update(required)
    if not candidates: return ask("unknown_object",lang,pending)
    if not any(("empty_cup",k) in facts for k in candidates):
        return ask("unknown_empty",lang,pending)
    try:
        result=choose_cup(d,objects,initial,exclude,required=candidates)
    except TimeoutError:
        return Decision("retry_planner")
    if result is None: return ask("unreachable",lang,pending)
    _,_,goal,plan=result
    return Decision("plan",goal=goal) if plan else Decision("done")
