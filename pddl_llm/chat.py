"""Phrasings from the BeerBot operator chat (2026-12-22) that went wrong on the robot.

- question (unsupported): questions about the robot or the map that name a place but ask
  for no goal ("Сколько заряда в батарее?", "Какие зоны соседние с «wc»?");
- alias (ok): English/short map labels (wc, openspace, charger...) with the everyday,
  inflected word the operator actually types ("Езжай к туалетам");
- everyday (unknown_object): an ordinary thing that is not in the world ("Найди ключи в X").
Fragments ("Ну туда") are left out: here clarify is a choice between two candidates,
and a fragment has none (the robot handles them with rules).
About a third of the rows write labels without «quotes». Train only: the evaluation
files stay frozen, like the other extension streams.
"""
import random
from .core import goal_text, parse_goal, solve
from .domains import DOMAINS, lit

KINDS = ("question", "alias", "everyday")
SIZES = (200, 200, 80)  # rows per language

# English map labels as mapannotator/the operator names zones on a real robot.
MAP = ("wc", "openspace", "meeting room", "small hall", "kitchen", "charger", "entrance", "corridor")
# label -> (English, Russian, Serbian) commands that mean "go to <label>"
ALIASES = {
    "wc": ("Go to the restroom|Head to the toilets",
           "Поезжай в туалет|Езжай к туалетам|Доберись до туалета",
           "Idi do toaleta|Vozi do WC-a"),
    "openspace": ("Go to the open-plan office|Head over to the open space",
                  "Поезжай в опенспейс|Езжай в open space|Доедь до опенспейса",
                  "Idi u open space|Vozi do otvorene kancelarije"),
    "meeting room": ("Go to the conference room|Head to the meeting room",
                     "Поезжай в переговорку|Езжай в переговорную",
                     "Idi u salu za sastanke|Vozi do sale za sastanke"),
    "small hall": ("Go to the small lobby|Head to the little hall",
                   "Поезжай в малый холл|Езжай в маленький холл",
                   "Idi u mali hol|Vozi do malog hola"),
    "kitchen": ("Go to the kitchenette|Head to the kitchen area",
                "Поезжай на кухню|Езжай на кухню|Доедь до кухни",
                "Idi u kuhinju|Vozi do kuhinje"),
    "charger": ("Go back to your dock|Return to the charging station",
                "Поезжай на базу|Вернись на зарядку|Езжай заряжаться",
                "Vrati se na punjač|Idi na bazu"),
    "entrance": ("Go to the front door|Head to the way in",
                 "Поезжай ко входу|Езжай к входной двери",
                 "Idi do ulaza|Vozi do ulaznih vrata"),
    "corridor": ("Go to the hallway|Head out into the hallway",
                 "Выезжай в коридор|Поезжай в коридор",
                 "Idi u hodnik|Izađi u hodnik"),
}
LOCAL = (("office", "kitchen", "hall", "storage", "lobby"),
         ("кабинет", "кухня", "холл", "кладовая", "вестибюль"),
         ("kancelarija", "kuhinja", "hodnik", "ostava", "predvorje"))
QUESTIONS = (
    ("What is in {y} right now?|Where is {y}?|Which zones are next to {y}?|Have you already been to {y}?"
     "|How much battery do you have left?|Where are you now and which zones are next to you?"
     "|How far is it to {y}?|What time is it?|Do you know where {y} is?"),
    ("Что сейчас находится в {y}?|Где {y}?|Какие зоны соседние с {y}?|Ты уже был в {y}?"
     "|Сколько заряда в батарее?|Где ты находишься и какие зоны соседние?|Сколько ехать до {y}?"
     "|Сколько время?|знаешь где {y}?"),
    ("Šta se sada nalazi u {y}?|Gde je {y}?|Koje zone su pored {y}?|Da li si već bio u {y}?"
     "|Koliko ti je baterije ostalo?|Gde si sada i koje su zone pored tebe?|Koliko je daleko do {y}?"
     "|Koliko je sati?|Znaš li gde je {y}?"))
EVERYDAY = (("keys", "umbrella", "laptop", "backpack"),
            ("ключи", "зонт", "ноутбук", "рюкзак"),
            ("ključeve", "kišobran", "laptop", "ranac"))
FIND = ("Find the {t} in {y}|Bring my {t} to {y}",
        "Найди {t} в {y}|Принеси мой {t} в {y}|Поищи {t} в {y}",
        "Pronađi {t} u {y}|Donesi moj {t} u {y}")


def chat_stream(seed):
    rng = random.Random(seed + 700001)
    names = [d.name for d in DOMAINS.values() if d.split == "train" and d.mode not in ("mapping", "docking")]
    rows = []
    for lang in ("en", "ru", "sr"):
        for kind, size in zip(KINDS, SIZES):
            for _ in range(size):
                rows.append((DOMAINS[rng.choice(names)], lang, "chat_" + kind, rng.getrandbits(64)))
    rng.shuffle(rows)
    return rows


def chat_row(d, lang, seed, idx, case):
    from .generate import input_text
    rng = random.Random(seed)
    i = ("en", "ru", "sr").index(lang)
    kind = case.removeprefix("chat_")
    plain = rng.random() < .35
    q = (lambda s: s) if plain else (lambda s: "«" + s + "»")
    def choose(texts): return rng.choice(texts[i].split("|"))
    objects = {}
    def add(t, label):
        k = t[0] + str(rng.randrange(100, 9999))
        while k in objects:
            k = t[0] + str(rng.randrange(100, 9999))
        objects[k] = dict(type=t, label=label)
        return k
    r = add("robot", ("robot", "робот", "robot")[i])
    # A real map: English zone labels whatever the operator's language (always for alias).
    english = kind == "alias" or rng.random() < .5
    pool = list(MAP if english else LOCAL[i])
    rng.shuffle(pool)
    locs = [add("location", x) for x in pool[:5]]
    edges = []
    for n in range(1, len(locs)):
        a, b = locs[n], rng.choice(locs[:n])
        edges += [(a, b), (b, a)]
    start = rng.choice(locs)
    initial = [(d.at, r, start)] + [("adjacent", a, b) for a, b in edges]
    y = rng.choice([x for x in locs if x != start])
    label = objects[y]["label"]
    status, goals = "ok", []
    if kind == "question":
        status = "unsupported"
        request = choose(QUESTIONS).format(y=q(label))
    elif kind == "alias":
        request = choose(ALIASES[label])
        goals = [lit(d.at, r, y)]
    elif kind == "everyday":
        status = "unknown_object"
        request = choose(FIND).format(t=rng.choice(EVERYDAY[i]), y=q(label))
    else:
        raise ValueError(case)
    if rng.random() < .2:
        request = ("Please, ", "Пожалуйста, ", "Molim te, ")[i] + request[0].lower() + request[1:]
    if request[-1] not in "?!.":
        request += "."
    rng.shuffle(initial)
    g = goal_text(goals) if status == "ok" else None
    plan = solve(d, objects, initial, parse_goal(g, d.predicates, objects)) if g else None
    if g and not plan:
        raise ValueError("no plan for " + case)
    return dict(id=f"train-{idx:05}", domain=d.name, lang=lang, case=case, source_seed=seed,
                objects=objects, initial=initial, request=request, history=None,
                input=input_text(d, objects, initial, request, None, rng),
                output=dict(status=status, goal=g), witness=plan, candidate_goal=None)
