"""Original small domains. Split by family, not by random rows."""
from dataclasses import dataclass
from .core import Action, atom, goal_text

# domain, split, mechanics, robot-position predicate, target predicate, target label en/ru/sr, location label en/ru/sr, goal verb phrases
PROFILES = [
 ("home_delivery","train","carry","robot_at","stored_at",("cup","чашка","šolja"),("room","комната","soba")),
 ("warehouse","train","carry","vehicle_at","stocked_in",("crate","ящик","sanduk"),("zone","зона","zona")),
 ("mailroom","train","carry","courier_at","mail_at",("parcel","посылка","paket"),("office","кабинет","kancelarija")),
 ("patrol","train","visit","patrol_at","checked",("checkpoint","пост","kontrolna tačka"),("sector","сектор","sektor")),
 ("cleaning","train","flag","cleaner_at","clean",("surface","поверхность","površina"),("area","участок","oblast")),
 ("maintenance","train","toggle","technician_at","enabled",("device","устройство","uređaj"),("workshop","мастерская","radionica")),
 ("access_control","train","toggle","guard_at","unlocked",("door","дверь","vrata"),("hall","зал","hodnik")),
 ("inventory","train","flag","scanner_at","registered",("asset","объект","predmet"),("aisle","ряд","red")),
 ("hospital_supply","validation","carry","porter_at","delivered_to",("kit","набор","komplet"),("ward","палата","odeljenje")),
 ("greenhouse","validation","toggle","tender_at","irrigating",("valve","клапан","ventil"),("bed","грядка","leja")),
 ("lab_custody","test","assign","assistant_at","assigned_to",("sample","образец","uzorak"),("station","станция","stanica")),
 ("field_survey","test","visit","rover_at","surveyed",("site","точка","lokacija"),("region","район","region")),
 ("factory_quality","test","flag","inspector_at","certified",("machine","станок","mašina"),("cell","ячейка","ćelija")),
]
# Every profile has its own schema, not just a new name.
MEANING={"stored_at":"item is stored at location","stocked_in":"crate is stocked in zone","mail_at":"parcel is at office","delivered_to":"kit is at ward",
"checked":"checkpoint has been checked","clean":"surface has been cleaned","enabled":"device is switched on","unlocked":"door is unlocked",
"registered":"asset has been registered","irrigating":"valve is open for irrigation","assigned_to":"sample is assigned exclusively to recipient",
"surveyed":"site has been surveyed","certified":"machine has passed inspection"}
def lit(name,*args,pos=True): return (pos,(name,*args))
@dataclass
class Domain:
    name:str; split:str; mode:str; at:str; target:str; labels:tuple; places:tuple
    @property
    def types(self): return ("robot","location","target")+(("recipient",) if self.mode=="assign" else ())
    @property
    def predicates(self):
        p={self.at:{"types":["robot","location"],"meaning":"robot is at location"},
           "adjacent":{"types":["location","location"],"meaning":"directed traversable link"}}
        def add(n,ts,m): p[n]={"types":ts,"meaning":m}
        if self.name=="home_delivery":
            add("empty_cup",["target"],"verified empty cup")
            add("requester_at",["location"],"user is at location")
        if self.mode=="carry":
            add(self.target,["target","location"],MEANING[DOMAINS[self.name].target]); add("carrying",["robot","target"],"robot holds target"); add("free_hand",["robot"],"gripper is empty")
        elif self.mode=="assign":
            add(self.target,["target","recipient"],MEANING[DOMAINS[self.name].target]); add("sample_site",["target","location"],"sample is available at station"); add("unassigned",["target"],"sample has no recipient")
        else:
            add("target_site",["target","location"],"target is at location"); add(self.target,["target"],MEANING[DOMAINS[self.name].target])
        return p
    @property
    def actions(self):
        L=lit; a=self.at; t=self.target
        move=Action("move",(("?r","robot"),("?a","location"),("?b","location")),(L(a,"?r","?a"),L("adjacent","?a","?b")),(L(a,"?r","?a",pos=False),L(a,"?r","?b")))
        base=(("?r","robot"),("?x","target"),("?p","location"))
        if self.mode=="carry":
            return [move,
              Action("pick",base,(L(a,"?r","?p"),L(t,"?x","?p"),L("free_hand","?r")),(L(t,"?x","?p",pos=False),L("free_hand","?r",pos=False),L("carrying","?r","?x"))),
              Action("place",base,(L(a,"?r","?p"),L("carrying","?r","?x")),(L(t,"?x","?p"),L("free_hand","?r"),L("carrying","?r","?x",pos=False)))]
        if self.mode=="assign":
            params=base+(("?y","recipient"),)
            return [move,Action("assign",params,(L(a,"?r","?p"),L("sample_site","?x","?p"),L("unassigned","?x")),(L(t,"?x","?y"),L("unassigned","?x",pos=False))),
                Action("release",params,(L(a,"?r","?p"),L("sample_site","?x","?p"),L(t,"?x","?y")),(L(t,"?x","?y",pos=False),L("unassigned","?x")))]
        pre=(L(a,"?r","?p"),L("target_site","?x","?p"))
        actions=[move,Action("perform",base,pre,(L(t,"?x"),))]
        if self.mode=="toggle": actions.append(Action("reverse",base,pre,(L(t,"?x",pos=False),)))
        return actions
    def pddl(self):
        def typed(params): return " ".join(f"{v} - {t}" for v,t in params)
        predicates="\n  ".join(atom((n, *typed(tuple((f"?x{i}",t) for i,t in enumerate(p["types"]))).split())) for n,p in self.predicates.items())
        actions="\n".join(f" (:action {a.name}\n  :parameters ({typed(a.params)})\n  :precondition {goal_text(a.pre)}\n  :effect {goal_text(a.effects)})" for a in self.actions)
        return f"(define (domain {self.name})\n (:requirements :strips :typing :negative-preconditions)\n (:types {' '.join(self.types)})\n (:predicates\n  {predicates})\n{actions}\n)\n"
DOMAINS={p[0]:Domain(*p) for p in PROFILES}

class Mapping(Domain):
    """Each job refers to the environment accessible from the current pose."""
    types = ("robot", "job")
    @property
    def predicates(self):
        meanings = {
            "pending":"new request for this robot at its current pose",
            "prior":"a previous verified map exists for this site",
            "running":"exploration is in progress",
            "fresh":"this job started with empty SLAM state, no prior map",
            "covered":"all accessible space explored and coverage verified",
            "saved":"verified complete map committed for this job",
        }
        return {p:dict(types=["robot","job"],meaning=m) for p,m in meanings.items()}

    @property
    def actions(self):
        def step(name, before, after, extra=(), add=()):
            def fact(p, positive=True):
                return lit(p,"?r","?j",pos=positive)
            return Action(name,(("?r","robot"),("?j","job")),
                          tuple(map(fact,(before,*extra))),
                          (fact(before,False),fact(after),*map(fact,add)))
        return [step("start-empty","pending","running",add=("fresh",)),
                step("start-existing","pending","running",extra=("prior",)),
                step("explore-all","running","covered"),
                Action("verify-and-save",(("?r","robot"),("?j","job")),(lit("covered","?r","?j"),),(lit("saved","?r","?j"),))]
DOMAINS["mapping"]=Mapping("mapping","train","mapping","","",(),())

def domain_for(row):
    from dataclasses import replace
    d=DOMAINS[row["domain"]]
    aliases=row.get("aliases")
    if not aliases: return d
    import re
    if d.mode=="mapping" or set(aliases)!={"at","target"} or len(set(aliases.values()))!=2 or not all(re.fullmatch("rel[0-9]+",v) for v in aliases.values()):
        raise ValueError("invalid aliases")
    return replace(d,**aliases)

class Docking(Domain):
    types = ("robot","location")
    @property
    def predicates(self):
        return {
            "position":dict(types=["robot","location"],meaning="robot is at location"),
            "adjacent":dict(types=["location","location"],meaning="traversable directed link"),
            "station":dict(types=["location"],meaning="charging station"),
            "docked":dict(types=["robot","location"],meaning="mechanically connected at station"),
            "full":dict(types=["robot"],meaning="battery fully charged"),
        }
    @property
    def actions(self):
        r,p="?r","?p"
        params=((r,"robot"),(p,"location"))
        return [
            Action("drive",params+(("?q","location"),),
                   (lit("position",r,p),lit("adjacent",p,"?q"),lit("docked",r,p,pos=False)),
                   (lit("position",r,p,pos=False),lit("position",r,"?q"))),
            Action("connect",params,(lit("position",r,p),lit("station",p)),(lit("docked",r,p),)),
            Action("recharge",params,(lit("docked",r,p),),(lit("full",r),)),
            Action("disconnect",params,(lit("docked",r,p),),(lit("docked",r,p,pos=False),)),
        ]

DOMAINS["docking"]=Docking("docking","train","docking","position","full",(),())
