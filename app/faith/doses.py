"""Whether two ways of saying one medicine come to the same dose (HH-677): what a bottle in the home says, beside a line on the list.

A line is read the way a nurse reads it. Strength times tablets is the dose. Volume times concentration is the dose. "Was 5, now 2.5" is 2.5.
A blood pressure to hold for, the most in a day, a refill and a date aren't doses, and they're taken out first, each one by itself, so a
second dose behind one is still read. What only one line says isn't a difference. When two lines can't be compared, that's a difference too:
both are on the page either way, and a look costs less than a dose nobody noticed."""
import re

N = r"(?>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)"          # all of a number or none of it, so 400 never reads as 40
UNITS = dict(mcg=("mass", 1), mg=("mass", 1000), g=("mass", 1e6), units=("units", 1), meq=("meq", 1), ml=("ml", 1)); UNITS["%"] = ("percent", 1)
U = r"(?:mcg|mg|g|units|meq|ml|%)(?![a-z])"
TAKEN, OTHER = r"(?:tab\w*|cap(?:s|let|lets|sule|sules)?|pills?)\b", r"(?:puffs?|inh\w*|sprays?|drops?|gtts?|patch\w*|supp\w*|lozenges?)\b"
WORDS = {w: str(i) for i, w in enumerate("one two three four five six seven eight nine ten".split(), 1)}
SPELLED = [(r"\ba\.?c\.?h\.?s\b", "ac hs"), (r"[\u00b5\u03bc]g|\bug\b|micrograms?", "mcg"), (r"milligrams?", "mg"), (r"\b(?:gm|grams?)\b|(?<=\d)gm\b", "g"), (r"(?<=\d)\s*(?:iu|u)\b|\b(?:iu|units?)\b|(?<=\d)\s*units?\b", " units"), (r"milliequivalents?", "meq"), (r"\bcc\b|(?<=\d)cc\b|milliliters?", "ml"), ("\u00bd", " 1/2 "), (r"[\u2013\u2014]", "-"), (r"percent", "%"),
    (rf"\b({'|'.join(WORDS)})\b", lambda m: WORDS[m[1]]), (r"\b(\d+)\s+(?:and\s+(?:a\s+half|1/2)|1/2)\b", r"\1.5"), (r"(?<![\d./])1/2(?=\s*(?:an?\s+|of\s+an?\s+)?(?:tab|cap|pill))", "0.5"), (r"\bhalf(?:\s+of)?(?:\s+an?)?(?=\s+(?:tab|cap|pill))", "0.5"), (r"(?<=\d)\s*(?:an?|of an?)\s+(?=tab|cap|pill)", " "), (r"\b(?:tsp|teaspoons?)\b", "* 5 ml"), (r"\b(?:tbsp|tablespoons?)\b", "* 15 ml"), (rf"({N})\s*\* (\d+) ml", lambda m: f"{num(m[1]) * int(m[2]):g} ml"), (rf"({N})\s*(?:to|or)\s*({N})(?=\s*(?:mg|mcg|units)\b)", r"\1-\2"), (r"\bs/s\b", "sat/sun"), (r"\bmg per\b", "mg /"), (r"\bmcg per\b", "mcg /"), (r"\bunits per\b", "units /"), (r"\bmeq per\b", "meq /")]
VITAL = r"(?:s?bp|dbp|systolic|diastolic|blood pressure|top number|bottom number|heart rate|(?<!\d)(?<!\d )hr|pulse|(?:blood )?sugars?|bs|bg|glucose|fsbs|cbg|inr|ef|o2|sats?|spo2|a1c|gfr|weight|wt|goal|temp|level)"
THAN = r"(?:[<>=\u2264\u2265]+|less than|greater than|lower than|higher than|more than|under|below|above|over)"
CLOCKS = r"\bat \d{1,2}(?::\d\d)?\s*(?:am|pm)?\b(?! units)(?:\s*(?:,|and|&|,\s*and)\s*(?:at\s*)?\d{1,2}(?::\d\d)?\s*(?:am|pm)\b)*"
WEAR = rf"\b(?:on|off)\s*(?:for\s*)?{N}\s*(?:h\b|hrs?\b|hours?\b)|{N}\s*(?:h\b|hrs?\b|hours?\b)?\s*(?:on|off)\b"
NOISE = [rf"{N}\s*(?:mg/dl|mmhg|bpm|lbs?\b|kg\b|pounds?)", rf"\b{VITAL}\b[^a-z\d.]*(?:(?:is|was|of|goal|range|at|or|today|yesterday|now|this|morning|reading|running|ran|runs|{THAN})[^a-z\d.]*)*{N}(?:\s*(?:-|/|to)\s*{N})?(?!\s*(?:mcg|mg|g|units|meq|ml)\b)(?!\s*{TAKEN})\s*%?", rf"\(?\s*{N}\s*mg\s*(?:of\s*)?(?:elemental|iron)\b[^);,]*\)?", rf"{THAN}\s*{N}(?:\s*/\s*{N})?(?!\s*(?:{U}|{TAKEN}))",
    r"#\s*\d+", r"\b(?:qty|quantity|disp\w*|refills?|rf|rx|ref|ext|lot|ndc|phone|ph|call|room|apt)\b[^a-z\d]*(?:(?:no|left|x)\b[^a-z\d]*)?[\d-]+", r"\b\d+\s*refills?\b", r"\(?\b\d{3}\)?[ -]\d{3}-\d{4}\b|\b\d{3}-\d{4}\b", r"\b\d{1,2}[/-]\d{1,2}[/-](?:20)?\d\d\b(?!\.)(?!\s*(?:mcg|mg|units))", r"\b\d{1,2}/0\d\b", r"\bon \d{1,2}/\d{1,2}\b(?!\s*(?:mcg|mg|units))", r"(?<=glycol) 3350|\bpeg\W?3350", r"\b\d+/\d+\s*left\b", r"\b(?:refilled|filled|fill|opened|dated?|since|exp\w*|until|through|thru|started|last|picked up|bottle from|label from)\s*(?:on\s*)?\d{1,2}[/-]\d{1,2}\b", CLOCKS, r"\b\d{1,2}:\d\d\b", r"\b\d+\s*(?:year|yr)s?\b"]
MOST = [rf"\b(?:max(?:imum)?|nte|not to exceed|(?:do not|don'?t|never) (?:exceed|take more than)|no more than|limit|up to|total)\b[^a-z\d.]*(?:(?:of|is|dose|daily|total|a|per|day|in|24|h|hrs?|hours?)\b[^a-z\d.]*)*{N}\s*(?:{U}|{TAKEN}|{OTHER})?(?:\s*(?:/|per|a|in|every)\s*(?:24\s*h\w*|day|d\b))?", rf"{N}\s*(?:{U}|{TAKEN})\s*(?:(?:/|per|a|in)\s*(?:24\s*h\w*|day|d\b)|daily)?\s*(?:max\w*|total|limit)\b"]
BEFORE = rf"\b(?:was|were|used to (?:be|take)|previously|formerly|old dose|from|instead of|not)\b\W*(?:(?:on|at|taking|the|was)\b\W*)?{N}\s*(?:{U})?(?!\s*/)"
OFTEN = [(r"\bq\.?\s*o\.?d\b|every other day|\bq\s*48\s*h\w*|every 48 h\w*|every 2(?:nd)? days?|\bq\s*2\s*d\w*", .5), (r"every 3(?:rd)? days?|\bq\s*72\s*h\w*|every 72 h\w*|\bq\s*3\s*d\w*", .33), (r"every 7 days|weekly|(?:once|1 time) (?:a|per|every) week|every week|\bq\s*(?:week|wk|7\s*d\w*)|(?<!/)\b1\s*x\s*/?\s*(?:week|wk)", .14), (r"every 2 weeks|every other week|\bq\s*2\s*(?:weeks?|wks?)", .07), (r"monthly|every month|once a month|\bq\s*month|every 30 days", .03),
    (r"\bq\.?i\.?d\b|(?:4\s*x|4 times)\s*(?:/|a|per|every)?\s*(?:day|daily|d\b)|(?:q|every)\s*6\s*h\w*", 4), (r"\bt\.?i\.?d\b|(?:3\s*x|3 times)\s*(?:/|a|per|every)?\s*(?:day|daily|d\b)|(?:q|every)\s*8\s*h\w*", 3), (r"\bb\.?i\.?d\b|twice (?:a day|daily|per day|every day)|(?:2\s*x|2 times)\s*(?:/|a|per|every)?\s*(?:day|daily|d\b)|(?:q|every)\s*12\s*h\w*", 2), (r"(?:q|every)\s*4\s*(?:-|to)\s*6\s*h\w*", 5), (r"(?:q|every)\s*4\s*h\w*", 6), (r"(?:q|every)\s*3\s*h\w*", 8), (r"(?:q|every)\s*2\s*h\w*", 12), (r"(?:5\s*x|5 times)\s*(?:/|a|per)?\s*(?:day|daily)", 5.5),
    (r"once (?:a day|daily|every day|per day)|1\s*x\s*/?\s*(?:a |per )?(?:day|daily)|(?:q|every)\s*24\s*h\w*|\bq\.?d\b|\bq\s*day\b|every day|\bdaily\b|(?<!/)(?<!/ )\ba day\b", 1)]
PARTS = [r"\b(?:q?\s*am|qam|mornings?|breakfast)\b", r"\b(?:noon|lunch|mid-?day)\b", r"\b(?:q?\s*pm|qpm|evenings?|supper|dinner|afternoons?)\b", r"\b(?:q?\s*hs|qhs|bedtime|nightly|nights?)\b"]
MEALS = r"(?<!between )(?<!\d )\b(?:(\d) )?meals\b|\b(?:each|every) meal\b|\bmealtimes?\b|\ba\.?c\b|\bp\.?c\b"
DAYS = [r"\bm(?:on(?:days?)?)?\b", r"\bt(?:ues?(?:days?)?)?\b", r"\bw(?:ed(?:nesdays?)?)?\b", r"\bth(?:u(?:rs?(?:days?)?)?)?\b", r"\bf(?:ri(?:days?)?)?\b", r"\bsa(?:t(?:urdays?)?)?\b", r"\bsu(?:n(?:days?)?)?\b"]
LASTS = dict(sr="sr", xl="xl", cr="cr", la="la", cd="cd", dr="dr", ir="ir", er="long", xr="long")
INSULIN = r"insulin|humulin|novolin|humalog|novolog|lispro|aspart|nph|lantus|glargine|basaglar|levemir|detemir|tresiba|degludec|toujeo|admelog|fiasp"

RANGE = r"(?<![\d./-])([6-9]\d|[1-6]\d\d)\s*(?:-|to)\s*([1-6]\d\d)(?![\d./-])"          # sugars on a sliding scale

def num(s): return float(s.replace(",", ""))
def clean(words):
    w = " " + words.lower().replace("\u2019", "'") + " "
    for a, b in SPELLED: w = re.sub(a, b, w)
    return re.sub(r"\s+", " ", w)

def often(w):
    """How many times a day, for every way it's said. "20 units in the morning and 12 at supper" is twice."""
    got, rest = set(), re.sub(r"\b(?:check|monitor|test|weigh|rinse|brush)\b[^,;.]*", " ", w)
    for rx, n in OFTEN:
        if re.search(rx, rest): got.add(n); rest = re.sub(rx, " ", rest)
    if not got and re.search(r"(?<!at )\bonce\b", rest): got.add(1)
    if not got and (m := re.search(MEALS, rest)) and not any(re.search(p, rest) for p in PARTS[:3]): return {int(m[1] or 3) + bool(re.search(PARTS[3], rest))}          # with meals is three times, and bedtime is one more
    parts = sum(bool(re.search(p, rest)) for p in PARTS); return {parts} if parts > 1 and got <= {1} else got or ({1} if parts else set())

def week(w):
    """{day: dose} when a line names days, the way warfarin is written. Each dose goes with the days said after it, or before it when the line starts with a day."""
    w = re.sub(r"\bmwf\b", "m w f", re.sub(r"\btths?\b", "t th", w)); at = [(m.start(), num(m[1])) for m in re.finditer(rf"(?<![\d./-])({N})(?:\s*mg)?(?![\d/])", w)]; named = lambda s: [i for i, d in enumerate(DAYS) if re.search(d, s)]
    if not at or not named(w) or re.search(r"\b(?:weekly|(?:a|per|every|each|/)\s*(?:week|wk))\b", w) and len(named(w)) < 2: return None          # once a week, on Sunday
    lead = bool(named(w[:at[0][0]])); cuts = [0, *[a for a, _ in at[1:]], len(w)] if not lead else None; out, rest = {}, None
    for k, (a, n) in enumerate(at):
        s = w[a:at[k + 1][0] if k + 1 < len(at) else len(w)] if not lead else w[at[k - 1][0] if k else 0:a]; L = named(re.sub(rf"^{N}\s*(?:mg|tabs?)?", " ", s))
        if L: out.update({d: n for d in L})
        else: rest = n if rest is None else rest
    return {d: out.get(d, rest) for d in range(7)}

def read(words):
    """One line: {dose: {family: {(amount, the number as written)}}, pairs, count, often, lasts, mix, strength, week, scale, days}."""
    w = clean(words); sweet = bool(re.search(INSULIN, w)); r = dict(mix=set(), strength=set(), scale=set())
    if sweet:
        r["mix"] = {m[1] + "/" + m[2] for m in re.finditer(r"\b(70|75|50)\s*[/-]\s*(30|25|50)\b", w)}; w = re.sub(r"\b(70|75|50)\s*[/-]\s*(30|25|50)\b", " ", w)
        r["mix"] = r["mix"] or {m[1] or m[2][0] for m in re.finditer(r"\b(?:humulin|novolin)\W*(n|r)\b|\b(nph|regular)\b", w)}
        steps = [(m.start(), m[1], m[2]) for m in re.finditer(RANGE, w)]; gives = [(m.start(), num(m[1])) for m in re.finditer(rf"({N})\s*units", re.sub(RANGE, lambda m: " " * len(m[0]), w))]
        r["scale"] = {(a, b, u) for (_, a, b), (_, u) in zip(steps, gives)} if len(steps) == len(gives) else {(a, b, None) for _, a, b in steps}; w = re.sub(RANGE, " ", w)
        r["strength"] = {m[1] or m[2] for m in re.finditer(r"\bu\s*-?\s*(100|200|300|500)\b|\b(100|200|300|500)\s*units\s*/\s*(?:1\s*)?ml", w)}; w = re.sub(r"\bu\s*-?\s*(100|200|300|500)\b|\b(100|200|300|500)\s*units\s*/\s*(?:1\s*)?ml", " ", w)
    if re.search(r"\b(?:s?bp|blood pressure)\b", w): w = re.sub(rf"(?<![\d./])(\d{{2,3}})\s*/\s*(\d{{2,3}})(?![\d./])(?!\s*{U})", lambda m: " ; " if 70 <= int(m[1]) <= 260 and 40 <= int(m[2]) <= 140 and int(m[2]) < int(m[1]) < 2.6 * int(m[2]) else m[0], w)
    r["wear"] = {tuple(sorted((re.search(r"on|off", m[0])[0], num(re.search(N, m[0])[0]))  for m in re.finditer(WEAR, w)))} - {()} if re.search(r"\boff\b", w) else set(); w = re.sub(WEAR, " ; ", w) if r["wear"] else w
    clocks = sum(len(re.findall(r"\d{1,2}(?::\d\d)?\s*(?:am|pm)\b", m[0])) for m in re.finditer(CLOCKS, w))
    for rx in NOISE: w = re.sub(rx, " ; ", w)
    for rx in MOST: w = re.sub(rx, " ; ", w)
    since = re.search(r"\b(?:was|used to|previously|formerly)\b.*?\b(?:now|currently)\b", w); r["often"] = since and often(w[since.end():]) or often(w) or ({clocks} if clocks else set())
    kept = re.sub(BEFORE, " ; ", w); w = kept if re.search(rf"(?:{N})\s*{U}|\b(?:now|to)\s+{N}", kept) else w
    r["days"] = {int(m[1]) for m in re.finditer(r"(?:\bx|\bfor)\s*(\d+)\s*(?:days?\b|d\b)", w)}; w = re.sub(r"(?:\bx|\bfor)\s*\d+\s*(?:days?\b|d\b|weeks?\b|wks?\b)", " ", w); r["week"] = week(w)
    near = lambda k: re.search(rf"\b{k}\b(?=[\s,]*\d)|\d\s*(?:{U}\s*)?(?:(?:24\s*h\w*\s*)?{TAKEN}\s*)?{k}\b(?!\s*(?:doc|dr\b|physician|nurse|visit|room|md\b))|\b[a-z]{{4,}} {k}\b(?=\s*$|\s*[,;(])", w)
    r["lasts"] = {v for k, v in LASTS.items() if near(k)} | ({"long"} if re.search(r"\b(?:extended|sustained|controlled)[- ]release|metoprolol succ\w*|\btoprol", w) else set()) | ({"ir"} if re.search(r"immediate[- ]release|metoprolol tart\w*|lopressor", w) else set())
    if "long" in r["lasts"] and len(r["lasts"]) > 1: r["lasts"].discard("long")
    w = re.sub(r"(?<![\d./-])([1-4])\s*-\s*([1-4])(?=\s+(?:every|q|at|prn|as needed|by|po|daily|[btq]id|once|twice)\b)", r"\1-\2 tab", w)          # "Tylenol 325, 1-2 every 6 hours"
    # Two or three medicines in one pill or one puff: 5-325, 160/4.5 mcg, 25 mg/100 mg, 100/62.5/25
    pairs = []
    def pair(m):
        if re.match(rf"\s*(?:{TAKEN}|{OTHER})", w[m.end():]) and num(re.findall(N, m[0])[-1]) <= 10: return m[0]          # 1-2 tabs is how many. 5/325 tabs is what's in it
        pairs.append((tuple(sorted(num(n) for n in re.findall(N, m[0]))), m.start())); return " @ "
    w = re.sub(rf"(?<![\d./-])({N})\s*(?:mg|mcg)?\s*[/-]\s*({N})\s*(?:(?:mg|mcg)?\s*[/-]\s*({N}))?(?!\s*(?:h\b|hr|hour|ml|act|days?\b|weeks?\b|times|x\b))(?:\s*(?:mcg|mg)(?![a-z]))?(?:/(?:act\w*|dose|inh\w*))?(?![\d/])", pair, w); r["pairs"] = {p for p, _ in pairs}
    # The rest, in the order it's written
    thick = next(((num(m[1]) * UNITS[m[2]][1] / num(m[3] or "1"), UNITS[m[2]][0]) for m in re.finditer(rf"({N})\s*(mcg|mg|g|units|meq)\s*/\s*({N})?\s*ml", w)), None); w = re.sub(rf"({N})\s*(mcg|mg|g|units|meq)\s*/\s*({N})?\s*ml", " ", w); r["thick"] = thick and round(thick[0], 6)
    w = re.sub(rf"({N}\s*(?:mcg|mg|units))\s*/\s*(?:\d+\s*)?(?:h\b|hrs?|hours?|act\w*|dose|day|puff|inh\w*|patch)\b\.?", r"\1 ", w)
    dose, count, order, cur, wait, used = {}, set(), [], None, None, False; put = lambda f, n, raw: (dose.setdefault(f, set()).add((round(n, 6), round(raw, 6))), order.append(round(n, 6)))
    w = re.sub(rf"(?<=\s)([12]|0?\.5|1\.5)(?=\s+(?:in (?:the )?|at |with |w/ ?|q ?)?(?:am|pm|morning|evening|night|bedtime|breakfast|supper|dinner|hs)\b)", r"\1 tab", w) if re.search(rf"{N}\s*(?:mg|mcg|g)(?![a-z])", w) else w
    F = lambda u: UNITS[u]
    for m in re.finditer(rf"({N})(?:\s*(?:-|to|or)\s*({N}))?\s*({U}|{TAKEN}|{OTHER})", w):
        ns, u = [num(n) for n in (m[1], m[2]) if n], m[3]
        if re.match(OTHER, u): count.add(tuple(ns)); continue
        if u in UNITS:
            f, by = F(u)
            if f == "ml" and thick: [(put(thick[1], n * thick[0], n * thick[0] / (1000 if thick[1] == "mass" else 1)), put(f, n, n)) for n in ns]; continue
            if f in ("mass", "units", "meq"):
                if cur and not used: [put(cur[0], n * cur[1], n) for n in cur[2]]
                if wait: [put(f, n * by * c, n * c) for n in ns for c in wait]; cur, wait, used = (f, by, ns), None, "all"
                else: cur, used = (f, by, ns), False
            else: [put(f, n * by, n) for n in ns]
        elif cur and used != "all": [put(cur[0], n * cur[1] * c, n * c) for n in cur[2] for c in ns]; used = True
        else: wait = ns
    if cur and not used: [put(cur[0], n * cur[1], n) for n in cur[2]]
    r["tabs"] = {tuple(ns) for m in re.finditer(rf"({N})(?:\s*(?:-|to|or)\s*({N}))?\s*{TAKEN}", w) if (ns := [num(n) for n in (m[1], m[2]) if n])}
    # A number nobody put a unit on: right after the name, after "takes" or "now", or right before how often
    bare = re.sub(rf"({N})(?:\s*(?:-|to|or)\s*({N}))?\s*(?:{U}|{TAKEN}|{OTHER})", " ~ ", w); bare = re.sub(r"\bvitamin [a-z]\W?\d+|\bomega\W?\d", " ", bare); no = r"(?!\s*(?:h\b|hrs?\b|hours?|days?\b|d\b|weeks?|wks?|months?|times|x\b|x/|st\b|nd\b|rd\b|th\b|%|/|-\s*\d|:))"; fam = next((f for f in ("mass", "units", "meq") if f in dose), None); by = next((UNITS[u][1] for u in re.findall(rf"{N}\s*({U})", w) if UNITS[u][0] == fam), 1)
    for m in re.finditer(rf"(?:^\s*[a-z][a-z/'() -]*?\s|\b(?:takes?|taking|now|on|to|then|except|and|plus|but|just|only|second|extra|says|gets?|gives?|uses?)\s)({N}){no}|(?<![\d./<>=:-])(?<!q)(?<!every )({N})(?=\s*(?:daily|qd|bid|tid|qid|q\s*d|q?am\b|q?pm\b|q?hs\b|nightly|once|twice|every|at bedtime|at night|in the|on (?:{'|'.join(d[2:] for d in DAYS)})|w/|with|before|[mtwf]\b|mon|tue|wed|thu|fri|sat|sun))", bare):
        n = num(m[1] or m[2]); [put(fam or "bare", n * c * (by if fam else 1), n * c) for c in ({1} if fam else {c for t in r["tabs"] for c in t} or {1})]
    r["dose"], r["count"] = dose, count; r["order"] = order if len(order) > 1 and (r["days"] or re.search(r"\bthen\b", w)) else []; return r

def every(r, other):
    """The week as this line has it. One dose every day is the same dose on all seven, beside a line that names the days."""
    return r["week"] or (dict.fromkeys(range(7), next(iter(r["dose"]["mass"]))[1]) if other["week"] and r["often"] == {1} and len(r["dose"].get("mass", ())) == 1 else None)

def same(a, b):
    """Whether two lines about one medicine come to the same dose, as often. What only one of them says isn't a difference."""
    x, y = read(a), read(b); both = lambda k: x[k] and y[k]; raw = lambda r: {n for f in r["dose"].values() for _, n in f}
    if re.search(r"vitamin d|cholecalciferol|\bd3\b", clean(a) + clean(b)):          # 40 units are 1 microgram, for this one only
        for r in (x, y): r["dose"] = {"mass" if f == "units" else f: {(n / 40, v) if f == "units" else (n, v) for n, v in L} for f, L in r["dose"].items()}
    x["week"], y["week"] = every(x, y), every(y, x)
    if x["order"] and y["order"] and x["order"] != y["order"]: x["order"], y["order"] = [r["order"][1:] if len(r["order"]) > len(o["order"]) else r["order"] for r, o in ((x, y), (y, x))]          # the strength said once, before the steps
    if any(both(k) and x[k] != y[k] for k in ("strength", "scale", "wear", "days", "week", "often", "order")) or x["mix"] != y["mix"]: return False          # a mix on one line only is another insulin
    if both("lasts") and x["lasts"] != y["lasts"] and not ("long" in x["lasts"] | y["lasts"] and "ir" not in x["lasts"] | y["lasts"]): return False
    if both("count") and x["count"] != y["count"]: return False
    if both("pairs") and (x["pairs"] != y["pairs"] or (x["tabs"] or {(1.0,)}) != (y["tabs"] or {(1.0,)})): return False
    p, q = x["dose"], y["dose"]
    if bool(x["pairs"]) != bool(y["pairs"]) and (p if y["pairs"] else q): return {n for t in x["pairs"] | y["pairs"] for n in t} == (raw(x) or raw(y)) and len(x["pairs"] | y["pairs"]) == 1          # "20/12.5" and "20 mg-hydrochlorothiazide 12.5 mg"
    if x["pairs"] or not p or not q: return bool(both("pairs")) or not (x["tabs"] and y["tabs"]) or x["tabs"] == y["tabs"] if not (x["thick"] and y["thick"]) else x["thick"] == y["thick"]
    if "bare" in p or "bare" in q: return raw(x) == raw(y)
    shared = [f for f in p if f in q]; return bool(shared) and all({n for n, _ in p[f]} == {n for n, _ in q[f]} for f in [f for f in shared if f != "ml"] or shared)
