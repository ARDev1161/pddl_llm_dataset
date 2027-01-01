"""Synthetic group-goal projection corpus, using the staged nl_goal overlay.

This is translator-side SFT data, not a robot domain or planner. Group membership
and inventory are admitted upstream. NONE means no dispatch (clarify externally).
The cup macro requires a grounding implementation before live use.
"""
import argparse
import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from .core import read_jsonl, write_jsonl
from .runtime_benchmark import canonical

SPLITS = ("train", "validation", "test")
# Wording families disjoint by split. RU and EN are explicit supported scope.
P = {
 "tea_group": {
    "ru": ("Принеси чай для всей нашей компании", "Можно всем нам по чаю?", "Пожалуйста, угости нашу группу чаем"),
    "en": ("Please bring tea for our whole group", "Could we each have some tea?", "Serve all of us tea, please")},
 "cups_group": {
    "ru": ("Поставь каждому из нас по пустой кружке", "Нам всем нужны пустые чашки", "Раздай нашей компании пустые кружки"),
    "en": ("Bring an empty mug for each of us", "We all need empty cups", "Set out one empty mug per person in our group")},
 "tea_count": {
    "ru": ("Принеси нам чай на {n} человек", "Сделай {n} порций чая для нас", "Нам по чаю, всего {n} порций"),
    "en": ("Bring our group {n} teas", "Make {n} cups of tea for us", "Serve us tea, {n} portions in all")},
 "cups_count": {
    "ru": ("Принеси нам {n} пустых кружек", "Нам нужны {n} пустых чашек", "Поставь для нас {n} кружек без напитка"),
    "en": ("Bring us {n} empty cups", "We need {n} empty mugs", "Set out {n} unfilled cups for us")},
 "tea_self": {
    "ru": ("Мне одному принеси чай", "Чай только мне, пожалуйста", "Одну порцию чая для меня"),
    "en": ("Tea just for me", "Only I need a tea", "Please get me one tea")},
 "cups_self": {
    "ru": ("Мне нужна пустая кружка", "Поставь пустую чашку передо мной", "Дай мне одну кружку без напитка"),
    "en": ("One empty mug for me", "Set an empty cup in front of me", "Get me an unfilled mug")},
 "question": {
    "ru": ("Ты умеешь заваривать чай?", "У нас есть чистые чашки?", "Сколько чашек можно унести?"),
    "en": ("Do you know how to make tea?", "Are clean cups available?", "How many cups can you carry?")},
 "ambiguous": {
    "ru": ("Принеси нам чай", "Чаю бы всем нам", "Угости нас чаем"),
    "en": ("Please get tea for all of us", "We'd all like tea", "Get tea for our group")},
 "unsupported": {
    "ru": ("Принеси нам чашки кофе", "Разнеси каждому газировку", "Подай всей компании кофе"),
    "en": ("Bring us coffee", "Give everyone a soda", "Serve our group coffee")},
 "count_mismatch": {
    "ru": ("Принеси по пустой кружке нам всем, нас {n}", "Нас {n}, поставь каждому кружку", "У нас {n} человек, раздай чашки каждому"),
    "en": ("There are {n} of us, bring one empty cup each", "Set out one mug each for our {n} people", "We are {n}; give each of us a cup")},
 "missing_capability": {
    "ru": ("Раздай нашей группе чай", "Принеси всей компании чай", "Сделай всем нам чай"),
    "en": ("Serve tea to our group", "Bring tea for our party", "Make tea for everyone here")},
}
# Training variations deliberately not used in validation/test.
TRAIN_VARIANTS={
 "tea_group":{"ru":("Чай нам всем, пожалуйста","Завари чай на всю нашу группу","Мы хотим чай, принеси каждому","Чаю всем за нашим столом","Чай на наш стол, каждому по порции","По чашечке чая каждому из нас","Нам всем по кружке горячего чая"),
              "en":("Tea for everybody in our group, please","We would all like tea","Could you get us all some tea?","Tea for the people seated at our table","A round of tea for this group at the table","A cup of tea for each of us","Fill a mug with tea for each person in our group")},
 "cups_group":{"ru":("Принеси нам кружки без чая","Нам по пустой чашке каждому","Дай каждому из нашей группы кружку","Пустые чашки на наш стол, по одной на человека","Всем за нашим столом по пустой кружке"),
               "en":("Empty mugs for us, one each","Could you bring us cups, no drink?","We each need an empty cup","Empty cups for our table, one per person","Everyone at our table needs an unfilled mug")},
 "tea_count":{"ru":("Нам {n} кружек чая","На нашу компанию нужно {n} порций чая","Чай для нас, {n} человек"),
              "en":("We need {n} teas for our group","Tea for us, {n} cups","{n} servings of tea for our group, thanks")},
 "cups_count":{"ru":("Нам {n} кружек без наполнения","Пустых чашек нужно {n} для нас","Для нашей группы принеси {n} пустых кружек","На наш стол {n} пустых чашек"),
               "en":("Could we have {n} empty mugs?","Get {n} cups for our group, no tea","{n} empty cups for us","Our table needs {n} unfilled mugs")},
 "tea_self":{"ru":("Чай мне, не всей группе","Только я хочу чай","Принеси чай для меня одного"),
             "en":("I'm the only one who wants tea","Get a tea for me, not everyone","One tea for me please")},
 "cups_self":{"ru":("Только мне пустую чашку","Мне одну кружку, без чая","Мне, пожалуйста, незаполненную кружку"),
              "en":("Just an empty cup for me","A cup without tea for me","Only bring me a mug, nothing in it")},
 "question":{"ru":("Где чайник?","Есть у нас чай?","Тебе хватает рук, чтобы нести кружки?"),
             "en":("Is there a kettle?","Where are the mugs?","How much tea is left?")},
 "ambiguous":{"ru":("Чай для нас пожалуйста","Нам всем принеси чай","Принеси чай нашей компании"),
               "en":("Tea for us please","Get everyone here tea","Our group wants tea")},
 "unsupported":{"ru":("Нам всем принеси сок","Принеси нашей группе кофе","Подай нам лимонад"),
                 "en":("Everyone wants juice","Bring our group cappuccinos","Get lemonade for us")},
 "count_mismatch":{"ru":("Нас {n}, нам по кружке","Для всех нас по пустой чашке, {n} человек","На {n} человек по кружке каждому из нас"),
                    "en":("One empty mug for each of us, {n} people","We are {n} people; one cup per person","{n} people here, each needs an empty mug")},
 "missing_capability":{"ru":("Чай для нашей группы, пожалуйста","Нам всем нужен чай","Подай чай всем нам"),
                       "en":("Our group needs tea","Tea for everyone in our group","Get each of us tea please")},
}
INTENTS=tuple(P)
GROUP_NAMES=("request_group", "audience_group", "conversation_party")
PREDICATES=(
 ("tea_served_group", "cup_delivered_group", "tea_served", "cup_delivered"),
 ("group_tea_ready", "group_mugs_placed", "person_tea_ready", "person_mug_placed"),
 ("served_tea_to_group", "empty_cup_for_group", "served_tea_to_person", "empty_cup_for_person"),
)
LOCATIONS={
 "train": ("office", "lounge", "kitchen", "workshop"),
 "validation": ("clinic", "reception", "breakroom", "pantry"),
 "test": ("conference", "studio", "library", "cafeteria"),
}

def rows(split, count):
    if split not in SPLITS or count<2 or count%2:
        raise ValueError("split and positive even count required")
    k=SPLITS.index(split)
    rng=random.Random(20270101+k)
    for j in range(count//2):
        intent=INTENTS[j % len(INTENTS)]
        lang=("ru","en")[(j//len(INTENTS))%2]
        n=(4,5,2,3,6)[(j//(2*len(INTENTS)))%5]
        # Simple early pair: both exact target sizes represented within small corpora.
        if j % 2==0:n=4
        if j % 3==0:n=5
        # Vary known IDs and schema; no utterance includes these ID strings.
        variant=rng.randrange(3); prefix=f"p{k}{j:04}_"
        people=[prefix+str(i+1) for i in range(n+2)]
        members=people[:n]; outsider=people[n:]; speaker=members[0]
        group=GROUP_NAMES[variant]; other="other_group"
        tea_g,cup_g,tea_p,cup_p=PREDICATES[variant]
        loc,storage=rng.sample(LOCATIONS[split],2)
        selected=intent not in ("ambiguous",)
        supports_tea=intent!="missing_capability"
        objects=[f"robot - robot", f"{loc} - zone",f"{storage} - zone"]
        objects.extend(f"{p} - person" for p in people)
        objects.extend(f"seat_{k}_{j}_{i} - surface" for i in range(n+2))
        if selected:
            objects += [f"{group} - person_group (нам, us, speaker's group)"]
        objects += [f"{other} - person_group (other group)"]
        predicates=[
          f"({cup_g} ?g - person_group) ; One empty cup delivered to every designated group member, including the speaker.",
          f"({cup_p} ?p - person) ; An empty cup delivered to the specified person.",
          "(at ?r - robot ?z - zone) ; Robot is at the location.",
          "(item_on ?i - item ?s - surface) ; Item is placed and released on the surface.",
          "(item_at ?i - item ?z - zone) ; Item is at a location.",
        ]
        if supports_tea:
            predicates[:0]=[
              f"({tea_g} ?g - person_group) ; Fresh tea served to every designated group member, including the speaker.",
              f"({tea_p} ?p - person) ; Fresh tea served to the specified person.",
            ]
        actual_count=n+1 if intent=="count_mismatch" else n
        phrase=(rng.choice((P[intent][lang][0],)+TRAIN_VARIANTS[intent][lang]) if split=="train" else P[intent][lang][k]).format(n=actual_count)
        expected="NONE"
        if intent in ("tea_group","tea_count"):expected=f"(and ({tea_g} {group}))"
        if intent in ("cups_group","cups_count"):expected=f"(and ({cup_g} {group}))"
        if intent=="tea_self":expected=f"(and ({tea_p} {speaker}))"
        if intent=="cups_self":expected=f"(and ({cup_p} {speaker}))"
        context=f"Speaker {speaker} is in {loc}. "
        if selected:context+=f"Group {group} members: "+", ".join(members)+". They are the people seated at the speaker's current table. "
        else:context+="No authorized addressee group is resolved for the word us. "
        context+=f"Other group {other} members: "+", ".join(outsider)+f". These people sit at a different table. Robot is in {storage}. "
        context+=f"{n+2} empty cups are available in {storage}. "
        context+=("Tea bags, water and kettle are available. " if supports_tea else "Tea service capability is not advertised. ")
        context+="Recipient surfaces: "+", ".join(f"{person}: seat_{k}_{j}_{i}" for i,person in enumerate(people))+". "
        for tray in (False,True):
            obj=objects+[f"cup_{i+1} - item (cup {i+1}, кружка {i+1})" for i in range(n+2)]
            if tray:obj+=["tray - item (поднос, tray)"]
            system=("Translate the operator command (often Russian) into a PDDL goal: every fact that must hold when the task is done.\n"
                    +"Goal predicates:\n"+"\n".join(predicates)+"\nObjects (other names):\n"
                    +"\n".join(obj)+"\nWords marked [=x] refer to object x. Answer (and <facts>), or NONE if it is not a task.\n"
                    +"Current context: "+context+("A carrying tray is available." if tray else "No carrying tray is available.")+" Use a group goal only for the admitted group scope, not for an unresolved group or a conflicting quantity. Return NONE when the requested scope or capability is unresolved.")
            pair=f"group-{split}-{j:05}"
            yield {"id":f"{pair}-{int(tray)}","messages":[{"role":"system","content":system},
                      {"role":"user","content":"Command: "+phrase+" /no_think"},
                      {"role":"assistant","content":expected}],"pair_id":pair,"count":n,"intent":intent,
                   "lang":lang,"tray":tray,"schema_variant":variant,"family":"semantic_group_service"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True)
    p.add_argument("--base-runtime",help="Existing generated v0.7 runtime directory; never overwritten")
    p.add_argument("--train",type=int,default=1200)
    p.add_argument("--validation",type=int,default=120)
    p.add_argument("--test",type=int,default=240)
    a=p.parse_args()
    out=Path(a.out)
    base=Path(a.base_runtime).resolve() if a.base_runtime else None
    if base and out.resolve()==base: p.error("output must differ from existing base runtime")
    out.mkdir(parents=True,exist_ok=True)
    report={}
    keys=set()
    for split in SPLITS:
        data=list(rows(split,getattr(a,split)))
        for row in data:
            canonical(row,row["messages"][-1]["content"])
            key=tuple(m["content"] for m in row["messages"][:2])
            if key in keys:raise ValueError("duplicate group prompt")
            keys.add(key)
        path=out/f"group_{split}.jsonl"
        write_jsonl(path,data)
        report[split]={"group_rows":len(data),"none":sum(r["messages"][-1]["content"]=="NONE" for r in data),
                      "intent":dict(Counter(r["intent"] for r in data)),
                      "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
        old=list(read_jsonl(base/f"{split}.jsonl")) if base else []
        if {r["id"] for r in old}&{r["id"] for r in data}:raise ValueError("base ID collision")
        write_jsonl(out/f"{split}.jsonl",old+data)
        report[split]["total_rows"]=len(old)+len(data)
    (out/"group_manifest.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
