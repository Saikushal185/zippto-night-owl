"""Local question answering over verified aggregates. No user-supplied code or SQL."""
from dataclasses import dataclass
from pathlib import Path
import re

from dashboard.metrics import METRICS, ratios, fmt, rupees, week_label

REPORTS = Path(__file__).resolve().parents[1] / "reports"
REPO = "https://github.com/Saikushal185/zippto-night-owl/blob/main/"
DIMENSIONS = ("City", "Hour band", "Week", "Group")
ARMS = {"control": "Control", "free_delivery": "Free delivery", "All": "Both groups"}
HELP = ("Try one measure such as orders, GMV, AOV, margin per order, total contribution, "
        "repeat rate, buyers or on-time rate. Compare cities, weeks 1–8, day vs night "
        "or free delivery vs control, one comparison at a time. For the full study, "
        "ask Q1–Q12, experiment results, daytime spillover or the forecast.")


@dataclass(frozen=True)
class Query:
    metric: str
    scope: tuple
    axis: int | None = None
    members: tuple = ()
    low_first: bool = False


@dataclass(frozen=True)
class Reply:
    text: str
    source: str = ""
    query: Query | None = None


def normalize(prompt):
    return " ".join(re.findall(r"\w+", prompt.lower().replace("_", " ")))


def report_answers():
    """Index the same answer table, SQL links and summaries the reviewers see."""
    answers = {}
    content = (REPORTS / "03-answers.md").read_text(encoding="utf-8")
    titles = dict(re.findall(r"^### (Q\d+)\n\n(.+)$", content, re.M))
    for row in content.splitlines():
        if not row.startswith("| [Q"):
            continue
        link, period, result, basis, _ = row.strip("| ").split(" | ")
        key = link.split("]")[0][1:]
        title = titles[key].replace("**", "")
        result = result.replace("<br>", "  \n")
        basis = basis.replace("<br>", "  \n")
        reply = Reply(f"**{key} · {title}**\n\n{result}\n\n{basis}",
                      f"Full study · {period} · Dashboard filters ignored · "
                      f"[Answer table]({REPO}reports/03-answers.md#{key.lower()}) · "
                      f"[SQL]({REPO}sql/q{int(key[1:]):02}.sql)")
        answers[key.lower()] = answers[normalize(title)] = reply

    def add(label, path, paragraphs):
        doc = (REPORTS / path).read_text(encoding="utf-8").split("\n\n")
        body = "\n\n".join(next(p for p in doc if p.startswith(prefix)) for prefix in paragraphs)
        body = body.replace("](../sql/", f"]({REPO}sql/")
        answers[label] = Reply(body, f"Full study · Dashboard filters ignored · [Read the analysis]({REPO}reports/{path})")

    add("economics", "02-economics.md", ["From 28 September", "| Component", "The [SQL]", "Every enabled store"])
    add("sensitivity", "02-economics.md", ["All four cities", "| City | Before refunds", "The first three"])
    add("balance", "04-experiment.md", ["There is no clear evidence", "| Before launch", "Pre-launch measures"])
    add("habit", "04-experiment.md", ["The weekly effect", "The last row compares"])
    add("experiment", "04-experiment.md",
        ["**The waiver", "Relative order lift", "| Night outcome", "The weekly effect"])
    add("daytime", "10-daytime.md", ["**There is", "**The waiver"])
    add("forecast", "11-forecast.md", ["**The forecast", "This is a forecast", "| Week in"])
    return answers


# Match complete questions before parsing dynamic filters. No city or week
# qualifiers are silently dropped from a request for study-wide evidence.
TOPICS = {
    "q1": r"(?:how many )?(?:delivered )?orders (?:after cleaning|(?:across |in )?(?:all )?16 weeks)",
    "q2": r"(?:rank cities by |what is the )?net gmv(?: by city)?(?: since launch)?",
    "q3": r"(?:what is the )?night order share|(?:what )?(?:share|percent|percentage) of (?:orders|deliveries)(?: since launch)? (?:were|are) (?:at )?night(?: orders)?",
    "q9": r"(?:what (?:is|was) the )?(?:night and day )?refund rates?(?: by (?:hour )?band)?",
    "q10": r"(?:how many )?duplicate(?: order)?s?(?: rows)?(?: did (?:we|you) remove| removed)?",
    "q11": r"(?:how many )?(?:raw )?(?:utc (?:rows|timestamps)|rows (?:are |were )?in utc)",
    "q12": r"(?:what (?:is|was) the )?(?:night )?orders per assigned (?:user|customer)(?: by group)?",
    "economics": r"(?:unit economics|(?:contribution|margin|cost) (?:bridge|breakdown)|how (?:is|was) margin calculated)",
    "sensitivity": r"(?:refund (?:assumptions?|sensitivity)|what if (?:we|zippto) (?:pay|pays|cover|covers) all refunds)",
    "balance": r"(?:randomi[sz]ation(?: check)?|was (?:the )?(?:experiment|assignment) balanced|sample ratio mismatch)",
    "habit": r"(?:habit|did (?:night delivery|nights|the waiver|free delivery) (?:build|create) a habit|has a habit formed)",
    "experiment": (
        r"(?:summarize (?:the )?)?experiment(?: results| readout)?"
        r"|(?:did|does) (?:free delivery|the (?:fee )?waiver) (?:work|help|pay off|increase (?:orders|conversion))"
        r"|(?:what (?:is|was) the )?(?:(?:free delivery|experiment|waiver|order) )?"
        r"(?:lift(?: in night orders)?|effect|conversion|novelty effect)"
        r"|was (?:the )?(?:lift|effect|experiment) significant|did the lift fade"
        r"|(?:compare )?free delivery (?:vs|versus|and|to) control"
    ),
    "daytime": (
        r"daytime (?:spillover|ordering)"
        r"|do night (?:users|buyers|customers) order more (?:in |during )?(?:the )?day(?:time)?(?: too)?"
    ),
    "forecast": (
        r"(?:what is the |show (?:me )?the )?(?:(?:4|four|next 4) week )?(?:night )?(?:demand )?forecast"
        r"|forecast (?:night )?(?:demand|orders)(?: for (?:the )?next (?:4|four) weeks)?"
    ),
}

# Consume longer names first so "average order value" is one metric.
MEASURES = {
    "AOV": r"aov|gmv per order|(?:average|avg) (?:order|basket) (?:value|size)",
    "Repeat rate": r"repeat(?: purchase| buyer)?s?(?: rate| percentage)?",
    "On time": r"on ?time(?: delivery)?(?: rate| percentage)?|within promise",
    "GMV": r"gmv|gross merchandise value",
    "Total contribution": (
        r"total (?:contribution(?: margin)?|cm|margin|loss(?:es)?|profit)"
        r"|(?:contribution|margin|loss|profit) in total"
    ),
    "Margin / order": (
        r"(?:contribution(?: margin)?|margin|cm|profit(?:ability|able)?|loss(?:es)?"
        r"|loses?|losing|lost|earn(?:ed)?|make|burn(?:ing)?)(?: (?:money|cash))?"
        r"(?: the most)?(?: per (?:order|delivery))?"
    ),
    "Buyers": r"(?:distinct |unique )?(?:customers|buyers|users)",
    "Orders": r"(?:delivered )?orders?|deliveries|volume|demand",
}
FILLER = set("""a about across all also am and are as at be between both by can
change changed compare compared comparison did do does each for from give go had has have how i
in is it its launch like look many me more most much my of on or our over please rank ranked
rate s see show since so than the their then there these they this to trend us value versus vs was
we were what which who why with would you your highest lowest best worst least negative biggest
smallest fewest top bottom sort down break breakdown perform performed get got tell that same
only total number count during now instead money cash deliver delivered""".split())


def parse(question, selection, cities, weeks, previous):
    """Resolve a fresh metric from dashboard filters or refine the last query."""
    remaining = re.sub(r"\bper (city|week|group|band)\b", r"by \1", question)

    def take(pattern):
        nonlocal remaining
        regex = rf"\b(?:{pattern})\b"
        hits = re.findall(regex, remaining)
        remaining = " ".join(re.sub(regex, " ", remaining).split())
        return hits

    options = (
        {**{c.lower(): c for c in cities}, "bangalore": "Bengaluru", "gurgaon": "Gurugram", "all cities": "All"},
        {"night": "Night", "nights": "Night", "nighttime": "Night", "day": "Day", "daytime": "Day", "all hours": "All"},
        {**{k: w for i, w in enumerate(weeks, 1) for k in (f"week {i}", f"w{i}")},
         "last week": weeks[-1], "first week": weeks[0], "all weeks": "All", "since launch": "All"},
        {"both groups": "All", "free delivery": "free_delivery", "free": "free_delivery",
         "treatment": "free_delivery", "control": "control", "paid": "control"},
    )
    selected = []
    for choices in options:
        hits = take("|".join(choices))
        selected.append(tuple(dict.fromkeys(choices[h] for h in hits)))

    dimensions = (r"cities|city", r"(?:hour )?bands?", r"weekly|weeks|week|trend|over time",
                  r"(?:assigned |experiment )?(?:groups?|arms?)")
    axes = [i for i, pattern in enumerate(dimensions) if take(pattern) and not selected[i]]
    axes += [i for i, labels in enumerate(selected) if len(labels) > 1]
    if len(axes) > 1 or any("All" in labels and len(labels) > 1 for labels in selected):
        raise ValueError("Please compare one dimension at a time, for example “Night AOV by city in week 3”.")
    # "AOV for night orders" specifies a population, not a second measure.
    remaining = re.sub(
        r"\b(aov|average order value|gmv|repeat rate|on time(?: delivery)?(?: rate)?) "
        r"(?:for|of|on) (?:the )?(?:orders|deliveries)\b", r"\1", remaining
    )
    metrics = [name for name, pattern in MEASURES.items() if take(pattern)]
    if len(metrics) > 1:
        raise ValueError("Please choose one measure at a time. Try “AOV by city” or “Orders by week”.")
    if set(remaining.split()) - FILLER:
        raise ValueError(HELP)
    if not metrics and not (previous and (axes or any(selected))):
        raise ValueError(HELP)
    follow = previous if not metrics or question.startswith(("and ", "what about ", "how about ", "same ")) else None
    scope = list(follow.scope if follow else selection)
    axis = axes[0] if axes else None
    members = ()
    if axis is not None:
        members = selected[axis] or (cities, ("Night", "Day"), weeks, ("control", "free_delivery"))[axis]
        if axis == 2:
            members = sorted(members)
        scope[axis] = "All"
    elif follow and follow.axis is not None and not selected[follow.axis]:
        axis, members = follow.axis, follow.members
    for i, labels in enumerate(selected):
        if len(labels) == 1:
            scope[i] = labels[0]
    low = bool(re.search(r"\b(lowest|worst|least|negative|smallest|fewest|bottom|lose|loses|losing|loss|losses)\b", question))
    metric = metrics[0] if metrics else previous.metric
    if follow and metric == follow.metric and not re.search(r"\b(highest|best|most|top)\b", question):
        low = low or follow.low_first
    return Query(metric, tuple(scope), axis, tuple(members), low)


def label(i, member):
    if i == 2:
        return week_label(member)
    if i == 3:
        return ARMS[member]
    return member if member != "All" else ("All cities", "All hours")[i]


def calculate(metric, row):
    if metric == "Total contribution":
        return row["contribution"], rupees(row["contribution"])
    if metric == "Buyers":
        return row["buyers"], f"{row['buyers']:,}"
    i = METRICS.index(metric)
    value = ratios(row)[i]
    return value, fmt(i, value)


def basis(metric, r):
    n = r["orders"]
    if metric in ("Margin / order", "Total contribution"):
        store = r["fixed_cost"] / n
        pre = (r["contribution"] + r["fixed_cost"]) / n
        return (f"Each order contributed {rupees(pre)} before store costs. "
                f"Allocated store costs were {rupees(store)} per order. "
                f"Total contribution was {rupees(r['contribution'])} on {n:,} deliveries.")
    return {
        "AOV": f"{rupees(r['gmv'])} in original GMV ÷ {n:,} deliveries.",
        "GMV": f"Original merchandise value across {n:,} deliveries, before refunds and discounts.",
        "Orders": f"{r['buyers']:,} distinct buyers. Only cleaned, delivered orders count.",
        "Buyers": f"Distinct customers with at least one of the {n:,} deliveries in this selection.",
        "On time": f"{r['on_time']:,} of {n:,} deliveries met the promised minutes.",
        "Repeat rate": f"{r['repeat_buyers']:,} of {r['buyers']:,} buyers ordered at least twice in this selection.",
    }[metric]


def describe(query, data):
    metric, axis = query.metric, query.axis
    scope = " · ".join(label(i, value) for i, value in enumerate(query.scope) if i != axis)
    rows = []
    for member in query.members or (None,):
        key = list(query.scope)
        if member:
            key[axis] = member
        row = data.get(tuple(key))
        if not row or not row["orders"] or not row["buyers"]:
            return Reply("That selection has no usable deliveries. Try another week or reset the filters.")
        value, shown = calculate(metric, row)
        rows.append((value, shown, label(axis, member) if member else "", row))
    if axis is None:
        _, shown, _, row = rows[0]
        body = f"**{metric} · {shown}**\n\n{basis(metric, row)}"
    else:
        if axis != 2:  # Weeks always run in chronological order.
            rows.sort(key=lambda r: r[0], reverse=not query.low_first)
        extreme = (min if query.low_first else max)(rows, key=lambda r: r[0])
        direction = "Lowest" if query.low_first else "Highest"
        winners = " and ".join(r[2] for r in rows if r[0] == extreme[0])
        name = metric if metric in ("AOV", "GMV") else metric.lower()
        intro = f"{direction} {name} · **{winners}** at **{extreme[1]}**."
        context = "Buyers" if metric in ("Orders", "Repeat rate") else "Orders"
        body = f"{intro}\n\n| {DIMENSIONS[axis]} | {metric} | {context} |\n|---|---:|---:|\n"
        body += "\n".join(f"| {name} | {shown} | {row[context.lower()]:,} |"
                          for _, shown, name, row in rows)
        if metric == "Repeat rate":
            body += "\n\nRepeat means at least two orders within each row’s selection."
    if query.scope[3] != "All" or axis == 3:
        body += "\n\nThese figures describe purchases. Ask “Experiment results” for effects across all assigned users."
    return Reply(body, f"{scope} · [Dashboard SQL]({REPO}sql/05_dashboard.sql)", query)


def answer(prompt, selection, data, reports, previous=None):
    question = normalize(prompt)
    if re.search(r"\b(sql|select|drop|delete|password|email|phone|address|ids?|names?|"
                 r"individual|raw data|credentials|export)\b", question):
        return Reply("I can only show aggregate results and links to reviewed queries. Try “Orders by city”.")
    number = re.fullmatch(r"(?:show |answer |what about )?(?:q|question) *0?([1-9]|1[0-2])", question)
    if number:
        question = "q" + number[1]
    if question in reports:
        return reports[question]
    for key, pattern in TOPICS.items():
        if re.fullmatch(pattern, question):
            return reports.get(key, Reply("Study evidence is unavailable. Check the local reports."))
    cities = sorted({key[0] for key in data} - {"All"})
    weeks = sorted({key[2] for key in data if key[2].startswith("W")})
    if not weeks or not cities:
        return Reply("The dashboard has no usable deliveries.")
    try:
        query = parse(question, selection, cities, weeks, previous)
    except ValueError as error:
        return Reply(str(error))
    return describe(query, data)
