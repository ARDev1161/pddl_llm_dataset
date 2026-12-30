"""Controlled six-way contrasts. Each group uses a single latent world."""
import random
from collections import defaultdict
from .domains import DOMAINS,lit
from .core import goal_text,parse_goal,solve

KINDS=("base","reword","reorder","rename","change","blocked")
FAMILIES=("home_delivery","docking","warehouse","inventory","maintenance")
# Last phrase is reserved for a separate diagnostic set.
TEXT={
    "home_delivery":(
        ("Bring me an empty mug","I could use a mug, any empty one will do","Could you fetch whichever mug is empty"),
        ("Принеси пустую кружку","Мне бы кружку, любую, лишь бы пустую","Сходи за кружкой, только чтобы внутри ничего не было"),
        ("Donesi mi praznu šolju","Treba mi šolja, bilo koja prazna","Možeš li mi doneti neku šolju bez sadržaja")),
    "docking":(
        ("Drive up to the charging point","Head for the place where you charge","Go where the charging unit is located"),
        ("Езжай туда, где стоит зарядная станция","Доберись до места зарядки","Подъедь к месту, где заряжаешься"),
        ("Idi tamo gde je stanica za punjenje","Dođi do mesta za punjenje","Odvezi se tamo gde puniš bateriju")),
    "landmark":(
        ("Go to the area containing «{}»","Meet me where «{}» is located","Reach the zone marked by the presence of «{}»"),
        ("Подъедь туда, где находится «{}»","Езжай в зону с объектом «{}»","Найди место, где сейчас «{}», и остановись там"),
        ("Idi do zone u kojoj je «{}»","Dođi tamo gde se nalazi «{}»","Zaustavi se u oblasti u kojoj se nalazi «{}»"))}

def stream(seed,probe=False):
    rng=random.Random(seed+(900012 if probe else 900011))
    entries=[]
    for lang in ("en","ru","sr"):
        for name in FAMILIES:
            for _ in range(2 if probe else 100):
                k=rng.getrandbits(63)
                for kind in KINDS:
                    entries.append((DOMAINS[name],lang,("probe_" if probe else "aug_")+kind,k))
    if not probe: rng.shuffle(entries)
    return entries

def build(d,lang,key,idx,case):
    from .generate import input_text
    rng=random.Random(key)
    prefix,kind=case.split("_")
    probe=prefix=="probe"
    i=("en","ru","sr").index(lang)
    objects={}
    def add(t,label):
        k=t[0]+str(rng.randrange(100,9999))
        while k in objects: k=t[0]+str(rng.randrange(100,9999))
        objects[k]=dict(type=t,label=label)
        return k
    r=add("robot","robot")
    a,b,c,e=[add("location",s) for s in rng.sample(
        (["hall","kitchen","office","lobby","garage","storage"],
         ["холл","кухня","кабинет","вестибюль","гараж","склад"],
         ["hodnik","kuhinja","kancelarija","predvorje","garaža","skladište"])[i],4)]
    edges=[(a,b),(a,c),(c,e)]
    if kind=="blocked": edges.remove((a,b))
    facts=[(d.at,r,a)]+[("adjacent",x,y) for u,v in edges for x,y in ((u,v),(v,u))]
    change=kind=="change"
    dest=c if change else b
    family=d.name if d.name in TEXT else "landmark"
    label=""
    if family=="docking":
        facts.append(("station",dest))
    else:
        tags=rng.sample("ABCDEFGH",3)
        targets=[add("target",d.labels[i]+" "+tag+str(rng.randrange(10,99))) for tag in tags]
        x,y,z=targets
        label=objects[x]["label"]
        site=d.target if d.mode=="carry" else "target_site"
        if family=="home_delivery":
            facts.extend([("requester_at",a),("empty_cup",y if change else x)])
        if d.mode=="carry": facts.append(("free_hand",r))
        facts.extend([(site,x,b if family=="home_delivery" else dest),(site,y,c),(site,z,e)])
    goal=lit(d.target,y if change else x,a) if family=="home_delivery" else lit(d.at,r,dest)
    phrases=TEXT[family][i]
    if probe:
        text=phrases[2]
        if kind=="reword": text=("Well, ","Слушай, ","Pa, ")[i]+text.lower()
    else:
        flip=rng.randrange(2)
        text=phrases[flip ^ int(kind=="reword")]
    request=text.format(label)
    if rng.random()<.4: request=("Please, ","Пожалуйста, ","Molim te, ")[i]+request[0].lower()+request[1:]
    if kind=="rename":
        names={k:"id"+str(n) for k,n in zip(objects,rng.sample(range(10000,99000),len(objects)))}
        objects={names[k]:v for k,v in objects.items()}
        facts=[(p,*[names[x] for x in args]) for p,*args in facts]
        goal=lit(goal[1][0],*[names[x] for x in goal[1][1:]])
    g=goal_text([goal])
    plan=solve(d,objects,facts,parse_goal(g,d.predicates,objects))
    if (plan is None)!=(kind=="blocked") or plan==[]: raise ValueError("wrong counterfactual")
    status="unreachable" if plan is None else "ok"
    prompt=input_text(d,objects,facts,request,None,random.Random(key+int(kind=="reorder")))
    return dict(id=f"{'stress' if probe else 'train'}-{idx:05}",domain=d.name,lang=lang,case=case,
        source_seed=key,group=f"{prefix}-{key}",objects=objects,initial=facts,request=request,
        history=None,input=prompt,output=dict(status=status,goal=g if plan else None),
        witness=plan,candidate_goal=None if plan else g)

def check_groups(rows):
    groups=defaultdict(dict)
    for row in rows:
        if "group" not in row: continue
        group=groups[row["group"]]
        kind=row["case"].split("_")[1]
        if kind in group: raise ValueError("duplicate variant")
        group[kind]=row
    for key,g in groups.items():
        if set(g)!=set(KINDS): raise ValueError("incomplete group")
        b=g["base"]
        for k in ("reword","reorder"):
            if any(b[f]!=g[k][f] for f in ("initial","objects","output")) or b["input"]==g[k]["input"]:
                raise ValueError("invariance failed")
        if g["reword"]["request"]==b["request"]: raise ValueError("identical rewording")
        if any(g[k]["request"]!=b["request"] for k in KINDS if k!="reword"): raise ValueError("request drift")
        if g["change"]["output"]==b["output"] or g["blocked"]["candidate_goal"]!=b["output"]["goal"]:
            raise ValueError("wrong change")
        def semantic(row):
            d=DOMAINS[row["domain"]]
            goal=parse_goal(row["output"]["goal"],d.predicates,row["objects"])
            return {(positive,p,tuple(row["objects"][a]["label"] for a in args)) for positive,(p,*args) in goal}
        if semantic(g["rename"])!=semantic(b) or set(b["objects"])&set(g["rename"]["objects"]):
            raise ValueError("incorrect entity renaming")
    return len(groups)
