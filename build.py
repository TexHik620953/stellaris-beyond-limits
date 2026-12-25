"""Generate standalone Stellaris scripts. Run with Python 3.10+."""
from collections import defaultdict
from scaffold import MODULES, ROOT, leader_defines
from expansion import LINES
from pathlib import Path
import os
import re

GAME = Path(os.environ.get("STELLARIS_DIR", Path.home()/".local/share/Steam/steamapps/common/Stellaris"))
if "STELLARIS_DIR" not in os.environ and not GAME.is_dir():
    GAME = next((Path("/run/media")/Path.home().name).glob("*/SteamLibrary/steamapps/common/Stellaris"), GAME)

files = defaultdict(list)
strings = defaultdict(dict)
N = 10
MEGAS = dict(art="mega_art_installation",gallery="mega_art_installation",nexus="think_tank",
             assembly="interstellar_assembly",hub="interstellar_assembly",matter="matter_decompressor",
             yard="mega_shipyard",coordination="strategic_coordination_center",dyson="dyson_sphere")


def emit(mod, folder, text):
    prefix = "" if folder == "events" else "common/"
    files[mod, f"{prefix}{folder}/bl_{mod}.txt"].append(text.strip() + "\n")


PLANET_CAP = 80
RING_CAP = 20
TIER_GROUPS = {"buildings":"buildings", "systems":"parts", "weapons":"parts",
               "stations":"stations", "fleets":"fleets", "mega":"mega"}

# Last vanilla mark per family. BL keys remain stable for existing designs.
MARKS = dict(laser=5, gauss=5, missile=5, pd=3, torpedo=3, hangar=3, arc=2,
             artillery=2, lance=2, psiarc=1, psitorp=1, armor=6, shield=6,
             psishield=7, drive=5, reactor=6, sensor=4, computer=3)


def roman(n):
    assert 1 <= n < 20
    return "X"*(n//10) + ("","I","II","III","IV","V","VI","VII","VIII","IX")[n%10]


def mark(branch, level):
    return roman(MARKS[branch]+level)


def loc(mod, key, en, ru, desc=None):
    assert key not in strings[mod], key
    strings[mod][key] = en, ru
    if desc:
        loc(mod, key + "_desc", *desc)


def tech(mod, branch, i, names, area, category, base, bonus="", repeat=False, extra=""):
    key = f"tech_bl_{branch}_{i}"
    prev = base if i == 1 else f"tech_bl_{branch}_{i-1}"
    number = mark(branch,i) if mod in ("weapons","systems") else i
    title = [name if repeat else f"{name} {number}" for name in names]
    desc = f"Beyond Limits: {names[0]}.", f"Beyond Limits: {names[1]}."
    if mod == "worlds":
        amount = (1, 2, 5, 10, 25)[i-1]
        desc = (f"Unlocks the planetary decision to increase size by {amount}.",
                f"Открывает решение для увеличения размера планеты на {amount}.")
    elif mod == "districts":
        desc = ("Unlocks a decision for two additional districts.",
                "Открывает решение, добавляющее два места для районов.")
    loc(mod, key, *title, desc)
    levels = f"levels = {10 if mod in ('administration','leaders') else -1} cost_per_level = 15000" if repeat else ""
    modifier = f"modifier = {{ {bonus} }}" if bonus else ""
    if i > 1 and mod in TIER_GROUPS:
        default = "NOT = { has_global_flag = bl_one_tier }" if i<=5 else "has_global_flag = bl_ten_tiers"
        group = TIER_GROUPS[mod]
        extra += f""" OR = {{
            AND = {{ NOT = {{ has_global_flag = bl_custom_{group} }} {default} }}
            has_global_flag = bl_allow_{group}_{i}
        }}"""
        extra+=f" OR = {{ is_ai = no NOT = {{ has_global_flag = bl_ai_cap_1 }} }}"
        if i>5:
            extra+=" OR = { is_ai = no NOT = { has_global_flag = bl_ai_cap_5 } }"
    prereq = f'"{prev}"'
    if branch == "computer":
        prereq = "OR = { tech_combat_computers_3 tech_combat_computers_autonomous tech_precognition_interface }"
    emit(mod, "technology", f"""
{key} = {{
    icon = {"tech_mega_assembly" if base=="tech_robot_assembly_complex" else base}
    area = {area}
    category = {{ {category} }}
    tier = 5
    cost = {40000 + 20000*i}
    weight = 25
    {levels}
    prerequisites = {{ {prereq} }}
    potential = {{
        NOT = {{ has_global_flag = bl_off_{mod} }}
        OR = {{ is_ai = no NOT = {{ has_global_flag = bl_humans_only }} }}
        {extra}
    }}
    {modifier}
    ai_weight = {{ factor = 1 }}
}}""")
    return key


def settings():
    # Query the loaded scripts each time; no persistent installation markers.
    probe=[]
    for mod in MODULES:
        if mod=="core":
            continue
        descriptor=(ROOT/f"mods/bl_{mod}/descriptor.mod").read_text()
        version=re.search(r'version="([^"]+)"',descriptor)[1]
        loc(mod,"bl_version_"+mod,version,version)
        probe.append(f"remove_country_flag = bl_loaded_{mod}")
        files[mod,f"common/on_actions/bl_probe_{mod}.txt"].append(
            f"bl_detect_modules = {{ events = {{ bl_probe_{mod}.1 }} }}\n")
        files[mod,f"events/bl_probe_{mod}.txt"].append(f"""namespace = bl_probe_{mod}
country_event = {{
    id = bl_probe_{mod}.1
    hide_window = yes
    is_triggered_only = yes
    immediate = {{ set_country_flag = bl_loaded_{mod} }}
}}
""")
    emit("core", "edicts", """
bl_settings = {
    length = 1
    icon = "GFX_edict_type_policy"
    potential = { is_ai = no }
    effect = { """+" ".join(probe)+""" fire_on_action = { on_action = bl_detect_modules } country_event = { id = bl_core.1 } }
    ai_weight = { weight = 0 }
}""")
    loc("core", "edict_bl_settings", "Beyond Limits", "Beyond Limits",
        ("Open campaign settings.", "Открыть настройки партии."))
    loc("core", "bl_menu", "Beyond Limits", "Beyond Limits",
        ("The first player to claim control manages the galaxy. Changes affect new research and decisions. Existing unlocks remain.",
         "Первый игрок, принявший управление, настраивает галактику. Изменения касаются новых исследований и решений. Полученные технологии сохраняются."))
    admin = "has_country_flag = bl_admin"
    pages = defaultdict(list)
    descriptions = defaultdict(list)
    limits = {1:"has_global_flag = bl_one_tier",
              5:"NOR = { has_global_flag = bl_one_tier has_global_flag = bl_ten_tiers }",
              10:"has_global_flag = bl_ten_tiers"}
    def status(number, key, condition, en, ru):
        loc("core",key,en,ru)
        descriptions[number].append(f"desc = {{ trigger = {{ {condition} }} text = {key} }}")
    page = 1

    def option(key, en, ru, trigger, effect, target=None):
        loc("core", key, en, ru)
        pages[page].append(f"""    option = {{
        name = {key}
        trigger = {{ {trigger} }}
        hidden_effect = {{
            if = {{ limit = {{ {trigger} }} {effect} }}
            country_event = {{ id = bl_core.{target or page} }}
        }}
    }}""")

    option("bl_claim", "Claim control", "Принять управление",
           "NOT = { any_country = { has_country_flag = bl_admin is_ai = no } }",
           "every_country = { limit = { has_country_flag = bl_admin } remove_country_flag = bl_admin } set_country_flag = bl_admin")
    option("bl_release", "Release control", "Освободить управление", admin,
           "remove_country_flag = bl_admin")
    groups = {4:("buildings","Buildings","Здания"),5:("parts","Components and weapons","Компоненты и оружие"),
              6:("fleets","Fleets","Флот"),7:("stations","Starbases","Звёздные базы"),
              8:("mega","Megastructure research","Исследования мегасооружений")}
    for number, en, ru in [(2, "AI and planets", "ИИ и планеты"),
                           (3, "Modules: 1/3", "Модули: 1/3"),
                           (13,"Campaign overview","Сводка партии"),
                           (9, "Tier limits", "Пределы уровней"),
                           (10, "Extra district slots", "Дополнительные районы"),
                           (11, "Presets and reset", "Профили и сброс"),
                           *((n,e,r) for n,(_,e,r) in groups.items())]:
        loc("core", f"bl_page_{number}", en, ru)
        visible={4:"buildings",6:"fleets",7:"stations",8:"mega",10:"districts"}.get(number)
        show=f"has_country_flag = bl_loaded_{visible}" if visible else ""
        if number==5:
            show="OR = { has_country_flag = bl_loaded_systems has_country_flag = bl_loaded_weapons }"
        pages[9 if number in groups else 1].append(f"""    option = {{
        name = bl_page_{number}
        trigger = {{ {admin} {show} }}
        hidden_effect = {{ country_event = {{ id = bl_core.{number} }} }}
    }}""")
    clear_custom = ""
    def link(source,target,key,en,ru):
        loc("core",key,en,ru)
        pages[source].append(f"""    option = {{
        name = {key}
        trigger = {{ {admin} }}
        hidden_effect = {{ country_event = {{ id = bl_core.{target} }} }}
    }}""")

    for page,(group,_,_) in groups.items():
        first = page
        flags = [f"bl_custom_{group}"]+[f"bl_allow_{group}_{i}" for i in range(2,N+1)]
        clear = " ".join("remove_global_flag = "+f for f in flags)
        clear_custom += " "+clear
        for value,test in limits.items():
            status(page,f"bl_{group}_shared_{value}",f"NOT = {{ has_global_flag = {flags[0]} }} {test}",
                   f"Shared limit: {value}. Existing research is retained.",
                   f"Действует общий предел: {value}. Изученные технологии сохраняются.")
        option("bl_inherit_"+group,"Use shared limit","Использовать общий предел",
               admin+" has_global_flag = "+flags[0],clear)
        for i in range(1,N+1):
            page = first if i<=5 else first+20
            selected = "has_global_flag = "+flags[i-1]
            if i<N:
                selected += " NOT = { has_global_flag = "+flags[i]+" }"
            status(first,f"bl_{group}_current_{i}",selected,
                   f"Custom limit: {i}. Existing research is retained.",
                   f"Свой предел: {i}. Изученные технологии сохраняются.")
            option(f"bl_{group}_limit_{i}",f"Additional tiers: {i}",f"Дополнительных уровней: {i}",
                   f"{admin} NOT = {{ AND = {{ {selected} }} }}",
                   clear+" "+" ".join("set_global_flag = "+f for f in flags[:i]))
        descriptions[first+20]=descriptions[first]
        link(first,first+20,f"bl_{group}_more","Levels 6–10","Уровни 6–10")
        link(first+20,first,f"bl_{group}_less","Levels 1–5","Уровни 1–5")
        pages[first+20].insert(0,pages[first][0].replace(f"id = bl_core.{first} ",f"id = bl_core.{first+20} "))
    page = 9
    clear_tiers = "remove_global_flag = bl_one_tier remove_global_flag = bl_ten_tiers"
    for limit, effect in [(1, "set_global_flag = bl_one_tier"), (5, ""), (10, "set_global_flag = bl_ten_tiers")]:
        current = limits[limit]
        status(page,f"bl_shared_{limit}",current,f"Shared limit: {limit}. Each group can override it.",
               f"Общий предел: {limit}. Для каждой группы можно задать свой.")
        option(f"bl_cap_{limit}", f"Shared limit: {limit}", f"Общий предел: {limit}", f"{admin} NOT = {{ {current} }}",
               clear_tiers + " " + effect)
    clear_slots = "remove_global_flag = bl_slots_2 remove_global_flag = bl_slots_4"
    clear_custom += " "+clear_slots
    page = 10
    for slots in (2,4,6):
        flag = f"bl_slots_{slots}"
        active = f"has_global_flag = {flag}" if slots<6 else "NOR = { has_global_flag = bl_slots_2 has_global_flag = bl_slots_4 }"
        status(page,flag+"_status",active,
               f"BL decisions: up to +{slots} slots per planet or habitat. Existing slots remain.",
               f"Решения BL: до +{slots} мест для районов на планете или среде обитания. Полученные места сохраняются.")
        option(flag,f"Limit: +{slots}",f"Предел: +{slots}",f"{admin} NOT = {{ {active} }}",
               clear_slots+(f" set_global_flag = {flag}" if slots<6 else ""))
    page = 2
    status(2,"bl_prices_help","always = yes",
           "Planet size and price apply to ordinary planet expansion only. Existing worlds keep their size.",
           "Предел и цена действуют только на расширение обычных планет. Уже достигнутый размер сохраняется.")
    for number in (3,12,14):
        status(number,f"bl_module_help_{number}","always = yes",
               "Select a module to toggle new research and decisions. Existing technologies stay unlocked. Only installed modules have an effect.",
               "Нажмите на модуль, чтобы переключить новые исследования и решения. Изученные технологии останутся. Действуют только установленные модули.")
    loc("core","bl_page_12","Modules: 2/3","Модули: 2/3")
    loc("core","bl_page_14","Modules: 3/3","Модули: 3/3")
    for flag,first,second in [
        ("bl_small",("Planet size: 80 → 50","Размер планет: 80 → 50"),("Planet size: 50 → 80","Размер планет: 50 → 80")),
        ("bl_discount",("Planet expansion: 100% → 50%","Расширение планет: 100% → 50%"),("Planet expansion: 50% → 100%","Расширение планет: 50% → 100%"))]:
        option(flag+"_no",*first,f"{admin} has_country_flag = bl_loaded_worlds NOT = {{ has_global_flag = {flag} }}",f"set_global_flag = {flag}")
        option(flag+"_yes",*second,f"{admin} has_country_flag = bl_loaded_worlds has_global_flag = {flag}",f"remove_global_flag = {flag}")
    toggles = {"bl_humans_only": ("AI research", "Исследования ИИ")}
    ru_names = "Оружие|Компоненты|Здания|Районы|Расширение планет|Флот|Базы|Мегасооружения|Повторяемые технологии|Управление империей"
    ru_names+="|Лидеры|Орбитальные кольца|Традиции|Секции кораблей"
    for mod, ru in zip((m for m in MODULES if m not in ("core","debug")), ru_names.split("|"), strict=True):
        toggles["bl_off_" + mod] = MODULES[mod][0], ru
    for index,(flag, (en, ru)) in enumerate(toggles.items()):
        page = 2 if index==0 else 3 if index<=5 else 12 if index<=10 else 14
        gate=admin
        if index:
            gate+=" has_country_flag = bl_loaded_"+flag[7:]
            en+=f" · $bl_version_{flag[7:]}$"
            ru+=f" · $bl_version_{flag[7:]}$"
        option(flag + "_no", f"§GON§!   {en}", f"§GВКЛ§!   {ru}",
               f"{gate} NOT = {{ has_global_flag = {flag} }}", f"set_global_flag = {flag}")
        option(flag + "_yes", f"§ROFF§!   {en}", f"§RВЫКЛ§!   {ru}",
               f"{gate} has_global_flag = {flag}", f"remove_global_flag = {flag}")
    link(12,14,"bl_modules_more","Next modules","Следующие модули")
    link(14,12,"bl_modules_less","Previous modules","Предыдущие модули")
    pages[13]=[]
    for value,test in limits.items():
        status(13,f"bl_summary_{value}",test,f"Settings 0.6.1 · Shared tiers: {value}",f"Настройки 0.6.1 · Общий предел: {value}")
    for flag,en,ru in [
        ("small",("Size 80","Size 50"),("Размер 80","Размер 50")),
        ("discount",("Price 100%","Price 50%"),("Цена 100%","Цена 50%")),
        ("humans_only",("AI enabled","AI disabled"),("ИИ включён","ИИ отключён"))]:
        for j in range(2):
            test="has_global_flag = bl_"+flag
            status(13,f"bl_summary_{flag}_{j}",test if j else "NOT = { "+test+" }",en[j],ru[j])
    for group,en,ru in groups.values():
        for i in range(1,11):
            test=f"has_global_flag = bl_custom_{group}"
            if i>1:test+=f" has_global_flag = bl_allow_{group}_{i}"
            if i<10:test+=f" NOT = {{ has_global_flag = bl_allow_{group}_{i+1} }}"
            status(13,f"bl_summary_{group}_{i}",test,f"{en}: {i}",f"{ru}: {i}")
    for i in (2,4,6):
        test=f"has_global_flag = bl_slots_{i}" if i<6 else "NOR = { has_global_flag = bl_slots_2 has_global_flag = bl_slots_4 }"
        status(13,f"bl_summary_slots_{i}",test,f"Districts +{i}",f"Районы +{i}")
    status(13,"bl_summary_monitor","has_country_flag = bl_loaded_debug","Tick Monitor $bl_version_debug$","Tick Monitor $bl_version_debug$")
    link(3,12,"bl_modules_next","Next modules","Следующие модули")
    link(12,3,"bl_modules_prev","Previous modules","Предыдущие модули")
    page=2
    clear_ai="remove_global_flag = bl_ai_cap_1 remove_global_flag = bl_ai_cap_5"
    for cap in (1,5,10):
        option(f"bl_ai_tiers_{cap}",f"AI ceiling: {cap}",f"Предел ИИ: {cap}",admin,
               clear_ai+(f" set_global_flag = bl_ai_cap_{cap}" if cap<10 else ""))
        test=f"has_global_flag = bl_ai_cap_{cap}" if cap<10 else "NOR = { has_global_flag = bl_ai_cap_1 has_global_flag = bl_ai_cap_5 }"
        status(13,f"bl_ai_summary_{cap}",test,f"AI ceiling {cap}",f"Предел ИИ {cap}")
    page = 11
    status(page,"bl_profile_help","always = yes",
           "Selecting a preset immediately resets all custom limits, enables all modules and AI research, and restores +6 district slots. Back cancels.",
           "Выбор профиля сразу сбросит личные пределы веток, включит все модули и исследования ИИ, вернёт +6 районов. «Назад» — без изменений.")
    reset = clear_tiers + clear_custom + " "+clear_ai+" " + " ".join("remove_global_flag = " + flag for flag in (*toggles,"bl_small","bl_discount"))
    option("bl_short", "Preset: 1 tier, size 50", "Профиль: 1 уровень, размер 50", admin,
           reset + " set_global_flag = bl_one_tier set_global_flag = bl_small",1)
    option("bl_long", "Preset: 10 tiers, half price", "Профиль: 10 уровней, полцены", admin,
           reset + " set_global_flag = bl_ten_tiers set_global_flag = bl_discount",1)
    option("bl_reset", f"Defaults: 5 tiers, size {PLANET_CAP}", f"Сброс: 5 уровней, размер {PLANET_CAP}", admin, reset,1)
    loc("core", "bl_close", "Close", "Закрыть")
    loc("core", "bl_back", "Back", "Назад")
    emit("core", "events", "namespace = bl_core")
    for number, options in pages.items():
        section = number-20 if number-20 in groups else number
        parent = 9 if section in groups else 1
        exit_option = "name = bl_close" if number == 1 else f"name = bl_back hidden_effect = {{ country_event = {{ id = bl_core.{parent} }} }}"
        title = "bl_menu" if number==1 else f"bl_page_{section}"
        desc = "\n    ".join(descriptions[number]) or "desc = bl_menu_desc"
        emit("core", "events", """
country_event = {
    id = bl_core.%d
    title = %s
    picture = GFX_evt_space_station
    %s
    is_triggered_only = yes
""" % (number,title,desc) + "\n".join(options) + "\n    option = { " + exit_option + " }\n}")


def decision(mod, key, name, desc, req, where, allow, effect, price):
    loc(mod, key, *name, desc)
    emit(mod, "decisions", f"""
{key} = {{
    owned_planets_only = yes
    icon = {"decision_arcology_project" if mod=="districts" else "decision_resources"}
    potential = {{
        is_colony = yes
        owner = {{ is_ai = no has_technology = {req} }}
        NOT = {{ has_global_flag = bl_off_{mod} }}
        {where}
    }}
    allow = {{ {allow} }}
    resources = {{ category = decisions {price} }}
    effect = {{ {effect} }}
    ai_weight = {{ weight = 0 }}
}}""")


def planets():
    artificial = "planet_is_habitat_equivalent = yes is_ringworld = yes planet_is_ring_world_equivalent = yes"
    for i, (n, price) in enumerate([(1, 10000), (2, 10000), (5, 30000), (10, 75000), (25, 250000)], 1):
        req = tech("worlds", "worlds", i, ("Planetary engineering", "Планетарная инженерия"),
                   "society", "new_worlds", "tech_terrestrial_sculpting")
        res = "minerals" if n == 1 else "alloys"
        cap = f"""OR = {{
            planet_size <= {50-n}
            AND = {{ NOT = {{ has_global_flag = bl_small }} planet_size <= {PLANET_CAP-n} }}
        }}"""
        costs = []
        for cond, mult in [("planet_size < 30", 1), ("planet_size >= 30 planet_size < 50", 2),
                           ("planet_size >= 50", 3)]:
            for discount in (False, True):
                test = "has_global_flag = bl_discount"
                if not discount:
                    test = "NOT = { " + test + " }"
                costs.append(f"cost = {{ trigger = {{ {cond} {test} }} {res} = {price*mult//(2 if discount else 1)} }}")
        decision("worlds", f"decision_bl_expand_{n}", (f"Expansion {i}: +{n}", f"Расширение {i}: +{n}"),
                 ("Permanent. Price doubles at size 30 and triples at 50.",
                  "Навсегда. С размера 30 цена удваивается, с 50 — утраивается."),
                 req, f"NOR = {{ {artificial} }}", cap, f"change_planet_size = {n}", "\n        ".join(costs))
        if n <= 10:
            decision("worlds", f"decision_bl_ring_{n}", (f"Extend ring segment: +{n}", f"Расширить сегмент кольца: +{n}"),
                     (f"Permanent. Maximum segment size: {RING_CAP}.", f"Навсегда. Предел размера сегмента: {RING_CAP}."),
                     req, "planet_is_ring_world_equivalent = yes", f"planet_size <= {RING_CAP-n}",
                     f"change_planet_size = {n}", f"cost = {{ alloys = {10000*n} }}")
    for mod, where, en, ru in [("worlds", "planet_is_habitat_equivalent = yes", "Orbital extension", "Орбитальная пристройка"),
                               ("districts", f"NOR = {{ {artificial} }}", "District planning", "Планировка районов")]:
        for i in range(1, 4):
            req = "tech_bl_worlds_" + str(i) if mod == "worlds" else tech(
                mod, mod, i, (en, ru), "society", "new_worlds", "tech_galactic_administration")
            key = f"bl_{mod}_space_{i}"
            loc(mod, "d_"+key, f"{en} {i}", f"{ru} {i}",
                (f"District capacity: +{2*i}", f"Вместимость районов: +{2*i}"))
            emit(mod, "deposits", f"""d_{key} = {{
    is_for_colonizable = yes
    category = deposit_cat_rare
    icon = d_geothermal_vent
    planet_modifier = {{ planet_max_districts_add = {2*i} }}
    potential = {{ always = no }}
}}""")
            previous = f"d_bl_{mod}_space_{i-1}"
            prev = f"has_deposit = {previous}" if i > 1 else "NOR = { " + " ".join(
                f"has_deposit = d_bl_{mod}_space_{j}" for j in range(1,4)) + " }"
            remove = f"remove_deposit = {previous}" if i > 1 else ""
            limit = ("always = yes", "NOT = { has_global_flag = bl_slots_2 }",
                     "NOR = { has_global_flag = bl_slots_2 has_global_flag = bl_slots_4 }")[i-1]
            decision(mod, "decision_" + key, (f"{en} {i}", f"{ru} {i}"),
                     ("Permanently adds two district slots.", "Навсегда добавляет два места для районов."),
                     req, where + " " + prev + " " + limit, "always = yes",
                     f"{remove} add_deposit = d_{key}", f"cost = {{ alloys = {5000*i} }}")


def building_jobs(kind, level):
    # AMOUNT is per discipline for researchers but a single pool for foundries.
    base, step = {"forge":(600,150), "lab":(180,80),
                  "feforge":(600,200), "felab":(600,100)}[kind]
    return base + step*level


def economy():
    for i in range(1, N+1):
        for kind, names, category, sets, jobs, base in [
            ("lab", ("Quantum campus", "Квантовый кампус"), "research", "research", "researchers", "tech_basic_science_lab_3"),
            ("forge", ("Plasma foundry", "Плазменный завод"), "manufacturing", "foundry industrial", "foundry", "tech_alloys_2")]:
            area, cat = ("physics", "computing") if kind == "lab" else ("engineering", "industry")
            req = tech("buildings", kind, i, names, area, cat, base, extra="is_wilderness_empire = no")
            key = f"building_bl_{kind}_{i}"
            loc("buildings", key, *(f"{name} {i}" for name in names),
                ("High-density production complex.", "Комплекс с повышенной вместимостью рабочих мест."))
            upgrade = f"upgrades = {{ building_bl_{kind}_{i+1} }}" if i < N else ""
            emit("buildings", "buildings", f"""
{key} = {{
    icon = {key}
    can_build = no
    base_buildtime = {600+120*i}
    category = {category}
    building_sets = {{ {sets} }}
    potential = {{ exists = owner owner = {{ is_wilderness_empire = no }} is_special_colony_type = no }}
    prerequisites = {{ "{req}" }}
    {upgrade}
    resources = {{
        category = planet_buildings
        cost = {{ minerals = {2000*i} alloys = {500*i} }}
        upkeep = {{ energy = {12*i} }}
    }}
    inline_script = {{ script = jobs/{jobs}_add AMOUNT = {building_jobs(kind,i)} }}
}}""")
        tech("fleets", "fleets", i, ("Fleet logistics", "Логистика флота"), "society", "statecraft",
             "tech_galactic_administration", "country_naval_cap_add = 100 command_limit_add = 25")
        tech("stations", "stations", i, ("Fortress network", "Сеть крепостей"), "engineering", "voidcraft",
             "tech_starbase_5", "country_starbase_capacity_add = 2 starbase_defense_platform_capacity_mult = 0.2")
        tech("mega", "mega", i, ("Parallel assembly", "Параллельная сборка"), "engineering", "voidcraft",
             "tech_mega_engineering", "country_megastructure_build_cap_add = 1 megastructure_build_speed_mult = 0.15")
    for area, category, base, resource, en, ru in [
        ("society", "statecraft", "tech_galactic_administration", "unity", "Civic dialogue", "Гражданский диалог"),
        ("physics", "field_manipulation", "tech_zero_point_power", "energy", "Vacuum induction", "Вакуумная индукция"),
        ("engineering", "industry", "tech_alloys_2", "alloys", "Alloy recovery", "Регенерация сплавов")]:
        tech("research", resource, 1, (en, ru), area, category, base,
             f"planet_jobs_{resource}_produces_mult = 0.05", repeat=True)
    loc("stations", "sm_bl_bastion", "Defense logistics hub", "Узел снабжения обороны",
        ("Supports additional defense platforms.", "Обеспечивает дополнительные оборонительные платформы."))
    emit("stations", "starbase_buildings", """
bl_bastion = {
    icon = "GFX_starbase_recruitment_office"
    construction_days = 720
    category = sm_utility_cat
    potential = { is_normal_starbase = yes exists = owner owner = { has_technology = tech_bl_stations_1 } }
    resources = { category = starbase_buildings cost = { alloys = 1500 } upkeep = { energy = 15 } }
    station_modifier = { starbase_defense_platform_capacity_add = 12 }
    show_in_tech = "tech_bl_stations_1"
}""")
    loc("mega", "bl_dyson", "Dyson sphere: outer collectors", "Сфера Дайсона: внешние коллекторы")
    loc("mega", "bl_dyson_DESC", "A second collection layer recovers radiated energy.", "Внешний слой собирает остаточное излучение.")
    emit("mega", "megastructures", """
bl_dyson = {
    entity = "dyson_sphere_phase_05_entity"
    construction_entity = "dyson_sphere_part_4_entity"
    portrait = "GFX_megastructure_dyson_sphere_background"
    build_time = 3600
    use_planet_resource = yes
    upgrade_from = { dyson_sphere_5 dyson_sphere_restored }
    prerequisites = { "tech_dyson_sphere" "tech_bl_mega_1" }
    show_prereqs = yes
    resources = {
        category = megastructures
        cost = { alloys = 25000 unity = 10000 }
        produces = { energy = 6000 }
    }
}""")


# Base damage, range, tracking and fire interval by mount size.
GUNS = {
    "laser": [(17, 46, 40, .5, 30), (43, 115, 60, .3, 35), (102, 276, 80, .05, 40)],
    "gauss": [(16, 46, 50, .5, 20), (40, 115, 75, .3, 25), (96, 276, 100, .05, 30)],
    "missile": [(49, 72, 100, .25, 60)],
    "torpedo": [(169, 254, 30, .1, 200)],
    "pd": [(4, 8, 30, .3, 5)],
    "lance": [(780, 1950, 150, 0, 70)],
    "artillery": [(195, 585, 120, 0, 50)],
    "arc": [(2, 1690, 150, 0, 71)],
    "psiarc": [(1, 139, 70, .3, 23.5)],
    "psitorp": [(130, 280, 120, 0, 150)],
}


BEAMS = ("blue", "uv", "xray", "infrared", "dark_matter", "gamma")


def weapon(kind, index, slot, scale, level):
    if kind == "hangar":
        return f"""entity = "bomber_entity"
    weapon_type = point_defence
    projectile_gfx = "strike_craft_laser_3"
    count = 8 regeneration_per_day = 0.5 launch_time = 2
    damage = {{ min = {round(8*scale)} max = {round(18*scale)} }}
    cooldown = 2.3 range = 10 engagement_range = 125 accuracy = 1 tracking = 1
    health = {round(13*scale)} armor = {round(5*scale)} shield = {round(25*scale)} evasion = 0.85
    speed = 725 rotation_speed = 0.8 acceleration = 1
    shield_penetration = 1 armor_damage = 1.5
    ship_behavior = "fighters_behavior"
    tags = {{ weapon_type_strike_craft }}
    ai_tags = {{ weapon_role_point_defense carrier }}"""
    lo, hi, reach, tracking, delay = GUNS[kind][index]
    stats = f"""damage = {{ min = {round(lo*scale)} max = {round(hi*scale)} }}
    total_fire_time = {delay}
    range = {reach} tracking = {tracking}"""
    if kind in ("arc", "psiarc"):
        return stats + """
    type = instant accuracy = 1 armor_penetration = 1 shield_penetration = 1
    ai_tags = { weapon_role_artillery artillery }
""" + ("""    projectile_gfx = "focused_arc_emitter" firing_arc = 35 min_range = 10
    tags = { weapon_type_energy weapon_role_artillery x_slot }""" if kind == "arc" else
       """    projectile_gfx = "psionic_arc_emitter" target_focus = spread
    tags = { weapon_type_energy weapon_type_psionic l_slot }""")
    if kind == "psitorp":
        return stats + """
    type = instant accuracy = 0.75 firing_arc = 25 min_range = 45
    projectile_gfx = "psionic_torpedoes" shield_penetration = 0.5 armor_penetration = 0.5
    hull_damage = 1.75 shield_damage = 0.5 armor_damage = 1.5 size_damage_factor = 0.2
    tags = { weapon_type_energy weapon_type_psionic g_slot }
    ai_tags = { weapon_role_artillery artillery energy_torpedoes }"""
    if kind in ("lance", "artillery"):
        return stats + """
    type = instant
    ai_tags = { weapon_role_artillery artillery }
""" + ("""    projectile_gfx = "tachyon_lance" firing_arc = 25 accuracy = 0.85
    hull_damage = 1.5 armor_damage = 2 shield_damage = 0.5
    tags = { weapon_type_energy weapon_role_artillery x_slot }""" if kind == "lance" else
       """    projectile_gfx = "adv_kinetic_artillery" min_range = 45 accuracy = 0.75
    armor_damage = 0.5 shield_damage = 2
    tags = { weapon_type_kinetic weapon_role_artillery l_slot }""")
    if kind in ("laser", "gauss"):
        laser = kind == "laser"
        return stats + f"""
    type = instant
    projectile_gfx = "{BEAMS[(level-1)%len(BEAMS)]+"_laser" if laser else "gauss_cannon"}_{slot[0]}"
    accuracy = {0.9 if laser else 0.75}
    hull_damage = {1.25 if laser else 1}
    armor_damage = {1.5 if laser else 0.5} shield_damage = {0.5 if laser else 1.5}
    tags = {{ weapon_type_{"energy" if laser else "kinetic"} {slot[0]}_slot }}
    ai_tags = {{ gunship }}"""
    if kind == "pd":
        return stats + """
    type = point_defence projectile_gfx = "white_laser_pd"
    accuracy = 0.75 armor_damage = 2 armor_penetration = 0.25 shield_damage = 0.25
    tags = { weapon_type_point_defense weapon_type_energy }
    ai_tags = { weapon_role_point_defense }"""
    torpedo = kind == "torpedo"
    hp = round((10 if torpedo else 7)*scale)
    return stats + f"""
    type = missile accuracy = 1 shield_penetration = 1
    projectile_gfx = "{"large_torpedo_03" if torpedo else "small_missile"}"
    missile_speed = {250 if torpedo else 400} missile_health = {hp} missile_armor = {hp}
    missile_evasion = {0 if torpedo else 0.4} missile_retarget_range = 100
    tags = {{ weapon_type_explosive {"g" if torpedo else "s"}_slot }}
    ai_tags = {{ {"explosive" if torpedo else "artillery"} }}""" + (
        '\n    entity = "turret_torpedo_entity" firing_arc = 25 size_damage_factor = 0.2 armor_damage = 1.5' if torpedo else "")


def ships():
    reactors = dict(corvette=285, destroyer=550, cruiser=1030, battleship=2000, titan=4200,
                    juggernaut=14300, platform=750, colossus=10000, ion_cannon=2000)
    drives = dict(corvette=20, destroyer=16, cruiser=12, battleship=8, titan=4, colossus=0)
    core_sets = {"reactor": "power_core", "drive": "thruster_components", "sensor": "sensor_components"}
    sizes = ["small", "medium", "large"]
    for kind, en, ru, base, mounts, area, cat in [
        ("arc", "Focused Arc Emitter", "Направленный дуговой излучатель", "arc_emitter_2", ["extra_large"], "physics", "particles"),
        ("psiarc", "Psionic Lightning", "Псионическая молния", "psionic_lightning", ["large"], "society", "psionics"),
        ("psitorp", "Zro Launcher", "Пусковая установка на зро", "zro_launcher", ["torpedo"], "society", "psionics"),
        ("psishield", "Psionic Shields", "Псионические щиты", "psionic_shield", sizes, "society", "psionics"),
        ("laser", "Gamma Laser", "Гамма-лазер", "lasers_5", sizes, "physics", "particles"),
        ("gauss", "Gauss Cannon", "Гаусс-система", "mass_drivers_5", sizes, "engineering", "propulsion"),
        ("lance", "Tachyon Lance", "Тахионное копьё", "energy_lance_2", ["extra_large"], "physics", "particles"),
        ("artillery", "Kinetic Artillery", "Кинетическая артиллерия", "kinetic_artillery_2", ["large"], "engineering", "propulsion"),
        ("missile", "Marauder Missile", "Ракета-хищник", "missiles_5", ["small"], "engineering", "propulsion"),
        ("torpedo", "Devastator Torpedoes", "Разрушительные торпеды", "torpedoes_3", ["torpedo"], "engineering", "propulsion"),
        ("pd", "Guardian Point-Defense", "Оборонительный комплекс «Защитник»", "pd_tracking_3", ["point_defence"], "physics", "computing"),
        ("hangar", "Advanced Strike Craft", "Продвинутый штурмовик", "strike_craft_3", ["large"], "engineering", "voidcraft"),
        ("armor", "Neutronium Armor", "Нейтрониевая броня", "ship_armor_5", sizes, "engineering", "materials"),
        ("shield", "Dark Matter Deflectors", "Отражатели тёмной материи", "dark_matter_deflector", sizes, "physics", "field_manipulation"),
        ("sensor", "Tachyon Sensors", "Тахионные сенсоры", "sensors_4", ["medium"], "physics", "computing"),
        ("drive", "Dark Matter Thrusters", "Двигатели тёмной материи", "dark_matter_propulsion", drives, "engineering", "propulsion"),
        ("reactor", "Dark Matter Reactor", "Реактор тёмной материи", "dark_matter_power_core", reactors, "physics", "particles")]:
        mod = "systems" if kind in core_sets or kind in ("armor", "shield", "psishield") else "weapons"
        template = "utility" if mod == "systems" else ("strike_craft" if kind == "hangar" else "weapon")
        for i in range(1, N+1):
            # Apply the ratio to the vanilla baseline, rounding only the final stat.
            scale = (1.27 if kind in ("armor","shield","psishield") else 1.30)**i
            icon = f"bl_{kind}_{i}"
            condition = "country_uses_bio_ships = no"
            if kind in ("psiarc", "psitorp"):
                condition += " has_shroud_dlc = yes"
            req = tech(mod, kind, i, (en, ru), area, cat, "tech_" + base, extra=condition)
            group = f"BL_{kind.upper()}_{i}"
            names = f"{en} {mark(kind,i)}", f"{ru} {mark(kind,i)}"
            prior = f"$tech_{base}$" if i == 1 else f"$tech_bl_{kind}_{i-1}$"
            desc = f"Developed from: {prior}.", f"Предыдущая технология: {prior}."
            if kind not in core_sets:
                loc(mod, group, *names, desc)
                emit(mod, "component_sets", f'component_set = {{ key = "{group}" icon = "GFX_ship_part_{icon}" icon_frame = 1 }}')
            else:
                group = core_sets[kind]
            for j, slot in enumerate(mounts):
                prefix = f"BL_{slot.upper()}_{kind.upper()}_"
                loc(mod, prefix + str(i), *names, desc)
                upgrade = f'upgrades_to = "{prefix}{i+1}"' if i < N else ""
                extra = ""
                size = slot
                if kind == "reactor":
                    size = "large" if slot == "platform" else "small"
                    power = round(reactors[slot]*scale)
                    price = max(20, round(power/8))
                    rule = "components" if slot in ("colossus","ion_cannon") else "reactors"
                    extra = f"ship_uses_{slot}_{rule} = yes"
                    stats = ""
                elif kind == "sensor":
                    power, price = -round(20*1.16**i), round(10*1.25**i)
                    stats = f"sensor_range = {round(4*1.18**i)} hyperlane_range = {round(5*1.18**i)} ship_modifier = {{ ship_tracking_add = {round(15*1.12**i)} }}"
                elif kind == "drive":
                    size = "small"
                    power, price = -round((30,60,120,240,480,600)[j]*1.16**i), round(15*1.25**i)*2**j
                    rule = "components" if j < 3 else "thrusters"
                    extra = f"ship_uses_{slot}_{rule} = yes"
                    speed = 2.25*1.12**i - 1
                    evasion = max(drives[slot]+i, round(drives[slot]*1.09**i))
                    stats = f"modifier = {{ ship_base_speed_mult = {speed:.3f} ship_evasion_add = {evasion} }}"
                elif kind == "psishield":
                    amount = round(400*3**j*scale)
                    power, price = -round(60*2**j*1.23**i), round(50*2.5**j*scale)
                    stats = f"""modifier = {{ ship_shield_add = {amount} ship_shield_regen_add_static = {amount/200:.3f} }}
    ship_modifier = {{ ship_shield_hardening_add = 0.06 }}"""
                elif kind in ("armor", "shield"):
                    amount = round(325*3**j*scale)
                    price = round(35*2.5**j*scale)
                    power = -round(55*2**j*1.23**i) if kind == "shield" else 0
                    regen = f"ship_shield_regen_add_static = {amount/200:.3f}" if kind == "shield" else ""
                    stats = f"""modifier = {{ ship_{kind}_add = {amount} {regen} }}
    ship_modifier = {{ ship_{kind}_hardening_add = 0.06 }}"""
                else:
                    cost, drain = {"torpedo": (68,64), "pd": (10,10), "hangar": (173,88),
                                   "arc": (325,260), "psiarc": (68,70), "psitorp": (148,118),
                                   "lance": (325,260), "artillery": (156,91)}.get(kind, [(30,17),(73,39),(173,88)][j])
                    power, price = -round(drain*1.25**i), round(cost*scale)
                    stats = weapon(kind, j, slot, scale, i)
                rare = ""
                if kind.startswith("psi"):
                    rare = f"sr_zro = {1+j}"
                elif kind in ("reactor","drive","shield"):
                    rare = f"sr_dark_matter = {max(1,round(price/20))}"
                emit(mod, "component_templates", f"""
{template}_component_template = {{
    key = "{prefix}{i}"
    size = {size}
    icon = "GFX_ship_part_{icon}"
    icon_frame = 1
    component_set = "{group}"
    prerequisites = {{ "{req}" }}
    potential = {{ {extra} from = {{ country_uses_bio_ships = no }} }}
    {upgrade}
    power = {power}
    {stats}
    resources = {{
        category = ship_components
        cost = {{ alloys = {price} {rare} }}
        upkeep = {{ energy = {price/100:.3f} alloys = {price/1000:.3f} }}
    }}
    ai_weight = {{ weight = {(1000 if kind=="sensor" else 6)+i} }}
}}""")


def computers():
    req = tech("systems", "computer", 1, ("Combat Computer", "Боевой компьютер"),
               "physics", "computing", "tech_combat_computers_3")
    roles = {
        "swarm": ("Рой", "brawler gunship", "ship_fire_rate_mult = 0.22 ship_evasion_mult = 0.3 ship_speed_mult = 0.25"),
        "torpedo": ("Торпеды", "explosive", "weapon_type_explosive_weapon_damage_mult = 0.22 ship_damage_against_starbases_mult = 1 ship_orbital_bombardment_mult = 1 ship_evasion_mult = 0.12"),
        "picket": ("Заслон", "screen", "ship_tracking_add = 45 ship_fire_rate_mult = 0.22 ship_evasion_mult = 0.12"),
        "line": ("Линия", "gunship", "ship_accuracy_add = 22 ship_fire_rate_mult = 0.25"),
        "artillery": ("Артиллерия", "artillery energy_torpedoes", "ship_weapon_range_mult = 0.25 ship_fire_rate_mult = 0.25"),
        "carrier": ("Авианосец", "carrier", "ship_engagement_range_mult = 1.25 ship_fire_rate_mult = 0.10"),
        "platform": ("Платформа", "", "ship_fire_rate_mult = 0.4 ship_tracking_add = 40 ship_accuracy_add = 12"),
        "paladin_line": ("Паладин", "gunship", "ship_accuracy_add = 22 ship_fire_rate_mult = 0.25"),
        "buffer": ("Поддержка", "buffer_role", "ship_evasion_mult = 0.25 buffer_role_weapon_fire_rate_mult = 0.25"),
        "debuffer": ("Подавление", "debuffer_role", "debuffer_role_weapon_fire_rate_mult = 0.25 ship_accuracy_add = 22"),
    }
    for role, (ru, tags, bonus) in roles.items():
        key = f"BL_{role.upper()}_COMPUTER_1"
        if role in ("torpedo","line","artillery","carrier","paladin_line"):
            bonus += " ship_tracking_add = 12"
        loc("systems", key, "Combat Computer IV: "+role.replace("_"," "), "Боевой компьютер IV: "+ru,
            ("Adaptive targeting and maneuver control.", "Адаптивное наведение и управление манёвром."))
        check = {"platform": "ship_uses_platform_computers = yes", "paladin_line": "is_ship_size = paladin_ship"}.get(
            role, f"ship_uses_{role}_role = yes")
        if role in ("buffer", "debuffer"):
            check += " from = { country_uses_bio_ships = yes }"
        if role == "line":
            check += " NOT = { is_ship_size = paladin_ship }"
        behavior = "swarm" if role in ("buffer", "debuffer") else role
        path = "line" if role == "paladin_line" else role
        emit("systems", "component_templates", f"""
utility_component_template = {{
    key = "{key}"
    size = small
    icon = "GFX_ship_part_bl_computer_{role}"
    icon_frame = 1
    power = -25
    component_set = "combat_computers"
    ship_behavior = "{behavior}"
    {f'upgrade_path = {path}' if role != 'platform' else ''}
    {'target_type = target_allies' if role == 'buffer' else ''}
    potential = {{ is_arkship_ship = no {check} }}
    prerequisites = {{ "{req}" {'tech_torpedoes_1' if role == 'torpedo' else ''} }}
    resources = {{
        category = ship_components
        cost = {{ {"food = 160" if role in ("buffer","debuffer") else "alloys = 40"} }}
    }}
    ship_modifier = {{ {bonus} }}
    ai_tags = {{ {tags} }}
    ai_weight = {{ weight = 6 }}
}}""")


ECONOMIC = {
    "market": ("fe_market_2","fe_market_2","society","statecraft","Galactic Exchange","Галактическая биржа"),
    "trade": ("commercial_zone","interstellar_economics","society","statecraft","Commercial Arcology","Торговая аркология"),
    "grid": ("energy_nexus","power_hub_2","physics","field_manipulation","Quantum Grid","Квантовая энергосеть"),
    "food": ("food_processing_center","food_processing_2","society","biology","Biosynthesis Complex","Комплекс биосинтеза"),
    "mining": ("mineral_purification_hub","mineral_purification_2","engineering","industry","Molecular Refinery","Молекулярный очиститель"),
}


def economic_chain(kind, parent):
    """Keep the parent's conditional jobs, conversions, upkeep and restrictions."""
    _,base,area,category,en,ru=ECONOMIC[kind]
    mod="buildings"
    condition="is_wilderness_empire = no"
    if kind=="trade":
        condition+=" is_regular_empire = yes"
    if kind=="market":
        condition+=" NOT = { has_country_flag = cosmogenesis_aborted }"
        # Vanilla spends an archaeological upgrade charge on stage II only.
        parent=parent.split("\n\ton_queued =")[0]
        assert "branch_office_value_mult" in parent
    parent=re.sub(r"(?ms)^\tdesc = \{.*?^\t\}\s*\n","",parent)
    parent=re.sub(r"(?ms)^\tprerequisites = \{.*?^\t\}","",parent)
    if kind=="trade":
        # The base AI build limit counts the very zone we are upgrading.
        start=parent.index("\n\t\tOR = {")
        parent=parent[:start]+parent[parent.index("\n\t}",start):]
        parent+="\n\tcan_build = no"
    for i in range(1,N+1):
        req=tech(mod,kind,i,(en,ru),area,category,"tech_"+base,extra=condition)
        key=f"building_bl_{kind}_{i}"
        body=re.sub(r"base_buildtime = @b\d_time",f"base_buildtime = {600+120*i}",parent)
        if kind=="market":
            body=body.replace("AMOUNT = 1200",f"AMOUNT = {1200+300*i}")
            body=body.replace("trade_produces_add = 0.5",f"trade_produces_add = {0.5+0.1*i:.1f}")
            body=body.replace("@fe_alloy_cost_2",str(3000*i)).replace("@fe_sr_cost_2",str(80*i))
            desc=(f"{1200+300*i} trade jobs. Retains automation and branch office bonuses.",
                  f"Торговых мест: {1200+300*i}. Сохраняет автоматизацию и бонус филиалов.")
        elif kind=="trade":
            body=body.replace("AMOUNT = @building_static_jobs",f"AMOUNT = {200+100*i}")
            body=body.replace("COST = @b1_minerals",f"COST = {1000*i}")
            desc=(f"{200+100*i} trader jobs.",f"Мест для торговцев: {200+100*i}.")
        else:
            body=re.sub(r"COST = (@b2_minerals|900)",lambda m:f"COST = {(1500 if m[1]=='900' else 1000)*i}",body)
            body=re.sub(r"(planet_(?:technician_energy|farmers_food|miners_minerals|miners_alloys)_produces_add = )([\d.]+)",
                        lambda m:m[1]+f"{float(m[2])*(1+.2*i):.2f}",body)
            body=body.replace("= @building_static_jobs_high",f"= {400+80*i}")
            desc=(f"Boosts the original processing bonus by {20*i}%.",
                  f"Увеличивает исходный бонус переработки на {20*i}%.")
        body=body.replace("category = planet_buildings",f"category = planet_buildings\n\t\tupkeep = {{ energy = {2*i} }}")
        loc(mod,key,f"{en} {i}",f"{ru} {i}",desc)
        upgrade=f"upgrades = {{ building_bl_{kind}_{i+1} }}" if i<N else ""
        emit(mod,"buildings",f'{key} = {body.rstrip()}\n    icon = {key}\n    prerequisites = {{ "{req}" }}\n    {upgrade}\n}}'.replace("\n    \n","\n"))


def expanded_chain(kind, body):
    names=LINES[kind]
    found=re.search(r'\n\t(?:prerequisites = \{\s*"?|show_in_tech = )(tech_\w+)',body)
    base=found[1] if found else "tech_mineral_purification_2"
    fallen=base.startswith("tech_fe_")
    condition="is_wilderness_empire = no "+{
        "crystal_plant":"NOT = { has_country_flag = lithoid_crystal_plant }",
        "crystal_plant_2":"has_country_flag = lithoid_crystal_plant",
        "waste_reprocessing_center":"has_country_flag = bought_waste_reprocessing_center is_gestalt = yes",
        "factory_3":"country_uses_consumer_goods = yes",
        "system_conflux":"is_machine_empire = yes",
        "hive_confluence":"is_hive_empire = yes",
        "fe_administration_hive_2":"is_hive_empire = yes",
        "fe_administration_machine_2":"is_machine_empire = yes",
        "fe_administration_2":"is_regular_empire = yes is_spiritualist = no has_make_spiritualist_perk = no",
        "fe_temple_2":"is_spiritualist = yes",
        "sacred_nexus":"OR = { is_spiritualist = yes AND = { is_gestalt = no has_make_spiritualist_perk = yes } }",
        "bureaucratic_3":"is_regular_empire = yes is_spiritualist = no has_make_spiritualist_perk = no",
        "medical_3":"is_regular_empire = yes",
        "robot_assembly_complex":"is_regular_empire = yes is_individual_machine = no NOT = { has_policy_flag = robots_outlawed }",
    }.get(kind,"")
    if fallen:
        condition+=" NOT = { has_country_flag = cosmogenesis_aborted }"
        body=body.split("\n\ton_queued =")[0]
    body=re.sub(r"(?ms)^\t(?:prerequisites|desc|upgrades) = \{.*?^\t\}","",body)
    body=re.sub(r"(?m)^\t(?:can_build|icon) = .*$","",body)
    area,category="engineering","industry"
    if any(k in kind for k in ("administration","temple","bureau","sacred","forum","conflux","confluence")):
        area,category="society","statecraft"
    elif kind in ("medical_3","nourishment_center","fe_clinic_2"):
        area,category="society","biology"
    elif kind in ("military_academy","fortress","fe_stronghold"):
        area,category="society","military_theory"
    elif kind in ("class_4_singularity","planetary_shield_generator","dimensional_fabricator"):
        area,category="physics","field_manipulation"
    jobs={"@fe_jobs":600,"@fe2_jobs":1200,"@building_static_jobs":200,
          "@building_static_jobs_low":100,"@building_static_jobs_high":400,
          "@building_static_jobs_very_high":600}
    fields=r"AMOUNT|job_\w+_add|pop_(?:bureaucrat|coordinator|soldier|warrior_drone)_bonus_workforce_mult|planet_jobs_unity_produces_mult|\w+_produces_add|planet_amenities_add"
    for i in range(1,N+1):
        req=tech("buildings",kind,i,names,area,category,base,extra=condition.strip())
        key=f"building_bl_{kind}_{i}"
        percent=(25 if fallen else 20)*i
        def scale(m):
            value=float(jobs.get(m[2],m[2]))
            return m[1]+f"{value*(1+percent/100):.5f}".rstrip("0").rstrip(".")
        out,n=re.subn(rf"(?m)^(\s*(?:{fields}) = )(@\w+|[\d.]+)",scale,body)
        def production(m):
            return re.sub(r"(?m)^(\s*\w+ = )([\d.]+)",scale,m[0])
        out,p=re.subn(r"(?ms)^\t\tproduces = \{.*?^\t\t}",production,out)
        desc=(f"Main jobs or output: +{percent}% over the original building.",
              f"Основные рабочие места или производство: +{percent}% к исходному зданию.")
        if kind=="planetary_shield_generator":
            out=out.replace("= -0.5\n",f"= -{.5+.03*i:.2f}\n")
            desc=(f"Bombardment damage: −{50+3*i}%.",f"Урон от бомбардировки: −{50+3*i}%.")
        else:
            assert n+p,kind
        out=re.sub(r"base_buildtime = \S+",f"base_buildtime = {720+120*i}",out)
        out=re.sub(r"\bCOST = \S+",f"COST = {1500*i}",out)
        out=out.replace("@fe_alloy_cost_2",str(3000*i)).replace("@fe_sr_cost_2",str(80*i))
        out=re.sub(r"category = planet_buildings\w*",lambda m:m[0]+f"\n\t\tupkeep = {{ energy = {i*(5 if fallen else 2)} }}",out)
        loc("buildings",key,*(f"{s} {roman(i)}" for s in names),desc)
        link=f"\n    upgrades = {{ building_bl_{kind}_{i+1} }}" if i<N else ""
        emit("buildings","buildings",f'{key} = {out.rstrip()}\n    can_build = no\n    icon = {key}\n    prerequisites = {{ "{req}" }}{link}\n}}')


def building_links():
    # Stellaris stores upgrades on the parent. Preserve its complete vanilla
    # conditions (including queues and scripted costs) and change just that list.
    parents = {"research_lab_3": "lab", "foundry_3": "forge", "resource_silo": "silo",
               "fe_lab_2": "felab", "nano_forge": "feforge", "fe_silo_2": "fesilo"}
    parents.update({v[0]:k for k,v in ECONOMIC.items()})
    parents.update({k:k for k in LINES})
    for source in sorted((GAME/"common/buildings").glob("*.txt")):
        text = source.read_text(encoding="utf-8-sig")
        for name in list(parents):
            match = re.search(rf"(?ms)^building_{name}\s*=\s*\{{.*?^}}", text)
            if not match:
                continue
            block = re.sub(r"(?m)[ \t]*#.*$", "", match.group()[:-1])
            if name=="crystal_plant":
                expanded_chain(name,block.split("=",1)[1].lstrip())
                block=block.replace('"building_crystal_plant_2"','"building_crystal_plant_2"\n\t\tbuilding_bl_crystal_plant_1')
                files["buildings","common/buildings/zz_bl_links.txt"].append(block+"}\n")
                parents.pop(name)
                continue
            if re.search(r"\bupgrades\s*=", block):
                raise ValueError(f"Check new vanilla upgrades: {name}")
            branch = parents.pop(name)
            if branch in LINES:
                expanded_chain(branch,block.split("=",1)[1].lstrip())
            if branch in ECONOMIC:
                economic_chain(branch,block.split("=",1)[1].lstrip())
            files["buildings", "common/buildings/zz_bl_links.txt"].append(
                block.rstrip() + f"\n    upgrades = {{ building_bl_{branch}_1 }}\n}}\n")
    if parents:
        raise ValueError(f"Set STELLARIS_DIR to a 4.6 installation. Missing: {parents}")
    # Keep merchant conversion after upgrading the Fallen Empire market.
    for path in (GAME/"common/scripted_triggers").glob("*.txt"):
        trigger=re.search(r"(?ms)^politician_is_merchant = \{.*?^}",path.read_text(encoding="utf-8-sig"))
        if trigger:
            marker="has_active_building = building_fe_market_2"
            assert marker in trigger[0]
            variants=[f"has_active_building = building_bl_market_{n}" for n in range(1,N+1)]
            files["buildings","common/scripted_triggers/zz_bl_market.txt"].append(
                trigger[0].replace(marker,"\n\t\t".join([marker,*variants]))+"\n")
            break
    else:
        raise ValueError("Missing vanilla merchant trigger")


def advanced_buildings():
    for kind, names, base, category, sets in [
        ("silo", ("Modular silo", "Модульный склад"), "construction_templates", "resource", "generator mining farming urban harvest"),
        ("fesilo", ("Subspace vault", "Подпространственное хранилище"), "fe_silo_2", "resource", "fallen_empire generator mining farming"),
        ("felab", ("Quantum innovation nexus", "Узел квантовых инноваций"), "fe_lab_2", "research", "fallen_empire research physics society engineering"),
        ("feforge", ("Stellar hyperforge", "Звёздная гиперкузница"), "fe_forge_2", "manufacturing", "fallen_empire industrial foundry")]:
        ancient = kind.startswith("fe")
        for i in range(1, N+1):
            req = tech("buildings", kind, i, names, "physics" if kind in ("felab", "fesilo") else "engineering",
                       {"felab":"computing", "fesilo":"field_manipulation"}.get(kind, "industry"), "tech_"+base,
                       extra="is_wilderness_empire = no" + (" NOT = { has_country_flag = cosmogenesis_aborted }" if ancient else ""))
            key = f"building_bl_{kind}_{i}"
            upgrade = f"upgrades = {{ building_bl_{kind}_{i+1} }}" if i < N else ""
            output = ""
            effects = ""
            if kind.endswith("silo"):
                size = 100000*(i+1) if ancient else 10000+8000*i
                effects = f"""country_modifier = {{ country_resource_max_add = {size} {'country_resource_max_minor_artifacts_add = '+str(1000+500*i) if ancient else ''} }}
    triggered_country_modifier = {{ potential = {{ owner? = {{ is_nomadic = yes }} }} situation_nomad_economy_max_progress_add = {5000 if ancient else 1000} }}"""
                if not ancient:
                    effects += """
    triggered_country_modifier = {
        potential = { owner? = { has_valid_civic = civic_machine_obsessional_directive } }
        country_resource_max_consumer_goods_add = 5000
    }"""
                desc = ("Extends empire resource storage.", "Увеличивает вместимость хранилищ империи.")
            else:
                lab = kind == "felab"
                output = "produces = { " + (" ".join(f"{field}_research = {20+10*i}" for field in ("physics","engineering","society")) if lab else f"alloys = {25+15*i}") + " }"
                effects = f"""planet_limit = 1
    inline_script = {{ script = jobs/{"researchers" if lab else "foundry"}_add AMOUNT = {building_jobs(kind,i)} }}"""
                for job in (["physicist","biologist","engineer"] if lab else ["foundry"]):
                    gestalt = "calculator_"+job if lab else "fabricator"
                    effects += f"\n    inline_script = {{ script = jobs/fe_automation JOB = {job} GESTALT_JOB = {gestalt} TIER = specialist_2 }}"
                if not lab:
                    effects += "\n    planet_modifier = { planet_structures_upkeep_mult = -0.05 }"
                partner = "lab" if lab else "forge"
                present = " ".join(f"has_building = building_bl_{partner}_{level}" for level in range(1,N+1))
                resources = ["physics_research","engineering_research","society_research"] if lab else ["alloys"]
                synergy = " ".join(f"planet_jobs_{res}_produces_mult = 0.05" for res in resources)
                effects += f"""
    triggered_planet_modifier = {{
        potential = {{ OR = {{ {present} }} }}
        {synergy}
    }}"""
                desc = (("A Quantum Campus on the same planet adds 5% research from jobs.",
                         "С квантовым кампусом на той же планете: +5% исследований от работ.") if lab else
                        ("A Plasma Foundry on the same planet adds 5% alloys from jobs.",
                         "С плазменным заводом на той же планете: +5% сплавов от работ."))
            rare = {"felab":"exotic_gases","feforge":"sr_living_metal","fesilo":"sr_dark_matter"}.get(kind)
            loc("buildings", key, *(f"{name} {i}" for name in names), desc)
            emit("buildings", "buildings", f"""
{key} = {{
    icon = {key}
    category = {category}
    building_sets = {{ {sets} }}
    can_build = no
    base_buildtime = {360+90*i}
    prerequisites = {{ "{req}" }}
    potential = {{ owner? = {{ is_wilderness_empire = no }} }}
    {upgrade}
    resources = {{
        category = planet_buildings
        cost = {{ alloys = {(3000 if ancient else 300)*i} {rare+' = '+str(80*i) if rare else 'minerals = '+str(1000*i)} }}
        upkeep = {{ energy = {(30 if ancient else 3)*i} {rare+' = '+str(i+1) if rare else ''} }}
        {output}
    }}
    {effects}
}}""")


def monuments():
    source=(GAME/"common/scripted_triggers/07_scripted_triggers_ships.txt").read_text(encoding="utf-8-sig")
    stages="\n".join(f"    is_megastructure_type = bl_yard_{i}" for i in range(1,4))
    rules=[f"bl_is_expeditionary_yard = {{\n  OR = {{\n{stages}\n  }}\n}}"]
    for hull in ("titan","colossus","juggernaut"):
        for kind in ("potential","possible"):
            key=f"{hull}_{kind}_construction"
            block=re.search(rf"(?ms)^{key} = \{{.*?^}}",source)[0]
            block,n=re.subn(r"(?m)^(\t+)is_megastructure_type = mega_shipyard_restored$",
                            r"\g<0>\n\1bl_is_expeditionary_yard = yes",block)
            assert n==1,key
            rules.append(block)
    files["mega","common/scripted_triggers/zz_bl_yards.txt"].append("\n\n".join(rules)+"\n")
    # Base stages retain their vanilla access requirements. Art has two
    # different terminal stages depending on Ancient Relics ownership.
    for kind, title, parent, base, entity, portrait in [
        ("coordination", ("Joint command", "Объединённое командование"), "strategic_coordination_center_3 strategic_coordination_center_restored", "strategic_coordination", "strategic_coordination_center_stage_3", "megastructure_strategic_coordination_center"),
        ("art", ("Gallery of civilizations", "Галерея цивилизаций"), "mega_art_installation_4 mega_art_installation_restored_2", "mega_art", "mega_art_institution_stage_3", "mega_art_installation"),
        ("assembly", ("Galactic congress", "Галактический конгресс"), "interstellar_assembly_4 interstellar_assembly_restored", "interstellar_assembly", "interstellar_assembly_stage_4", "megastructure_interstellar_assembly"),
        ("nexus", ("Research continuum", "Исследовательский континуум"), "think_tank_3 think_tank_4 think_tank_restored", "science_nexus", "thinktank_phase_03", "megastructure_think_tank"),
        ("matter", ("Deep extraction", "Глубинная декомпрессия"), "matter_decompressor_4 matter_decompressor_restored", "matter_decompressor", "matter_decompressor_stage_4", "megastructure_matter_decompressor"),
        ("yard", ("Expeditionary shipyard", "Экспедиционная мегаверфь"), "mega_shipyard_3 mega_shipyard_restored", "mega_shipyard", "mega_shipyard_01_stage_3", "megastructure_mega_shipyard")]:
        for i in range(1,4):
            produces, bonus, station = "", "", ""
            if kind == "coordination":
                bonus = f"country_naval_cap_add = {300+150*i} country_starbase_capacity_add = {6+2*i} starbase_defense_platform_capacity_add = {12+4*i} ship_speed_mult = {0.15+.05*i:.2f}"
            elif kind == "assembly":
                bonus = f"diplo_weight_mult = {0.4+.15*i:.2f} empire_size_mult = {-0.1-.02*i:.2f} envoys_add = {2+i}"
                station = "station_modifier = { ideological_push_mult = 0.4 }"
            elif kind == "art":
                bonus = f"planet_amenities_mult = {0.2+.05*i:.2f} planetary_ascension_cost_mult = {-0.2-.03*i:.2f}"
                produces = f"unity = {400+200*i}"
                station = "station_modifier = { ideological_push_mult = 0.4 }"
            elif kind == "nexus":
                bonus = f"all_technology_research_speed = {0.15+.05*i:.2f}"
                produces = " ".join(f"{area}_research = {350+150*i}" for area in ("engineering","physics","society"))
                station = "station_modifier = { ideological_push_mult = 0.15 }"
            elif kind == "matter":
                produces = f"minerals = {2000+1000*i}"
            else:
                bonus = f"starbase_shipyard_build_speed_mult = {1+.25*i}"
                station = f"station_modifier = {{ starbase_shipyard_capacity_add = {20+10*i} }} ship_modifier = {{ ship_starting_experience_add = {100+25*i} }}"
            key = f"bl_{kind}_{i}"
            loc("mega", key, *(f"{name} {i}" for name in title))
            loc("mega", key+"_DESC", f"{title[0]}: expansion phase {i}.", f"{title[1]}: этап расширения {i}.")
            pos = (0,-20) if kind == "nexus" else (-20,-20) if kind == "matter" else (-27,-27)
            source = parent if i == 1 else f"bl_{kind}_{i-1}"
            if kind == "art" and i == 2:
                source += " bl_gallery_1"
            emit("mega","megastructures",f"""
{key} = {{
    entity = "{entity}_entity"
    construction_entity = "{entity}_entity"
    portrait = "GFX_{portrait}_background"
    place_entity_on_planet_plane = no
    entity_offset = {{ x = {pos[0]} y = {pos[1]} }}
    build_time = {2400+600*i}
    upgrade_from = {{ {source} }}
    prerequisites = {{ "tech_{base}" "tech_bl_mega_{i}" }}
    show_prereqs = yes
    resources = {{
        category = megastructures
        cost = {{ alloys = {15000+5000*i} unity = {5000*i} }}
        upkeep = {{ energy = {90+30*i} }}
        {f'produces = {{ {produces} }}' if produces else ''}
    }}
    {f'country_modifier = {{ {bonus} }}' if bonus else ''}
    {station}
}}""")
            if kind == "art" and i == 1:
                # Preserve the artifact-paid vanilla fourth stage with Ancient Relics.
                loc("mega", "bl_gallery_1", *strings["mega"][key])
                loc("mega", "bl_gallery_1_DESC", *strings["mega"][key+"_DESC"])
                stage = files["mega","common/megastructures/bl_mega.txt"][-1]
                emit("mega","megastructures",stage.replace(key+" = {", "bl_gallery_1 = {\n    potential = { has_ancrel = no }")
                     .replace(parent, "mega_art_installation_3 mega_art_installation_restored"))


def administration():
    mod = "administration"
    for key, names, area, category, prerequisite, effects in [
        ("sectors", ("Distributed government","Распределённое управление"), "society", "statecraft",
         "tech_galactic_administration", "empire_size_colonies_mult = -0.02"),
        ("records", ("Automated bureaucracy","Автоматизированная бюрократия"), "physics", "computing",
         "tech_administrative_ai", "empire_size_pops_mult = -0.02"),
        ("logistics", ("Spatial logistics","Пространственная логистика"), "engineering", "industry",
         "tech_construction_templates", "empire_size_systems_mult = -0.02 empire_size_districts_mult = -0.02")]:
        tech(mod,key,1,names,area,category,prerequisite,effects,repeat=True)
    req = tech(mod,"hub",1,("Galactic coordination hub","Галактический координационный узел"),
               "society","statecraft","tech_galactic_administration",
               extra="has_technology = tech_mega_engineering")
    loc(mod,"bl_hub_unique","Only one hub may be commissioned per empire.",
        "Каждая империя может заложить только один узел.")
    stages = [
        ("Construction site","Строительная площадка"),
        ("Central registry","Центральный реестр"),
        ("Sector exchange","Связь с секторами"),
        ("Administrative network","Административная сеть"),
        ("Interstellar council","Межзвёздный совет"),
        ("Galactic coordination hub","Галактический координационный узел")]
    for i,(en,ru) in enumerate(stages):
        key = f"bl_hub_{i}"
        loc(mod,key, *stages[-1] if i in (0,5) else (f"Galactic coordination hub — {en}",f"Галактический координационный узел — {ru}"))
        loc(mod,key+"_DESC", "Coordinates public services across star systems. Reduces empire size penalties.",
            "Координирует работу ведомств звёздных систем. Снижает штрафы от размера империи.")
        if not i:
            loc(mod,key+"_MEGASTRUCTURE_DETAILS", "Five stages reduce empire size penalties by up to 50%.",
                "Пять этапов строительства снижают штрафы от размера империи до 50%.")
        model = f"interstellar_assembly_stage_{min(i,4)}_entity" if i else "construction_platform_entity"
        rules = f"""upgrade_from = {{ bl_hub_{i-1} }}
    country_modifier = {{ empire_size_penalty_mult = {-i/10:.2f} }}""" if i else f"""
    potential = {{ NOT = {{ has_global_flag = bl_off_administration }} }}
    possible = {{
        exists = starbase
        is_inside_border = from
        has_no_non_gate_megastructure = yes
        custom_tooltip = {{
            fail_text = bl_hub_unique
            from = {{
                NOT = {{ has_country_flag = bl_hub_completed_site }}
                NOT = {{
                    any_owned_megastructure = {{
                        OR = {{ {" ".join(f"is_megastructure_type = bl_hub_{j}" for j in range(6))} }}
                        solar_system = {{ NOT = {{ is_same_value = prevprevprev }} }}
                    }}
                }}
            }}
        }}
    }}
    placement_rules = {{
        planet_possible = {{
            is_surveyed = {{ who = prev.from status = yes }}
            colonizable_planet = no
            has_anomaly = no
            is_asteroid = no
            is_moon = no
            is_star = no
            is_ringworld = no
            is_astral_scar = no
            NOT = {{ has_planet_flag = megastructure }}
        }}
    }}
    on_build_complete = {{ from = {{ set_country_flag = bl_hub_completed_site }} }}
    ai_weight = {{ factor = 5 }}"""
        emit(mod,"megastructures",f"""
{key} = {{
    entity = "{model}"
    construction_entity = "{model}"
    portrait = "GFX_megastructure_interstellar_assembly_background"
    place_entity_on_planet_plane = no
    entity_offset = {{ x = -27 y = -27 }}
    build_time = {1800+360*i}
    prerequisites = {{ "{req}" }}
    show_prereqs = yes
    resources = {{
        category = megastructures
        cost = {{ alloys = {5000+5000*i} unity = {2500+2500*i} }}
        upkeep = {{ energy = {10+30*i} }}
    }}
    {rules}
}}""")


def sprites():
    for mod, entries in strings.items():
        def sprite(name, path):
            files[mod, f"interface/bl_{mod}.gfx"].append(
                f'    spriteType = {{ name = "GFX_{name}" texturefile = "gfx/interface/icons/{path}.dds" }}')
        if mod=="administration":
            sprite("bl_hub_0_build_icon","technologies/tech_interstellar_assembly")
        if mod in ("mega","administration"):
            for key in entries:
                if key.endswith("_DESC"):
                    sprite(key[:-5]+"_outliner_icon", "megastructures/"+MEGAS[key.split("_")[1]])
        for name in sorted(set(re.findall(r'GFX_(ship_part_bl_\w+)', "\n".join(files.get((mod, f"common/component_templates/bl_{mod}.txt"), []))))):
            sprite(name,"ship_parts/"+name)
    for (_, path), data in files.items():
        if path.endswith(".gfx"):
            data.insert(0,"spriteTypes = {")
            data.append("}\n")


def leaders():
    for sprite,frames in (("leader_skill",51),("text_leader_skill",51),("outliner_leader_level",50)):
        files["leaders","interface/zz_bl_levels.gfx"].append(
            f'    spriteType = {{ name = "GFX_{sprite}" texturefile = "gfx/interface/bl_levels_{frames}.dds" noOfFrames = {frames} }}')
    emit("leaders","defines",leader_defines(20))
    for branch,en,ru,bonus,repeat in [
        ("cadres","Senior appointments","Высшие назначения","country_scientist_cap_add = 1 country_official_cap_add = 1 country_commander_cap_add = 1",True),
        ("mentors","Council mentorship","Наставничество совета","councilor_skill_add = 1 council_agenda_progress_speed = 0.1",False),
        ("longevity","Regenerative therapy","Регенеративная терапия","leader_lifespan_add = 5",True),
        ("training","Individual training","Индивидуальная подготовка","leader_trait_selection_options_add = 1",False)]:
        tech("leaders",branch,1,(en,ru),"society","statecraft","tech_galactic_administration",bonus,repeat)
    for name,en,ru,role,icon,modifier in [
        ("screen","Screen commander","Командир прикрытия","commander","trickster",
         "fleet_modifier = { ship_tracking_add = 5 ship_armor_mult = 0.05 }"),
        ("production","Industrial organizer","Организатор производства","official","intellectual",
         "planet_modifier = { planet_jobs_alloys_produces_mult = 0.08 planet_jobs_consumer_goods_produces_mult = 0.08 }"),
        ("theorist","Field theorist","Теоретик полевых исследований","scientist","spark_of_genius",
         "planet_modifier = { planet_jobs_physics_research_produces_mult = 0.15 planet_jobs_engineering_research_produces_mult = 0.05 }"),
        ("rigid","Rigid methods","Негибкие методы","leader","stubborn",
         "self_modifier = { species_leader_exp_gain = -0.10 }")]:
        negative=role=="leader"
        classes="commander scientist official" if negative else role
        trait="leader_trait_bl_"+name
        loc("leaders",trait,en,ru,("Advanced training: "+en+".","Углублённая подготовка: "+ru.lower()+"."))
        style="leader_trait_type = negative" if negative else "initial = no"
        template="trait/icon_negative" if negative else "trait/icon CLASS = "+role+" RARITY = common"
        emit("leaders","traits",f"""
{trait} = {{
    {style}
    inline_script = {{ script = {template} ICON = "GFX_leader_trait_{icon}" COUNCIL = no TIER = 1 }}
    leader_class = {{ {classes} }}
    leader_potential_add = {{
        owner? = {{ has_technology = tech_bl_training_1 }}
    }}
    {modifier}
    selectable_weight = {10 if negative else 25}
}}""")


def rings():
    # New infrastructure uses the existing ring, so vanilla orbital checks still work.
    for branch,en,ru,icon,effect in [
        ("habitat","Habitat belt","Жилой пояс","orbitalring_module_habitation","planet_modifier = { planet_max_districts_add = 3 }"),
        ("yard","Orbital drydock","Орбитальный док","starbase_shipyard","station_modifier = { starbase_shipyard_capacity_add = 2 starbase_shipyard_build_speed_mult = 0.25 }"),
        ("science","Orbital institute","Орбитальный институт","orbitalring_embassy_complex","planet_modifier = { planet_jobs_physics_research_produces_mult = 0.15 planet_jobs_society_research_produces_mult = 0.15 planet_jobs_engineering_research_produces_mult = 0.15 }"),
        ("industry","Orbital factories","Орбитальные фабрики","orbitalring_mineral_hub","planet_modifier = { planet_jobs_alloys_produces_mult = 0.15 planet_jobs_consumer_goods_produces_mult = 0.15 }"),
        ("defense","Orbital bastion","Орбитальный бастион","starbase_aura_emitter","station_modifier = { starbase_defense_platform_capacity_add = 12 ship_hull_mult = 0.5 ship_armor_mult = 0.5 }")]:
        name="bl_ring_"+branch
        req=tech("rings","ring_"+branch,1,(en,ru),"engineering","voidcraft","tech_orbital_ring_tier_1",
                 extra="has_overlord_dlc = yes is_nomadic = no has_technology = tech_starbase_5")
        loc("rings","sm_"+name,en,ru,("Requires a tier III orbital ring."+(" Requires a shipyard module." if branch=="yard" else ""),
            "Требуется орбитальное кольцо III уровня."+(" Требуется модуль верфи." if branch=="yard" else "")))
        yard="has_starbase_module = orbital_ring_shipyard" if branch=="yard" else ""
        emit("rings","starbase_buildings",f"""
{name} = {{
    icon = "GFX_{icon}"
    construction_days = 720
    starbase_type = orbital_ring
    category = sm_colony_cat
    potential = {{
        is_orbital_ring = yes
        has_starbase_size = orbital_ring_tier_3
        owner? = {{ has_technology = {req} }}
        {yard}
    }}
    show_in_tech = "{req}"
    {effect}
    resources = {{
        category = starbase_buildings
        cost = {{ alloys = 1500 rare_crystals = 100 }}
        upkeep = {{ energy = 10 rare_crystals = 1 }}
    }}
    ai_weight = {{ weight = 20 }}
}}""")


def traditions():
    emit("traditions","defines","NGameplay = { TRADITION_CATEGORIES_MAX = 11 ASCENSION_PERKS_SLOTS = 13 }")
    tech("traditions","heritage",1,("Cultural synthesis","Синтез культур"),"society","statecraft",
         "tech_ascension_theory","ascension_perks_add = 1")
    ui=(GAME/"interface/topbar_traditions_view.gui").read_text(encoding="utf-8-sig")
    # The game anchors perks to the panel, not to its nested tradition_box.
    positions=[(8+53*col,44+62*row) for row in range(2) for col in range(5)]
    positions.extend((61+53*col,168) for col in range(3))
    slots="\n".join(f'\tpositionType = {{ name = "ap_{i}" position = {{ x = {x} y = {y} }} }}' for i,(x,y) in enumerate(positions))
    ui,n=re.subn(r'(?ms)^\tpositionType = \{ name = "ap_0".*?^\tpositionType = \{ name = "ap_7"[^\n]*',slots,ui)
    assert n==1
    ui=ui.replace('name = "traditions_window"','''name = "traditions_window"
            verticalScrollbar = "right_vertical_slider"
            background = { name = "bl_scroll_bg" quadTextureSprite = "GFX_tiled_window_transparent" }''',1)
    ui=ui.replace("width = 1250 height = 525","width = 1250 height = 865",1).replace("x = 953 y = @entries_row2_y","x = 953 y = 595",1)
    files["traditions","interface/topbar_traditions_view.gui"].append(ui)


def sections():
    # Additional weapons share firing points without drawing overlapping turrets.
    extras={
        "cruisers":("2P","invisible_point_defence_turret",("medium_gun_01",)*2),
        "battleships":("1L","invisible_large_turret",("large_gun_01",)),
        "cosmogenesis_escort":("2G","invisible_missile_turret",("medium_gun_01","medium_gun_02")),
        "cosmogenesis_battlecruiser":("2H","large_strike_craft",("medium_gun_03","medium_gun_04")),
        "cosmogenesis_FE_titan":("1X","invisible_extra_large_fixed",("root",)),
    }
    for source,section,base,en,ru in [
        ("cruiser","CRUISER_STERN_M1","cruisers","Support stern","Корма поддержки"),
        ("battleship","BATTLESHIP_STERN_L1","battleships","Siege stern","Осадная корма"),
        ("cosmo_crisis","COSMO_CRISIS_DESTROYER_1L4S4P","cosmogenesis_escort","Riddle screen","Заградительная «Загадка»"),
        ("cosmo_crisis","COSMO_CRISIS_BATTLECRUISER_2H1X2L4M","cosmogenesis_battlecruiser","Enigma vanguard","Авангард «Энигма»"),
        ("cosmo_crisis","COSMO_CRISIS_TITAN_1T8L4M4H","cosmogenesis_FE_titan","Paradox flagship","Флагман «Парадокс»")]:
        text=(GAME/f"common/section_templates/{source}.txt").read_text(encoding="utf-8-sig")
        body=next(s for s in re.findall(r"(?ms)^ship_section_template = \{.*?^}",text) if f'"{section}"' in s)
        body=re.sub(r"(?m)[ \t]*#.*$","",body)
        name="BL_"+section
        req=tech("sections","section_"+base,1,(en,ru),"engineering","voidcraft","tech_"+base)
        label,template,points=extras[base]
        loc("sections",name,f"BL · {en} +{label}",f"BL · {ru} +{label}")
        strings["sections"][req+"_desc"]=(f"{en}: +{label}, +1 auxiliary slot. Section alloy cost +25%.",
                                         f"{ru}: +{label}, +1 вспомогательная ячейка. Цена секции в сплавах +25%.")
        extra="".join(f'''\tcomponent_slot = {{
\t\tname = "BL_{label[-1]}_{idx:02}"
\t\ttemplate = "{template}"
\t\tlocatorname = "{point}"
\t}}
''' for idx,point in enumerate(points,1))
        body=body.replace("\taux_utility_slots =",extra+"\n\taux_utility_slots =")
        assert "prerequisites" not in body
        body=body.replace(f'"{section}"',f'"{name}"\n\tprerequisites = {{ "{req}" }}')
        body=body.replace("@section_cost",{"cruiser":"240","battleship":"640"}.get(source,"0"))
        for field,factor,add in [("alloys",1.25,0),("aux_utility_slots",1,1)]:
            body,n=re.subn(rf"{field} = (\d+)",lambda m:f"{field} = {int(int(m[1])*factor)+add}",body)
            assert n==1,section
        emit("sections","section_templates",body)


def generate():
    files.clear()
    strings.clear()
    settings()
    planets()
    economy()
    ships()
    computers()
    building_links()
    advanced_buildings()
    monuments()
    administration()
    leaders()
    rings()
    traditions()
    sections()
    sprites()
    for mod, entries in strings.items():
        for idx, lang in enumerate(("english", "russian")):
            lines = [f"\ufeffl_{lang}:"]
            lines.extend(f' {k}:0 "{v[idx]}"' for k, v in entries.items())
            files[mod, f"localisation/{lang}/bl_{mod}_l_{lang}.yml"] = ["\n".join(lines) + "\n"]
    for (mod, path), blocks in files.items():
        text="\n".join(blocks)
        if (mod=="buildings" and path.startswith("common/")) or mod in ("rings","leaders","traditions","sections"):
            text=re.sub(r"(?m)[ \t]+$", "", text)
        yield ROOT / "mods" / f"bl_{mod}" / path, text


if __name__ == "__main__":
    for path, text in generate():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
