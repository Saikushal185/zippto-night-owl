"""Four-week night-delivery outlook from the last complete order week."""
from datetime import timedelta
from math import ceil, floor, sqrt
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
MODELS = ("Last week", "Two-week mean", "Four-week mean", "Expanding mean", "Linear trend")
# 97.5th percentiles of Student t for 1 to 7 degrees of freedom.
T975 = (None, 12.706205, 4.302653, 3.182446, 2.776445, 2.570582, 2.446912, 2.364624)


def predict(history, model, horizon):
    if not history or horizon < 1:
        raise ValueError("Expected history and a positive horizon")
    if model=="Last week":
        return history[-1]
    if model=="Two-week mean":
        return mean(history[-2:])
    if model=="Four-week mean":
        return mean(history[-4:])
    if model=="Expanding mean":
        return mean(history)
    if model=="Linear trend":
        center = (len(history)-1)/2
        slope = sum((i-center)*y for i,y in enumerate(history))/sum(
            (i-center)**2 for i in range(len(history)))
        return max(0,mean(history)+(center+horizon)*slope)
    raise ValueError("Unknown model")


def backtest(history):
    # Refit at each Sunday cutoff. Each forecast is fixed before observing its targets.
    cases = []
    for stop in range(4,len(history)):
        train = history[:stop]
        for h in range(1,min(4,len(history)-stop)+1):
            forecast = [predict(train,m,h) for m in MODELS]
            cases.append((stop,h,history[stop+h-1],forecast))
    return cases


def score(cases,idx):
    errors = [pred[idx]-actual for _,_,actual,pred in cases]
    return (mean(map(abs,errors)), sqrt(mean(e**2 for e in errors)),
            100*sum(map(abs,errors))/sum(row[2] for row in cases), mean(errors))


def interval(history,horizon,total=False):
    # Random walk with zero drift and unknown innovation variance.
    # For the cumulative forecast the next shock enters h times, then h-1, ..., 1.
    df = len(history)-1
    if not 1<=df<=7 or horizon<1:
        raise ValueError("Review calibration for a different sample length")
    scale = sqrt(sum((b-a)**2 for a,b in zip(history,history[1:]))/df)
    weight = sum(i*i for i in range(1,horizon+1)) if total else horizon
    point = history[-1]*(horizon if total else 1)
    half_width = T975[df]*scale*sqrt(weight)
    return point, max(0,floor(point-half_width)), ceil(point+half_width)


def chart(dates,history,future):
    """Static, accessible vector graphic using only four-city aggregate counts."""
    x = lambda i: 95+80*i
    y = lambda n: 363-(n-2700)*0.19
    if any(y(hi)<60 or y(lo)>385 for _,lo,hi in future):
        raise ValueError("Review forecast chart range")
    def line(points):
        return " ".join(f"{a:.1f},{b:.1f}" for a,b in points)
    actual = [(x(i),y(n)) for i,n in enumerate(history)]
    top = [(x(i),y(hi)) for i,(_,_,hi) in enumerate(future,8)]
    bottom = [(x(i),y(lo)) for i,(_,lo,_) in enumerate(future,8)]
    polygon = line([actual[-1]]+top+bottom[::-1])
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 440" role="img" aria-labelledby="title desc">',
        '<title id="title">Weekly night deliveries across four cities</title>',
        '<desc id="desc">Eight observed weeks and a four-week level forecast with widening 95% prediction intervals.</desc>',
        '<rect width="1060" height="440" rx="15" fill="#f4f8f8"/>',
        '<g font-family="Arial, sans-serif" font-size="15" fill="#15364a">',
        '<text x="40" y="36" font-size="21" font-weight="bold">Weekly night deliveries</text>',
        '<text x="341" y="36" fill="#087366">Observed</text>',
        '<text x="705" y="36">Forecast and 95% prediction interval</text>']
    for value in range(2700,4201,300):
        svg.extend([f'<path d="M81 {y(value)} H1002" stroke="#cddddd"/>',
                    f'<text x="71" y="{y(value)+5}" text-anchor="end">{value:,}</text>'])
    svg.extend([f'<polygon points="{polygon}" fill="#b9d5ea" opacity=".85"/>',
                f'<path d="M{x(7)} 57 V379" stroke="#698899" stroke-dasharray="4 5"/>',
                f'<polyline points="{line(actual)}" fill="none" stroke="#087366" stroke-width="4"/>',
                f'<path d="M{x(7)} {y(history[-1])} H{x(11)}" stroke="#235f94" stroke-width="3" stroke-dasharray="7 4"/>'])
    for i,d in enumerate(dates):
        svg.append(f'<text x="{x(i)}" y="407" text-anchor="middle">{d:%d %b}</text>')
    for a,b in actual:
        svg.append(f'<circle cx="{a}" cy="{b}" r="5" fill="#087366"/>')
    for n,dy in [(future[-1][1],21),(future[-1][2],-10),(future[-1][0],-12)]:
        svg.append(f'<text x="{x(11)}" y="{y(n)+dy}" text-anchor="middle" font-weight="bold">{n:,}</text>')
    svg.extend(['</g>','</svg>'])
    (ROOT/"reports/night-demand.svg").write_text("\n".join(svg)+"\n",encoding="utf-8",newline="\n")


def forecast(db,table,save,require):
    db.execute((ROOT/"sql/11_demand.sql").read_text(encoding="utf-8-sig"))
    def get(sql):
        return db.execute(sql).fetchone()[0]
    cities = [r[0] for r in db.execute("select distinct city from stores order by city").fetchall()]
    markets = cities+["Network"]
    by_market = {c:db.execute("""select monday,volume from demand_week
                     where market=? order by monday""",[c]).fetchall() for c in markets}
    launch,cutoff = db.execute("select launch(),cutoff()").fetchone()
    observed = [launch+timedelta(weeks=i) for i in range(8)]
    require(cutoff==launch+timedelta(weeks=8) and launch.weekday()==0,"eight launch weeks")
    require(get("select min(days_open)=7 from demand_week"),"seven complete dates per week")
    require(all([d for d,_ in by_market[c]]==observed for c in markets),"complete weeks by city")
    history = {c:[n for _,n in by_market[c]] for c in markets}
    y = history["Network"]
    require([sum(ns) for ns in zip(*(history[c] for c in cities))]==y,"city sums")
    require(db.execute("""select monday,volume from demand_week where market='Network' order by monday""").fetchall()
            ==db.execute("select week_start,sum(orders) from user_week group by 1 order by 1").fetchall(),
            "reconcile weekly demand with M4")
    require(get("select sum(slots) from demand_week where market='Network'")==get("select count(*) from store_nights"),
            "no lost store-nights")
    cases = backtest(y)
    scores = [score(cases,i) for i in range(len(MODELS))]
    winner = min(range(len(scores)),key=lambda i:scores[i][0])
    # The prediction interval below belongs specifically to a last-value forecast.
    require(winner==0,"revisit interval model if last week no longer minimizes MAE")
    scorecard=table(["Model","MAE","RMSE","WAPE","Mean signed error"],
        [(model,f"{a:.1f}",f"{b:.1f}",f"{c:.2f}%",f"{d:+.1f}") for model,(a,b,c,d) in zip(MODELS,scores)])
    horizons=[]
    for h in range(1,5):
        subset=[r for r in cases if r[1]==h]
        hits=sum(interval(y[:stop],h)[1]<=actual<=interval(y[:stop],h)[2] for stop,_,actual,_ in subset)
        horizons.append((h,len(subset),f"{score(subset,winner)[0]:.1f}",f"{hits}/{len(subset)}"))
    horizon_table=table(["Weeks ahead","Cases","MAE in deliveries","Inside nominal 95% interval"],horizons)
    origin_table=table(["Last training date","Horizon","Actual","Forecast","Error"],[
        (f"{observed[stop-1]+timedelta(days=6):%d %b}",h,f"{a:,}",f"{p[0]:,}",f"{p[0]-a:+,}")
        for stop,h,a,p in cases])
    future_dates=[cutoff+timedelta(weeks=i) for i in range(4)]
    future=[interval(y,h) for h in range(1,5)]
    total,lo,hi=interval(y,4,total=True)
    require(total==sum(p for p,_,_ in future),"forecast volumes")
    chart(observed+future_dates,y,future)
    def span(day):
        return f"{day:%d %b} – {day+timedelta(days=6):%d %b}"
    future_table=table(["Week in 2026","Night deliveries","95% prediction interval"],
        [(span(day),f"{p:,}",f"{l:,}–{u:,}") for day,(p,l,u) in zip(future_dates,future)]
        +[("**Four weeks**",f"**{total:,}**",f"**{lo:,}–{hi:,}**")])
    market_table=table(["City","Per week","Four weeks","Four-week 95% interval","City MAE"],
        [(c,f"{history[c][-1]:,}",f"{vol:,}",f"{lower:,}–{upper:,}",f"{score(backtest(history[c]),0)[0]:.1f}")
         for c in cities for vol,lower,upper in [interval(history[c],4,True)]])
    full_history=table(["Week starting",*cities,"Network"],
        [[f"{d:%d %b}"]+[f"{history[c][i]:,}" for c in markets] for i,d in enumerate(observed)])
    fixed,baseline,paid_orders,paid_contribution = db.execute("""
        select sum(fixed_cost),sum(variable_cm)/sum(volume),sum(paid),sum(paid_cm)
        from demand_week where market='Network' and monday>=cutoff()-28
    """).fetchone()
    assigned,control=db.execute("select count(*),countif(arm='control') from roster").fetchone()
    paid_total=paid_orders*assigned/control
    paid_unit=float(paid_contribution)/paid_orders
    fixed=float(fixed)
    threshold=ceil(fixed/baseline)
    require(hi<threshold and paid_total*paid_unit<fixed,"revisit cost implications")
    holdout=sum(y[4:])-4*y[3]
    recent_lo,recent_hi=interval(y[-4:],4,True)[1:]
    require(get("select sum(volume) from demand_week where market='Network'")==
            get("select count(*) from v_sales where band='Night'"), "independent launch demand")
    require(get("select sum(paid) from demand_week where market='Network'")==
            get("select sum(n) from v_people where arm='control'"), "control group coverage")
    require(abs(fixed-get("select count(*) from stores where night_enabled::boolean")*2300*28)<0.005,
            "four weeks of scheduled charges")
    save("11-forecast.md",f"""# Four-week night delivery forecast

**The forecast is {total:,} delivered night orders across the four cities**, or {y[-1]:,} per week if the final fee mix and operating footprint continue. The model-based 95% prediction interval for the total is **{lo:,}–{hi:,}**. Even the upper end is below the {threshold:,} deliveries needed to cover scheduled store costs at the recent contribution per order.

This is a forecast as of **22 November 2026**, the last complete order day in the supplied file. The target dates have since passed. No actuals for those four weeks are in the archive. Deliveries measure fulfilled demand and exclude cancellations, lost sales and refund postings. Night runs from midnight to just before 04:00 IST.

![Eight observed weeks and four forecast weeks with uncertainty](night-demand.svg)

{future_table}

## City plans

{market_table}

Each city keeps its own last-week level. City point forecasts sum to the network. Their interval endpoints cannot be added because cities may share demand shocks. Network uncertainty uses the aggregate series. City error uses the same rolling cutoffs as the network.

## If the waiver ends

The forecast above assumes continued assignment mix. The [daytime analysis](10-daytime.md) supports ending the blanket waiver. To stress-test that decision, the last four weeks of the paid control group recorded **{paid_orders:,}** night deliveries among {control:,} assigned users. Scaling its rate to {assigned:,} users gives **{paid_total:,.0f}** orders over four weeks at **₹{paid_unit:.2f}** before store costs per order.

| Four-week scenario | Orders | Before store / order | Store costs | Indicative contribution |
|---|---:|---:|---:|---:|
| Mix continues | {total:,} | ₹{baseline:.2f} | ₹{fixed:,.0f} | −₹{fixed-total*baseline:,.0f} |
| All pay the fee | {paid_total:,.0f} | ₹{paid_unit:.2f} | ₹{fixed:,.0f} | −₹{fixed-paid_total*paid_unit:,.0f} |

Break-even divides the 28-night store bill by recent contribution per order and rounds up. It assumes no increase in fixed costs with volume. Both scenarios keep the current 16-store footprint. They use the last four weeks’ realized contribution per order, with no extra capacity cost. The paid case assumes customers formerly receiving the waiver respond like controls, with no carryover or congestion effects. It is not a separately validated forecast. The main prediction interval does not apply to the policy change. Calculations use unrounded values.

## Model selection and backtest

Only eight full operating weeks exist. Earlier nights were closed and cannot supply demand history. At the end of weeks 4, 5, 6 and 7, fit only on weeks then available. Forecast each available lead up to four weeks without updating inside that forecast. Select the lowest mean absolute error (MAE) across all {len(cases)} forecast cases. Each case gets equal weight, so shorter horizons contribute more cases.

{scorecard}

RMSE is root mean squared error. WAPE divides total absolute error by total actual volume across cases. Signed error is forecast minus observed. The trend fits a straight line over available weeks, with negative forecasts clipped to zero. The means stay flat through each horizon.

The last-week rule won. Early launch demand was unusually high, so longer averages tended to overpredict later weeks. With so little history there is no strong basis for holiday or annual seasonality estimates. The four-week lead is especially uncertain.

{horizon_table}

Only one complete four-week path was testable. Using weeks 1–4 only, the forecast was {4*y[3]:,} orders against {sum(y[4:]):,} observed, an error of {-holdout:+,}. The same later weeks appear at several leads. This is a model-selection backtest with overlapping targets, not an independent performance guarantee.

## Prediction interval assumptions

Use a drift-free random walk. Assume independent, normally distributed weekly changes centered at zero with constant variance. Estimate the scale by the root mean square of the seven changes. For lead h, the 95% half-width is the Student t critical value with seven degrees of freedom times the scale times √h. Round bounds outward and truncate at zero.

For a four-week sum, the next change affects four weeks, the second affects three, and so on. The variance multiplier is 4² + 3² + 2² + 1² = 30. Backtest intervals use only changes available at each cutoff. Launch decay can violate the zero-drift assumption. With seven changes the interval is provisional and excludes model-selection and policy uncertainty. Using only the last four weeks to estimate volatility gives {recent_lo:,}–{recent_hi:,} orders for the same total forecast, with just three observed changes. Refit as new weeks arrive.

## Observed deliveries

{full_history}

<details><summary>All rolling forecasts for the selected model</summary>

{origin_table}

</details>

[Calendar and volume SQL](../sql/11_demand.sql) · [Forecast and interval calculations](../analysis/forecast.py) · [Backtest checks](../tests/test_forecast.py) · [Unit economics](02-economics.md)
""")
    return total, lo, hi, threshold, paid_total, future_dates, future, holdout
