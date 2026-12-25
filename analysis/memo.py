"""Generate the one-page CFO decision memo from M2 and M4 in the same build."""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from analysis.experiment import estimates, contrast

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT/"output"/"pdf"/"CFO-memo.pdf"
REPO = "https://github.com/Saikushal185/zippto-night-owl/blob/main/"


def make_memo(db, book=None):
    PDF.parent.mkdir(parents=True, exist_ok=True)
    rows = db.execute("""select city, orders, contribution, per_order,
        variable_cm/orders, fixed_cost/orders from economics
        where band='Night' order by per_order desc""").fetchall()
    total = next(row for row in rows if row[0]=="All")
    cities = [row for row in rows if row[0]!="All"]
    _, n, cm, per_order, pre, charge = total
    freq = estimates(db,"orders")
    lift = 100*(freq[0][0]/freq[1][0]-1)
    effect, low, high, _ = contrast(*estimates(db,"variable_cm"))
    decline = 100*(1-contrast(*estimates(db,"late"))[0]/contrast(*estimates(db,"early"))[0])
    if not (len(cities)==4 and all(r[3]<0 for r in rows) and high<0 and lift>0
            and cities[0][0]=="Bengaluru" and cities[-1][0]=="Hyderabad"):
        raise ValueError("Decision evidence changed. Review memo before issuing.")
    page = book or canvas.Canvas(str(PDF),pagesize=A4,invariant=1)
    if book is None:
        page.setTitle("Zippto Night Owl | CFO decision memo")
        page.setAuthor("Zippto Night Owl analysis")
    width, height = A4
    ink, teal, muted, warm = "#143447","#087366","#466171","#AF432E"

    def text(x,y,s,size=11,bold=False,color=ink,right=False):
        font = "Helvetica-Bold" if bold else "Helvetica"
        if not right and x+page.stringWidth(s,font,size)>width-27:
            raise ValueError("Memo line too long: "+s)
        page.setFont(font,size)
        page.setFillColor(colors.HexColor(color))
        (page.drawRightString if right else page.drawString)(x,height-y,s)

    def box(x,y,w,h,color):
        page.setFillColor(colors.HexColor(color))
        page.rect(x,height-y-h,w,h,stroke=0,fill=1)

    def rule(y):
        box(40,y,width-80,0.7,"#CBDADD")

    def lines(y,items):
        for i,s in enumerate(items):
            text(40,y+i*15,s,10.7)

    box(0,0,width,7,teal)
    text(40,39,"ZIPPTO    /    NIGHT OWL",11,True,teal)
    text(555,39,"CFO DECISION MEMO     /     28 SEP - 22 NOV 2026",9,True,muted,True)
    rule(52)
    text(40,88,"Pause expansion and end the blanket waiver",23,True)
    lines(113,[
        "Keep Bengaluru as a paid-delivery pilot. In Mumbai, Gurugram and Hyderabad, cut low-volume",
        "shifts only where the costs saved exceed the contribution those deliveries would have earned."
    ])
    box(40,148,515,88,ink)
    for x,label,value in [
        (55,"NIGHT DELIVERIES",f"{n:,}"),(218,"CONTRIBUTION LOSS",f"INR {-cm:,.0f}"),
        (410,"LOSS PER ORDER",f"INR {-per_order:.2f}")]:
        text(x,175,label,9,True,"#9EE4D4")
        text(x,209,value,19,True,"#FFFFFF")

    text(40,268,"01    Store costs exceed what each order earns",14,True)
    lines(289,[
        f"Deliveries averaged INR {pre:.2f} after refunds, discounts, fees, rider pay and packaging. Night stores",
        f"cost INR {charge:.2f} per delivery. At the same order mix and fixed spend, break-even requires",
        f"{100*(charge/pre-1):.1f}% more deliveries. That threshold assumes no extra staffing or capacity costs. [1]"
    ])
    rule(339)
    text(40,365,"02    Bengaluru is closest to breaking even",14,True)
    text(40,385,"Loss per night delivery, INR",10,True,muted)
    text(555,385,"Deliveries",10,True,muted,True)
    for i,(city,count,_,unit,*rest) in enumerate(cities):
        y = 409+i*22
        text(40,y,city,10.5,True)
        length = -unit*4.55
        box(137,y-8,length,9,teal if i==0 else "#D77758")
        text(146+length,y,f"{-unit:.2f}",10.5,True,warm)
        text(555,y,f"{count:,}",10.5,False,ink,True)
    lines(499,[
        "All four cities lose money under all three refund assumptions. Equal allocation within each",
        "store-night puts Hyderabad last. Pooling costs across the network puts Gurugram last. [1]"
    ])
    rule(533)
    text(40,559,"03    Free delivery buys volume at a loss",14,True)
    lines(581,[
        f"The waiver increased orders per assigned user by {lift:.2f}% but reduced night contribution before",
        f"store costs by INR {-effect:.2f} per assigned user (95% CI for the loss, INR {-high:.2f} to {-low:.2f}). The weekly",
        f"order lift shrank {decline:.1f}% between halves. The offer ran through the last week, so persistence",
        "after withdrawal remains unknown. The experiment tested the fee waiver only. [2]"
    ])
    box(40,650,515,94,"#E8F3F0")
    text(54,672,"What would change the decision",12,True,teal)
    for i,s in enumerate([
        f"With no demand shifting to daytime, closing all nights must save over {100*pre/charge:.2f}% of store costs.",
        "Expand only if a paid pilot covers avoidable costs after daytime displacement. Restore a waiver",
        "only if a randomized test lifts combined contribution, including follow-up after withdrawal."
    ]):
        text(54,692+i*15,s,10.4)

    text(40,768,"Night orders run from 00:00 to 04:00 IST. Refunds reverse 22% of returned GMV in the primary case.",9,False,muted)
    rule(782)
    for x,label,source in [(40,"[1]  M2 economics and scenarios","reports/02-economics.md"),
                           (245,"[2]  M4 waiver experiment","reports/04-experiment.md")]:
        text(x,805,label,9,True,teal)
        page.linkURL(REPO+source,(x,height-809,x+170,height-793),relative=0,thickness=0)
    text(555,805,"FINANCE     /     1 OF 1" if book is None else "ANALYSIS     /     1 OF 6",9,True,muted,True)
    page.showPage()
    if book is not None:
        return
    page.save()
    print("Verified and wrote", PDF.name)
