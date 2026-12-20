"""Small contrastive worlds. Only a blocking ambiguity needs a question."""
from .core import solve, parse_goal, goal_text
from .domains import lit

def question(slot, choices, objects, lang):
    """One short localized question. Do not send the model's free text to TTS."""
    i=("en","ru","sr").index(lang)
    if slot=="map_mode":
        if choices!=["build","rebuild"]: raise ValueError("invalid map modes")
        return ("Can I use the existing map or should I start from scratch?",
                "Можно использовать старую карту или начать с нуля?",
                "Da li da koristim staru mapu ili da krenem od nule?")[i]
    types={"target":"target","destination":"location","recipient":"recipient"}
    if slot not in types or len(choices)!=2 or len(set(choices))!=2 or any(
            k not in objects or objects[k]["type"]!=types[slot] for k in choices):
        raise ValueError("invalid clarification choices")
    forms={"target":("Which one, {} or {}?","Какой объект — {} или {}?","Koji predmet, {} ili {}?"),
           "destination":("Where to, {} or {}?","Куда — {} или {}?","Kuda, {} ili {}?"),
           "recipient":("Who should receive it, {} or {}?","Кому — {} или {}?","Kome, {} ili {}?")}
    return forms[slot][i].format(*(objects[k]["label"] for k in choices))

def dialogue(d,lang,rng,idx,case,seed):
    from .generate import input_text
    i=("en","ru","sr").index(lang)
    def say(*strings): return strings[i]
    split=("train","validation","test").index(d.split)
    def variant(*strings): return strings[split]
    objects={}
    def add(t,label):
        k=t[0]+str(rng.randrange(100,9999))
        while k in objects: k=t[0]+str(rng.randrange(100,9999))
        objects[k]=dict(type=t,label=label)
        return k
    r=add("robot","robot")
    def pair(t,base):
        return [add(t,f"{base} {tag}") for tag in rng.sample("ABCDEFGH",2)]
    if d.mode=="mapping":
        j=add("job","current request")
        initial=[("pending",r,j),("prior",r,j)]
        slot="map_mode"; options=["build","rebuild"]
        request=say("Make a map, I need a particular starting mode.","Сделай карту, но важно, с чего начать.","Napravi mapu, bitno mi je kako ćeš početi.")
        def intent(k):
            return [lit(p,r,j) for p in (["covered","saved","fresh"] if k=="rebuild" else ["covered","saved"])]
    else:
        places=pair("location",d.places[i])
        here=add("location",say("base","база","baza"))
        targets=pair("target",d.labels[i])
        initial=[(d.at,r,here)]+[("adjacent",a,b) for p in places for a,b in [(here,p),(p,here)]]
        if d.mode=="carry":
            initial.extend([(d.target,targets[0],here),(d.target,targets[1],places[1]),("free_hand",r)])
            slot=rng.choice(["target","destination"])
            if slot=="target":
                options=targets
                request=variant(say("Bring the one I meant to","Отнеси нужный мне предмет в","Odnesi onaj predmet koji tražim u"),
                                say("Deliver my usual kit to","Доставь мой обычный набор в","Dostavi moj uobičajeni komplet u"),"")+" «"+objects[places[0]]["label"]+"»."
                if d.name=="home_delivery":
                    request=say("Bring my cup to","Отнеси мою чашку в","Odnesi moju šolju u")+" «"+objects[places[0]]["label"]+"»."
                def intent(k): return [lit(d.target,k,places[0])]
            else:
                options=places
                request=variant(say("Take away","Отнеси","Odnesi"),say("Please deliver","Доставь в палату","Dostavi u sobu"),"")+" «"+objects[targets[0]]["label"]+"»."
                def intent(k): return [lit(d.target,targets[0],k)]
        elif d.mode=="assign":
            options=pair("recipient",say("recipient","получатель","primalac"))
            initial.extend([("sample_site",t,here) for t in targets]+[("unassigned",t) for t in targets])
            slot="recipient"
            request=say("Assign the sample","Назначь получателя для образца","Dodeli uzorak")+" «"+objects[targets[0]]["label"]+"»."
            def intent(k): return [lit(d.target,targets[0],k)]
        else:
            initial.extend([("target_site",t,p) for t,p in zip(targets,places)])
            options=targets;slot="target"
            from .generate import VERBS
            request=VERBS[d.target][i]+" "+say("the one we discussed","тот объект, о котором мы говорили","onaj o kojem smo pričali")+"."
            def intent(k): return [lit(d.target,k)]
    options=sorted(options) if slot!="map_mode" else options
    prompt=question(slot,options,objects,lang)
    history=None
    plan=None
    output=dict(status="clarify",goal=None,slot=slot,choices=options)
    if case!="clarify":
        history=f"User: {request}\nRobot: {prompt}"
        selected=rng.choice(options)
        if case=="cancel":
            request=variant(say("Forget it.","Отмени задание.","Otkaži zadatak."),say("Never mind.","Уже не надо.","Nema potrebe."),say("Drop that request.","Снимаю задачу.","Odustajem od toga."))
            output=dict(status="cancelled",goal=None)
        elif case=="unclear_again":
            request=variant(say("Yes.","Да.","Da."),say("That's right.","Верно.","Tako je."),say("Exactly.","Именно.","Upravo tako."))
        else:
            if case=="direct":
                history=None
                label=lambda k:"«"+objects[k]["label"]+"»"
                if d.mode=="carry":
                    x,y=(selected,places[0]) if slot=="target" else (targets[0],selected)
                    request=variant(say("Take {} to {}","Отвези {} в {}","Prenesi {} u {}"),say("Transport {} to {}","Перевези {} в {}","Transportuj {} do {}"),"").format(label(x),label(y))
                elif d.mode=="assign":
                    request=say("Give {} to recipient {}","Передай {} получателю {}","Daj {} primaocu {}").format(label(targets[0]),label(selected))
                else:
                    request=VERBS[d.target][i]+" "+label(selected)+"."
            elif slot=="map_mode":
                request=say("From scratch.","С нуля.","Od nule.") if selected=="rebuild" else say("You can use the old one.","Можно со старой.","Može sa starom.")
            elif case=="either":
                selected=options[0]
                request=variant(say("Either is fine.","Любой вариант подойдёт.","Može bilo koja opcija."),say("You choose.","На твой выбор.","Ti izaberi."),say("No preference.","Без разницы.","Svejedno mi je."))
            else:
                if rng.random()<.5:
                    request=variant(say("Option","Вариант","Opcija"),say("I meant number","Я про номер","Mislim na broj"),say("Choose number","Выбери номер","Izaberi broj"))+" "+str(options.index(selected)+1)+"."
                else:
                    request=variant(say("I mean","Мне нужен вариант","Mislim na"),say("Please use","Выбираю","Biram"),say("Let's go with","Пусть будет","Neka bude"))+" «"+objects[selected]["label"]+"»."
            g=goal_text(intent(selected))
            plan=solve(d,objects,initial,parse_goal(g,d.predicates,objects))
            if not plan: raise ValueError("dialogue needs a reachable nontrivial goal")
            output=dict(status="ok",goal=g)
    return dict(id=f"{d.split}-{idx:05}",domain=d.name,lang=lang,case=case,source_seed=seed,
                dialogue_id=f"{d.split}-{seed}",objects=objects,initial=initial,request=request,history=history,
                input=input_text(d,objects,initial,request,history,rng),output=output,witness=plan,candidate_goal=None)
