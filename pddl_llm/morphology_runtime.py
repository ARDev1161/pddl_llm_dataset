"""Capability-grounded runtime training fixtures, not deployable robot controllers.

A model sees only the goal schema, typed objects and human command through nl_prompt.
The same command has different answers when the advertised capabilities differ.
Names, parameter ordering, object vocabulary and phrasing vary independently.
"""
import random

SPLITS = ("train", "validation", "test")
# Profiles specify the capabilities exposed by this synthetic domain, not assumptions
# about every robot of that morphology. Held-out combinations are not in training.
CAPABILITIES = {
    "wheeled": ("navigate", "inspect", "dock"),
    "tracked": ("navigate", "inspect", "clean"),
    "mobile_arm": ("navigate", "inspect", "grasp", "place", "deliver", "door", "dock"),
    "fixed_arm": ("grasp", "place", "inspect"),
    "dual_arm": ("grasp", "place", "inspect"),
    "humanoid": ("navigate", "run", "crouch", "stand", "sit", "grasp", "place", "deliver", "door", "inspect"),
    "quadruped": ("navigate", "run", "crouch", "stand", "door", "inspect"),
    "quadruped_arm": ("navigate", "crouch", "stand", "grasp", "place", "deliver", "door", "inspect"),
    "floor_cleaner": ("navigate", "clean", "dock"),
    "civil_survey_rover": ("navigate", "inspect", "dock"),
    "surface_inspection": ("navigate", "inspect"),
    "mobile_dual_arm": ("navigate", "grasp", "place", "deliver", "door", "inspect", "dock"),
    "hexapod": ("navigate", "run", "crouch", "stand", "door", "inspect"),
    "stationary_multi_arm": ("grasp", "place", "inspect", "door"),
}
PROFILES = {
    "train": tuple(CAPABILITIES)[:11],
    "validation": ("mobile_dual_arm", "hexapod", "humanoid", "fixed_arm"),
    "test": ("stationary_multi_arm", "mobile_dual_arm", "hexapod", "humanoid", "quadruped", "wheeled", "floor_cleaner"),
}
# Semantic predicate, argument roles, description. Type aliases and parameter
# permutations below are deliberately independent of the robot morphology.
SEMANTICS = {
    "navigate": ("at", ("robot", "zone"), "Robot is at a location; ordinary navigation does not require running."),
    "run": ("ran_to", ("robot", "zone"), "Robot explicitly ran to a zone; use only when asked to run."),
    "crouch": ("crouched", ("robot",), "Robot stays crouched at task completion."),
    "stand": ("standing", ("robot",), "Robot stands upright at task completion."),
    "sit": ("seated_at", ("robot", "seat"), "Robot sits on the specified seat."),
    "grasp": ("holding", ("robot", "effector", "item"), "Robot grips an item with the specified manipulator."),
    "item_zone": ("item_at", ("item", "zone"), "Item is in a location, not on a surface."),
    "place": ("item_on", ("item", "surface"), "Item has been placed and released on the specified surface."),
    "door": ("door_open", ("door",), "The specified ordinary door is open."),
    "door_effector": ("opened_with", ("door", "effector"), "Door was opened using the specified effector."),
    "inspect": ("inspected", ("robot", "zone"), "Robot has inspected the specified location."),
    "clean": ("cleaned", ("robot", "zone"), "Robot has cleaned the specified location."),
    "dock": ("docked_at", ("robot", "dock"), "Robot is docked at the specified charging station."),
    # Distractors from real planning domains: valid vocabulary, but not the
    # final state requested merely by "bring", "take", or "go".
    "busy": ("busy", ("robot",), "Internal execution lock; not a user task goal."),
    "reach": ("reached", ("robot","effector","item","zone"), "Intermediate arm approach before grasping."),
    "ready": ("carry_ready", ("robot","effector","item"), "Intermediate carry preparation; use holding when asked to grasp."),
    "supporting": ("supported_by", ("robot","effector","item","surface"), "Intermediate supported grasp before release; use item_on for completed placement."),
    "stow": ("stowed", ("effector",), "Internal safe stow state after motion."),
    "empty": ("hand_empty", ("effector",), "Hand contains no object; not sufficient to indicate an item was delivered."),
}
ALIASES = (
    {},
    {"navigate":"located_at","run":"ran_into","crouch":"lowered","stand":"upright","sit":"resting_on",
     "grasp":"grips","item_zone":"object_in","place":"resting_item","door":"is_open","door_effector":"opened_using",
     "inspect":"survey_complete","clean":"clean_complete","dock":"connected_to_dock","busy":"in_operation","reach":"approached","ready":"transport_prepared","supporting":"supported_grasp","stow":"parked_effector","empty":"gripper_free"},
    {"navigate":"robot_at","run":"running_arrival","crouch":"in_crouch","stand":"is_standing","sit":"sitting_on",
     "grasp":"held_by","item_zone":"in_area","place":"on_support","door":"open_door_state","door_effector":"opened_by",
     "inspect":"checked_zone","clean":"area_cleaned","dock":"at_charger","busy":"execution_active","reach":"approach_done","ready":"carry_prepared","supporting":"on_support_held","stow":"effector_stowed","empty":"effector_empty"},
)
TYPE_ALIASES = (
    {"robot":"robot","zone":"zone","effector":"hand","leg":"leg","item":"item","seat":"seat","surface":"surface","door":"door","dock":"dock"},
    {"robot":"platform","zone":"location","effector":"manipulator","leg":"support_limb","item":"object","seat":"chair","surface":"support","door":"gate","dock":"charger"},
    {"robot":"machine","zone":"region","effector":"effector","leg":"foot","item":"payload","seat":"restpoint","surface":"placement","door":"doorway","dock":"station"},
)

# Each slot is a natural phrase, with disjoint train/validation/test wording.
# Format keys use names (not internal identifiers). Never insert PDDL literals
# into a human command. Explicit hand/leg is supplied only when requested.
# RU and SR use quoted labels as on a map to avoid invalid grammatical endings.
T = {
"navigate": {
 "en": ("Go to {z}", "Head over to {z}", "Make your way to {z}"),
 "ru": ("Иди в «{z}»", "Переместись в зону «{z}»", "Доберись до помещения «{z}»"),
 "sr": ("Idi u zonu „{z}“", "Premesti se do zone „{z}“", "Stigni u prostor „{z}“")},
"run": {
 "en": ("Run to {z}", "Reach {z} by running", "Jog over to {z}"),
 "ru": ("Беги в «{z}»", "Доберись бегом до «{z}»", "Пробегись до зоны «{z}»"),
 "sr": ("Trči do zone „{z}“", "Stigni trčeći do „{z}“", "Dotrči do prostora „{z}“")},
"crouch": {
 "en": ("Crouch down", "Lower yourself into a crouch", "Stay in a crouching position"),
 "ru": ("Присядь на корточки", "Опустись и оставайся на корточках", "Займи положение приседа"),
 "sr": ("Čučni", "Spusti se u čučanj", "Ostani u čučećem položaju")},
"stand": {
 "en": ("Stand up", "Rise to an upright posture", "Get back on your feet"),
 "ru": ("Встань", "Поднимись в вертикальное положение", "Выпрямись и стой"),
 "sr": ("Ustani", "Podigni se u uspravan položaj", "Uspravi se i stoj")},
"sit": {
 "en": ("Sit on {seat}", "Take a seat on {seat}", "Settle down on {seat}"),
 "ru": ("Сядь на «{seat}»", "Займи место «{seat}»", "Посиди на сиденье «{seat}»"),
 "sr": ("Sedi na „{seat}“", "Zauzmi mesto „{seat}“", "Smesti se na sedište „{seat}“")},
"grasp": {
 "en": ("Pick up {item} with {hand}", "Use {hand} to grasp {item}", "Take hold of {item} using {hand}"),
 "ru": ("Возьми «{item}» манипулятором «{hand}»", "Захвати «{item}» с помощью «{hand}»", "Удерживай предмет «{item}» захватом «{hand}»"),
 "sr": ("Uzmi „{item}“ pomoću „{hand}“", "Uhvatiti „{item}“ pomoću „{hand}“", "Drži predmet „{item}“ koristeći „{hand}“")},
"place": {
 "en": ("Put {item} on {surface}", "Set {item} down on {surface}", "Leave {item} resting on {surface}"),
 "ru": ("Положи «{item}» на «{surface}»", "Поставь предмет «{item}» на поверхность «{surface}»", "Оставь «{item}» лежать на «{surface}»"),
 "sr": ("Stavi „{item}“ na „{surface}“", "Položi predmet „{item}“ na „{surface}“", "Ostavi „{item}“ na površini „{surface}“")},
"deliver": {
 "en": ("Bring {item} to {z} and put it on {surface}", "Deliver {item} to {surface} in {z}", "Make sure {item} ends up on {surface} in {z}"),
 "ru": ("Отнеси «{item}» в «{z}» и положи на «{surface}»", "Доставь «{item}» на «{surface}» в зоне «{z}»", "Нужно, чтобы «{item}» оказался на «{surface}» в «{z}»"),
 "sr": ("Odnesi „{item}“ u „{z}“ i stavi na „{surface}“", "Dostavi „{item}“ na „{surface}“ u zoni „{z}“", "Neka „{item}“ završi na „{surface}“ u prostoru „{z}“")},
"door": {
 "en": ("Open {door}", "Leave {door} open", "Make sure {door} is open"),
 "ru": ("Открой дверь «{door}»", "Оставь дверь «{door}» открытой", "Сделай так, чтобы «{door}» была открыта"),
 "sr": ("Otvori vrata „{door}“", "Ostavi vrata „{door}“ otvorena", "Neka vrata „{door}“ budu otvorena")},
"door_effector": {
 "en": ("Open {door} using {hand}", "Push {door} open with {hand}", "Use {hand} to leave {door} open"),
 "ru": ("Открой «{door}» с помощью «{hand}»", "Толкни дверь «{door}» захватом «{hand}»", "Используй «{hand}», чтобы открыть «{door}»"),
 "sr": ("Otvori „{door}“ pomoću „{hand}“", "Gurni vrata „{door}“ sa „{hand}“", "Koristi „{hand}“ da otvoriš „{door}“")},
"inspect": {
 "en": ("Inspect {z}", "Check the area {z}", "Carry out an inspection of {z}"),
 "ru": ("Осмотри «{z}»", "Проверь зону «{z}»", "Проведи осмотр помещения «{z}»"),
 "sr": ("Pregledaj „{z}“", "Proveri zonu „{z}“", "Obavi pregled prostora „{z}“")},
"clean": {
 "en": ("Clean {z}", "Get {z} cleaned", "Leave the floor in {z} clean"),
 "ru": ("Убери «{z}»", "Очисти пол в «{z}»", "Сделай уборку в помещении «{z}»"),
 "sr": ("Očisti „{z}“", "Očisti pod u „{z}“", "Obavi čišćenje prostora „{z}“")},
"dock": {
 "en": ("Dock at {dock}", "Connect to {dock}", "Return to the charging station {dock} and dock"),
 "ru": ("Стыкуйся с «{dock}»", "Подключись к станции «{dock}»", "Вернись и встань на зарядку «{dock}»"),
 "sr": ("Priključi se na „{dock}“", "Pristani na stanicu „{dock}“", "Vrati se i spoji na punjač „{dock}“")},
"inspect_move": {
 "en": ("Inspect {z} and finish at {z2}", "Check {z}; end up at {z2}", "I want {z} inspected and you at {z2}"),
 "ru": ("Осмотри «{z}» и закончи в «{z2}»", "Проверь «{z}», затем отправляйся в «{z2}»", "Нужно осмотреть «{z}» и оказаться в «{z2}»"),
 "sr": ("Pregledaj „{z}“ i završi u „{z2}“", "Proveri „{z}“ i idi do „{z2}“", "Neka „{z}“ bude pregledana, a ti u „{z2}“")},
"deliver_sit": {
 "en": ("Put {item} on {surface} in {z}, and sit on {seat}", "Deliver {item} to {surface} in {z} and take a seat on {seat}", "I want {item} on {surface} in {z} and you sitting on {seat}"),
 "ru": ("Доставь «{item}» на «{surface}» в «{z}» и сядь на «{seat}»", "Поставь «{item}» на «{surface}» в «{z}» и займи место «{seat}»", "Пусть «{item}» будет на «{surface}» в «{z}», а ты сиди на «{seat}»"),
 "sr": ("Stavi „{item}“ na „{surface}“ u „{z}“ i sedi na „{seat}“", "Dostavi „{item}“ na „{surface}“ u „{z}“ i zauzmi „{seat}“", "Neka „{item}“ bude na „{surface}“ u „{z}“, a ti sedi na „{seat}“")},
"question": {
 "en": ("What is the battery level?", "How much battery is left?", "Can you tell me your remaining charge?"),
 "ru": ("Сколько заряда в батарее?", "Какой процент заряда остался?", "Скажи, сколько ещё батареи"),
 "sr": ("Koliko je baterije ostalo?", "Koji je nivo napunjenosti baterije?", "Reci mi koliko još imaš baterije")},
"chitchat": {
 "en": ("Nice work today", "Thank you, well done", "Good morning, how are you?"),
 "ru": ("Ты молодец", "Спасибо за помощь", "Доброе утро, как дела?"),
 "sr": ("Odlično si radio", "Hvala ti na pomoći", "Dobro jutro, kako si?")},
}
# Additional human utterances in the training partition; deliberately absent
# from validation/test. Phrases such as "don't run" preserve a positive ordinary
# arrival goal; they never translate into an unsupported negative PDDL literal.
TRAIN_VARIANTS = {
 "navigate": {"en":("Walk to {z}, don't run","I need you in {z}","Could you go to {z}?"),
              "ru":("Не беги, просто иди в «{z}»","Мне нужно, чтобы ты был в «{z}»","Можешь пройти в «{z}»?"),
              "sr":("Idi do „{z}“, nemoj da trčiš","Treba da budeš u „{z}“","Možeš li otići u „{z}“?")},
 "run":{"en":("Please run all the way to {z}","I want you to run to {z}"),
        "ru":("Именно пробеги до «{z}»","Мне нужно, чтобы ты добежал до «{z}»"),
        "sr":("Dotrči sve do „{z}“","Želim da trčiš do „{z}“")},
 "crouch":{"en":("Squat down","Get low and remain crouched"),"ru":("Сядь на корточки","Останься в приседе"),"sr":("Spusti se nisko","Ostani u čučnju")},
 "stand":{"en":("Stand upright again","Get up and remain standing"),"ru":("Поднимись на ноги","Стой прямо"),"sr":("Stani uspravno","Podigni se na noge")},
 "sit":{"en":("I want you seated on {seat}","Have a seat on {seat}"),"ru":("Хочу, чтобы ты сидел на «{seat}»","Садись на «{seat}»"),"sr":("Sedi i ostani na „{seat}“","Želim da sediš na „{seat}“")},
 "grasp":{"en":("Hold {item} in {hand}","Grab {item} with {hand}"),"ru":("Держи «{item}» в захвате «{hand}»","Подними «{item}» с помощью «{hand}»"),"sr":("Drži „{item}“ sa „{hand}“","Podigni „{item}“ pomoću „{hand}“")},
 "place":{"en":("Set down {item} on {surface} and let go","I need {item} on top of {surface}"),"ru":("Поставь «{item}» на «{surface}» и отпусти","Мне нужен «{item}» на «{surface}»"),"sr":("Spusti „{item}“ na „{surface}“ i pusti","Treba mi „{item}“ na „{surface}“")},
 "deliver":{"en":("Take {item} over to {z}, leave it on {surface}","The {item} needs to be on {surface} in {z}"),"ru":("Перенеси «{item}» в «{z}» на «{surface}»","Мне нужен «{item}» на «{surface}» в зоне «{z}»"),"sr":("Prenesi „{item}“ do „{z}“, ostavi na „{surface}“","Treba mi „{item}“ na „{surface}“ u „{z}“")},
 "door":{"en":("Get {door} open","Please open up {door}"),"ru":("Нужно открыть «{door}»","Распахни «{door}»"),"sr":("Otvori „{door}“","Treba da otvoriš „{door}“")},
 "door_effector":{"en":("Use {hand} to push {door} open","I need {door} opened with {hand}"),"ru":("Открой «{door}», задействуй «{hand}»","Нужно открыть «{door}» именно с помощью «{hand}»"),"sr":("Gurni i otvori „{door}“ pomoću „{hand}“","Otvori „{door}“ koristeći „{hand}“")},
 "inspect":{"en":("Look around {z}","Go over and inspect {z}"),"ru":("Посмотри, что в зоне «{z}»","Проверь обстановку в «{z}»"),"sr":("Razgledaj „{z}“","Proveri šta je u „{z}“")},
 "clean":{"en":("Please tidy up {z}","Clean the floor in {z}"),"ru":("Приведи «{z}» в порядок","Почисти пол в зоне «{z}»"),"sr":("Sredi prostor „{z}“","Očisti pod u „{z}“")},
 "dock":{"en":("Get back onto {dock}","Park and connect at {dock}"),"ru":("Встань на зарядную станцию «{dock}»","Припаркуйся и подключись к «{dock}»"),"sr":("Vrati se na „{dock}“ i priključi se","Parkiraj i spoji se na „{dock}“")},
 "inspect_move":{"en":("Look around {z} then end at {z2}","Visit and check {z}; afterwards head to {z2}"),"ru":("Проверь «{z}» и после этого иди в «{z2}»","Осмотри «{z}», а потом будь в «{z2}»"),"sr":("Pregledaj „{z}“, zatim idi u „{z2}“","Proveri „{z}“ i onda budi u „{z2}“")},
 "deliver_sit":{"en":("Leave {item} on {surface} in {z}, then sit on {seat}","Deliver {item} to {surface} in {z}; finish seated on {seat}"),"ru":("Отнеси «{item}» на «{surface}» в «{z}» и потом посиди на «{seat}»","Оставь «{item}» на «{surface}» в «{z}», затем сядь на «{seat}»"),"sr":("Ostavi „{item}“ na „{surface}“ u „{z}“ i onda sedi na „{seat}“","Dostavi „{item}“ na „{surface}“ u „{z}“ pa sedi na „{seat}“")},
 "question":{"en":("Where are you now?","Which rooms are available?","Is your battery charged?"),"ru":("Где ты сейчас?","Какие помещения доступны?","У тебя заряжена батарея?"),"sr":("Gde si sada?","Koje prostorije postoje?","Da li ti je baterija puna?")},
 "chitchat":{"en":("Thanks for the help","Hello there"),"ru":("Хорошая работа","Привет"),"sr":("Hvala na pomoći","Zdravo")},
}
INTENTS = tuple(T)
LANGS = ("ru", "en", "sr")

# Label vocabulary disjoint by split; local language aliases are supplied to
# the actual runtime annotator, so the object labels need not be English-only.
NAMES = {
 "train": {
  "zone": ("kitchen","workshop","hallway","storage","office","loading bay","lab"),
  "item": ("mug","box","bottle","book","tool","tray"),
  "surface": ("desk","shelf","counter","workbench","table"),
  "seat": ("sofa","chair","bench"),"door": ("entrance door","side door","swing door"),
  "dock": ("charging dock","home station"),},
 "validation": {
  "zone": ("canteen","lobby","garage","library","meeting room"),
  "item": ("cup","folder","package","sponge"),"surface": ("service cart","coffee table","rack"),
  "seat": ("armchair","stool"),"door": ("pantry door","office door"),"dock": ("base charger","north dock"),},
 "test": {
  "zone": ("reception","server room","inspection bay","ward","gallery","terrace"),
  "item": ("thermos","parcel","notebook","sample case","pitcher"),
  "surface": ("sideboard","delivery table","packing station"),"seat": ("couch","waiting bench"),
  "door": ("meeting door","service door","garden gate"),"dock": ("maintenance charger","east station"),},
}
# RU/SR command vocabulary broader than ASCII map labels, but the name is
# copied into the prompt as a known synonym. Includes realistic cup/object
# cases and hands/legs. No private operator transcripts are used.
LOCAL = {
 "kitchen":("кухня","kuhinja"),"workshop":("мастерская","radionica"),"hallway":("коридор","hodnik"),
 "storage":("склад","magacin"),"office":("офис","kancelarija"),"loading bay":("зона погрузки","rampa"),
 "lab":("лаборатория","laboratorija"),"mug":("кружка","šolja"),"box":("коробка","kutija"),
 "bottle":("бутылка","flaša"),"book":("книга","knjiga"),"tool":("инструмент","alat"),"tray":("поднос","poslužavnik"),
 "desk":("письменный стол","radni sto"),"shelf":("полка","polica"),"counter":("стойка","pult"),
 "workbench":("верстак","radni sto za alat"),"table":("стол","sto"),"sofa":("диван","kauč"),
 "chair":("стул","stolica"),"bench":("скамейка","klupa"),"entrance door":("входная дверь","ulazna vrata"),
 "side door":("боковая дверь","bočna vrata"),"swing door":("распашная дверь","krilna vrata"),
 "charging dock":("зарядная станция","stanica za punjenje"),"home station":("база","baza"),
 "canteen":("столовая","menza"),"lobby":("вестибюль","hol"),"garage":("гараж","garaža"),
 "library":("библиотека","biblioteka"),"meeting room":("переговорка","sala za sastanke"),
 "cup":("чашка","šoljica"),"folder":("папка","fascikla"),"package":("посылка","paket"),"sponge":("губка","sunđer"),
 "service cart":("сервисная тележка","servisna kolica"),"coffee table":("журнальный столик","klub sto"),
 "rack":("стеллаж","stalak"),"armchair":("кресло","fotelja"),"stool":("табурет","hoklica"),
 "pantry door":("дверь кладовой","vrata ostave"),"office door":("дверь кабинета","vrata kancelarije"),
 "base charger":("базовая зарядка","bazni punjač"),"north dock":("северная зарядка","severna stanica"),
 "reception":("ресепшен","recepcija"),"server room":("серверная","serverska soba"),"inspection bay":("зона осмотра","zona pregleda"),
 "ward":("палата","bolnička soba"),"gallery":("галерея","galerija"),"terrace":("терраса","terasa"),
 "thermos":("термос","termos"),"parcel":("бандероль","pošiljka"),"notebook":("блокнот","sveska"),
 "sample case":("контейнер образцов","kutija za uzorke"),"pitcher":("кувшин","bokal"),
 "sideboard":("буфет","komoda"),"delivery table":("стол выдачи","sto za dostavu"),
 "packing station":("упаковочный стол","sto za pakovanje"),"couch":("кушетка","ležaj"),
 "waiting bench":("скамейка ожидания","klupa za čekanje"),"meeting door":("дверь переговорки","vrata sale"),
 "service door":("служебная дверь","servisna vrata"),"garden gate":("садовая калитка","baštenska kapija"),
 "maintenance charger":("сервисная зарядка","servisni punjač"),"east station":("восточная станция","istočna stanica"),
 "left hand":("левая рука","leva ruka"),"right hand":("правая рука","desna ruka"),
 "front left leg":("левая передняя лапа","prednja leva noga"),"front right leg":("правая передняя лапа","prednja desna noga"),
 "gripper":("захват","hvataljka"),"arm one":("первый манипулятор","prvi manipulator"),
 "arm two":("второй манипулятор","drugi manipulator"),"arm three":("третий манипулятор","treći manipulator"),
}
def schema(profile, variant):
    caps = set(CAPABILITIES[profile])
    keys = (caps - {"deliver"}) | ({"item_zone"} if "deliver" in caps else set()) | ({"door_effector"} if "door" in caps else set())
    # Even wheeled robots can observe surfaces/doors/items; capability is
    # inferred from available goal predicates, never from an invented flag.
    if "grasp" in caps:
        keys |= {"busy","reach","ready","supporting","stow","empty"}
    elif "navigate" in caps:
        keys.add("busy")
    types = TYPE_ALIASES[variant]
    result={}
    for key in sorted(keys):
        name, roles, desc = SEMANTICS[key]
        if key == "door_effector" and profile in ("quadruped","quadruped_arm","hexapod"):
            roles=("door","leg")
            desc="Door was opened using the specified support limb; not a gripping arm."
        order = tuple(range(len(roles)))
        if variant == 2 and len(roles) > 1:
            order=tuple(reversed(order))
        result[key]={"name":ALIASES[variant].get(key,name),"types":[types[roles[i]] for i in order],
                     "roles":[roles[i] for i in order],"order":order,"description":desc}
    return result

def domain_text(s, variant):
    # Projection-only synthetic PDDL. Each goal is in an action effect, as
    # required by nl_prompt's actual predicate selection. No physical planner
    # or feasibility evaluation should use these artificial actions.
    predicates=[]; actions=[]
    for semantic,p in s.items():
        args=[f"?a{i}" for i in range(len(p["types"]))]
        params=" ".join(f"{a} - {t}" for a,t in zip(args,p["types"]))
        effect="("+p["name"]+" "+" ".join(args)+")"
        predicates.append("    ;; "+p["description"]+"\n    ("+p["name"]+" "+params+")")
        actions.append(f"  (:action witness_{semantic} :parameters ({params}) :precondition (and) :effect {effect})")
    return ("(define (domain capability_projection)\n  (:requirements :typing)\n  (:types "+
            " ".join(TYPE_ALIASES[variant].values())+")\n  (:predicates\n"+
            "\n".join(predicates)+"\n  )\n"+"\n".join(actions)+"\n)\n")

def rows(split, count):
    split_i=SPLITS.index(split)
    if count < 0: raise ValueError("count")
    rng=random.Random(41260+split_i)
    profiles=PROFILES[split]
    # Cycle intent, profile, language and supported/unsupported contrasts.
    combinations=[(profile,intent,lang) for profile in profiles for intent in INTENTS for lang in LANGS]
    # Favor feasible goal translations over NONE, while keeping contrast cases.
    requirements={"run":{"navigate","run"},"deliver":{"deliver","place"},
                  "door_effector":{"door"},"inspect_move":{"inspect","navigate"},
                  "deliver_sit":{"deliver","place","sit"},"question":{"__none__"},
                  "chitchat":{"__none__"}}
    positive=[x for x in combinations if requirements.get(x[1],{x[1]}) <= set(CAPABILITIES[x[0]])]
    negative=[x for x in combinations if x not in positive]
    rng.shuffle(positive); rng.shuffle(negative)
    indices=[0,0]
    for i in range(count):
        # ~25% unsupported/ordinary non-task commands. Every class remains.
        neg = i % 4 == 3
        pool=negative if neg else positive
        profile,intent,lang=pool[indices[neg]%len(pool)]
        indices[neg]+=1
        variant=rng.randrange(len(ALIASES))
        s=schema(profile,variant); types=TYPE_ALIASES[variant]
        objs=[]; names={}; ids={}
        def add(slot, role, name):
            ident=f"{role}_{rng.randrange(10000,99999)}"
            while ident in ids.values(): ident=f"{role}_{rng.randrange(10000,99999)}"
            aliases=LOCAL.get(name,(name,name))
            local= name if lang=="en" else aliases[0 if lang=="ru" else 1]
            # Alternate English map label and operator-local display label.
            display=local if lang!="en" and rng.randrange(2) else name
            names[slot]=local;ids[slot]=ident
            objs.append([ident,types[role],display,list(dict.fromkeys([name,*aliases]))])
        add("r","robot","robot")
        z,z2,z3=rng.sample(NAMES[split]["zone"],3)
        for slot,name in zip(("z","z2","z3"),(z,z2,z3)):add(slot,"zone",name)
        for role in ("item","surface","seat","door","dock"):
            two=rng.sample(NAMES[split][role],2)
            add(role,role,two[0]);add(role+"2",role,two[1])
        if profile=="humanoid":
            hands=["left hand","right hand"]
        elif profile=="stationary_multi_arm":
            hands=["arm one","arm two","arm three"]
        elif "dual_arm" in profile:
            hands=["arm one","arm two"]
        else:
            hands=["gripper"] if "grasp" in s or "door" in s and profile not in ("quadruped","hexapod") else []
        legs=["front left leg","front right leg"] if profile in ("quadruped","quadruped_arm","hexapod") else []
        if not hands and intent=="grasp": intent="place"
        if not hands and not legs and intent=="door_effector": intent="door"
        rng.shuffle(hands);rng.shuffle(legs)
        for k,h in enumerate(hands):add("hand" if k==0 else "hand"+str(k+1),"effector",h)
        for k,h in enumerate(legs):add("leg" if k==0 else "leg"+str(k+1),"leg",h)
        if intent=="door_effector" and legs:
            names["hand"]=names["leg"]
            ids["door_hand"]=ids["leg"]
        elif hands: ids["door_hand"]=ids["hand"]
        needed={
            "navigate":[("navigate","r","z")],"run":[("navigate","r","z"),("run","r","z")],
            "crouch":[("crouch","r")],"stand":[("stand","r")],"sit":[("sit","r","seat")],
            "grasp":[("grasp","r","hand","item")],"place":[("place","item","surface")],
            "deliver":[("item_zone","item","z"),("place","item","surface")],
            "door":[("door","door")],"door_effector":[("door","door"),("door_effector","door","door_hand")],
            "inspect":[("inspect","r","z")],"clean":[("clean","r","z")],"dock":[("dock","r","dock")],
            "inspect_move":[("inspect","r","z"),("navigate","r","z2")],
            "deliver_sit":[("item_zone","item","z"),("place","item","surface"),("sit","r","seat")],
            "question":[],"chitchat":[],
        }[intent]
        supported=bool(needed) and all(x[0] in s for x in needed)
        facts=[]
        if supported:
            for key,*slots in needed:
                spec=s[key]
                facts.append("("+spec["name"]+" "+" ".join(ids[slots[j]] for j in spec["order"])+")")
        goal="(and "+" ".join(facts)+")" if facts else None
        templates=(T[intent][lang][0],)+TRAIN_VARIANTS[intent][lang] if split=="train" else (T[intent][lang][split_i],)
        template_index=rng.randrange(len(templates))
        command=templates[template_index].format(**names)
        # Vary speech-style politeness and punctuation without creating new
        # template families across evaluation boundaries.
        if rng.randrange(3)==0:
            command=({"ru":"Пожалуйста, ","en":"Please, ","sr":"Molim te, "}[lang])+command[0].lower()+command[1:]
        if rng.randrange(3)==0: command += "."
        rng.shuffle(objs)
        job={"domain":domain_text(s,variant),"objects":objs,"command":command,"goal":goal,
             "language":"ru" if lang=="ru" else "en"}
        meta={"profile":profile,"lang":lang,"intent":intent,"template":f"{split}:{lang}:{intent}:{template_index}",
              "schema":s,"negative":not supported,"variant":variant}
        yield f"morph-{split}-{i:05}",job,meta
