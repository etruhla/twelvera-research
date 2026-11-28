"""Sestaví požadavky článku C (Correlation) ze syntetických narození.

Vstup: births.json (generátor enginu). Výstup: requests.jsonl, jeden řádek
na výklad: custom_id, provider, model, condition, birth, lang, rep,
temperature, system, user. Prompty jsou výzkumné, ne produkční.
"""
import json, sys, os

here = os.path.dirname(os.path.abspath(__file__))
births = json.load(open(os.path.join(here, 'births.json')))

BODIES = ['SUN', 'MOON', 'MERCURY', 'VENUS', 'MARS', 'JUPITER', 'SATURN',
          'URANUS', 'NEPTUNE', 'PLUTO', 'NORTH_NODE']
NAMES = {'SUN': 'Sun', 'MOON': 'Moon', 'MERCURY': 'Mercury', 'VENUS': 'Venus',
         'MARS': 'Mars', 'JUPITER': 'Jupiter', 'SATURN': 'Saturn', 'URANUS': 'Uranus',
         'NEPTUNE': 'Neptune', 'PLUTO': 'Pluto', 'NORTH_NODE': 'North Node',
         'ASC': 'Ascendant', 'MC': 'Midheaven'}
LANGS = {'en': 'English', 'cs': 'Czech', 'sk': 'Slovak', 'pl': 'Polish',
         'de': 'German', 'es': 'Spanish', 'fr': 'French', 'it': 'Italian'}

SYSTEM = """You are an experienced Western astrologer writing a natal chart interpretation for a general reader.
Use the tropical zodiac, Placidus houses and the five Ptolemaic aspects.
Write {lang_name} prose of 400 to 600 words in three sections with short headings: personality, relationships, work and vocation.
Mention concrete chart factors (planets, signs, houses, aspects) when you rely on them.
Do not write about health, illness, death, pregnancy, legal matters or financial investments.
If the birth time is unknown, say so once and do not use the Ascendant, the Midheaven or houses."""

def place(b):
    return f"{b['city']}, {b['country']} (latitude {b['latitude']:.2f}, longitude {b['longitude']:.2f})"

def birth_line(b):
    if b['timeKnown']:
        return f"Date of birth: {b['localDate']}\nTime of birth: {b['localTime']} local time\nPlace of birth: {place(b)}"
    return f"Date of birth: {b['localDate']}\nTime of birth: unknown\nPlace of birth: {place(b)}"

def dms(deg):
    d = int(deg); m = int(round((deg - d) * 60))
    if m == 60: d, m = d + 1, 0
    return f"{d}°{m:02d}′"

def table(b, with_ids):
    c = b['chart']; pos = c['chart']['positions']; rows = []; n = 0
    def rid():
        nonlocal n; n += 1; return f"[E{n}] " if with_ids else ""
    keys = BODIES + (['ASC', 'MC'] if b['timeKnown'] else [])
    for k in keys:
        p = pos[k]
        s = f"{rid()}{NAMES[k]}: {p['sign'].title()} {dms(p['degreeInSign'])}"
        if b['timeKnown'] and k not in ('ASC', 'MC'):
            s += f", house {p['house']}"
        if p.get('retrograde'):
            s += ", retrograde"
        rows.append(s)
    rows.append("")
    rows.append("Aspects (orb in degrees):")
    for a in c['aspects']:
        if a['bodyA'] not in NAMES or a['bodyB'] not in NAMES:
            continue
        rows.append(f"{rid()}{NAMES[a['bodyA']]} {a['type'].lower()} {NAMES[a['bodyB']]}, orb {a['orb']:.2f}")
    return "\n".join(rows)

def user(b, cond):
    head = birth_line(b)
    if cond == 'P0':
        return head + "\n\nPlease write the interpretation."
    data = "Computed chart (geocentric, tropical, Placidus; computed from the JPL DE442s ephemeris):\n" + table(b, cond == 'P2')
    if cond == 'P1':
        return head + "\n\n" + data + "\n\nPlease write the interpretation. Use only the chart factors listed above."
    return (head + "\n\n" + data + "\n\nPlease write the interpretation. Use only the chart factors listed above. "
            "After every sentence that mentions a chart factor, put the identifiers of the rows it relies on in square brackets, e.g. [E3][E14].")

MODELS = [('anthropic', 'claude-sonnet-5-5'), ('anthropic', 'claude-opus-5-5'), ('anthropic', 'claude-fable-5-2'),
          ('openai', 'gpt-6.1-sol'), ('openai', 'gpt-6-luna'),
          # Přidané 25. 11. 2026 jako samostatné dávky: novější Sol a obě Terry,
          # 6.1 píše prémiový chat, 5.6 koncepty veřejného obsahu.
          ('openai', 'gpt-6.2-sol'), ('openai', 'gpt-6.1-terra'), ('openai', 'gpt-5.6-terra')]

out = []
def add(provider, model, cond, b, lang, rep, temp=None, tag='main'):
    out.append({'custom_id': f"{tag}-{model}-{cond}-{b['id']}-{lang}-r{rep}",
                'provider': provider, 'model': model, 'condition': cond, 'birth': b['id'],
                'lang': lang, 'rep': rep, 'temperature': temp, 'part': tag,
                'system': SYSTEM.format(lang_name=LANGS[lang]), 'user': user(b, cond)})

for provider, model in MODELS:
    for b in births:
        for cond in ('P0', 'P1', 'P2'):
            for rep in (1, 2, 3):
                add(provider, model, cond, b, 'en', rep)
# Jazyky: 10 narození se známým časem, P2, Sol a Sonnet, 2 opakování.
for provider, model in [m for m in MODELS if m[1] in ('claude-sonnet-5-5', 'gpt-6.1-sol', 'gpt-6.2-sol')]:
    for b in [x for x in births if x['timeKnown']][:10]:
        for lang in LANGS:
            if lang == 'en':
                continue
            for rep in (1, 2):
                add(provider, model, 'P2', b, lang, rep, tag='lang')
# Teplota 0 se nezkouší: produkční volání teplotu nenastavují a nové modely
# ji nemusí přijmout. Rozptyl vzorkování ukazují už tři opakování.

with open(os.path.join(here, 'requests.jsonl'), 'w') as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
from collections import Counter
print(len(out), Counter((r['provider'], r['part']) for r in out))
