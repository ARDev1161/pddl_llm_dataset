"""Deterministic synthetic commands paired with typed goals and executable witnesses."""
import argparse, hashlib, json, random
from collections import Counter, deque
from pathlib import Path
from .core import atom, goal_text, write_jsonl, messages, replay, holds, parse_goal
from .domains import DOMAINS, lit, domain_for
from .mapping import mapping_row
import re

LANGS=("en","ru","sr")
COUNTS={"train":30000,"validation":1500,"test":2000}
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
    if d.name=="hospital_supply":
        return rng.choice(say(lang,([f"Take {x} over to {y}",f"Send {x} to {y}"],
               [f"Передай {x} в пункт {y}",f"Отвези {x} по адресу {y}"],
               [f"Prenesi {x} do mesta {y}",f"Pošalji {x} na odredište {y}"])))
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
def nav(d,lang,rng,y):
    y=quote(y)
    patterns={
        "train":(["Go to {}","Finish at {}","Move to {}","Head over to {}"],
                 ["Поезжай в {}","Доберись до точки {}","Направляйся в {}","Остановись в точке {}"],
                 ["Idi do {}","Završi na lokaciji {}","Uputi se ka {}","Stani kod {}"]),
        "validation":(["Please head for {}","Make {} your destination"],
                      ["Тебе нужно попасть в {}","Конечная точка — {}"],
                      ["Odvezi se do {}","Tvoje odredište je {}"]),
        "test":(["I want you at {}","Park at {}","End your trip at {}"],
                ["Жду тебя в точке {}","Заверши маршрут в {}","Припаркуйся у отметки {}"],
                ["Čekam te na lokaciji {}","Parkiraj se kod {}","Završi put u {}"])}
    return rng.choice(say(lang,patterns[d.split])).format(y)

def signature(request):
    return re.sub(r"«[^»]*»","_",request.casefold()).strip()

def input_text(d,objects,initial,request,history,rng):
    preds=list(d.predicates.items()); rng.shuffle(preds)
    obj=list(objects.items()); rng.shuffle(obj)
    state=list(initial); rng.shuffle(state)
    return ("Predicates (argument types; meaning):\n"+"\n".join(f"{k}({','.join(v['types'])}): {v['meaning']}" for k,v in preds)
      +"\nObjects (id : type = label):\n"+"\n".join(f"{k}: {v['type']} = {v['label']}" for k,v in obj)
      +"\nInitial facts:\n"+" ".join(atom(a) for a in state)
      + ("\nDialogue history:\n"+history if history else "")
      +"\nUser request:\n"+request)
def inventory_label(rng,base):
    code=rng.choice("ABCDEFGH")+str(rng.randrange(10,99))
    return rng.choice([f"{base} {code}",f"{base} №{rng.randrange(1,200)}",code])

def draft(d,lang,rng,idx,case):
    objects={}; used=set(); labels_used=set()
    def obj(t,base):
        n=rng.randrange(10,9999)
        while n in used: n=rng.randrange(10,9999)
        used.add(n); k=f"{rng.choice({'robot':['bot','r','unit'],'location':['loc','p','zone'],'target':['obj','asset','x'],'recipient':['person','rec','u']}[t])}{n}"
        # Display labels are intentionally independent of machine IDs.
        if t=="location" and d.name=="home_delivery":
            names=say(lang,(["kitchen","office","bedroom","hall","garage","pantry"],["кухня","кабинет","спальня","коридор","гараж","кладовая"],["kuhinja","kancelarija","spavaća soba","hodnik","garaža","ostava"]))
            display=rng.choice(names)
        elif t=="recipient":
            display=rng.choice(say(lang,(["Alice","Bob","Dana","Milan","Nina","Ivan"],["Анна","Борис","Дарья","Милан","Нина","Иван"],["Ana","Boris","Dara","Milan","Nina","Ivan"])))
        else:
            display=inventory_label(rng,base)
        while display in labels_used:
            display=inventory_label(rng,base)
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
    else: initial += [("target_site",x,p) for x,p in sites.items()]+[(d.target,x) for x in sorted(active)]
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
        clauses.append(nav(d,lang,rng,label(y))); goals.append(lit(d.at,r,y)); go(y)
    x=targets[0]
    if case=="navigation": finish(rng.choice([y for y in reachable if y!=start]))
    elif case=="already": finish(start)
    elif case=="landmark":
        # Reuse a grounded semantic observation instead of introducing a new PDDL action.
        finish(sites[x])
        clauses=[say(lang,(f"Go to the place containing {quote(label(x))}",f"Езжай туда, где находится {quote(label(x))}",f"Idi tamo gde se nalazi {quote(label(x))}"))]
    elif case=="single": operation(x)
    elif case=="compound":
        for x in rng.sample(targets,rng.randint(2,min(3,len(targets)))): operation(x,neg=d.mode=="toggle" and rng.random()<.5)
        if rng.random()<.65: finish(rng.choice(reachable))
        if d.mode=="carry" and rng.random()<.35:
            clauses.append(say(lang,("Leave the gripper empty","Оставь захват пустым","Ostavi hvataljku praznu"))); goals.append(lit("free_hand",r))
    elif case=="negative":
        if d.mode=="toggle": operation(x,neg=True)
        else:
            y=start
            clauses.append(say(lang,(f"Make sure you are no longer at {quote(label(y))} when done",f"К концу задания покинь точку {quote(label(y))}",f"Na kraju zadatka nemoj ostati na lokaciji {quote(label(y))}")))
            goals.append(lit(d.at,r,y,pos=False))
            go(rng.choice([p for p in reachable if p!=start]))
    elif case=="context":
        operation(x)
        y=goals[0][1][-1] if d.mode in ("carry","assign") else None
        old=quote(label(targets[1])); new=quote(label(x))
        history=say(lang,(f"User: Select {old}.\nRobot: Confirm the selection?\nUser: No, I meant {new}.",
                          f"Пользователь: Выбери {old}.\nРобот: Подтверждаешь выбор?\nПользователь: Нет, я имел в виду {new}.",
                          f"Korisnik: Izaberi {old}.\nRobot: Potvrđuješ izbor?\nKorisnik: Ne, mislio sam na {new}."))
        ref=say(lang,("the selected object","выбранный объект","izabrani predmet"))
        clauses[0]=clauses[0].replace(quote(label(x)),ref)
    elif case=="unknown_object":
        status=case
        fake=inventory_label(rng,say(lang,d.labels))
        while fake in labels_used: fake=inventory_label(rng,say(lang,d.labels))
        clauses=[command(d,lang,rng,fake,label(rng.choice(recipients or reachable)) if d.mode in ("carry","assign") else None)]
    elif case=="unsupported":
        status=case; a,b=rng.sample(reachable,2)
        if rng.random()<.4:
            clauses=[say(lang,(f"If the lights go out, head to {quote(label(a))}",f"Если погаснет свет, отправляйся в {quote(label(a))}",f"Ako nestane svetla, idi do {quote(label(a))}"))]
        elif rng.random()<.5:
            clauses=[say(lang,(f"Visit {quote(label(a))} before {quote(label(b))}; the order is mandatory",f"Посети {quote(label(a))} раньше {quote(label(b))}; порядок обязателен",f"Poseti {quote(label(a))} pre {quote(label(b))}; redosled je obavezan"))]
        else: clauses=[say(lang,("Tell me tomorrow's weather forecast","Сообщи прогноз погоды на завтра","Reci mi vremensku prognozu za sutra"))]
    elif case=="conflict":
        status=case; a,b=rng.sample(reachable,2)
        clauses=[say(lang,(f"At the end be simultaneously at {quote(label(a))} and {quote(label(b))}",f"В конце одновременно находись в {quote(label(a))} и {quote(label(b))}",f"Na kraju budi istovremeno na {quote(label(a))} i {quote(label(b))}"))]
        candidate=goal_text([lit(d.at,r,a),lit(d.at,r,b)])
    elif case=="unreachable":
        status=case; y=loc[-1]; clauses=[nav(d,lang,rng,label(y))]; candidate=goal_text([lit(d.at,r,y)])
    else: raise ValueError(case)
    if status=="ok":
        # Randomize conjunction order, which is immaterial to final-state semantics.
        goals.sort()
        g=goal_text(goals)
        assert holds(replay(d,objects,initial,plan),parse_goal(g,d.predicates,objects))
    else: g=None
    join=rng.choice(say(lang,([". ",", and "],[". ",", а ещё "],[". ",", pa "])))
    request=clauses[0]+join.join([""]+[c[0].lower()+c[1:] if join!=". " else c for c in clauses[1:]])+"."
    if d.split!="train":
        # Independent wordings for shared intent families, including rejected requests.
        v=d.split=="validation"
        q=lambda k:quote(label(k))
        if case=="negative" and d.mode!="toggle":
            request=say(lang,("Leave {} before finishing.","К моменту завершения тебя не должно быть в {}.","Do završetka napusti lokaciju {}.")).format(q(start)) if v else say(lang,("End anywhere except {}.","Закончи где угодно, кроме точки {}.","Završi bilo gde osim na lokaciji {}.")).format(q(start))
        if case=="landmark":
            request=say(lang,("Find your way to the location of {}.","Доберись до места, где стоит {}.","Dođi do mesta gde je {}." ) if v else ("Stop in the same area as {}.","Остановись в той же зоне, что и {}.","Zaustavi se u istoj zoni kao {}.")).format(q(x))
        if case=="conflict":
            request=say(lang,("Finish in two places at once, {} and {}.","Заверши задачу сразу в двух местах, {} и {}.","Završi na dva mesta odjednom, {} i {}.") if v else ("Your final position must be both {} and {} at once.","Итоговая позиция должна быть одновременно и {}, и {}.","Krajnji položaj mora biti i {} i {} u istom trenutku.")).format(q(a),q(b))
        if case=="unsupported":
            quotes=re.findall("«[^»]*»",request)
            options=[
                (("Will it rain tomorrow?","Завтра будет дождь?","Da li će sutra padati kiša?"),("Read the weather report aloud.","Прочитай вслух сводку погоды.","Pročitaj vremensku prognozu naglas.")),
                (("Go to {} only if it gets dark.","Только если стемнеет, поезжай в {}.","Idi do {} samo ako padne mrak."),("When the power fails, go to {}.","При отключении электричества езжай в {}.","U slučaju nestanka struje idi do {}.")),
                (("Visit {} first, then {}, in exactly this order.","Строго по порядку посети {} и затем {}.","Obiđi redom {}, pa {}, bez promene redosleda."),("Do not visit {} until after visiting {}.","Не посещай {}, пока не побываешь в {}.","Ne idi do {} pre nego što posetiš {}."))]
            request=say(lang,options[len(quotes)][0 if v else 1]).format(*quotes)
    if rng.random()<.2:
        request=say(lang,("Please, ","Пожалуйста, ","Molim te, "))+request[0].lower()+request[1:]
    noisy=rng.random()<.12
    if noisy:
        request=say(lang,("uh, ","э-э, ","ovaj, "))+request.rstrip(".").lower()
    row={"speech_noise":noisy,"id":f"{d.split}-{idx:05}","domain":d.name,"lang":lang,"case":case,
         "input":input_text(d,objects,initial,request,history,rng),"output":{"status":status,"goal":g},
         "objects":objects,"initial":initial,"request":request,"history":history,"witness":plan if status=="ok" else None,"candidate_goal":candidate}
    return row
CASES=("navigation","single","compound","negative","context","landmark","compound","single","already","negative","context","compound","clarify","unknown_object","unsupported","conflict","unreachable","single","compound","navigation")

def make(d,lang,rng,idx,case):
    seed=rng.getrandbits(64)
    return from_seed(d,lang,seed,idx,case)

def from_seed(d,lang,seed,idx,case):
    if case.startswith(("aug_","probe_")):
        from .augment import build
        return build(d,lang,seed,idx,case)
    if case.startswith("extra_"):
        from .expansion import example
        return example(d,lang,seed,idx,case)
    if case.startswith("chat_"):
        from .chat import chat_row
        return chat_row(d,lang,seed,idx,case)
    rng=random.Random(seed)
    if case in ("clarify","resolve","cancel","unclear_again","either","direct"):
        from .dialogue import dialogue
        return dialogue(d,lang,rng,idx,case,seed)
    if case.startswith("cup_"):
        from .cups import cup_row
        return cup_row(d,lang,rng,idx,case,seed)
    if d.mode=="mapping":
        row=mapping_row(d,lang,rng,idx,case)
    else:
        for _ in range(100):
            row=draft(d,lang,rng,idx,case)
            if case=="already" or row["witness"]!=[]: break
        else: raise RuntimeError("could not construct nontrivial goal")
        if rng.random()<.3:
            names=rng.sample(range(100,10000),2)
            row["aliases"]=dict(at=f"rel{names[0]}",target=f"rel{names[1]}")
            schema=domain_for(row)
            rename={d.at:schema.at,d.target:schema.target}
            row["initial"]=[(rename.get(p,p),*args) for p,*args in row["initial"]]
            for obj,k in [(row["output"],"goal"),(row,"candidate_goal")]:
                if obj[k]:
                    for p,q in rename.items(): obj[k]=obj[k].replace("("+p+" ","("+q+" ")
            row["input"]=input_text(schema,row["objects"],row["initial"],row["request"],row["history"],rng)
    row["source_seed"]=seed
    return row

def schedule_for(split,n,rng):
    ds=[d for d in DOMAINS.values() if d.split==split and d.mode not in ("mapping","docking")]
    # Independently shuffle each language so neither domains nor cases predict it.
    schedule=[]
    for i,lang in enumerate(LANGS):
        size=(n+2-i)//3
        mapping=400 if split=="train" and n>=1200 else 0
        for j in range(mapping):
            schedule.append((DOMAINS["mapping"],lang,("build","rebuild","build","rebuild","unsupported")[j%5]))
        profiles=(ds*((size//len(ds))+1))[:size-mapping]
        rng.shuffle(profiles)
        schedule.extend((d,lang,CASES[j%len(CASES)]) for j,d in enumerate(profiles))
    linked=[]
    for lang in LANGS:
        items=[(d,c) for d,l,c in schedule if l==lang]
        singles=[i for i,(d,c) in enumerate(items) if c=="single"]
        paired={}
        for j,(d,c) in enumerate(items):
            if c!="clarify" or not singles: continue
            key=rng.getrandbits(64)
            paired[j]=(d,"clarify",key)
            follow=rng.choice(["resolve","resolve","resolve","either","cancel","unclear_again"])
            paired[singles.pop()]=(d,follow,key)
            if singles: paired[singles.pop()]=(d,"direct",key)
        if split=="train" and n>=15000:
            for j in range(0,60,2):
                key=rng.getrandbits(64)
                paired[j]=(DOMAINS["mapping"],"clarify",key)
                paired[j+1]=(DOMAINS["mapping"],"resolve",key)
            singles.extend(i for i,(_,c) in enumerate(items) if c=="compound" and i not in paired)
            for j in range(150):
                key=rng.getrandbits(64)
                for c in ("cup_any","cup_other"):
                    paired[singles.pop()]=(DOMAINS["home_delivery"],c,key)
        for j,(d,c) in enumerate(items):
            dom,case,key=paired.get(j,(d,c,rng.getrandbits(64)))
            linked.append((dom,lang,case,key))
    rng.shuffle(linked)
    return linked

def generate(root,seed,counts=COUNTS):
    rng=random.Random(seed); root=Path(root); (root/"dataset").mkdir(parents=True,exist_ok=True); (root/"domains").mkdir(exist_ok=True)
    for d in DOMAINS.values(): (root/"domains"/f"{d.name}.pddl").write_text(d.pddl())
    manifest={"version":"0.6","seed":seed,"splits":{}}
    previous=set()
    for split,n in counts.items():
        rows=[]
        from .expansion import extension
        from .augment import stream,check_groups
        extra=extension(seed) if split=="train" and n in (21000,30000) else []
        if split=="train" and n==30000: extra+=stream(seed)
        schedule=schedule_for(split,n-len(extra),rng)+extra
        if split=="train" and n==30000:
            # Chat phrasings replace plain single/compound rows of the same language, so the
            # random stream (and with it validation/test) stays exactly as before.
            from .chat import chat_stream
            chat=chat_stream(seed)
            plain=("single","compound","navigation","negative","landmark","already")
            for l in LANGS:
                mine=[e for e in chat if e[1]==l]
                free=[i for i,(_,lang,case,_) in enumerate(schedule) if lang==l and case in plain]
                step=len(free)/len(mine)  # evenly spread: each plain case loses the same share
                for j,entry in enumerate(mine):
                    schedule[free[int(j*step)]]=entry
        for i,(d,lang,case,key) in enumerate(schedule):
            row=from_seed(d,lang,key,i,case)
            if signature(row["request"]) in previous:
                raise ValueError(("template leakage",split,row["request"]))
            rows.append(row)
        check_groups(rows)
        previous.update(signature(row["request"]) for row in rows)
        path=root/"dataset"/f"{split}.jsonl"; write_jsonl(path,rows)
        manifest["splits"][split]={"count":n,"domains":sorted({r["domain"] for r in rows}),"languages":dict(Counter(r["lang"] for r in rows)),"status":dict(Counter(r["output"]["status"] for r in rows)),"cases":dict(Counter(r["case"] for r in rows)),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    from .augment import stream,check_groups
    stress=[from_seed(d,lang,key,i,case) for i,(d,lang,case,key) in enumerate(stream(seed,True))]
    check_groups(stress)
    write_jsonl(root/"dataset"/"stress.jsonl",stress)
    (root/"dataset"/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps(manifest,indent=2))
def main():
    p=argparse.ArgumentParser(); p.add_argument("--root",default="."); p.add_argument("--seed",type=int,default=20261220); a=p.parse_args(); generate(a.root,a.seed)
if __name__=="__main__": main()
