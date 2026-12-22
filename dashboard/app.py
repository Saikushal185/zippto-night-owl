"""Local Streamlit view. Uses only non-identifying aggregates and study reports."""
from datetime import timedelta
from pathlib import Path
import json

import streamlit as st

from dashboard.ask import answer, report_answers, HELP
from dashboard.metrics import METRICS, fmt, ratios, rupees, stamp, week_label

BASE = Path(__file__).parent
st.set_page_config(page_title="Zippto · Night Owl", layout="wide", page_icon="🌙")
st.html(BASE / "style.css")


@st.cache_data
def load(payload):
    obj = json.loads(payload)
    return {tuple(row[:4]): dict(zip(obj["columns"][4:], row[4:])) for row in obj["rows"]}


def tone(x):
    return "loss" if x<0 else "gain"


def reset():
    for key in ("city","band","week","arm","measure","detail","conversation"):
        st.session_state.pop(key, None)


extract = BASE / "aggregate.json"
if not extract.exists():
    st.error("No aggregate found. Run python build.py in the project root.")
    st.stop()
data = load(extract.read_bytes())
cities = sorted({k[0] for k in data} - {"All"})
weeks = sorted({k[2] for k in data if k[2].startswith("W")})
metrics = METRICS
st.html("""<div class="mast"><span class="moon">◕</span><div><div class="eyebrow">ZIPPTO &nbsp; / &nbsp; FINANCE</div>
<div class="brand">Night Owl</div></div><div class="date">28 Sep – 22 Nov 2026<br>Launch weeks 1–8 · IST</div></div>""")
for key, value in {"city":"All","band":"Night","week":"All","arm":"All"}.items():
    if key not in st.session_state:
        st.session_state[key] = value
cols = st.columns([1.1,1.1,1.35,1.12,.55],vertical_alignment="bottom")
city = cols[0].selectbox("City", ["All",*cities], index=None, format_func=lambda v: "All cities" if v=="All" else v, key="city",on_change=lambda: st.session_state.pop("detail",None))
band = cols[1].selectbox("Hour band", ["Night","Day","All"], index=None, key="band",
    format_func={"Night":"Night · 00–04","Day":"Day · 04–24","All":"All hours"}.get)
week = cols[2].selectbox("Week", ["All",*weeks], index=None, format_func=week_label, key="week")
arm = cols[3].selectbox("Assigned group",["All","control","free_delivery"],index=None,key="arm",
    format_func={"All":"Both groups","control":"Control","free_delivery":"Free delivery"}.get)
cols[4].button("Reset", on_click=reset, width="stretch")
selection = city,band,week,arm
r = data.get(selection)
if not r or not r["orders"] or not r["buyers"]:
    st.info("No deliveries match these filters. Reset to see all night deliveries.")
    st.stop()

overview, chat = st.tabs(["Overview", "Ask the Data"])
with overview:
    values = ratios(r)
    cm = r["contribution"]
    store = r["fixed_cost"]/r["orders"]
    pre = values[3]+store
    direction = "loss" if cm<0 else "surplus"
    title = f"{rupees(abs(cm))} contribution {direction}"
    explain = (f"{rupees(pre)} per order before store costs, less {rupees(store)} in allocated store costs."
               if store else "Day orders carry no night-store charge.")
    if arm!="All":
        explain += " Group totals describe purchases. Use the experiment readout for causal effects."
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
        return f"""<div class="panel"><div class="head">{name}<span>{measure}</span></div>
        <div class="{'vertical' if vertical else 'horizontal'}" style="--zero:{zero}%">{''.join(bars)}</div></div>"""


    compare = [(c, ratios(data[c,band,week,arm])[idx]) for c in cities]
    compare.sort(key=lambda pair: pair[1],reverse=True)
    time_series = [(f"{stamp(p):%d %b}", ratios(data[city,band,p,arm])[idx]) for p in periods]
    geography = "All cities" if city=="All" else city
    city_panel = chart("City comparison",compare)
    time_panel = chart(("Weekly" if week=="All" else "Daily")+" · "+geography,time_series,True)
    st.html(f'<div class="panels">{city_panel}{time_panel}</div>')
    st.caption("The city chart keeps all four cities for comparison. Choose a city to focus the totals and trend. Choose a week to see individual days.")

    with st.expander("Drill down by city and time"):
        focus = st.selectbox("Detail city",["All",*cities],index=["All",*cities].index(city),key="detail",
                             format_func=lambda c:"All cities" if c=="All" else c)
        if focus is None:
            st.info("Choose a detail city.")
            st.stop()
        detail = []
        for p in periods:
            row = data[focus,band,p,arm]
            detail.append({"Period":week_label(p) if p.startswith("W") else f"{stamp(p):%a %d %b}",
                           **{m:fmt(i,x) for i,(m,x) in enumerate(zip(metrics,ratios(row)))},
                           "Contribution":rupees(row["contribution"])})
        st.dataframe(detail,hide_index=True,width="stretch")
    with st.expander("Metric definitions and calculation checks"):
        st.markdown(f"""
    **Orders** count unique delivered originals by IST placement time, after removing tests and duplicates. Night includes midnight and excludes 04:00. Refunds stay with the original order.

    **GMV** is original merchandise value before discounts and refunds, shown to the nearest rupee. **AOV** is {rupees(r['gmv'])} divided by {r['orders']:,} deliveries.

    **Margin / order** is {rupees(cm)} divided by deliveries. Revenue is 22% of GMV less linked refunds and discounts inside the margin base, plus delivery fees. Subtract rider cost, ₹7 packaging and the allocated share of ₹2,300 per enabled store-night. All 896 store-nights had deliveries. The refund treatment is an assumption.

    **Repeat rate** is {r['repeat_buyers']:,} buyers with at least two deliveries divided by {r['buyers']:,} buyers in this selection. It measures repeat within the selected period. Each daily or weekly row has its own buyer population.

    **On time** is {r['on_time']:,} deliveries at or below the promised minutes divided by deliveries. All ratios use underlying totals. Assigned group is randomized at customer level, while these purchase metrics exclude nonbuyers.
    """)


with chat:
    if st.session_state.get("chat_filters") != selection:
        st.session_state.chat_filters = selection
        st.session_state.conversation = []
    history = st.session_state.setdefault("conversation", [])
    head, clear = st.columns([5, 1], vertical_alignment="center")
    head.markdown("#### Ask about the launch")
    if clear.button("Clear chat", width="stretch"):
        history.clear()
    st.caption("New questions start from the filters above. Name a city, week, band or group to override it. Changing a filter clears the chat.")
    examples = ["Which city has the lowest margin per order?", "Show weekly orders", "Did free delivery work?"]
    suggestion = None
    for col, example in zip(st.columns(3), examples):
        if col.button(example, width="stretch"):
            suggestion = example
    prompt = st.chat_input("Try “Compare night and day AOV in Mumbai”", max_chars=280)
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
        st.info("**Try a follow-up**\n\nAsk “Margin per order in Mumbai”, then “What about Hyderabad in week 3?” "
                "Each answer shows the filters or report it used.")
    for question, reply in reversed(history):
        with st.chat_message("user", avatar=":material/person:"):
            st.text(question)
        with st.chat_message("assistant", avatar=":material/analytics:"):
            if reply.source:
                st.caption(reply.source)
            st.markdown(reply.text)
    with st.expander("What can I ask?"):
        st.write(HELP)
        st.markdown("**Study topics** · Unit economics, refund sensitivity, randomization check, "
                    "experiment results, habit, daytime spillover and forecast. "
                    "Use [the numbered brief](https://github.com/Saikushal185/zippto-night-owl/blob/main/questions.md) "
                    "to pick a question from Q1 to Q12.")
        st.caption("Answers come from local dashboard totals and study reports. No AI service or database connection is used. "
                   "The latest eight exchanges stay in this session, newest first. Avoid entering personal data.")
