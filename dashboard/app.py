"""Local Streamlit view. Uses only non-identifying aggregates and study reports."""
from datetime import timedelta
from pathlib import Path
import json
import sys

import streamlit as st

# The streamlit CLI adds the script folder, while python -m also adds the project root.
BASE = Path(__file__).resolve().parent
if str(BASE.parent) not in sys.path:
    sys.path.insert(0, str(BASE.parent))

from dashboard.ask import answer, report_answers, HELP, REPO
from dashboard.metrics import METRICS, fmt, ratios, rupees, stamp, week_label

st.set_page_config(page_title="Zippto · Night Owl", layout="wide", page_icon="🌙")
st.html(BASE / "style.css")


@st.cache_data
def load(payload):
    obj = json.loads(payload)
    return {tuple(row[:4]): dict(zip(obj["columns"][4:], row[4:])) for row in obj["rows"]}


def tone(x):
    return "loss" if x<0 else "gain"


def reset():
    for key in ("city","band","week","arm","measure","detail","conversation","study_question"):
        st.session_state.pop(key, None)


extract = BASE / "aggregate.json"
if not extract.exists():
    st.error("No aggregate found. Run python build.py in the project root.")
    st.stop()
data = load(extract.read_bytes())
cities = sorted({k[0] for k in data} - {"All"})
weeks = sorted({k[2] for k in data if k[2].startswith("W")})
metrics = METRICS
st.html("""<div class="mast">
    <h1 class="brand">Zippto Night Owl</h1>
    <div class="date">28 Sep – 22 Nov 2026 IST</div>
</div>""")
for key, value in {"city":"All","band":"Night","week":"All","arm":"All"}.items():
    if key not in st.session_state:
        st.session_state[key] = value
cols = st.columns([1.1,1.1,1.35,1.12,.55],vertical_alignment="bottom")
city = cols[0].selectbox("City", ["All",*cities], index=None, format_func=lambda v: "All cities" if v=="All" else v, key="city",on_change=lambda: st.session_state.pop("detail",None))
band = cols[1].selectbox("Hour band", ["Night","Day","All"], index=None, key="band",
    format_func={"Night":"Night (00–04)","Day":"Day (04–24)","All":"All hours"}.get)
week = cols[2].selectbox("Week", ["All",*weeks], index=None, format_func=week_label, key="week")
arm = cols[3].selectbox("Assigned group",["All","control","free_delivery"],index=None,key="arm",
    format_func={"All":"Both groups","control":"Control","free_delivery":"Free delivery"}.get)
cols[4].button("Reset", on_click=reset, width="stretch")
selection = city,band,week,arm
r = data.get(selection)
if not r or not r["orders"] or not r["buyers"]:
    st.info("No deliveries match these filters. Reset to see all night deliveries.")
    st.stop()

overview, chat, outlook = st.tabs(["Overview", "Ask the Data", "Daytime & forecast"])
with overview:
    values = ratios(r)
    cm = r["contribution"]
    store = r["fixed_cost"]/r["orders"]
    pre = values[3]+store
    direction = "loss" if cm<0 else "surplus"
    title = f"{rupees(abs(cm))} contribution {direction}"
    explain = (f"Average contribution per order was {rupees(pre)} before deducting {rupees(store)} in store costs."
               if store else "Day orders carry no night-store charge.")
    if arm!="All":
        explain += " Group totals exclude nonbuyers. For all assigned users, ask “Did free delivery work?”"
    cards = "".join(f'<div class="tile"><div>{name}</div><b class="{tone(val) if i==3 else ""}">{fmt(i,val)}</b></div>'
                    for i,(name,val) in enumerate(zip(metrics,values)))
    st.html(f"""<div class="banner"><div class="big">{title}</div><div>{explain}</div></div>
    <div class="tiles">{cards}</div>""")

    measure = st.radio("Compare",metrics,index=3,key="measure",horizontal=True,label_visibility="collapsed")
    idx = metrics.index(measure)
    if week=="All":
        periods = weeks
    else:
        periods = ["D"+(stamp(week)+timedelta(days=i)).isoformat() for i in range(7)]


    def chart(name, rows, vertical=False):
        # All bars share a true zero baseline within each panel.
        lo = min([0]+[x for _,x in rows])
        hi = max([0]+[x for _,x in rows])
        span = hi-lo or 1
        zero = -100*lo/span
        bars = []
        for label,x in rows:
            length = abs(x)*100/span
            start = zero-length if x<0 else zero
            display = fmt(idx,x)
            if idx==1 and vertical:
                display = f"₹{x/1e6:.2f}m"
            style = f"bottom:{start}%;height:{length}%" if vertical else f"left:{start}%;width:{length}%"
            bars.append(f'<div class="bar"><span>{label}</span><div class="track"><i style="{style}" '
                        f'class="{tone(x)}"></i></div><strong>{display}</strong></div>')
        return f"""<div class="panel" role="group" aria-label="{measure}, {name}"><div class="head">{name}</div>
        <div class="{'vertical' if vertical else 'horizontal'}" style="--zero:{zero}%">{''.join(bars)}</div></div>"""


    compare = [(c, ratios(data[c,band,week,arm])[idx]) for c in cities]
    compare.sort(key=lambda pair: pair[1],reverse=True)
    time_series = [(f"{stamp(p):%d %b}", ratios(data[city,band,p,arm])[idx]) for p in periods]
    geography = "All cities" if city=="All" else city
    city_panel = chart("City comparison",compare)
    time_panel = chart(("Weekly" if week=="All" else "Daily")+" · "+geography,time_series,True)
    st.html(f'<div class="panels">{city_panel}{time_panel}</div>')

    with st.expander("City and date breakdown"):
        focus = st.selectbox("Detail city",["All",*cities],index=["All",*cities].index(city),key="detail",
                             format_func=lambda c:"All cities" if c=="All" else c)
        if focus is None:
            st.info("Choose a detail city.")
        else:
            detail = []
            for p in periods:
                row = data[focus,band,p,arm]
                detail.append({"Period":week_label(p) if p.startswith("W") else f"{stamp(p):%a %d %b}",
                               **{m:fmt(i,x) for i,(m,x) in enumerate(zip(metrics,ratios(row)))},
                               "Contribution":rupees(row["contribution"])})
            st.dataframe(detail,hide_index=True,width="stretch")
    with st.expander("Metric definitions"):
        st.markdown(f"""
    **Orders** count unique delivered originals by IST placement time, after removing tests and duplicates. Night includes midnight and excludes 04:00. Refunds stay with the original order.

    **GMV** is original merchandise value before discounts and refunds, shown to the nearest rupee. **AOV** is {rupees(r['gmv'])} divided by {r['orders']:,} deliveries.

    **Margin / order** is {rupees(cm)} divided by deliveries. Revenue is 22% of GMV less linked refunds and discounts inside the margin base, plus delivery fees. Subtract rider cost, ₹7 packaging and the allocated share of ₹2,300 per enabled store-night. All 896 store-nights had deliveries. The refund treatment is an assumption.

    **Repeat rate** is {r['repeat_buyers']:,} buyers with at least two deliveries divided by {r['buyers']:,} buyers in this selection. It measures repeat within the selected period. Each daily or weekly row has its own buyer population.

    **On time** is {r['on_time']:,} deliveries at or below the promised minutes divided by deliveries. All ratios use underlying totals. Assigned group is randomized at customer level, while these purchase metrics exclude nonbuyers.
    """)

    with st.expander("Report, CFO memo and SQL"):
        st.caption("Full study across all four cities. Dashboard filters do not change these results.")
        docs = [("Six-page report", "Zippto-Night-Owl.pdf"), ("CFO memo", "CFO-memo.pdf")]
        for col, (title, name) in zip(st.columns(2), docs):
            path = BASE.parent / "output" / "pdf" / name
            if path.is_file():
                col.download_button(title + " (PDF)", path.read_bytes(), file_name=name,
                                    mime="application/pdf", on_click="ignore", width="stretch")
            else:
                col.markdown(f"[{title} (PDF)]({REPO}output/pdf/{name})")
        st.markdown(f"[All 12 answers and queries]({REPO}reports/03-answers.md) · "
                    f"[Cleaning audit]({REPO}reports/01-audit.md) · "
                    f"[Experiment]({REPO}reports/04-experiment.md) · "
                    f"[AI judgment]({REPO}reports/07-ai-judgment.md)")
        topics = ["Clean deliveries", "Net GMV by city", "Night share", "Average order value",
                  "On-time rate", "Contribution per order", "Lowest night margin", "Night repeat",
                  "Refund rate", "Duplicate rows", "UTC timestamps", "Fee waiver experiment"]
        labels = {f"Q{i}": f"Q{i} · {topic}" for i, topic in enumerate(topics, 1)}
        question = st.selectbox("Inspect a business question", list(labels), index=5,
                                format_func=labels.get, key="study_question")
        if question:
            sql_path = BASE.parent / "sql" / f"q{int(question[1:]):02}.sql"
            try:
                result = report_answers()[question.lower()]
                sql = sql_path.read_text(encoding="utf-8")
            except (OSError, KeyError, ValueError, StopIteration, RuntimeError):
                st.warning("Open the answer table above to see the full results and SQL.")
            else:
                st.markdown(result.text)
                st.caption(result.source)
                st.code(sql, language="sql")

with chat:
    if st.session_state.get("chat_filters") != selection:
        st.session_state.chat_filters = selection
        st.session_state.conversation = []
    history = st.session_state.setdefault("conversation", [])
    head, clear = st.columns([5, 1], vertical_alignment="center")
    head.markdown("Questions use the filters above unless you specify others. Changing a filter clears the chat.")
    if clear.button("Clear chat", width="stretch"):
        history.clear()
    examples = ["Which city has the lowest margin per order?", "Show weekly orders", "Did free delivery work?"]
    suggestion = None
    for col, example in zip(st.columns(3), examples):
        if col.button(example, width="stretch"):
            suggestion = example
    prompt = st.chat_input("Compare night and day AOV in Mumbai", max_chars=280)
    if suggestion or prompt:
        question = suggestion or prompt
        previous = history[-1][1].query if history else None
        try:
            reports = report_answers()
        except (OSError, KeyError, ValueError, StopIteration, RuntimeError):
            st.warning("Study reports could not be loaded. Filtered dashboard questions still work.")
            reports = {}
        reply = answer(question, selection, data, reports, previous)
        history.append((question, reply))
        del history[:-8]
    if not history:
        st.caption('Then ask “What about Hyderabad in week 3?”')
    for question, reply in reversed(history):
        with st.chat_message("user", avatar=":material/person:"):
            st.text(question)
        with st.chat_message("assistant", avatar=":material/analytics:"):
            if reply.source:
                st.caption(reply.source)
            st.markdown(reply.text)
    with st.expander("What can I ask?"):
        st.write(HELP)
        st.markdown("Other topics include unit economics, refund sensitivity, randomization and habit. "
                    "[View questions 1–12](https://github.com/Saikushal185/zippto-night-owl/blob/main/questions.md)")
        st.caption("The chat uses local totals and study reports. It keeps the last eight exchanges in this session. "
                   "Avoid entering personal data.")

with outlook:
    st.caption("Full study across four cities. The filters above apply to Overview and chat calculations.")
    try:
        evidence = report_answers()
    except (OSError, KeyError, ValueError, StopIteration, RuntimeError):
        st.warning("Study reports are unavailable. Restore the reports folder from the repository.")
    else:
        left, right = st.columns(2, gap="large")
        with left:
            st.subheader("Do night buyers order more during the day?")
            st.markdown(evidence["daytime"].text)
            st.caption("The buyer comparison is observational. Only the fee waiver was randomized.")
            st.markdown("[Daytime analysis and intervals](https://github.com/Saikushal185/zippto-night-owl/blob/main/reports/10-daytime.md)")
        with right:
            st.subheader("Four-week night demand")
            forecast = evidence["forecast"].text.split("\n\n")
            st.markdown(forecast[0])
            graphic = BASE.parent / "reports" / "night-demand.svg"
            if graphic.is_file():
                st.image(graphic.read_text(encoding="utf-8"), width="stretch")
            st.caption("As of 22 November 2026. Only one complete four-week forecast could be backtested.")
            with st.expander("Weekly estimates and assumptions"):
                st.markdown("\n\n".join(forecast[1:]))
            st.markdown("[Backtests and paid-delivery scenario](https://github.com/Saikushal185/zippto-night-owl/blob/main/reports/11-forecast.md)")
