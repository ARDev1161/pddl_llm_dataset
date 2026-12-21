"""Independent extension stream. Keep the 0.3 evaluation files frozen."""
import random
from .core import goal_text,parse_goal,solve
from .domains import DOMAINS,lit

DOCK = {
 "approach":("Drive to the charging station|Stop at the charger",
             "Подъедь к зарядной станции|Доберись до зарядки",
             "Priđi stanici za punjenje|Idi do punjača"),
 "connect":("Dock at the charger|Connect to the charging station",
            "Пристыкуйся к зарядке|Подключись к станции",
            "Spoji se sa punjačem|Priključi se na stanicu"),
 "charge":("Charge the battery completely|Get a full charge",
           "Зарядись полностью|Доведи заряд до ста процентов",
           "Napuni bateriju do kraja|Napuni bateriju do sto posto"),
 "return":("Recharge fully and return to where you started|Come back here fully charged",
           "Зарядись до конца и вернись сюда|Вернись на исходную позицию с полной батареей",
           "Napuni bateriju i vrati se ovde|Vrati se na početnu poziciju sa punom baterijom"),
 "stay":("Finish fully charged and docked|Charge fully and stay connected",
         "Зарядись и останься подключённым|Оставайся на станции с полной батареей и не отстыковывайся",
         "Napuni bateriju i ostani priključen|Ostani povezan sa punjačem sa punom baterijom"),
 "leave":("Get a full charge and disconnect|Finish fully charged but undocked",
          "Полностью зарядись и отстыкуйся|В конце батарея должна быть полной, а робот отключён от станции",
          "Napuni bateriju i odvoji se|Na kraju neka baterija bude puna, a robot odvojen od punjača"),
}
GROUPS=(("approach","connect","charge","return","stay","leave"),
        ("colour","instead","missing","blocked"),
        ("bring_two","swap","bring_back","pair_return"))
def extension(split_seed):
    rng=random.Random(split_seed+400000)
    rows=[]
    for lang in ("en","ru","sr"):
        # Contrastive examples share the same world, never the same request.
        for family,size in zip(GROUPS,(804,796,400)):
            for _ in range(size//len(family)):
                seed=rng.getrandbits(64)
                for case in family:
                    domain="docking" if family==GROUPS[0] else "home_delivery"
                    rows.append((DOMAINS[domain],lang,"extra_"+case,seed))
    rng.shuffle(rows)
    return rows

def example(d,lang,seed,idx,case):
    from .generate import input_text
    rng=random.Random(seed)
    i=("en","ru","sr").index(lang)
    task=case.removeprefix("extra_")
    def choose(*texts): return rng.choice(texts[i].split("|"))
    objects={}
    def add(t,label):
        k=t[0]+str(rng.randrange(100,9999))
        while k in objects: k=t[0]+str(rng.randrange(100,9999))
        objects[k]=dict(type=t,label=label)
        return k
    r=add("robot","robot")
    names=list((("office","kitchen","hall","storage","lobby"),
                ("кабинет","кухня","холл","кладовая","вестибюль"),
                ("kancelarija","kuhinja","hodnik","ostava","predvorje"))[i])
    rng.shuffle(names)
    a,b,c,z=[add("location",x) for x in names[:4]]
    edges=[(a,b),(b,c)]
    if task!="blocked": edges.append((c,z))
    initial=[(d.at,r,a)]+[("adjacent",u,v) for x,y in edges for u,v in [(x,y),(y,x)]]
    history=None
    status="ok"
    goals=[]
    if d.mode=="docking":
        dock=rng.choice([b,c,z])
        initial.append(("station",dock))
        full=lit("full",r)
        goals={"approach":[lit("position",r,dock)],"connect":[lit("docked",r,dock)],
               "charge":[full],"return":[full,lit("position",r,a)],
               "stay":[full,lit("docked",r,dock)],"leave":[full,lit("docked",r,dock,pos=False)]}[task]
        request=choose(*DOCK[task])
    else:
        colours=list(zip(["red","white","blue","green","yellow"],
                         ["красную","белую","синюю","зелёную","жёлтую"],
                         ["crvenu","belu","plavu","zelenu","žutu"]))
        rng.shuffle(colours)
        def cup(n):
            colour=colours[n][i]
            return (f"{colour} mug",f"{colour} кружку",f"{colour} šolju")[i]
        def label(n):
            return cup(n).replace("ую кружку","ая кружка").replace("юю кружку","яя кружка").replace("u šolju","a šolja")
        x,y,w=[add("target",label(n)) for n in range(3)]
        initial += [("free_hand",r),("requester_at",a),(d.target,x,z),(d.target,y,b),(d.target,w,c),
                    ("empty_cup",x),("empty_cup",y)]
        X,Y=cup(0),cup(1)
        send=lambda item,dest:lit(d.target,item,dest)
        goals=[send(x,a)]
        if task in ("colour","blocked","missing"):
            if task=="missing":
                X=cup(3)
                status="unknown_object"
            elif task=="blocked": status="unreachable"
            request=choose(f"Bring me the {X}|Fetch the {X} for me",f"Принеси мне {X}|Мне принеси {X}",f"Donesi mi {X}|Donesi {X} do mene")
        elif task=="instead":
            history=choose(f"User: Bring the {Y}.",f"Пользователь: Принеси {Y}.",f"Korisnik: Donesi {Y}.")
            request=choose(f"Actually, the {X} instead",f"Нет, лучше {X}",f"Ipak mi donesi {X}")
        elif task=="bring_two":
            request=choose(f"Bring the {X} and the {Y}",f"Принеси {X} и {Y}",f"Donesi mi {X} i {Y}")
            goals.append(send(y,a))
        elif task=="swap":
            request=choose(f"Swap the {X} and the {Y}",f"Поменяй местами {X} и {Y}",f"Zameni mesta za {X} i {Y}")
            goals=[send(x,b),send(y,z)]
        elif task=="bring_back":
            request=choose(f"Bring the {X} and finish where the mug was",f"Принеси {X} и вернись туда, где она стояла",f"Donesi {X} i vrati se tamo gde je stajala")
            goals.append(lit(d.at,r,z))
        elif task=="pair_return":
            request=choose(f"Bring the {Y} and the {X} and end at «{names[2]}»",f"Доставь мне {Y} и {X}, в конце будь в точке «{names[2]}»",f"Donesi mi {Y} i {X} i završi na lokaciji «{names[2]}»")
            goals.extend([send(y,a),lit(d.at,r,c)])
        else: raise ValueError(task)
    rng.shuffle(initial)
    if rng.random()<.3:
        request=choose("Please, ","Пожалуйста, ","Molim te, ")+request[0].lower()+request[1:]
    g=goal_text(goals) if status!="unknown_object" else None
    plan=solve(d,objects,initial,parse_goal(g,d.predicates,objects)) if status=="ok" else None
    if status=="ok" and not plan: raise ValueError(task)
    return dict(id=f"train-{idx:05}",domain=d.name,lang=lang,case=case,source_seed=seed,
                objects=objects,initial=initial,request=request,history=history,
                input=input_text(d,objects,initial,request,history,rng),
                output=dict(status=status,goal=g if status=="ok" else None),witness=plan,
                candidate_goal=g if status=="unreachable" else None)
