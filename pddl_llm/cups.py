"""Generic cup delivery and corrections. Occupancy and requester pose are observations."""
from .core import goal_text,parse_goal,solve
from .domains import lit

def choose_cup(d,objects,initial,exclude=None,*,required=None):
    facts=set(map(tuple,initial))
    starts=[(r,p) for pred,r,p in (a for a in facts if a[0]==d.at)]
    users=[a[1] for a in facts if a[0]=="requester_at"]
    if len(starts)!=1 or len(users)!=1: return None
    r,start=starts[0]
    distance={start:0}
    frontier=[start]
    for p in frontier:
        for fact in facts:
            if fact[:2]==("adjacent",p) and fact[2] not in distance:
                distance[fact[2]]=distance[p]+1
                frontier.append(fact[2])
    candidates=[]
    for fact in facts:
        if fact[0]!=d.target: continue
        _,x,p=fact
        if (required is not None and x not in required) or x==exclude or ("empty_cup",x) not in facts or p not in distance: continue
        g=goal_text([lit(d.target,x,users[0])])
        plan=solve(d,objects,initial,parse_goal(g,d.predicates,objects))
        if plan is not None: candidates.append((distance[p],x,g,plan))
    return min(candidates,default=None)

def cup_row(d,lang,rng,idx,case,seed):
    from .generate import input_text,say
    objects={}
    def add(t,label):
        key=t[0]+str(rng.randrange(100,9999))
        while key in objects: key=t[0]+str(rng.randrange(100,9999))
        objects[key]=dict(type=t,label=label)
        return key
    r=add("robot","robot")
    home=add("location",say(lang,("office","кабинет","kancelarija")))
    near=add("location",say(lang,("kitchen","кухня","kuhinja")))
    far=add("location",say(lang,("pantry","кладовая","ostava")))
    cups=[add("target",label) for label in say(lang,(
        ["red mug","white mug","blue mug"],["красная кружка","белая кружка","синяя кружка"],
        ["crvena šolja","bela šolja","plava šolja"]))]
    rng.shuffle(cups)
    facts=[(d.at,r,home),("requester_at",home),("free_hand",r),
           ("adjacent",home,near),("adjacent",near,home),("adjacent",near,far),("adjacent",far,near),
           (d.target,cups[0],near),(d.target,cups[1],far),(d.target,cups[2],near),
           ("empty_cup",cups[0]),("empty_cup",cups[1])]
    rng.shuffle(facts)
    request=rng.choice(say(lang,(["Bring me a mug","Get me any empty cup","I need a cup"],
        ["Принеси кружку","Принеси мне любую пустую кружку","Мне нужна кружка","Сгоняй за кружкой"],
        ["Donesi mi šolju","Daj mi bilo koju praznu šolju","Treba mi šolja"])))
    history=None
    _,first,g,plan=choose_cup(d,objects,facts)
    if case=="cup_other":
        history="User: "+request+"\nRobot: "+say(lang,("Delivered","Доставлено","Dostavljeno"))+" «"+objects[first]["label"]+"»."
        facts.remove((d.target,first,near))
        facts.append((d.target,first,home))
        request=rng.choice(say(lang,(["No, get me another one","I meant the other empty mug"],
            ["Нет, принеси другую","Я имел в виду другую пустую кружку","Не эту, другую"],
            ["Ne tu, donesi drugu","Mislio sam na drugu praznu šolju"])))
        _,_,g,plan=choose_cup(d,objects,facts,first)
    return dict(id=f"train-{idx:05}",domain=d.name,lang=lang,case=case,source_seed=seed,
                dialogue_id=f"train-{seed}",objects=objects,initial=facts,request=request,history=history,
                input=input_text(d,objects,facts,request,history,rng),output=dict(status="ok",goal=g),
                witness=plan,candidate_goal=None)
