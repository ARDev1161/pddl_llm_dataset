"""Robot-domain phrases in English, Serbian (Latin), Polish, Latvian and German, and an
office-service domain with other task types, as worlds for robot_planner's nl_prompt.

Russian lives in pddl_llm.robot_phrases (more cases). Here each language gives, per zone,
the forms the templates need: nominative (the name on the map), "to" (direction with its
preposition), "at" (location) and the accusative (object of "visit"); people have
nominative/accusative/"with" forms. Labels on the map are either English or the local
name; the operator may also use a learned synonym ("baza", "Basis"). TRAIN and EVAL
templates are disjoint per language.
"""
import random

# zone key -> per language (nom, to, at, acc); synonyms as extra tuples
Z = {
 "kitchen": {"en": [("kitchen", "to the kitchen", "in the kitchen", "the kitchen")],
             "sr": [("kuhinja", "u kuhinju", "u kuhinji", "kuhinju")],
             "pl": [("kuchnia", "do kuchni", "w kuchni", "kuchnię")],
             "lv": [("virtuve", "uz virtuvi", "virtuvē", "virtuvi")],
             "de": [("Küche", "in die Küche", "in der Küche", "die Küche")]},
 "office": {"en": [("office", "to the office", "in the office", "the office")],
            "sr": [("kancelarija", "u kancelariju", "u kancelariji", "kancelariju")],
            "pl": [("biuro", "do biura", "w biurze", "biuro")],
            "lv": [("birojs", "uz biroju", "birojā", "biroju")],
            "de": [("Büro", "ins Büro", "im Büro", "das Büro")]},
 "lobby": {"en": [("lobby", "to the lobby", "in the lobby", "the lobby")],
           "sr": [("hol", "u hol", "u holu", "hol")],
           "pl": [("hol", "do holu", "w holu", "hol")],
           "lv": [("zāle", "uz zāli", "zālē", "zāli")],
           "de": [("Foyer", "ins Foyer", "im Foyer", "das Foyer")]},
 "wc": {"en": [("restroom", "to the restroom", "in the restroom", "the restroom"), ("toilet", "to the toilet", "in the toilet", "the toilet")],
        "sr": [("toalet", "u toalet", "u toaletu", "toalet")],
        "pl": [("łazienka", "do łazienki", "w łazience", "łazienkę"), ("toaleta", "do toalety", "w toalecie", "toaletę")],
        "lv": [("tualete", "uz tualeti", "tualetē", "tualeti")],
        "de": [("Toilette", "zur Toilette", "auf der Toilette", "die Toilette")]},
 "meeting room": {"en": [("meeting room", "to the meeting room", "in the meeting room", "the meeting room")],
                  "sr": [("sala za sastanke", "u salu za sastanke", "u sali za sastanke", "salu za sastanke")],
                  "pl": [("sala konferencyjna", "do sali konferencyjnej", "w sali konferencyjnej", "salę konferencyjną")],
                  "lv": [("sanāksmju telpa", "uz sanāksmju telpu", "sanāksmju telpā", "sanāksmju telpu")],
                  "de": [("Besprechungsraum", "in den Besprechungsraum", "im Besprechungsraum", "den Besprechungsraum")]},
 "corridor": {"en": [("corridor", "to the corridor", "in the corridor", "the corridor"), ("hallway", "to the hallway", "in the hallway", "the hallway")],
              "sr": [("hodnik", "u hodnik", "u hodniku", "hodnik")],
              "pl": [("korytarz", "na korytarz", "na korytarzu", "korytarz")],
              "lv": [("gaitenis", "uz gaiteni", "gaitenī", "gaiteni")],
              "de": [("Flur", "in den Flur", "im Flur", "den Flur")]},
 "entrance": {"en": [("entrance", "to the entrance", "at the entrance", "the entrance")],
              "sr": [("ulaz", "do ulaza", "kod ulaza", "ulaz")],
              "pl": [("wejście", "do wejścia", "przy wejściu", "wejście")],
              "lv": [("ieeja", "pie ieejas", "pie ieejas", "ieeju")],
              "de": [("Eingang", "zum Eingang", "am Eingang", "den Eingang")]},
 "storage": {"en": [("storage room", "to the storage room", "in the storage room", "the storage room")],
             "sr": [("magacin", "u magacin", "u magacinu", "magacin")],
             "pl": [("magazyn", "do magazynu", "w magazynie", "magazyn")],
             "lv": [("noliktava", "uz noliktavu", "noliktavā", "noliktavu")],
             "de": [("Lager", "ins Lager", "im Lager", "das Lager")]},
 "lab": {"en": [("lab", "to the lab", "in the lab", "the lab")],
         "sr": [("laboratorija", "u laboratoriju", "u laboratoriji", "laboratoriju")],
         "pl": [("laboratorium", "do laboratorium", "w laboratorium", "laboratorium")],
         "lv": [("laboratorija", "uz laboratoriju", "laboratorijā", "laboratoriju")],
         "de": [("Labor", "ins Labor", "im Labor", "das Labor")]},
 "charger": {"en": [("charging station", "to the charging station", "at the charging station", "the charging station"), ("dock", "to the dock", "at the dock", "the dock")],
             "sr": [("punjač", "na punjač", "na punjaču", "punjač"), ("baza", "na bazu", "na bazi", "bazu")],
             "pl": [("ładowarka", "do ładowarki", "przy ładowarce", "ładowarkę"), ("baza", "do bazy", "w bazie", "bazę")],
             "lv": [("lādētājs", "pie lādētāja", "pie lādētāja", "lādētāju"), ("bāze", "uz bāzi", "bāzē", "bāzi")],
             "de": [("Ladestation", "zur Ladestation", "an der Ladestation", "die Ladestation"), ("Basis", "zur Basis", "an der Basis", "die Basis")]},
 "canteen": {"en": [("canteen", "to the canteen", "in the canteen", "the canteen")],
             "sr": [("menza", "u menzu", "u menzi", "menzu")],
             "pl": [("stołówka", "do stołówki", "w stołówce", "stołówkę")],
             "lv": [("ēdnīca", "uz ēdnīcu", "ēdnīcā", "ēdnīcu")],
             "de": [("Kantine", "in die Kantine", "in der Kantine", "die Kantine")]},
 # Other premises. "{n}" keys come in numbered instances ("classroom 3", "sala 3").
 "bedroom": {"en": [("bedroom", "to the bedroom", "in the bedroom", "the bedroom")],
             "sr": [("spavaća soba", "u spavaću sobu", "u spavaćoj sobi", "spavaću sobu")],
             "pl": [("sypialnia", "do sypialni", "w sypialni", "sypialnię")],
             "lv": [("guļamistaba", "uz guļamistabu", "guļamistabā", "guļamistabu")],
             "de": [("Schlafzimmer", "ins Schlafzimmer", "im Schlafzimmer", "das Schlafzimmer")]},
 "living room": {"en": [("living room", "to the living room", "in the living room", "the living room")],
                 "sr": [("dnevna soba", "u dnevnu sobu", "u dnevnoj sobi", "dnevnu sobu")],
                 "pl": [("salon", "do salonu", "w salonie", "salon")],
                 "lv": [("viesistaba", "uz viesistabu", "viesistabā", "viesistabu")],
                 "de": [("Wohnzimmer", "ins Wohnzimmer", "im Wohnzimmer", "das Wohnzimmer")]},
 "garage": {"en": [("garage", "to the garage", "in the garage", "the garage")],
            "sr": [("garaža", "u garažu", "u garaži", "garažu")],
            "pl": [("garaż", "do garażu", "w garażu", "garaż")],
            "lv": [("garāža", "uz garāžu", "garāžā", "garāžu")],
            "de": [("Garage", "in die Garage", "in der Garage", "die Garage")]},
 "classroom {n}": {"en": [("classroom {n}", "to classroom {n}", "in classroom {n}", "classroom {n}")],
                   "sr": [("učionica {n}", "u učionicu {n}", "u učionici {n}", "učionicu {n}")],
                   "pl": [("sala {n}", "do sali {n}", "w sali {n}", "salę {n}")],
                   "lv": [("klase {n}", "uz klasi {n}", "klasē {n}", "klasi {n}")],
                   "de": [("Klassenzimmer {n}", "in Klassenzimmer {n}", "in Klassenzimmer {n}", "Klassenzimmer {n}")]},
 "library": {"en": [("library", "to the library", "in the library", "the library")],
             "sr": [("biblioteka", "u biblioteku", "u biblioteci", "biblioteku")],
             "pl": [("biblioteka", "do biblioteki", "w bibliotece", "bibliotekę")],
             "lv": [("bibliotēka", "uz bibliotēku", "bibliotēkā", "bibliotēku")],
             "de": [("Bibliothek", "in die Bibliothek", "in der Bibliothek", "die Bibliothek")]},
 "dining hall": {"en": [("dining hall", "to the dining hall", "in the dining hall", "the dining hall")],
                 "sr": [("trpezarija", "u trpezariju", "u trpezariji", "trpezariju")],
                 "pl": [("jadalnia", "do jadalni", "w jadalni", "jadalnię")],
                 "lv": [("ēdamzāle", "uz ēdamzāli", "ēdamzālē", "ēdamzāli")],
                 "de": [("Speisesaal", "in den Speisesaal", "im Speisesaal", "den Speisesaal")]},
 "terrace": {"en": [("terrace", "to the terrace", "on the terrace", "the terrace")],
             "sr": [("terasa", "na terasu", "na terasi", "terasu")],
             "pl": [("taras", "na taras", "na tarasie", "taras")],
             "lv": [("terase", "uz terasi", "uz terases", "terasi")],
             "de": [("Terrasse", "auf die Terrasse", "auf der Terrasse", "die Terrasse")]},
 "loading dock": {"en": [("loading dock", "to the loading dock", "at the loading dock", "the loading dock")],
                  "sr": [("rampa", "na rampu", "na rampi", "rampu")],
                  "pl": [("rampa", "do rampy", "przy rampie", "rampę")],
                  "lv": [("rampa", "uz rampu", "pie rampas", "rampu")],
                  "de": [("Laderampe", "zur Laderampe", "an der Laderampe", "die Laderampe")]},
 "aisle {n}": {"en": [("aisle {n}", "to aisle {n}", "in aisle {n}", "aisle {n}")],
               "sr": [("prolaz {n}", "u prolaz {n}", "u prolazu {n}", "prolaz {n}")],
               "pl": [("alejka {n}", "do alejki {n}", "w alejce {n}", "alejkę {n}")],
               "lv": [("eja {n}", "uz eju {n}", "ejā {n}", "eju {n}")],
               "de": [("Gang {n}", "in Gang {n}", "in Gang {n}", "Gang {n}")]},
 "parking": {"en": [("parking lot", "to the parking lot", "in the parking lot", "the parking lot")],
             "sr": [("parking", "na parking", "na parkingu", "parking")],
             "pl": [("parking", "na parking", "na parkingu", "parking")],
             "lv": [("stāvvieta", "uz stāvvietu", "stāvvietā", "stāvvietu")],
             "de": [("Parkplatz", "zum Parkplatz", "auf dem Parkplatz", "den Parkplatz")]},
 # hospital, hotel: eval only (HELD_OUT)
 "ward {n}": {"en": [("ward {n}", "to ward {n}", "in ward {n}", "ward {n}")],
              "sr": [("soba {n}", "u sobu {n}", "u sobi {n}", "sobu {n}")],
              "pl": [("sala {n}", "do sali {n}", "w sali {n}", "salę {n}")],
              "lv": [("palāta {n}", "uz palātu {n}", "palātā {n}", "palātu {n}")],
              "de": [("Zimmer {n}", "in Zimmer {n}", "in Zimmer {n}", "Zimmer {n}")]},
 "pharmacy": {"en": [("pharmacy", "to the pharmacy", "in the pharmacy", "the pharmacy")],
              "sr": [("apoteka", "u apoteku", "u apoteci", "apoteku")],
              "pl": [("apteka", "do apteki", "w aptece", "aptekę")],
              "lv": [("aptieka", "uz aptieku", "aptiekā", "aptieku")],
              "de": [("Apotheke", "zur Apotheke", "in der Apotheke", "die Apotheke")]},
 "room {n}": {"en": [("room {n}", "to room {n}", "in room {n}", "room {n}")],
              "sr": [("soba {n}", "u sobu {n}", "u sobi {n}", "sobu {n}")],
              "pl": [("pokój {n}", "do pokoju {n}", "w pokoju {n}", "pokój {n}")],
              "lv": [("numurs {n}", "uz numuru {n}", "numurā {n}", "numuru {n}")],
              "de": [("Zimmer {n}", "in Zimmer {n}", "in Zimmer {n}", "Zimmer {n}")]},
 "pool": {"en": [("pool", "to the pool", "at the pool", "the pool")],
          "sr": [("bazen", "na bazen", "na bazenu", "bazen")],
          "pl": [("basen", "na basen", "na basenie", "basen")],
          "lv": [("baseins", "uz baseinu", "baseinā", "baseinu")],
          "de": [("Schwimmbad", "ins Schwimmbad", "im Schwimmbad", "das Schwimmbad")]},
 "reception": {"en": [("reception", "to the reception", "at the reception", "the reception")],
               "sr": [("recepcija", "na recepciju", "na recepciji", "recepciju")],
               "pl": [("recepcja", "do recepcji", "w recepcji", "recepcję")],
               "lv": [("reģistratūra", "uz reģistratūru", "reģistratūrā", "reģistratūru")],
               "de": [("Rezeption", "zur Rezeption", "an der Rezeption", "die Rezeption")]},
}
SETTINGS = {
 "office": ["kitchen", "office", "lobby", "wc", "meeting room", "corridor", "entrance", "storage", "lab", "canteen"],
 "home": ["kitchen", "bedroom", "living room", "garage", "corridor", "entrance", "wc"],
 "school": ["classroom {n}", "library", "canteen", "corridor", "entrance", "wc"],
 "restaurant": ["dining hall", "terrace", "kitchen", "wc", "storage", "entrance"],
 "warehouse": ["loading dock", "aisle {n}", "storage", "office", "parking"],
 "hospital": ["ward {n}", "pharmacy", "corridor", "entrance", "lobby", "wc"],
 "hotel": ["room {n}", "pool", "reception", "lobby", "parking", "canteen"],
}
HELD_OUT = ("hospital", "hotel")
TRAIN_SETTINGS = tuple(k for k in SETTINGS if k not in HELD_OUT)
HELD_OUT_KEYS = {k for h in HELD_OUT for k in SETTINGS[h]} - {k for t in TRAIN_SETTINGS for k in SETTINGS[t]}
CHARGER_LABELS = ["charger", "dock", "base", "home", "station", "other"]
ID_SCHEMES = ["zone_{}", "room_{}", "area_{}", "loc{}", "z{}", "wp_{}", "place_{}"]
# unnamed zone N: to, at, acc (with {n})
NUM = {"en": ("to zone {n}", "in zone {n}", "zone {n}"), "sr": ("u zonu {n}", "u zoni {n}", "zonu {n}"),
       "pl": ("do strefy {n}", "w strefie {n}", "strefę {n}"), "lv": ("uz zonu {n}", "zonā {n}", "zonu {n}"),
       "de": ("in Zone {n}", "in Zone {n}", "Zone {n}")}
# English map label used in another language: "to"/"at" prefix
LABEL_PREP = {"en": ("to ", "in "), "sr": ("u ", "u "), "pl": ("do ", "w "), "lv": ("uz ", "pie "), "de": ("zu ", "bei ")}
# people: nom, acc, x (the form after "follow"/"stay with" in that language), gen
PEOPLE = {
 "en": [("Anna", "Anna", "Anna", "Anna"), ("John", "John", "John", "John"), ("Maria", "Maria", "Maria", "Maria"), ("Peter", "Peter", "Peter", "Peter")],
 "sr": [("Ana", "Anu", "Anom", "Ane"), ("Marko", "Marka", "Markom", "Marka"), ("Jelena", "Jelenu", "Jelenom", "Jelene"), ("Nikola", "Nikolu", "Nikolom", "Nikole")],
 "pl": [("Anna", "Annę", "Anną", "Anny"), ("Jan", "Jana", "Janem", "Jana"), ("Marta", "Martę", "Martą", "Marty"), ("Piotr", "Piotra", "Piotrem", "Piotra")],
 "lv": [("Anna", "Annu", "Annai", "Annas"), ("Jānis", "Jāni", "Jānim", "Jāņa"), ("Marta", "Martu", "Martai", "Martas"), ("Pēteris", "Pēteri", "Pēterim", "Pētera")],
 "de": [("Anna", "Anna", "Anna", "Annas"), ("Jonas", "Jonas", "Jonas", "Jonas"), ("Marie", "Marie", "Marie", "Maries"), ("Peter", "Peter", "Peter", "Peters")],
}
AT, VIS, VIS2, SEQ, VID, VIDGO, FIND, FOLLOW, NO = ("(at R A)", "(visited A)", "(visited A) (visited B)", "(visited A) (at R B)",
                                                   "(video_active R)", "(video_active R) (at R A)", "(found R P)", "(following R P)", None)
TRAIN = {
 "en": [("Go {to:a}", AT), ("Drive {to:a}", AT), ("Head {to:a}", AT), ("Move {to:a}", AT), ("Return {to:a}", AT), ("Be {at:a}", AT),
        ("Go {to:a}, please", AT), ("Visit {acc:a}", VIS), ("Check {acc:a}", VIS), ("Inspect {acc:a}", VIS),
        ("Visit {acc:a} and {acc:b}", VIS2), ("Check {acc:a}, then go {to:b}", SEQ), ("Watch the surroundings", VID),
        ("Turn on video surveillance and go {to:a}", VIDGO), ("Find {p.nom}", FIND), ("Follow {p.x}", FOLLOW),
        ("Escort {p.acc}", FOLLOW), ("Hi, go {to:a}", AT),
        ("Tell me a joke", NO), ("Hello", NO), ("What time is it?", NO), ("How much battery do you have?", NO),
        ("What is {at:a}?", NO), ("Who is {at:a}?", NO), ("Thanks, good job", NO), ("Where is {p.nom}?", NO), ("Which zones are there?", NO)],
 "sr": [("Idi {to:a}", AT), ("Vozi {to:a}", AT), ("Kreni {to:a}", AT), ("Vrati se {to:a}", AT), ("Budi {at:a}", AT),
        ("Poseti {acc:a}", VIS), ("Proveri {acc:a}", VIS), ("Obiđi {acc:a} i {acc:b}", VIS2), ("Proveri {acc:a}, pa idi {to:b}", SEQ),
        ("Nadgledaj okolinu", VID), ("Uključi video nadzor i idi {to:a}", VIDGO), ("Pronađi {p.acc}", FIND), ("Prati {p.acc}", FOLLOW),
        ("Idi za {p.x}", FOLLOW), ("Zdravo, idi {to:a}", AT),
        ("Ispričaj vic", NO), ("Zdravo", NO), ("Koliko je sati?", NO), ("Koliko ti je baterije?", NO), ("Šta ima {at:a}?", NO),
        ("Ko je {at:a}?", NO), ("Hvala, bravo", NO), ("Gde je {p.nom}?", NO)],
 "pl": [("Jedź {to:a}", AT), ("Idź {to:a}", AT), ("Udaj się {to:a}", AT), ("Wróć {to:a}", AT), ("Bądź {at:a}", AT),
        ("Odwiedź {acc:a}", VIS), ("Sprawdź {acc:a}", VIS), ("Odwiedź {acc:a} i {acc:b}", VIS2), ("Sprawdź {acc:a}, potem jedź {to:b}", SEQ),
        ("Obserwuj otoczenie", VID), ("Włącz monitoring i jedź {to:a}", VIDGO), ("Znajdź {p.acc}", FIND), ("Jedź za {p.x}", FOLLOW),
        ("Cześć, jedź {to:a}", AT),
        ("Opowiedz dowcip", NO), ("Cześć", NO), ("Która godzina?", NO), ("Ile masz baterii?", NO), ("Co jest {at:a}?", NO),
        ("Kto jest {at:a}?", NO), ("Dzięki, dobra robota", NO), ("Gdzie jest {p.nom}?", NO)],
 "lv": [("Brauc {to:a}", AT), ("Ej {to:a}", AT), ("Dodies {to:a}", AT), ("Atgriezies {to:a}", AT), ("Esi {at:a}", AT),
        ("Apmeklē {acc:a}", VIS), ("Pārbaudi {acc:a}", VIS), ("Apmeklē {acc:a} un {acc:b}", VIS2), ("Pārbaudi {acc:a}, tad brauc {to:b}", SEQ),
        ("Novēro apkārtni", VID), ("Ieslēdz videonovērošanu un brauc {to:a}", VIDGO), ("Atrodi {p.acc}", FIND), ("Seko {p.x}", FOLLOW),
        ("Sveiks, brauc {to:a}", AT),
        ("Pastāsti joku", NO), ("Sveiks", NO), ("Cik ir pulkstenis?", NO), ("Cik tev ir akumulatora?", NO), ("Kas ir {at:a}?", NO),
        ("Kas atrodas {at:a}?", NO), ("Paldies, labi padarīts", NO), ("Kur ir {p.nom}?", NO)],
 "de": [("Fahr {to:a}", AT), ("Geh {to:a}", AT), ("Begib dich {to:a}", AT), ("Kehr {to:a} zurück", AT), ("Sei {at:a}", AT),
        ("Besuche {acc:a}", VIS), ("Überprüfe {acc:a}", VIS), ("Besuche {acc:a} und {acc:b}", VIS2), ("Überprüfe {acc:a}, dann fahr {to:b}", SEQ),
        ("Beobachte die Umgebung", VID), ("Schalte die Videoüberwachung ein und fahr {to:a}", VIDGO), ("Finde {p.nom}", FIND), ("Folge {p.x}", FOLLOW),
        ("Hallo, fahr {to:a}", AT),
        ("Erzähl einen Witz", NO), ("Hallo", NO), ("Wie spät ist es?", NO), ("Wie voll ist dein Akku?", NO), ("Was ist {at:a}?", NO),
        ("Wer ist {at:a}?", NO), ("Danke, gut gemacht", NO), ("Wo ist {p.nom}?", NO)],
}
EVAL = {
 "en": [("Make your way {to:a}", AT), ("Get yourself {to:a}", AT), ("Swing by {acc:a}", VIS), ("Look around {acc:a} and {acc:b}", VIS2),
        ("Keep an eye on things", VID), ("Stick with {p.x}", FOLLOW), ("Locate {p.nom}", FIND), ("What's your name?", NO), ("Is it warm {at:a}?", NO)],
 "sr": [("Odvezi se {to:a}", AT), ("Svrati {to:a}", VIS), ("Pregledaj {acc:a} i {acc:b}", VIS2), ("Ostani uz {p.acc}", FOLLOW),
        ("Potraži {p.acc}", FIND), ("Kako se zoveš?", NO), ("Da li je toplo {at:a}?", NO)],
 "pl": [("Podjedź {to:a}", AT), ("Zajrzyj {to:a}", VIS), ("Przejrzyj {acc:a} i {acc:b}", VIS2), ("Trzymaj się blisko {p.gen}", FOLLOW),
        ("Odszukaj {p.acc}", FIND), ("Jak masz na imię?", NO), ("Czy {at:a} jest ciepło?", NO)],
 "lv": [("Aizbrauc {to:a}", AT), ("Ieskaties {at:a}", VIS), ("Apskati {acc:a} un {acc:b}", VIS2), ("Turies blakus {p.x}", FOLLOW),
        ("Sameklē {p.acc}", FIND), ("Kā tevi sauc?", NO), ("Vai {at:a} ir silti?", NO)],
 "de": [("Mach dich auf den Weg {to:a}", AT), ("Schau {at:a} vorbei", VIS), ("Kontrolliere {acc:a} und {acc:b}", VIS2), ("Bleib bei {p.x}", FOLLOW),
        ("Such {p.nom}", FIND), ("Wie heißt du?", NO), ("Ist es {at:a} warm?", NO)],
}
FILLERS = {"en": ["ok, ", "so, ", "well, "], "sr": ["dakle, ", "ajde, "], "pl": ["no, ", "dobra, "], "lv": ["nu, ", "labi, "], "de": ["also, ", "okay, "]}


def _zone_world(rng, lang, settings=TRAIN_SETTINGS):
    kinds = rng.sample(settings, 2 if len(settings) > 1 and rng.random() < .2 else 1)
    pool = list(dict.fromkeys(k for kind in kinds for k in SETTINGS[kind]))
    keys = rng.sample(pool, min(len(pool), rng.randint(2, 7)))
    entries = []  # (key, n)
    for k in keys:
        if "{n}" in k:
            entries += [(k, n) for n in rng.sample(range(1, 13) if rng.random() < .6 else range(101, 420), rng.randint(1, 3))]
        else:
            entries.append((k, None))
    if rng.random() < .5:
        entries.append(("charger", None))
    scheme = rng.choice(ID_SCHEMES)
    ids = rng.sample(range(1, 60), len(entries))
    zones = []
    for (k, n), num in zip(entries, ids):
        forms = [tuple(x.format(n=n) for x in f) for f in Z[k][lang]]
        display_en = rng.choice(CHARGER_LABELS) if k == "charger" else k.format(n=n)
        style = rng.random()
        if style < .12 and n is None:
            zones.append({"id": f"zone_{num}", "display": f"zone_{num}", "names": [], "say": None, "n": num})
            continue
        zid = scheme.format(num)
        if style < .5 or lang == "en":  # local name on the map
            say = rng.choice(forms)
            zones.append({"id": zid, "display": forms[0][0], "names": [f[0] for f in forms[1:]], "say": say, "n": None})
        else:  # English label; operator uses the label or a learned local word
            learned = [f for f in forms if rng.random() < .5]
            say = rng.choice(learned) if learned and rng.random() < .6 else None
            zones.append({"id": zid, "display": display_en, "names": [f[0] for f in learned], "say": say, "n": None})
    while len(zones) < 2:
        num = rng.choice([x for x in range(60, 99) if f"zone_{x}" not in [z["id"] for z in zones]])
        zones.append({"id": f"zone_{num}", "display": f"zone_{num}", "names": [], "say": None, "n": num})
    return zones


def _mention(z, form, lang):
    i = {"nom": 0, "to": 1, "at": 2, "acc": 3}[form]
    if z["say"]:
        return z["say"][i]
    if z["n"] is not None:
        return {"nom": NUM[lang][2], "to": NUM[lang][0], "at": NUM[lang][1], "acc": NUM[lang][2]}[form].format(n=z["n"])
    pre = LABEL_PREP[lang]
    return {"to": pre[0] + z["display"], "at": pre[1] + z["display"]}.get(form, z["display"])


def _fill(text, goal, zones, people, rng, lang):
    a = rng.choice(zones)
    b = rng.choice([z for z in zones if z is not a])
    p = rng.choice(people) if people else None
    for slot, z in (("a", a), ("b", b)):
        for form in ("to", "at", "acc", "nom"):
            text = text.replace("{%s:%s}" % (form, slot), _mention(z, form, lang))
    if p:
        text = (text.replace("{p.nom}", p[0]).replace("{p.acc}", p[1]).replace("{p.x}", p[2]).replace("{p.gen}", p[3]))
    if goal:
        goal = goal.replace("R", "robot").replace("A", a["id"]).replace("B", b["id"])
        if p:
            goal = goal.replace("P", f"person_{people.index(p)}")
        goal = "(and " + goal + ")"
    return text, goal


def robot_rows(domain_text, n, seed, templates, langs=("en", "sr", "pl", "lv", "de"), settings=TRAIN_SETTINGS):
    rng = random.Random(seed)
    for i in range(n):
        lang = langs[i % len(langs)]
        zones = _zone_world(rng, lang, settings)
        people = rng.sample(PEOPLE[lang], rng.randint(0, 3))
        usable = [t for t in templates[lang] if people or "{p." not in t[0]]
        cmd, goal = rng.choice(usable)
        text, goal = _fill(cmd, goal, zones, people, rng, lang)
        if rng.random() < .12:
            text = rng.choice(FILLERS[lang]) + text[0].lower() + text[1:]
        if rng.random() < .15:
            text = "".join(ch for ch in text.lower() if ch not in ",.!?")
        objects = [["robot", "robot", "robot"]] + [[z["id"], "location", z["display"], z["names"]] for z in zones]
        objects += [[f"person_{j}", "person", p[0], []] for j, p in enumerate(people)]
        yield {"domain": domain_text, "objects": objects, "command": text, "goal": goal, "language": "en"}, (lang, i)


# ---------------------------------------------------------------------------
# Office-service domain: other task types (bring things to people or rooms, doors, lights,
# photos), all languages including Russian.
SERVICE_DOMAIN = """(define (domain office_service)
  (:requirements :strips :typing)
  (:types robot location person item door lamp)
  (:predicates
    ;; robot position
    (robot_at ?r - robot ?l - location)
    ;; item lies in a room
    (item_at ?i - item ?l - location)
    ;; item handed to a person
    (handed ?i - item ?p - person)
    ;; door is open
    (door_open ?d - door)
    ;; lamp is on
    (lamp_on ?x - lamp)
    ;; a photo of the room was taken
    (photographed ?l - location)
  )
  (:action move :parameters (?r - robot ?a - location ?b - location)
    :precondition (robot_at ?r ?a) :effect (and (robot_at ?r ?b) (not (robot_at ?r ?a))))
  (:action carry :parameters (?r - robot ?i - item ?a - location ?b - location)
    :precondition (and (robot_at ?r ?b) (item_at ?i ?a)) :effect (and (item_at ?i ?b) (not (item_at ?i ?a))))
  (:action hand :parameters (?r - robot ?i - item ?p - person ?l - location)
    :precondition (and (robot_at ?r ?l) (item_at ?i ?l)) :effect (and (handed ?i ?p) (not (item_at ?i ?l))))
  (:action open :parameters (?r - robot ?d - door) :precondition (and) :effect (door_open ?d))
  (:action switch_on :parameters (?r - robot ?x - lamp) :precondition (and) :effect (lamp_on ?x))
  (:action photo :parameters (?r - robot ?l - location) :precondition (robot_at ?r ?l) :effect (photographed ?l))
)
"""
ITEMS = {"ru": [("кофе", "кофе"), ("документы", "документы"), ("посылка", "посылку"), ("ноутбук", "ноутбук")],
         "en": [("coffee", "the coffee"), ("documents", "the documents"), ("parcel", "the parcel"), ("laptop", "the laptop")],
         "sr": [("kafa", "kafu"), ("dokumenta", "dokumenta"), ("paket", "paket"), ("laptop", "laptop")],
         "pl": [("kawa", "kawę"), ("dokumenty", "dokumenty"), ("paczka", "paczkę"), ("laptop", "laptopa")],
         "lv": [("kafija", "kafiju"), ("dokumenti", "dokumentus"), ("paka", "paku"), ("klēpjdators", "klēpjdatoru")],
         "de": [("Kaffee", "den Kaffee"), ("Dokumente", "die Dokumente"), ("Paket", "das Paket"), ("Laptop", "den Laptop")]}
DOORS = {"ru": ("дверь", "дверь"), "en": ("door", "the door"), "sr": ("vrata", "vrata"), "pl": ("drzwi", "drzwi"),
         "lv": ("durvis", "durvis"), "de": ("Tür", "die Tür")}
LAMPS = {"ru": ("свет", "свет"), "en": ("light", "the light"), "sr": ("svetlo", "svetlo"), "pl": ("światło", "światło"),
         "lv": ("gaisma", "gaismu"), "de": ("Licht", "das Licht")}
# person forms for "give to": ru dative
GIVE_TO = {"ru": {"Иван": "Ивану", "Мария": "Марии", "Анна": "Анне", "Олег": "Олегу"}}
SERVICE = {  # (template, goal); {i} item acc, {to:a}, {acc:a}, {p} person (dative-ish), {d} door name, {l} lamp
 "ru": [("Отнеси {i} {p.dat}", "(handed I P)"), ("Принеси {i} {p.dat}", "(handed I P)"), ("Отнеси {i} {to:a}", "(item_at I A)"),
        ("Открой {d} {at:a}", "(door_open D)"), ("Включи {l} {at:a}", "(lamp_on L)"), ("Сфотографируй {acc:a}", "(photographed A)"),
        ("Сделай фото {gen:a}", "(photographed A)"), ("Отнеси {i} {p.dat} и вернись {to:a}", "(handed I P) (robot_at R A)"),
        ("Открой {d} {at:a} и включи {l}", "(door_open D) (lamp_on L)"), ("Где {i.nom}?", None), ("Кто открыл {d}?", None)],
 "en": [("Bring {i} to {p.x}", "(handed I P)"), ("Give {i} to {p.x}", "(handed I P)"), ("Take {i} {to:a}", "(item_at I A)"),
        ("Open {d} {at:a}", "(door_open D)"), ("Turn on {l} {at:a}", "(lamp_on L)"), ("Take a photo of {acc:a}", "(photographed A)"),
        ("Give {i} to {p.x} and go {to:a}", "(handed I P) (robot_at R A)"), ("Where is {i}?", None)],
 "sr": [("Donesi {i} {p.x}", "(handed I P)"), ("Odnesi {i} {to:a}", "(item_at I A)"), ("Otvori {d} {at:a}", "(door_open D)"),
        ("Upali {l} {at:a}", "(lamp_on L)"), ("Fotografiši {acc:a}", "(photographed A)"), ("Gde je {i.nom}?", None)],
 "pl": [("Zanieś {i} {p.x}", "(handed I P)"), ("Zanieś {i} {to:a}", "(item_at I A)"), ("Otwórz {d} {at:a}", "(door_open D)"),
        ("Włącz {l} {at:a}", "(lamp_on L)"), ("Zrób zdjęcie {gen:a}", "(photographed A)"), ("Gdzie jest {i.nom}?", None)],
 "lv": [("Aiznes {i} {p.x}", "(handed I P)"), ("Aiznes {i} {to:a}", "(item_at I A)"), ("Atver {d} {at:a}", "(door_open D)"),
        ("Ieslēdz {l} {at:a}", "(lamp_on L)"), ("Nofotografē {acc:a}", "(photographed A)"), ("Kur ir {i.nom}?", None)],
 "de": [("Bring {i} zu {p.x}", "(handed I P)"), ("Bring {i} {to:a}", "(item_at I A)"), ("Öffne {d} {at:a}", "(door_open D)"),
        ("Schalte {l} {at:a} ein", "(lamp_on L)"), ("Fotografiere {acc:a}", "(photographed A)"), ("Wo ist {i.nom}?", None)],
}
# person forms in service phrases: (nom, x) — x is the "to whom" form
SERVICE_PEOPLE = {"ru": [("Иван", "Ивану"), ("Мария", "Марии"), ("Анна", "Анне"), ("Олег", "Олегу")],
                  "en": [("Anna", "Anna"), ("John", "John"), ("Maria", "Maria")], "sr": [("Ana", "Ani"), ("Marko", "Marku"), ("Jelena", "Jeleni")],
                  "pl": [("Anna", "Annie"), ("Jan", "Janowi"), ("Marta", "Marcie")], "lv": [("Anna", "Annai"), ("Jānis", "Jānim"), ("Marta", "Martai")],
                  "de": [("Anna", "Anna"), ("Jonas", "Jonas"), ("Marie", "Marie")]}
# Russian zone forms for the service domain (to, at, acc, gen) — a small set
RU_SERVICE_ZONES = [("кухня", "на кухню", "на кухне", "кухню", "кухни"), ("офис", "в офис", "в офисе", "офис", "офиса"),
                    ("переговорка", "в переговорку", "в переговорке", "переговорку", "переговорки"),
                    ("склад", "на склад", "на складе", "склад", "склада"), ("холл", "в холл", "в холле", "холл", "холла")]


def service_rows(n, seed, langs=("ru", "en", "sr", "pl", "lv", "de")):
    rng = random.Random(seed)
    for i in range(n):
        lang = langs[i % len(langs)]
        if lang == "ru":
            zs = rng.sample(RU_SERVICE_ZONES, 3)
            zones = [{"id": f"room_{j}", "display": z[0], "f": {"to": z[1], "at": z[2], "acc": z[3], "gen": z[4], "nom": z[0]}} for j, z in enumerate(zs)]
        else:
            keys = rng.sample([k for k in Z if k != "charger" and "{n}" not in k and k not in HELD_OUT_KEYS], 3)
            zones = []
            for j, k in enumerate(keys):
                f = Z[k][lang][0]
                zones.append({"id": f"room_{j}", "display": f[0], "f": {"nom": f[0], "to": f[1], "at": f[2], "acc": f[3], "gen": f[3]}})
        items = rng.sample(ITEMS[lang], 2)
        people = rng.sample(SERVICE_PEOPLE[lang], 2)
        cmd, goal = rng.choice(SERVICE[lang])
        a = rng.choice(zones)
        it, p = items[0], people[0]
        text = cmd.replace("{i}", it[1]).replace("{i.nom}", it[0]).replace("{p.dat}", p[1]).replace("{p.x}", p[1])
        text = text.replace("{d}", DOORS[lang][1]).replace("{l}", LAMPS[lang][1])
        for form in ("to", "at", "acc", "gen", "nom"):
            text = text.replace("{%s:a}" % form, a["f"][form])
        objects = [["robot", "robot", "robot"]] + [[z["id"], "location", z["display"], []] for z in zones]
        objects += [[f"item_{j}", "item", x[0], []] for j, x in enumerate(items)]
        objects += [[f"person_{j}", "person", x[0], []] for j, x in enumerate(people)]
        objects += [[f"door_{a['id']}", "door", DOORS[lang][0] + " " + a["display"], []],
                    [f"lamp_{a['id']}", "lamp", LAMPS[lang][0] + " " + a["display"], []]]
        if goal:
            goal = (goal.replace("R", "robot").replace("I", "item_0").replace("P", "person_0").replace("A", a["id"])
                    .replace("D", f"door_{a['id']}").replace("L", f"lamp_{a['id']}"))
            goal = "(and " + goal + ")"
        yield {"domain": SERVICE_DOMAIN, "objects": objects, "command": text, "goal": goal, "language": "en"}, (lang, i)
