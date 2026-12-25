"""Write the self-contained six-page decision report with source links."""
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit
from analysis.memo import REPO, make_memo
from analysis.experiment import contrast, estimates, ptext

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "output/pdf/Zippto-Night-Owl.pdf"
INK, TEAL, DIM, RED = "#143447", "#087366", "#466171", "#AF432E"
PALE, LINE = "#E8F3F0", "#CBDADD"
W,H = A4


def report(db, outlook):
    page = canvas.Canvas(str(FILE),pagesize=A4,invariant=1)
    page.setTitle("Zippto Night Owl | Delivery economics and the fee experiment")
    page.setAuthor("India AI Open | Round 2 | Data Analyst")
    page.bookmarkPage("p1")
    page.addOutlineEntry("Decision memo", "p1")
    make_memo(db, book=page)

    def box(x,y,w,h,color):
        page.setFillColor(HexColor(color))
        page.rect(x,H-y-h,w,h,stroke=0,fill=1)

    def text(x,y,s,size=10,bold=False,color=INK,align="left",limit=None):
        s = str(s)
        font = "Helvetica-Bold" if bold else "Helvetica"
        width = page.stringWidth(s,font,size)
        start = x-width if align=="right" else x
        if start<25 or start+width>W-25 or (limit and width>limit):
            raise ValueError(f"Check text width: {s}")
        page.setFillColor(HexColor(color))
        page.setFont(font,size)
        page.drawString(start,H-y,s)

    def para(y,s,limit,sz=10.4,x=40,w=515):
        for line in simpleSplit(s,"Helvetica",sz,w):
            if y>limit:
                raise ValueError("Paragraph overflow: "+line)
            text(x,y,line,sz)
            y+=sz*1.38

    def link(x,y,s,path):
        text(x,y,s,9,True,TEAL)
        page.linkURL(REPO+path,(x,H-y-3,x+page.stringWidth(s,"Helvetica-Bold",9),H-y+10),
                     relative=0,thickness=0)

    def header(i,topic,title):
        page.bookmarkPage(f"p{i}")
        page.addOutlineEntry(title,f"p{i}")
        box(0,0,W,7,TEAL)
        text(40,39,"ZIPPTO    /    NIGHT OWL",11,True,TEAL)
        text(555,39,topic,9,True,DIM,"right")
        box(40,52,515,.7,LINE)
        text(40,88,title,22,True)

    def footer(i,links):
        box(40,782,515,.7,LINE)
        for x,s,path in links:
            link(x,805,s,path)
        text(555,805,f"ANALYSIS     /     {i} OF 6",9,True,DIM,"right")
        page.showPage()

    def grid(y,widths,headers,rows,step=23,size=10):
        for k,row in enumerate([headers,*rows]):
            x=40
            top=y+k*step
            box(x,top,sum(widths),step,INK if k==0 else ("#F0F5F6" if k%2 else "#FFFFFF"))
            for j,(s,span) in enumerate(zip(row,widths,strict=True)):
                color = "#FFFFFF" if k==0 else (RED if str(s).startswith("-") else INK)
                text(x+9 if j==0 else x+span-9,top+step/2+3.5,s,size if k else 9,
                     k==0 or j==0,color,"left" if j==0 else "right",span-15)
                x+=span
        box(40,y+step*(len(rows)+1),sum(widths),.6,LINE)

    def heading(y,s):
        text(40,y,s,13.3,True)

    def note(y,title,s):
        box(40,y,515,79,PALE)
        text(53,y+20,title,11.5,True,TEAL)
        para(y+38,s,y+70,10,53,489)

    def query(n):
        return db.execute((ROOT/f"sql/q{n:02}.sql").read_text(encoding="utf-8-sig")).fetchall()

    results = [query(n) for n in range(1,13)]
    q1,cities,q3,aov,otp,cm,worst,repeat,refund,dup,utc,arms = results
    n,all_orders,share=q3[0]
    free,nf,mf,control,nc,mc,lift=arms[0]
    get=lambda sql: db.execute(sql).fetchone()[0]
    header(2,"UNIT ECONOMICS    /    28 SEP - 22 NOV 2026","The night store charge tips the result below zero")
    para(113,"All amounts are INR. Each band uses the original order time in IST. Night starts at midnight and ends just before 04:00. Every other hour counts as day.",141)
    bridge=db.execute("""select orders,gmv,refunds,discounts,fees,revenue,rider,packaging,
                          variable_cm,fixed_cost,contribution,per_order from economics
                          where city='All' order by band desc""").fetchall()
    labels=["Deliveries","Original GMV","Less refunds","Less discounts","Add delivery fees",
            "Net revenue","Less rider costs","Less packaging","Before store costs",
            "Less store costs","Contribution","Contribution per order"]
    grid(151,[207,154,154],["Component","Night","Day"],
         [[label,*[f"{v[i]:,.2f}" if i else f"{v[i]:,}" for v in bridge]]
          for i,label in enumerate(labels)],21)
    para(448,"Net revenue equals 22% of (GMV less refunds and discounts) plus delivery fees. Packaging costs INR 7 per delivery. Riders cost INR 58 at night and INR 34 or 42 during the day, depending on the hour.",493)
    heading(509,"City results depend on which stores carry the cost")
    geo=db.execute("""select city,orders,contribution,per_order,before_refunds,full_expense
                 from economics where city<>'All' and band='Night' order by per_order desc""").fetchall()
    grid(524,[94,67,95,83,86,90],["City","Orders","Total CM","CM/order","No reversal","Full expense"],
         [[c,f"{cnt:,}",f"{val:,.0f}",f"{unit:.2f}",f"{before:.2f}",f"{full:.2f}"]
          for c,cnt,val,unit,before,full in geo],23,9.6)
    para(663,"CM means contribution margin. The final two columns show CM per order if refunds reverse none or all of the refund amount. All four cities lose money in both cases.",692)
    note(698,"What closing a shift could save",
         "The model charges INR 2,300 for each of 16 enabled stores on each of 56 nights. All 896 store-nights had deliveries. A closure only saves cash if the store charge is avoidable. Demand moving to another hour could also change the result.")
    footer(2,[(40,"Cost and allocation SQL","sql/02_margin.sql"),(209,"City and band totals","reports/02-economics.md")])

    header(3,"BUSINESS QUESTIONS    /    LINKED SQL","All twelve answers")
    para(112,"Select a question number to open its SQL. Unless stated otherwise, results cover delivered orders from 28 September through 22 November 2026 IST. Values use unrounded totals. Money is in INR.",145)
    def pair(rows,fmt):
        return "     /     ".join(f"{r[0]} {fmt(r)}" for r in rows)
    answers=[
      ("Delivered orders after cleaning",f"{q1[0][0]:,} across all 16 weeks, 3 August to 22 November."),
      ("Net GMV by city, ranked","   |   ".join(f"{c} {v:,.2f}" for _,c,v in cities[:2])+"\n"+
       "   |   ".join(f"{c} {v:,.2f}" for _,c,v in cities[2:])),
      ("Night share of deliveries",f"{share:.2f}%   /   {n:,} of {all_orders:,} orders"),
      ("Average order value, before refunds",pair(aov,lambda r:f"{r[3]:.2f}")),
      ("Delivered within the promised minutes",pair(otp,lambda r:f"{r[3]:.2f}%")),
      ("Contribution per order after store costs",pair(cm,lambda r:f"{r[3]:.2f}")),
      ("Lowest night contribution per order",f"{worst[0][0]}   /   {worst[0][2]:.2f} across {worst[0][1]:,} deliveries"),
      ("Night buyers with two or more night orders",f"{repeat[0][2]:.2f}%   /   {repeat[0][0]:,} of {repeat[0][1]:,} night buyers"),
      ("Refunded GMV as a share of original GMV",pair(refund,lambda r:f"{r[3]:.2f}%")),
      ("Duplicate rows removed",f"{dup[0][0]:,} across the raw file, before removing test IDs"),
      ("Raw rows stamped in UTC",f"{utc[0][0]:,} of {utc[0][1]:,} rows, before exclusions"),
      ("Night orders per assigned user",f"Free {mf:.6f}   /   Control {mc:.6f}   /   Lift {lift:+.2f}%")]
    y=152
    for i,(label,answer) in enumerate(answers,1):
        step = 61 if i==2 else 46
        box(40,y,515,step,"#F0F5F6" if i%2 else "#FFFFFF")
        link(51,y+18,f"Q{i:02}",f"sql/q{i:02}.sql")
        text(93,y+17,label,10.5,True)
        for k,line in enumerate(answer.splitlines()):
            text(93,y+33+14*k,line,10.3,False,DIM,limit=451)
        y+=step
    para(739, f"Q6 reverses 22% of refund GMV. With no refund reversal, the cost sheet gives {pair(cm,lambda r:f'{r[4]:.2f}')}. "
         "Q12 includes nonbuyers in both groups. The linked table gives the wording, SQL and denominators.",770,9.7)
    footer(3,[(40,"Full answers and SQL","reports/03-answers.md"),(197,"Independent calculations","sql/08_independent.sql")])
    header(4,"RANDOMIZED WAIVER    /    CUSTOMER-LEVEL RESULTS","More night orders, less contribution per user")
    para(113,f"The trial assigned {nf:,} users to free delivery and {nc:,} to control. All assigned users count, including {nf+nc-repeat[0][1]:,} without a night delivery. Differences below are free delivery minus control.",145)
    stats = []
    for name,num,den,digits in [
        ("Conversion (%)","100*converted","1",3),("Orders / user","orders","1",4),
        ("AOV (INR)","gross","orders",2),("CM / user (INR)","variable_cm","1",2),
        ("CM / order (INR)","variable_cm","orders",2)]:
        a,b = estimates(db,num,den)
        effect,lo,hi,p = contrast(a,b)
        stats.append([name,f"{a[0]:.{digits}f}",f"{b[0]:.{digits}f}",f"{effect:+.{digits}f}",
                      f"[{lo:+.{digits}f}, {hi:+.{digits}f}]",ptext(p)])
    grid(149,[108,62,64,66,144,71],["Measure","Free","Control","Change","95% interval","p"],stats,24,9.4)
    para(315,"Conversion means at least one night delivery. Its difference is in percentage points. Contribution excludes common store costs for this decision. Changes in who orders can affect AOV and per-order results. Intervals use customer-level variation and keep repeat orders together.",359)
    heading(383,"The weekly advantage narrowed during the offer")
    text(40,404,"Extra orders per 1,000 assigned users, with pointwise 95% intervals",10,False,DIM)
    def xpos(v):
        return 136+(v+10)*6.5
    for tick in (-10,0,10,20,30,40):
        box(xpos(tick),438,1,172,INK if tick==0 else LINE)
        text(xpos(tick)+5,430,tick,8,False,DIM,"right")
    text(555,430,"Extra orders",9,True,DIM,"right")
    for w in range(1,9):
        source=f"user_week where week_no={w}"
        effect,lo,hi,p=contrast(*estimates(db,"orders",source=source))
        y=448+(w-1)*21.5
        date=get(f"select min(week_start) from {source}")
        text(40,y+3,f"W{w}   {date:%d %b}",9.5,True)
        color=TEAL if lo>0 else DIM
        box(xpos(lo*1000),y-1,xpos(hi*1000)-xpos(lo*1000),2,color)
        page.setFillColor(HexColor(color))
        page.circle(xpos(effect*1000),H-y,4,stroke=0,fill=1)
        text(555,y+3,f"{effect*1000:+.2f}",10,True,color,"right")
    early=contrast(*estimates(db,"early"))[0]
    late=contrast(*estimates(db,"late"))[0]
    _,lo,hi,p=contrast(*estimates(db,"change_per_week"))
    para(634,f"The first four weeks averaged {early*1000:.2f} extra orders per 1,000 users per week, versus {late*1000:.2f} in the last four. The paired change was {(late-early)*1000:+.2f} (95% interval {lo*1000:+.2f} to {hi*1000:+.2f}). Weekly comparisons are exploratory. The linked readout also adjusts for eight tests.",680)
    note(698,"What Growth can conclude",
         "The response faded while the waiver was still active. Week eight is compatible with a small positive or negative effect. The repeat rate describes buyers only. A holdout observed after withdrawal is needed to test whether a habit persists.")
    footer(4,[(40,"Assignment and weekly SQL","sql/04_experiment.sql"),(222,"Experiment and adjusted p-values","reports/04-experiment.md")])

    header(5,"METHODS    /    INDEPENDENT CHECKS","From raw events to a defensible denominator")
    para(113,"The v1.1 archive spans 16 weeks. The launch decision uses weeks 9 to 16. The last refund records posted on 23 November belong to earlier deliveries and stay in the reconciliation.",143)
    raw=dup[0][1]
    counts = [raw,dup[0][2],get("select count(*) from events"),
              get("select count(*) from events where status<>'CANCELLED'"),q1[0][0]]
    grid(150,[283,110,122],["Audit step","Rows removed","Rows left"],
        [[label,f"{counts[i-1]-counts[i]:,}" if i else "-",f"{counts[i]:,}"] for i,label in enumerate(
            ["Raw order file","Collapse duplicate IDs","Remove flagged test IDs",
             "Exclude cancellations","Attach refund amounts to deliveries"])],23)
    para(311,"Seventeen duplicate copies were test rows. Filtering tests first would remove 917 test rows and leave 3,685 duplicates. Both sequences lead to the same delivery count. Store IDs map 13 city labels to four cities.",354)
    heading(379,"Two choices that move records across time bands")
    para(401,"All 1,547 cross-source pairs agree after UTC conversion to IST. Refund IDs end in -R. Matching after deduplication links every refund to one original. Posting time would move 4,303 refunds into the wrong band. A refund changes money, never order volume.",450)
    heading(476,"The assignment roster exposed an AI counting error")
    para(499,"The initial AI query counted 31,366 nonbuyers. Adding 8,968 night buyers left 1,666 of the 42,000 assigned users missing. For people with no deliveries, a conditional count returned null. Counting matched IDs and checking the roster independently both give 33,032 nonbuyers. Q12 already used every assignment.",558)
    heading(587,"Independent checks and remaining risks")
    para(608,"A separate SQL calculation matched all 12 answers. Reconstructing buyer counts at every dashboard filter combination verified 2,925 rows. Deleting one customer at a time gave the same statistical conclusions for eight measures.",648)
    para(663,"The planned 50/50 allocation showed no clear imbalance (p = 0.339). Assignment timestamps contain dates only. Omitting launch day preserved the main conclusions.",688,10)
    note(698,"Scope of the evidence",
         "Random assignment supports a waiver comparison if orders are captured consistently and shared rider congestion does not distort the groups. Service eligibility and offer views are unknown. The data cannot identify the effect of launching night delivery itself.")
    footer(5,[(40,"Audit","reports/01-audit.md"),(112,"Validation","reports/08-validation.md"),
              (205,"AI judgment","reports/07-ai-judgment.md"),(310,"Dashboard and rebuild","README.md")])
    from analysis.daytime import comparison
    header(6,"DAYTIME ORDERS    /    FOUR-WEEK OUTLOOK","Daytime orders do not cover the waiver loss")
    a, b, gap, low, high, _ = comparison(db, "post_day", by_cohort=True)
    para(116,f"Night buyers averaged {a:.3f} daytime orders versus {b:.3f} for everyone else. The difference was "
         f"{gap:+.4f} per person (95% interval {low:+.4f} to {high:+.4f}). Customers chose whether to order at night. "
         "The comparison below instead uses the randomized fee assignment.",155)
    heading(186,"Contribution before store costs per assigned user, INR")
    rows = []
    for label, field in [("Day","day_cm"), ("Night","night_cm"), ("Combined","all_cm")]:
        a, b, delta, low, high, _ = comparison(db, field)
        rows.append([label,f"{a:.2f}",f"{b:.2f}",f"{delta:+.2f}",f"{low:+.2f} to {high:+.2f}"])
    grid(201,[105,92,87,95,136],["Band","Free","Control","Difference","95% interval"],rows,24)
    para(318,"The daytime gain is uncertain. The combined estimate uses each customer's total across both bands, "
         "so the interval accounts for related daytime and night purchases. These are exploratory comparisons.",352)
    total, lo, hi, threshold, paid, dates, future, holdout = outlook
    heading(390,"Night deliveries from 23 November to 20 December 2026")
    para(415,f"As of 22 November, the forecast was {total:,} deliveries under unchanged fees and coverage. "
         f"Break-even required {threshold:,} at the recent contribution per order. The archive has no actuals for these dates.",451)
    forecasts = [[d.strftime("%d %b"),f"{p:,}",f"{l:,} to {h:,}"] for d,(p,l,h) in zip(dates,future,strict=True)]
    forecasts.append(["Four weeks",f"{total:,}",f"{lo:,} to {hi:,}"])
    grid(464,[151,144,220],["Week starting","Deliveries","95% prediction interval"],forecasts,23)
    para(629,f"The last-week forecast had the lowest rolling error. With eight weeks of history, only one full "
         f"four-week backtest was possible. It missed by {abs(holdout):,} orders. The intervals assume independent "
         "weekly changes with stable variance.",678)
    note(698,"If everyone pays the delivery fee",
         f"Applying the recent control rate to every assignment gives about {paid:,.0f} night deliveries. This scenario "
         "assumes no carryover or congestion effects. The prediction intervals above apply only to the current mix.")
    footer(6,[(40,"Daytime estimates","reports/10-daytime.md"),(163,"Demand forecast","reports/11-forecast.md"),
              (277,"Ask the Data","README.md")])
    page.save()
    print("Wrote", FILE.name)
