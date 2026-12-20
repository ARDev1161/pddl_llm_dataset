"""Deterministic synthetic commands paired with typed goals and executable witnesses."""
import argparse, hashlib, json, random
from collections import Counter, deque
from pathlib import Path
from .core import atom, goal_text, write_jsonl, messages, replay, holds, parse_goal
from .domains import DOMAINS, lit

LANGS=("en","ru","sr")
COUNTS={"train":15000,"validation":1500,"test":2000}
# Explicit semantics for each operation, not an unconstrained text generator.
VERBS={
 "checked":("Inspect","Проверь","Proveri"),
 "clean":("Clean","Очисти","Očisti"),
 "enabled":("Switch on","Включи","Uključi"),
 "unlocked":("Unlock","Разблокируй","Otključaj"),
 "registered":("Register","Зарегистрируй","Registruj"),
 "irrigating":("Open the irrigation valve","Открой клапан полива","Otvori ventil za navodnjavanje"),
 "surveyed":("Survey","Обследуй","Istraži"),
 "certified":("Certify after inspection","Проверь и сертифицируй","Pregledaj i sertifikuj"),
}
REVERSE={"enabled":("Switch off","Выключи","Isključi"),"unlocked":("Lock","Заблокируй","Zaključaj"),"irrigating":("Close the irrigation valve","Закрой клапан полива","Zatvori ventil za navodnjavanje")}
def choose(rng,variants): return rng.choice(variants)
def say(lang,phrases): return phrases[LANGS.index(lang)]
def quote(x): return "«"+x+"»"
def command(d,lang,rng,x,dest=None,neg=False):
    x=quote(x); y=quote(dest) if dest else None
    if d.mode=="carry":
        return choose(rng,say(lang,(
            [f"Bring {x} to {y}",f"Deliver {x} to {y}",f"Leave {x} in {y}",f"I need {x} at {y}",f"Move {x} into {y}"],
            [f"Принеси {x} в {y}",f"Доставь {x} в {y}",f"Оставь предмет {x} в {y}",f"Мне нужно, чтобы {x} находился в {y}",f"Перенеси {x} в {y}"],
            [f"Odnesi {x} u {y}",f"Dostavi {x} na {y}",f"Ostavi {x} u {y}",f"Treba mi {x} na lokaciji {y}",f"Premesti {x} u {y}"])))
    if d.mode=="assign":
        return choose(rng,say(lang,(
            [f"Assign {x} to {y}",f"Make {y} the recipient of {x}",f"Allocate {x} to {y}"],
            [f"Назначь {x} получателю {y}",f"Закрепи {x} за {y}",f"Получателем образца {x} должен стать {y}"],
            [f"Dodeli {x} primaocu {y}",f"Odredi {y} kao primaoca za {x}",f"Pridruži {x} primaocu {y}"])))
    verb=say(lang,REVERSE[d.target] if neg else VERBS[d.target])
    return choose(rng,say(lang,([f"{verb} {x}",f"Please: {verb.lower()} {x}",f"The task is to {verb.lower()} {x}"],[f"{verb} {x}",f"Пожалуйста, {verb.lower()} {x}",f"Задача: {verb.lower()} {x}"],[f"{verb} {x}",f"Molim te, {verb.lower()} {x}",f"Zadatak: {verb.lower()} {x}"])))
def nav(lang,rng,y):
    y=quote(y)
    return choose(rng,say(lang,([f"Go to {y}",f"End up at {y}",f"Finish at {y}"],[f"Поезжай в {y}",f"Окажись в {y}",f"Закончи работу в {y}"],[f"Idi do {y}",f"Završi na lokaciji {y}",f"Na kraju budi u {y}"])))
def input_text(d,objects,initial,request,history,rng):
    preds=list(d.predicates.items()); rng.shuffle(preds)
    obj=list(objects.items()); rng.shuffle(obj)
    state=list(initial); rng.shuffle(state)
    return ("Predicates (argument types; meaning):\n"+"\n".join(f"{k}({','.join(v['types'])}): {v['meaning']}" for k,v in preds)
      +"\nObjects (id : type = label):\n"+"\n".join(f"{k}: {v['type']} = {v['label']}" for k,v in obj)
      +"\nInitial facts:\n"+" ".join(atom(a) for a in state)
      + ("\nDialogue history:\n"+history if history else "")
      +"\nUser request:\n"+request)
def make(d,lang,rng,idx,case):
    objects={}; used=set(); labels_used=set()
    def obj(t,base):
        n=rng.randrange(10,9999)
        while n in used: n=rng.randrange(10,9999)
        used.add(n); k=f"{rng.choice({'robot':['bot','r','unit'],'location':['loc','p','zone'],'target':['obj','asset','x'],'recipient':['person','rec','u']}[t])}{n}"
        # Display labels are intentionally independent of machine IDs.
        descriptors=say(lang,(
            ["red","blue","green","yellow","small","large","spare","new","old"],
            ["красный","синий","зелёный","жёлтый","малый","большой","запасной","новый","старый"],
            ["crveni","plavi","zeleni","žuti","mali","veliki","rezervni","novi","stari"]))
        if t=="location" and d.name=="home_delivery":
            names=say(lang,(["kitchen","office","bedroom","hall","garage","pantry"],["кухня","кабинет","спальня","коридор","гараж","кладовая"],["kuhinja","kancelarija","spavaća soba","hodnik","garaža","ostava"]))
            display=rng.choice(names)
        elif t=="recipient":
            display=rng.choice(say(lang,(["Alice","Bob","Dana","Milan","Nina","Ivan"],["Анна","Борис","Дарья","Милан","Нина","Иван"],["Ana","Boris","Dara","Milan","Nina","Ivan"])))
        elif rng.random()<.5:
            display=f"{base} {rng.choice('ABCDEFGH')}-{rng.randrange(1,99):02}"
        else:
            display=f"{base} ({rng.choice(descriptors)})"
        while display in labels_used: display=f"{base} {rng.randrange(1,9999)}"
        labels_used.add(display); objects[k]={"type":t,"label":display}
        return k
    r=obj("robot",say(lang,("robot","робот","robot")))
    loc=[obj("location",say(lang,d.places)) for _ in range(rng.randint(4,5))]
    targets=[obj("target",say(lang,d.labels)) for _ in range(rng.randint(3,5))]
    recipients=[obj("recipient",say(lang,("recipient","получатель","primalac"))) for _ in range(3)] if d.mode=="assign" else []
    isolated=(case=="unreachable" or rng.random()<.12)
    reachable=loc[:-1] if isolated else loc[:]
    edges=[]
    for i in range(1,len(reachable)):
        a,b=reachable[i],rng.choice(reachable[:i]); edges.extend([(a,b),(b,a)])
    if len(reachable)>3 and rng.random()<.5:
        a,b=rng.sample(reachable,2)
        if (a,b) not in edges: edges.extend([(a,b),(b,a)])
    start=rng.choice(reachable)
    initial=[(d.at,r,start)]+[("adjacent",a,b) for a,b in edges]
    sites={x:rng.choice(reachable) for x in targets}
    active={x for x in targets if rng.random()<.35}
    if d.mode=="carry": initial += [(d.target,x,p) for x,p in sites.items()]+[("free_hand",r)]
    elif d.mode=="assign": initial += [("sample_site",x,p) for x,p in sites.items()]+[("unassigned",x) for x in targets]
    else: initial += [("target_site",x,p) for x,p in sites.items()]+[(d.target,x) for x in active]
    label=lambda k:objects[k]["label"]
    plan=[]; goals=[]; clauses=[]; history=None; status="ok"; curr=start; candidate=None
    def go(y):
        nonlocal curr
        q=deque([(curr,[])]); seen={curr}
        while q:
            p,path=q.popleft()
            if p==y:
                for n in path: plan.append(("move",r,curr,n)); curr=n
                return
            for a,b in edges:
                if a==p and b not in seen: seen.add(b); q.append((b,path+[b]))
        raise ValueError("unreachable waypoint")
    def operation(x,y=None,neg=False):
        if d.mode=="carry":
            y=y or rng.choice(reachable); clauses.append(command(d,lang,rng,label(x),label(y))); goals.append(lit(d.target,x,y))
            if sites[x]!=y:
                go(sites[x]); plan.append(("pick",r,x,sites[x])); go(y); plan.append(("place",r,x,y))
        elif d.mode=="assign":
            y=y or rng.choice(recipients); clauses.append(command(d,lang,rng,label(x),label(y))); goals.append(lit(d.target,x,y))
            go(sites[x]); plan.append(("assign",r,x,sites[x],y))
        else:
            clauses.append(command(d,lang,rng,label(x),neg=neg)); goals.append(lit(d.target,x,pos=not neg))
            if (x in active)==neg:
                go(sites[x]); plan.append(("reverse" if neg else "perform",r,x,sites[x]))
    def finish(y):
        clauses.append(nav(lang,rng,label(y))); goals.append(lit(d.at,r,y)); go(y)
    x=targets[0]
    if case=="navigation": finish(rng.choice(reachable))
    elif case=="single": operation(x)
    elif case=="compound":
        for x in rng.sample(targets,rng.randint(2,min(3,len(targets)))): operation(x,neg=d.mode=="toggle" and rng.random()<.5)
        if rng.random()<.65: finish(rng.choice(reachable))
        if d.mode=="carry" and rng.random()<.35:
            clauses.append(say(lang,("Leave the gripper empty","Оставь захват пустым","Ostavi hvataljku praznu"))); goals.append(lit("free_hand",r))
    elif case=="negative":
        if d.mode=="toggle": operation(x,neg=True)
        else:
            y=rng.choice(reachable[1:]); z=rng.choice([p for p in reachable if p!=y]); finish(z)
            clauses.append(say(lang,(f"Do not end at {quote(label(y))}",f"В конце не находись в {quote(label(y))}",f"Na kraju nemoj biti na {quote(label(y))}"))); goals.append(lit(d.at,r,y,pos=False))
    elif case=="context":
        operation(x)
        y=goals[0][1][-1] if d.mode in ("carry","assign") else None
        history=say(lang,(f"User: By the target I mean {quote(label(x))}.",f"Пользователь: Под этим объектом я имею в виду {quote(label(x))}.",f"Korisnik: Pod tim predmetom mislim na {quote(label(x))}."))
        ref=say(lang,("that target","этот объект","taj predmet"))
        clauses[0]=clauses[0].replace(quote(label(x)),ref)
    elif case=="clarify":
        status="clarify"
        if d.mode in ("carry","assign"):
            clauses=[say(lang,(f"Handle {quote(d.labels[0])} and deliver it",f"Возьми объект типа {quote(d.labels[1])} и доставь его",f"Uzmi predmet tipa {quote(d.labels[2])} i dostavi ga"))]
        else: clauses=[command(d,lang,rng,say(lang,d.labels))+say(lang,("; I mean a particular one","; я имею в виду конкретный объект","; mislim na određeni predmet"))]
    elif case=="unknown_object":
        status=case; fake=f"{say(lang,d.labels)} 10001"
        clauses=[command(d,lang,rng,fake,label(rng.choice(recipients or reachable)) if d.mode in ("carry","assign") else None)]
    elif case=="unsupported":
        status=case; a,b=rng.sample(reachable,2)
        if rng.random()<.5:
            clauses=[say(lang,(f"Visit {quote(label(a))} before {quote(label(b))}; the order is mandatory",f"Посети {quote(label(a))} раньше {quote(label(b))}; порядок обязателен",f"Poseti {quote(label(a))} pre {quote(label(b))}; redosled je obavezan"))]
        else: clauses=[say(lang,("Tell me tomorrow's weather forecast","Сообщи прогноз погоды на завтра","Reci mi vremensku prognozu za sutra"))]
    elif case=="conflict":
        status=case; a,b=rng.sample(reachable,2)
        clauses=[say(lang,(f"At the end be simultaneously at {quote(label(a))} and {quote(label(b))}",f"В конце одновременно находись в {quote(label(a))} и {quote(label(b))}",f"Na kraju budi istovremeno na {quote(label(a))} i {quote(label(b))}"))]
        candidate=goal_text([lit(d.at,r,a),lit(d.at,r,b)])
    elif case=="unreachable":
        status=case; y=loc[-1]; clauses=[nav(lang,rng,label(y))]; candidate=goal_text([lit(d.at,r,y)])
    else: raise ValueError(case)
    if status=="ok":
        # Randomize conjunction order, which is immaterial to final-state semantics.
        rng.shuffle(goals)
        g=goal_text(goals)
        assert holds(replay(d,objects,initial,plan),parse_goal(g,d.predicates,objects))
    else: g=None
    join=say(lang,(". Also, ",". И ещё: ",". Takođe: "))
    request=join.join(clauses)+"."
    if rng.random()<.15: request=say(lang,("Could you: ","Пожалуйста: ","Molim te: "))+request
    if rng.random()<.08: request=request.lower()
    row={"id":f"{d.split}-{idx:05}","domain":d.name,"lang":lang,"case":case,
         "input":input_text(d,objects,initial,request,history,rng),"output":{"status":status,"goal":g},
         "objects":objects,"initial":initial,"request":request,"history":history,"witness":plan if status=="ok" else None,"candidate_goal":candidate}
    return row
CASES=("navigation","single","single","single","compound","compound","compound","compound","negative","negative","context","context","clarify","unknown_object","unsupported","conflict","unreachable","single","compound","navigation")
def generate(root,seed,counts=COUNTS):
    rng=random.Random(seed); root=Path(root); (root/"dataset").mkdir(parents=True,exist_ok=True); (root/"domains").mkdir(exist_ok=True)
    for d in DOMAINS.values(): (root/"domains"/f"{d.name}.pddl").write_text(d.pddl())
    manifest={"seed":seed,"splits":{}}
    for split,n in counts.items():
        ds=[d for d in DOMAINS.values() if d.split==split]
        schedule=[(ds[i%len(ds)],LANGS[(i//len(ds))%3],CASES[(i//(len(ds)*3))%len(CASES)]) for i in range(n)]
        rng.shuffle(schedule); rows=[make(d,lang,rng,i,case) for i,(d,lang,case) in enumerate(schedule)]
        path=root/"dataset"/f"{split}.jsonl"; write_jsonl(path,rows)
        manifest["splits"][split]={"count":n,"domains":sorted({r["domain"] for r in rows}),"languages":dict(Counter(r["lang"] for r in rows)),"status":dict(Counter(r["output"]["status"] for r in rows)),"cases":dict(Counter(r["case"] for r in rows)),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    (root/"dataset"/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps(manifest,indent=2))
def main():
    p=argparse.ArgumentParser(); p.add_argument("--root",default="."); p.add_argument("--seed",type=int,default=20261220); a=p.parse_args(); generate(a.root,a.seed)
if __name__=="__main__": main()
