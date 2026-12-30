"""SLAM job semantics. Persistence is the responsibility of an external executor."""
from .domains import lit
from .core import goal_text
PHRASES={
 "build":[
 ["Build a map","Map the entire accessible floor","Explore this place and save the map","Map everywhere you can reach"],
 ["Построй карту","Составь карту помещения","Объедь всё доступное пространство и сохрани карту","Исследуй весь этаж и построй карту"],
 ["Napravi mapu","Mapiraj ceo dostupni prostor","Istraži prostor i sačuvaj mapu","Napravi kartu svega što možeš da obiđeš"]],
 "rebuild":[
 ["Rebuild the map","Remap from scratch","Start a brand new map without loading the old one","Discard the old SLAM state and map everything again"],
 ["Перестрой карту","Перестрой карту с нуля","Построй карту заново","Начни картирование с чистого листа","Объедь всё заново без использования старой карты"],
 ["Ponovo napravi mapu","Mapiraj sve iz početka","Kreni od nule i napravi novu mapu","Napravi novu mapu bez prethodne"]],
 "unsupported":[
 ["Delete the saved map","Show the map","Only save the current partial map"],
 ["Удали сохранённую карту","Покажи карту","Просто сохрани текущую неполную карту"],
 ["Obriši sačuvanu mapu","Prikaži mapu","Samo sačuvaj trenutnu nepotpunu mapu"]]}
def mapping_row(d,lang,rng,idx,case):
    from .generate import input_text,LANGS
    i=LANGS.index(lang)
    r="robot"+str(rng.randrange(1,500))
    j=f"job{idx:05}_{rng.randrange(1000000)}".replace('_','x')
    objects={r:dict(type="robot",label="mobile robot"),j:dict(type="job",label="current request")}
    prior=rng.choice([True,False])
    initial=[("pending",r,j)]+([("prior",r,j)] if prior else [])
    request=rng.choice(PHRASES[case][i])
    status="unsupported" if case=="unsupported" else "ok"
    plan=goal=None
    if status=="ok":
        empty=case=="rebuild" or not prior
        actions=["start-empty" if empty else "start-existing","explore-all","verify-and-save"]
        plan=[(a,r,j) for a in actions]
        goals=["covered","saved"]+(["fresh"] if case=="rebuild" else [])
        goal=goal_text([lit(p,r,j) for p in goals])
    return dict(id=f"train-{idx:05}",domain=d.name,lang=lang,case=case,objects=objects,
                initial=initial,request=request,history=None,witness=plan,candidate_goal=None,
                input=input_text(d,objects,initial,request,None,rng),output=dict(status=status,goal=goal))

def completion_allowed(job, evidence, *, rebuild):
    """Proposed executor boundary, not a ROS node. Fail closed on absent evidence."""
    if not job or evidence.get("job") != job:
        return False
    if rebuild and (evidence.get("empty_start_verified") is not True
                    or evidence.get("prior_loaded") is not False):
        return False
    required=("slam_healthy","coverage_verified","no_reachable_frontiers",
              "no_unresolved_passages","map_verified","commit_succeeded")
    return all(evidence.get(k) is True for k in required)

def require_mapping_goal(robot, job, *, rebuild, literals):
    """Check a parsed proposal against the caller's confirmed operation and job."""
    predicates={"covered","saved"}
    if rebuild:
        predicates.add("fresh")
    expected={(True,(name,robot,job)) for name in predicates}
    if literals!=expected:
        raise ValueError("mapping goal does not match confirmed request")
