"""Operator phrases for the robot's own domain (robot_planner pddl/domain.pddl), as worlds
for robot_planner's nl_prompt tool (see pddl_llm.runtime).

Zones are named like on a real map: English labels from the map (kitchen, wc, small hall),
Russian names the operator gave them, other words the robot learned ("база" for the
charger), and unnamed zones (zone_7, "зона 7"). Commands use the right case and
preposition ("в кухню", "на кухне", "до кухни", "на базу"), people in their cases ("Ивана",
"за Иваном"), fillers, lower-case/no-punctuation speech-like text, mixed chit-chat + task,
and hard negatives (questions that name a place, statements) that are not tasks.

TRAIN and EVAL use disjoint phrase templates, so the eval set measures phrasing the model
has not seen; REAL holds phrases operators actually typed to the robot.
"""
import random

# Russian zone words: (nom, acc, prep, gen, dat, ins, preposition "в"/"на")
RU = {
    "кухня": ("кухня", "кухню", "кухне", "кухни", "кухне", "кухней", "на"),
    "офис": ("офис", "офис", "офисе", "офиса", "офису", "офисом", "в"),
    "холл": ("холл", "холл", "холле", "холла", "холлу", "холлом", "в"),
    "туалет": ("туалет", "туалет", "туалете", "туалета", "туалету", "туалетом", "в"),
    "уборная": ("уборная", "уборную", "уборной", "уборной", "уборной", "уборной", "в"),
    "опенспейс": ("опенспейс", "опенспейс", "опенспейсе", "опенспейса", "опенспейсу", "опенспейсом", "в"),
    "переговорка": ("переговорка", "переговорку", "переговорке", "переговорки", "переговорке", "переговоркой", "в"),
    "коридор": ("коридор", "коридор", "коридоре", "коридора", "коридору", "коридором", "в"),
    "вход": ("вход", "вход", "входе", "входа", "входу", "входом", "к"),
    "склад": ("склад", "склад", "складе", "склада", "складу", "складом", "на"),
    "лаборатория": ("лаборатория", "лабораторию", "лаборатории", "лаборатории", "лаборатории", "лабораторией", "в"),
    "зарядка": ("зарядка", "зарядку", "зарядке", "зарядки", "зарядке", "зарядкой", "на"),
    "база": ("база", "базу", "базе", "базы", "базе", "базой", "на"),
    "серверная": ("серверная", "серверную", "серверной", "серверной", "серверной", "серверной", "в"),
    "ресепшн": ("ресепшн", "ресепшн", "ресепшне", "ресепшна", "ресепшну", "ресепшном", "на"),
    "столовая": ("столовая", "столовую", "столовой", "столовой", "столовой", "столовой", "в"),
    "мастерская": ("мастерская", "мастерскую", "мастерской", "мастерской", "мастерской", "мастерской", "в"),
    "кабинет": ("кабинет", "кабинет", "кабинете", "кабинета", "кабинету", "кабинетом", "в"),
    "кабинет директора": ("кабинет директора", "кабинет директора", "кабинете директора", "кабинета директора",
                          "кабинету директора", "кабинетом директора", "в"),
    # home
    "спальня": ("спальня", "спальню", "спальне", "спальни", "спальне", "спальней", "в"),
    "гостиная": ("гостиная", "гостиную", "гостиной", "гостиной", "гостиной", "гостиной", "в"),
    "ванная": ("ванная", "ванную", "ванной", "ванной", "ванной", "ванной", "в"),
    "прихожая": ("прихожая", "прихожую", "прихожей", "прихожей", "прихожей", "прихожей", "в"),
    "детская": ("детская", "детскую", "детской", "детской", "детской", "детской", "в"),
    "балкон": ("балкон", "балкон", "балконе", "балкона", "балкону", "балконом", "на"),
    "кладовка": ("кладовка", "кладовку", "кладовке", "кладовки", "кладовке", "кладовкой", "в"),
    "гараж": ("гараж", "гараж", "гараже", "гаража", "гаражу", "гаражом", "в"),
    # warehouse
    "рампа": ("рампа", "рампу", "рампе", "рампы", "рампе", "рампой", "на"),
    "участок упаковки": ("участок упаковки", "участок упаковки", "участке упаковки", "участка упаковки",
                         "участку упаковки", "участком упаковки", "на"),
    "стеллажи": ("стеллажи", "стеллажи", "стеллажах", "стеллажей", "стеллажам", "стеллажами", "к"),
    "проход": ("проход", "проход", "проходе", "прохода", "проходу", "проходом", "в"),
    # school
    "класс": ("класс", "класс", "классе", "класса", "классу", "классом", "в"),
    "аудитория": ("аудитория", "аудиторию", "аудитории", "аудитории", "аудитории", "аудиторией", "в"),
    "библиотека": ("библиотека", "библиотеку", "библиотеке", "библиотеки", "библиотеке", "библиотекой", "в"),
    "спортзал": ("спортзал", "спортзал", "спортзале", "спортзала", "спортзалу", "спортзалом", "в"),
    "учительская": ("учительская", "учительскую", "учительской", "учительской", "учительской", "учительской", "в"),
    # restaurant, shop
    "зал": ("зал", "зал", "зале", "зала", "залу", "залом", "в"),
    "бар": ("бар", "бар", "баре", "бара", "бару", "баром", "в"),
    "терраса": ("терраса", "террасу", "террасе", "террасы", "террасе", "террасой", "на"),
    "гардероб": ("гардероб", "гардероб", "гардеробе", "гардероба", "гардеробу", "гардеробом", "в"),
    "торговый зал": ("торговый зал", "торговый зал", "торговом зале", "торгового зала", "торговому залу", "торговым залом", "в"),
    "касса": ("касса", "кассу", "кассе", "кассы", "кассе", "кассой", "к"),
    "примерочная": ("примерочная", "примерочную", "примерочной", "примерочной", "примерочной", "примерочной", "в"),
    # factory, outdoor
    "цех": ("цех", "цех", "цехе", "цеха", "цеху", "цехом", "в"),
    "конвейер": ("конвейер", "конвейер", "конвейере", "конвейера", "конвейеру", "конвейером", "к"),
    "проходная": ("проходная", "проходную", "проходной", "проходной", "проходной", "проходной", "на"),
    "парковка": ("парковка", "парковку", "парковке", "парковки", "парковке", "парковкой", "на"),
    "двор": ("двор", "двор", "дворе", "двора", "двору", "двором", "во"),
    "сад": ("сад", "сад", "саду", "сада", "саду", "садом", "в"),
    # hospital, hotel: eval only (HELD_OUT)
    "палата": ("палата", "палату", "палате", "палаты", "палате", "палатой", "в"),
    "аптека": ("аптека", "аптеку", "аптеке", "аптеки", "аптеке", "аптекой", "в"),
    "пост медсестры": ("пост медсестры", "пост медсестры", "посту медсестры", "поста медсестры", "посту медсестры",
                       "постом медсестры", "на"),
    "процедурная": ("процедурная", "процедурную", "процедурной", "процедурной", "процедурной", "процедурной", "в"),
    "регистратура": ("регистратура", "регистратуру", "регистратуре", "регистратуры", "регистратуре", "регистратурой", "в"),
    "номер": ("номер", "номер", "номере", "номера", "номеру", "номером", "в"),
    "бассейн": ("бассейн", "бассейн", "бассейне", "бассейна", "бассейну", "бассейном", "в"),
    "ресторан": ("ресторан", "ресторан", "ресторане", "ресторана", "ресторану", "рестораном", "в"),
    "прачечная": ("прачечная", "прачечную", "прачечной", "прачечной", "прачечной", "прачечной", "в"),
}
# Map zones: English label and the Russian words that may name it.
ZONES = [
    ("kitchen", ["кухня"]), ("office", ["офис"]), ("lobby", ["холл"]), ("small hall", ["холл"]),
    ("wc", ["туалет", "уборная"]), ("openspace", ["опенспейс"]), ("meeting room", ["переговорка"]),
    ("corridor", ["коридор"]), ("entrance", ["вход"]), ("storage", ["склад"]), ("lab", ["лаборатория"]),
    ("charger", ["зарядка", "база"]), ("server room", ["серверная"]), ("reception", ["ресепшн"]),
    ("canteen", ["столовая"]), ("workshop", ["мастерская"]), ("cabinet", ["кабинет"]), ("director office", ["кабинет директора"]),
]
# Premises of other kinds: the robot may work anywhere, so no map, room set or zone purpose
# is special. Each world is one kind of premises (sometimes two mixed); hospital and hotel
# words never appear in training (robot_eval_newmap measures maps the model has not seen).
SETTINGS = {
    "office": ZONES,
    "home": [("kitchen", ["кухня"]), ("bedroom", ["спальня"]), ("living room", ["гостиная"]), ("bathroom", ["ванная"]),
             ("hallway", ["прихожая"]), ("nursery", ["детская"]), ("balcony", ["балкон"]), ("pantry", ["кладовка"]),
             ("garage", ["гараж"])],
    "warehouse": [("loading dock", ["рампа"]), ("packing", ["участок упаковки"]), ("shelves", ["стеллажи"]),
                  ("aisle", ["проход"]), ("storage", ["склад"]), ("office", ["офис"]), ("parking", ["парковка"])],
    "school": [("classroom", ["класс"]), ("auditorium", ["аудитория"]), ("library", ["библиотека"]), ("gym", ["спортзал"]),
               ("teachers room", ["учительская"]), ("canteen", ["столовая"]), ("corridor", ["коридор"]), ("entrance", ["вход"])],
    "restaurant": [("dining hall", ["зал"]), ("bar", ["бар"]), ("terrace", ["терраса"]), ("cloakroom", ["гардероб"]),
                   ("kitchen", ["кухня"]), ("wc", ["туалет"]), ("storage", ["склад"]), ("entrance", ["вход"])],
    "shop": [("sales floor", ["торговый зал"]), ("checkout", ["касса"]), ("fitting room", ["примерочная"]),
             ("storage", ["склад"]), ("entrance", ["вход"]), ("parking", ["парковка"])],
    "factory": [("shop floor", ["цех"]), ("conveyor", ["конвейер"]), ("checkpoint", ["проходная"]), ("workshop", ["мастерская"]),
                ("lab", ["лаборатория"]), ("storage", ["склад"]), ("yard", ["двор"])],
    "outdoor": [("parking", ["парковка"]), ("yard", ["двор"]), ("garden", ["сад"]), ("entrance", ["вход"]), ("garage", ["гараж"])],
    "hospital": [("ward", ["палата"]), ("pharmacy", ["аптека"]), ("nurse station", ["пост медсестры"]),
                 ("treatment room", ["процедурная"]), ("registry", ["регистратура"]), ("corridor", ["коридор"]), ("lobby", ["холл"])],
    "hotel": [("room", ["номер"]), ("pool", ["бассейн"]), ("restaurant", ["ресторан"]), ("laundry", ["прачечная"]),
              ("reception", ["ресепшн"]), ("lobby", ["холл"]), ("parking", ["парковка"])],
}
HELD_OUT = ("hospital", "hotel")
TRAIN_SETTINGS = tuple(k for k in SETTINGS if k not in HELD_OUT)
# Kinds that come in several numbered instances ("палата 3", "кабинет 204") or with a proper
# name ("переговорка Орион"); the robot must tell siblings apart by the number or name.
NUMBERED = {"кабинет", "переговорка", "класс", "аудитория", "цех", "проход", "палата", "номер", "склад", "офис"}
PROPER = {"переговорка": [("Орион", "Orion"), ("Альфа", "Alpha"), ("Байкал", "Baikal"), ("Сатурн", "Saturn"), ("Вега", "Vega")],
          "кабинет": [("Альфа", "Alpha"), ("Бета", "Beta"), ("Север", "Sever")]}
# The charging place: any name, and "база" only when the robot learned it.
CHARGER_LABELS = ["charger", "dock", "docking station", "base", "home", "other", "station"]
ID_SCHEMES = ["zone_{}", "room_{}", "area_{}", "loc{}", "z{}", "wp_{}", "place_{}"]
# People: nom, acc, ins (за кем), gen
PEOPLE = [("Иван", "Ивана", "Иваном", "Ивана"), ("Мария", "Марию", "Марией", "Марии"), ("Пётр", "Петра", "Петром", "Петра"),
          ("Анна", "Анну", "Анной", "Анны"), ("Олег", "Олега", "Олегом", "Олега"), ("Ольга", "Ольгу", "Ольгой", "Ольги"),
          ("Алексей", "Алексея", "Алексеем", "Алексея"), ("Дарья", "Дарью", "Дарьей", "Дарьи"),
          ("Сергей", "Сергея", "Сергеем", "Сергея"), ("Елена", "Елену", "Еленой", "Елены")]

# Templates. Slots: {to:a} "в кухню"/"на кухню"/"к входу", {at:a} "в кухне", {acc:a}, {gen:a}, {dat:a},
# {ins:a}; zones a, b, c; people {p.acc} {p.ins} {p.nom} {q.acc}.
# Goals: R robot, A/B/C zones, P/Q people; None = not a task (NONE).
TRAIN = [
    ("Поезжай {to:a}", "(at R A)"), ("Езжай {to:a}", "(at R A)"), ("Едь {to:a}", "(at R A)"),
    ("Отправляйся {to:a}", "(at R A)"), ("Двигай {to:a}", "(at R A)"), ("Направляйся {to:a}", "(at R A)"),
    ("Сгоняй {to:a}", "(at R A)"), ("Доедь до {gen:a}", "(at R A)"), ("Доберись до {gen:a}", "(at R A)"),
    ("Вернись {to:a}", "(at R A)"), ("{To:a} поезжай", "(at R A)"), ("Давай {to:a}", "(at R A)"),
    ("Будь {at:a}", "(at R A)"), ("Окажись {at:a}", "(at R A)"), ("Мне нужно, чтобы ты был {at:a}", "(at R A)"),
    ("Подъедь к {dat:a}", "(at R A)"), ("Прокатись до {gen:a}", "(at R A)"), ("Езжай в зону {n:a}", "(at R A)"),
    ("Посети {acc:a}", "(visited A)"), ("Осмотри {acc:a}", "(visited A)"), ("Проверь {acc:a}", "(visited A)"),
    ("Загляни {to:a}", "(visited A)"), ("Объезди {acc:a} и {acc:b}", "(visited A) (visited B)"),
    ("Посети {acc:a} и {acc:b}", "(visited A) (visited B)"), ("Проверь {acc:a}, {acc:b} и {acc:c}", "(visited A) (visited B) (visited C)"),
    ("Обойди {acc:a} и {acc:b}", "(visited A) (visited B)"),
    ("Проверь {acc:a}, потом езжай {to:b}", "(visited A) (at R B)"), ("Осмотри {acc:a} и вернись {to:b}", "(visited A) (at R B)"),
    ("Сначала осмотри {acc:a}, а потом {to:b}", "(visited A) (at R B)"), ("Заедь {to:a}, потом {to:b}", "(visited A) (at R B)"),
    ("Наблюдай за обстановкой", "(video_active R)"), ("Включи видеонаблюдение", "(video_active R)"),
    ("Веди наблюдение", "(video_active R)"), ("Включи камеру и смотри", "(video_active R)"),
    ("Включи видеонаблюдение и езжай {to:a}", "(video_active R) (at R A)"),
    ("Найди {p.acc}", "(found R P)"), ("Разыщи {p.acc} и {q.acc}", "(found R P) (found R Q)"),
    ("Где {p.nom}? Найди", "(found R P)"), ("Следуй за {p.ins}", "(following R P)"),
    ("Сопровождай {p.acc}", "(following R P)"), ("Иди за {p.ins}", "(following R P)"), ("Езжай за {p.ins}", "(following R P)"),
    ("Привет, поезжай {to:a}", "(at R A)"), ("Спасибо, а теперь езжай {to:a}", "(at R A)"),
    ("Сначала скажи, который час, потом езжай {to:a}", "(at R A)"),
    ("Расскажи анекдот", None), ("Привет", None), ("Который час?", None), ("Сколько заряда в батарее?", None),
    ("Какие зоны есть?", None), ("Где ты?", None), ("Что ты умеешь?", None), ("Какая сегодня погода?", None),
    ("Спасибо, ты молодец", None), ("Что {at:a}?", None), ("Какие зоны рядом с {ins:a}?", None),
    ("Кто {at:a}?", None), ("{At:a} чисто?", None), ("Я {at:a}", None), ("Сколько ехать до {gen:a}?", None),
    ("Ты уже был {at:a}?", None), ("Где {p.nom}?", None), ("42 это ответ на главный вопрос жизни", None),
    ("Задача", None), ("Покажи, что ты знаешь о мире", None), ("Как дела?", None),
]
EVAL = [
    ("Выдвигайся {to:a}", "(at R A)"), ("Перебирайся {to:a}", "(at R A)"), ("Ступай {to:a}", "(at R A)"),
    ("Метнись {to:a}", "(at R A)"), ("Давай-ка {to:a}, пожалуйста", "(at R A)"), ("Жду тебя {at:a}", "(at R A)"),
    ("Подкатись к {dat:a}", "(at R A)"), ("Отправься в зону {n:a}", "(at R A)"),
    ("Наведайся {to:a}", "(visited A)"), ("Проинспектируй {acc:a}", "(visited A)"),
    ("Пробегись по {dat:a} и {dat:b}", "(visited A) (visited B)"), ("Глянь {acc:a} и {acc:b}", "(visited A) (visited B)"),
    ("Сперва проверь {acc:a}, затем дуй {to:b}", "(visited A) (at R B)"),
    ("Последи за обстановкой", "(video_active R)"), ("Запусти видеонаблюдение и выдвигайся {to:a}", "(video_active R) (at R A)"),
    ("Отыщи {p.acc}", "(found R P)"), ("Держись рядом с {p.ins}", "(following R P)"), ("Не отставай от {p.gen}", "(following R P)"),
    ("Здорово! Двигай {to:a}", "(at R A)"), ("Слушай, а метнись-ка {to:a}", "(at R A)"),
    ("Как тебя зовут?", None), ("Ты устал?", None), ("Что нового?", None), ("Холодно {at:a}?", None),
    ("Есть кто {at:a}?", None), ("Далеко ли до {gen:a}?", None), ("Ну ты даёшь", None), ("Покажи карту", None),
]
# Phrases operators typed to the robot on 2026-12-22 (zones of the lab map).
REAL = [
    ("сколько заряда в батарее", None), ("ну на роботе сколько заряда", None), ("знаешь где туалеты?", None),
    ("какие соседние с туалетами зоны?", None), ("где ты находишься и какие зоны соседние", None),
    ("а какие еще есть зоны", None), ("а что ты знаешь о мире из pddl?", None), ("а какая задача для тебя", None),
    ("сколько время?", None), ("какое сегодня число?", None), ("расскажи анекдот", None), ("привет", None),
    ("42 это ответ на главный вопрос жизни, вселенной и всего такого", None), ("что ты умеешь", None),
    ("Поезжай в corridor", "(at R corridor)"), ("Езжай в small hall", "(at R small hall)"),
    ("Вернись на базу", "(at R other)"), ("Съезди в туалеты", "(at R wc)"), ("Посети wc и corridor", "(visited wc) (visited corridor)"),
    ("Объезди entrance и openspace", "(visited entrance) (visited openspace)"), ("Езжай в zone 5", "(at R zone_5)"),
    ("Проверь corridor, потом езжай в entrance", "(visited corridor) (at R entrance)"), ("Наблюдай за обстановкой", "(video_active R)"),
]
LAB_MAP = [("zone_9", "entrance", []), ("zone_10", "small hall", []), ("zone_7", "corridor", []), ("zone_5", None, []),
           ("zone_3", "openspace", ["опенспейс"]), ("zone_6", "wc", ["туалеты"]), ("zone_1", "other", ["база"])]


def _mention(z, form, cap=False):
    """Zone z -> words: Russian form when the operator uses a Russian name, else the label."""
    if z["ru"]:
        w = RU[z["ru"]]
        idx = {"nom": 0, "acc": 1, "at": 2, "gen": 3, "dat": 4, "ins": 5, "to": 1}[form]
        text = w[idx]
        if form == "to":
            text = ("к " if w[6] == "к" else w[6] + " ") + (w[4] if w[6] == "к" else w[1])
        elif form == "at":
            text = ("у " + w[3]) if w[6] == "к" else (w[6] + " " + w[2])
        text += z.get("suffix", "")
    elif z["n"] is not None and not z["label"]:
        num = str(z["n"])
        text = {"to": "в зону " + num, "at": "в зоне " + num, "acc": "зону " + num, "gen": "зоны " + num,
                "dat": "зоне " + num, "ins": "зоной " + num, "nom": "зона " + num}[form]
    else:
        text = {"to": "в " + z["label"], "at": "в " + z["label"]}.get(form, z["label"])
    return text[0].upper() + text[1:] if cap else text


def world(rng, templates, settings=TRAIN_SETTINGS):
    """One robot-domain world + command -> (objects, command, goal with ids or None)."""
    kinds = rng.sample(settings, 2 if len(settings) > 1 and rng.random() < .2 else 1)
    pool = list({label: (label, words) for k in kinds for label, words in SETTINGS[k] if label != "charger"}.values())
    picks = rng.sample(pool, min(len(pool), rng.randint(2, 8)))
    if rng.random() < .5:
        picks.append((rng.choice(CHARGER_LABELS), ["зарядка", "база"]))
    entries = []  # (label, words, Russian suffix, label suffix)
    for label, words in picks:
        if words[0] in NUMBERED and rng.random() < .5:
            nums = rng.sample(range(1, 13) if rng.random() < .6 else range(101, 420), rng.randint(1, 3))
            entries += [(label, words, f" {n}", f" {n}") for n in nums]
        elif words[0] in PROPER and rng.random() < .3:
            for ru, en in rng.sample(PROPER[words[0]], rng.randint(1, 2)):
                entries.append((label, words, " " + ru, " " + en))
        else:
            entries.append((label, words, "", ""))
    scheme = rng.choice(ID_SCHEMES)
    ids = rng.sample(range(1, 60), len(entries))
    zones = []
    for (label, words, suffix, lsuffix), k in zip(entries, ids):
        style = rng.random()
        if style < .12 and not suffix:   # unnamed zone: label = id
            zones.append({"id": f"zone_{k}", "label": None, "ru": None, "n": k, "names": []})
            continue
        zid = scheme.format(k)
        if style < .45:  # Russian name on the map
            ru = words[0]
            zones.append({"id": zid, "label": ru + suffix, "ru": ru, "n": None, "suffix": suffix,
                          "names": [w + suffix for w in words[1:]]})
        else:  # English map label; the operator may still say a Russian word the robot learned
            learned = [w for w in words if rng.random() < .5]
            ru = rng.choice(learned) if learned and rng.random() < .6 else None
            zones.append({"id": zid, "label": label + lsuffix, "ru": ru, "n": None, "suffix": suffix,
                          "names": [w + suffix for w in learned]})
    while len(zones) < 3:  # templates name up to three zones
        k = rng.choice([x for x in range(60, 99) if f"zone_{x}" not in [z["id"] for z in zones]])
        zones.append({"id": f"zone_{k}", "label": None, "ru": None, "n": k, "names": []})
    people = [p for p in rng.sample(PEOPLE, rng.randint(0, 3))]
    usable = [t for t in templates if (people or "{p." not in t[0]) and (len(people) > 1 or "{q." not in t[0])
              and ("{n:" not in t[0] or any(z["n"] is not None for z in zones))]
    cmd, goal = rng.choice(usable)
    numbered = [z for z in zones if z["n"] is not None]
    a = rng.choice(numbered) if "{n:" in cmd else rng.choice(zones)
    b, c = rng.sample([z for z in zones if z is not a], 2) if len(zones) > 2 else (a, a)
    p, q = (rng.sample(people, 2) if len(people) > 1 else (people[0], people[0]) if people else (None, None))
    text = cmd
    for slot, z in (("a", a), ("b", b), ("c", c)):
        for form in ("to", "at", "acc", "gen", "dat", "ins", "nom"):
            text = text.replace("{%s:%s}" % (form, slot), _mention(z, form))
            text = text.replace("{%s:%s}" % (form.capitalize(), slot), _mention(z, form, cap=True))
        text = text.replace("{n:%s}" % slot, str(z["n"]))
    for tag, person in (("p", p), ("q", q)):
        if person:
            text = (text.replace("{%s.nom}" % tag, person[0]).replace("{%s.acc}" % tag, person[1])
                    .replace("{%s.ins}" % tag, person[2]).replace("{%s.gen}" % tag, person[3]))
    # Speech-like noise and fillers.
    if rng.random() < .12:
        text = rng.choice(["ну ", "слушай, ", "так, ", "короче, ", "э-э, "]) + text[0].lower() + text[1:]
    if rng.random() < .08 and goal:
        text += ", пожалуйста"
    if rng.random() < .15:
        text = "".join(ch for ch in text.lower() if ch not in ",.!?")
    objects = [["robot", "robot", "робот"]]
    for z in zones:
        display = z["label"] or z["id"]
        objects.append([z["id"], "location", display, z["names"]])
    for i, person in enumerate(people):
        objects.append([f"person_{i}", "person", person[0], []])
    if goal:
        g = goal.replace("R", "robot").replace("A", a["id"]).replace("B", b["id"]).replace("C", c["id"])
        if p:
            g = g.replace("P", f"person_{people.index(p)}").replace("Q", f"person_{people.index(q)}")
        goal = "(and " + g + ")"
    return objects, text, goal


def rows(domain_text, n, seed, templates, settings=TRAIN_SETTINGS):
    rng = random.Random(seed)
    for i in range(n):
        objects, text, goal = world(rng, templates, settings)
        yield {"domain": domain_text, "objects": objects, "command": text, "goal": goal, "language": "ru"}, i


def real_rows(domain_text):
    """REAL phrases on the lab map the robot used that day."""
    objects = [["robot", "robot", "робот"]] + [[zid, "location", lab or zid, names] for zid, lab, names in LAB_MAP]
    ids = {lab: zid for zid, lab, _ in LAB_MAP if lab}
    ids["zone_5"] = "zone_5"
    for i, (text, goal) in enumerate(REAL):
        g = None
        if goal:
            g = goal.replace("R", "robot")
            for lab in sorted(ids, key=len, reverse=True):
                g = g.replace(" " + lab + ")", " " + ids[lab] + ")")
            g = "(and " + g + ")"
        yield {"domain": domain_text, "objects": objects, "command": text, "goal": g, "language": "ru"}, i
