"""Build the two-slide deck: target AWS architecture and the one-week storyboard.

    python -m slides.build_slides [optional output path]
Output: slides/CloudNine_Architecture_and_Storyboard.pptx (all shapes editable).
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

from slides.characters import draw_all

HERE = Path(__file__).resolve().parent
OUT = HERE / "CloudNine_Architecture_and_Storyboard.pptx"
FONT = "Segoe UI"

NAVY = RGBColor(0x14, 0x2D, 0x50)
TEAL = RGBColor(0x0F, 0x9D, 0x8A)
INK = RGBColor(0x33, 0x3B, 0x4A)
GREY = RGBColor(0x6B, 0x75, 0x85)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BROWN = RGBColor(0x5C, 0x40, 0x33)
CREAM = RGBColor(0xFF, 0xF8, 0xEC)
LIVE = RGBColor(0x0F, 0x9D, 0x8A)
STANDIN = RGBColor(0xE8, 0x9A, 0x2C)
PLANNED = RGBColor(0x9A, 0xA4, 0xB2)
STAMP = RGBColor(0xE0, 0x4F, 0x4F)


# ------------------------------------------------------------------------------ helpers
def box(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12,
        line_w=1.0, shadow=False):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    if not shadow:
        sp = s._element.spPr
        sp.append(sp.makeelement(qn("a:effectLst"), {}))
    s.text_frame.text = ""
    return s


def text(slide, x, y, w, h, runs, size=11, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, shape=None, margin=0.04, spacing=1.0):
    """runs: str, or list of paragraphs; a paragraph is str or list of (text, {opts})."""
    tb = shape if shape is not None else slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, f"margin_{side}", Inches(margin))
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        parts = para if isinstance(para, list) else [(para, {})]
        for t, o in parts:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
    return tb


def badge(slide, x, y, kind):
    label, col = {"live": ("LIVE TODAY", LIVE), "standin": ("LOCAL STAND-IN", STANDIN),
                  "planned": ("PLANNED", PLANNED)}[kind]
    w = {"live": 0.78, "standin": 1.0, "planned": 0.68}[kind]
    b = box(slide, x, y, w, 0.2, fill=col, radius=0.5)
    text(slide, 0, 0, 0, 0, [[(label, {"size": 7, "bold": True, "color": WHITE})]], shape=b,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, margin=0.01)
    return w


def arrow(slide, x1, y1, x2, y2, color=GREY, width=1.75, dash=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    if dash:
        ln.append(ln.makeelement(qn("a:prstDash"), {"val": "dash"}))
    return c


def service(slide, x, y, w, h, title, detail, status, note=None, fill=WHITE, edge=None):
    b = box(slide, x, y, w, h, fill=fill, line=edge or RGBColor(0xD5, 0xDD, 0xE8), line_w=1)
    paras = [[(title, {"bold": True, "size": 10.5, "color": NAVY})], [(detail, {"size": 8.5, "color": INK})]]
    if note:
        paras.append([(note, {"size": 7.5, "italic": True, "color": STANDIN if status == "standin" else GREY})])
    text(slide, x + 0.08, y + 0.06, w - 0.16, h - 0.3, paras, spacing=0.95)
    badge(slide, x + w - {"live": 0.78, "standin": 1.0, "planned": 0.68}[status] - 0.06, y + h - 0.26, status)
    return b


def column(slide, x, y, w, h, title, tint):
    box(slide, x, y, w, h, fill=tint, radius=0.06)
    text(slide, x + 0.1, y + 0.06, w - 0.2, 0.3, [[(title, {"bold": True, "size": 11, "color": NAVY})]])


# ------------------------------------------------------------------------------ slide 1
def architecture(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    box(s, 0, 0, 13.333, 0.95, fill=NAVY, shape=MSO_SHAPE.RECTANGLE)
    text(s, 0.4, 0.12, 12.6, 0.45, [[("Manufacturing agents on Amazon Bedrock, inside your own AWS account",
                                     {"size": 22, "bold": True, "color": WHITE})]])
    text(s, 0.4, 0.55, 11, 0.3, [[("Target architecture for the Cloud Nine Fizz Works demo series. "
                                   "Badges show what runs in today's build.", {"size": 11, "color": RGBColor(0xC9, 0xD6, 0xE6)})]])

    top, colh = 1.15, 4.95
    cols = [(0.3, 2.35, "1  Plant & business systems", RGBColor(0xF3, 0xF5, 0xF8)),
            (2.85, 3.0, "2  Data in your AWS account", RGBColor(0xEA, 0xF4, 0xF2)),
            (6.05, 3.55, "3  Agents and model", RGBColor(0xEC, 0xF0, 0xF8)),
            (9.8, 3.23, "4  People and approvals", RGBColor(0xFB, 0xF1, 0xE6))]
    for x, w, t, tint in cols:
        column(s, x, top, w, colh, t, tint)

    # 1. Sources
    src = [("ERP", "Orders, job costs, inventory, POs, suppliers (exports)"),
           ("QMS", "Inspections, NCRs, CAPAs"),
           ("CMMS", "Work orders, PMs, operator notes"),
           ("Line telemetry", "Capper vibration, temperature, current"),
           ("Documents", "SOPs, manuals, purchasing policy"),
           ("Photos", "Inspection and maintenance photos")]
    for i, (t, d) in enumerate(src):
        y = top + 0.45 + i * 0.73
        b = box(s, 0.45, y, 2.05, 0.62, fill=WHITE, line=RGBColor(0xD5, 0xDD, 0xE8))
        text(s, 0, 0, 0, 0, [[(t, {"bold": True, "size": 10, "color": NAVY})], [(d, {"size": 8, "color": INK})]],
             shape=b, margin=0.07, spacing=0.95)
    text(s, 0.45, top + colh - 0.2, 2.1, 0.2, [[("Synthetic data for a fictional company", {"size": 7.5, "italic": True, "color": GREY})]])

    # 2. Data
    service(s, 3.0, top + 0.45, 2.7, 1.05, "Amazon S3 data lake",
            "ERP and plant tables as Parquet, documents, photos. Encrypted at rest (SSE-S3).",
            "standin", "Today: local CSV files (setup script ready)")
    service(s, 3.0, top + 1.6, 2.7, 1.05, "Amazon Athena",
            "SQL over ERP and plant tables via the AWS Glue Data Catalog. Parameterized queries only.",
            "standin", "Today: DuckDB over the same tables")
    service(s, 3.0, top + 2.75, 2.7, 1.05, "Amazon Bedrock Knowledge Bases",
            "SOPs, past CAPAs, manuals and policies, with citations (S3 Vectors).",
            "standin", "Today: local keyword search")
    service(s, 3.0, top + 3.9, 2.7, 0.88, "AWS IoT SiteWise",
            "Live equipment telemetry (optional).", "planned", "Today: telemetry files")

    # 3. Agents
    service(s, 6.2, top + 0.45, 3.25, 1.45, "Amazon Bedrock AgentCore Runtime",
            "Hosts four Strands agents: Estimating (Ep 1), Quality (Ep 2), Maintenance & Sourcing "
            "(Ep 3), Reporting (Ep 4).", "planned", "Today: Strands agents run in the app process")
    service(s, 6.2, top + 2.0, 3.25, 1.2, "Deterministic tools",
            "Cost model, capacity, containment, repair options, bid scoring, policy gates. "
            "The model never does the math.", "live")
    claude = service(s, 6.2, top + 3.3, 3.25, 1.48, "Claude on Amazon Bedrock",
                     "Claude Sonnet 5.5 via US cross-Region inference (us-west-2). Reads text and "
                     "photos; plans tool calls; drafts quotes, CAPAs, plans and reports.", "live",
                     fill=RGBColor(0xE6, 0xF6, 0xF3), edge=TEAL)
    text(s, 6.28, top + 4.5, 2.3, 0.22, [[("+ Amazon Bedrock Guardrails (optional)", {"size": 7.5, "color": GREY})]])

    # 4. People
    service(s, 9.95, top + 0.45, 2.93, 1.45, "Web app with approval gates",
            "Estimator releases the quote, QE signs the CAPA, technician picks the repair, buyer "
            "approves the PO, plant manager sends the report.", "live",
            "Planned hosting: Amazon ECS on AWS Fargate + Amazon Cognito")
    service(s, 9.95, top + 2.0, 2.93, 1.2, "AWS Step Functions",
            "Approval-gated write-back to the ERP: released quote, PO, stock transfer.",
            "standin", "Today: local approval records")
    service(s, 9.95, top + 3.3, 2.93, 1.48, "Amazon Quick",
            "Weekly KPI dashboard; the VP asks follow-up questions in plain language.",
            "standin", "Today: dashboard preview + KPI CSV export")

    # Arrows
    arrow(s, 2.62, top + 2.4, 2.95, top + 2.4)
    arrow(s, 5.75, top + 2.15, 6.15, top + 2.15)
    arrow(s, 7.83, top + 1.93, 7.83, top + 1.97)
    arrow(s, 7.83, top + 3.23, 7.83, top + 3.27)
    arrow(s, 9.5, top + 1.2, 9.9, top + 1.2)
    arrow(s, 11.4, top + 1.93, 11.4, top + 1.97)
    arrow(s, 11.4, top + 3.23, 11.4, top + 3.27)

    # Governance band
    gy = top + colh + 0.15
    box(s, 0.3, gy, 12.73, 0.55, fill=NAVY, radius=0.2)
    text(s, 0.5, gy + 0.05, 12.4, 0.45,
         [[("Security and governance (target design)   ", {"bold": True, "size": 10.5, "color": WHITE}),
           ("Data stays in your account and Region  ·  IAM least privilege per tool  ·  encryption "
            "at rest  ·  AWS CloudTrail audit  ·  every tool call logged with its sources (live today)  ·  "
            "nothing is written to a system of record without a person's approval",
            {"size": 9.5, "color": RGBColor(0xDC, 0xE6, 0xF2)})]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 0.3, 7.12, 12.7, 0.3,
         [[("Fictional company and synthetic data. A pattern built on Amazon Bedrock, not Anthropic's "
            "Claude for Manufacturing plugin.", {"size": 8, "italic": True, "color": GREY})]])
    # Legend
    lx = 9.15
    text(s, lx - 0.65, 0.98, 0.65, 0.2, [[("Legend:", {"size": 7.5, "color": GREY})]])
    for kind in ("live", "standin", "planned"):
        lx += badge(s, lx, 0.98, kind) + 0.08


# ------------------------------------------------------------------------------ slide 2
PANELS = [
    {"when": "MON 08:12", "ep": "Ep 1  The RFQ", "who": "estimator", "tint": RGBColor(0xFF, 0xE3, 0xE8),
     "say": "380,000 cases of sparkling water! What do we quote?",
     "claude": "Spots 5 things the customer forgot. Past look-alike jobs ran ~4% over, so the price covers it.",
     "ok": "Mei Lin releases the quote"},
    {"when": "THU 09:00", "ep": "Ep 2  The Rejects", "who": "quality", "tint": RGBColor(0xDF, 0xF0, 0xFC),
     "say": "Why are only heads 7 and 12 failing?",
     "claude": "Worn chuck inserts. Finds a 2024 CAPA nobody remembered and warns: the gearbox is next.",
     "ok": "Kenji signs the CAPA"},
    {"when": "THU 14:20", "ep": "Ep 3  Line Down", "who": "technician", "tint": RGBColor(0xFF, 0xEB, 0xD2),
     "say": "Grrrind... the capper stopped!",
     "claude": "Reads the drain plug photo: a bearing, not the gears. Rebuild in place, back by 2 am.",
     "ok": "Arif approves the repair"},
    {"when": "FRI 10:00", "ep": "Ep 3  New Spare", "who": "buyer", "tint": RGBColor(0xE6, 0xF5, 0xDC),
     "say": "The cheapest supplier is the fastest. Can we?",
     "claude": "Not qualified, so it's out. Three bids checked against policy: Gear Garden wins.",
     "ok": "Ji-woo approves the PO"},
    {"when": "FRI 22:30", "ep": "Ep 4  The Friday Report", "who": "plant_manager", "tint": RGBColor(0xEC, 0xE6, 0xFA),
     "say": "What did this week cost? Do we need Saturday shifts?",
     "claude": "About $8k cash plus $10k of lost capacity. The job is still on time: no overtime.",
     "ok": "Priya sends the report"},
]
NAMES = {"estimator": "Mei Lin · Estimator", "quality": "Kenji · Quality Engineer",
         "technician": "Arif · Technician", "buyer": "Ji-woo · Buyer",
         "plant_manager": "Priya · Plant Manager"}


def storyboard(prs, art):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = CREAM

    s.shapes.add_picture(str(art["cloud"]), Inches(0.3), Inches(0.12), height=Inches(1.0))
    text(s, 1.25, 0.18, 9.5, 0.55, [[("One bubbly week at Cloud Nine Fizz Works", {"size": 26, "bold": True, "color": BROWN})]])
    text(s, 1.27, 0.72, 10.5, 0.35, [[("A fictional drinks plant in Penang, Malaysia. Five days, four Claude skills on "
                                       "Amazon Bedrock, and a person approves every step.", {"size": 12, "color": GREY})]])
    s.shapes.add_picture(str(art["bottle"]), Inches(12.15), Inches(0.1), height=Inches(1.05))

    pw, gap, x0, y0, ph = 2.42, 0.13, 0.32, 1.32, 5.25
    for i, p in enumerate(PANELS):
        x = x0 + i * (pw + gap)
        box(s, x, y0, pw, ph, fill=WHITE, line=BROWN, line_w=1.75, radius=0.07)
        hd = box(s, x + 0.1, y0 + 0.1, pw - 0.2, 0.62, fill=p["tint"], radius=0.25)
        text(s, 0, 0, 0, 0, [[(p["when"], {"size": 9, "bold": True, "color": GREY})],
                             [(p["ep"], {"size": 11.5, "bold": True, "color": BROWN})]],
             shape=hd, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, margin=0.02, spacing=0.9)

        # Speech bubble pointing down at the character.
        b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGULAR_CALLOUT, Inches(x + 0.15), Inches(y0 + 0.83),
                               Inches(pw - 0.3), Inches(0.72))
        b.adjustments[0], b.adjustments[1] = -0.18, 0.78
        b.fill.solid()
        b.fill.fore_color.rgb = WHITE
        b.line.color.rgb = BROWN
        b.line.width = Pt(1.25)
        sp = b._element.spPr
        sp.append(sp.makeelement(qn("a:effectLst"), {}))
        text(s, 0, 0, 0, 0, [[(p["say"], {"size": 9.5, "color": BROWN})]], shape=b,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, margin=0.05)

        s.shapes.add_picture(str(art[p["who"]]), Inches(x + 0.5), Inches(y0 + 1.68), height=Inches(1.65))
        text(s, x + 0.1, y0 + 3.32, pw - 0.2, 0.25, [[(NAMES[p["who"]], {"size": 8.5, "bold": True, "color": GREY})]],
             align=PP_ALIGN.CENTER)

        # What Claude did.
        cb = box(s, x + 0.12, y0 + 3.62, pw - 0.24, 1.0, fill=RGBColor(0xE4, 0xF4, 0xFB), radius=0.18)
        s.shapes.add_picture(str(art["cloud"]), Inches(x + 0.14), Inches(y0 + 3.55), height=Inches(0.38))
        text(s, 0, 0, 0, 0, [[("Claude  ", {"size": 8.5, "bold": True, "color": TEAL}),
                             (p["claude"], {"size": 8.5, "color": INK})]], shape=cb,
             margin=0.08, anchor=MSO_ANCHOR.MIDDLE, spacing=0.95)
        cb.text_frame.margin_left = Inches(0.38)

        # Approval stamp.
        st_ = box(s, x + 0.14, y0 + 4.72, 0.42, 0.42, fill=None, line=STAMP, line_w=2,
                  shape=MSO_SHAPE.OVAL)
        text(s, 0, 0, 0, 0, [[("OK!", {"size": 9, "bold": True, "color": STAMP})]], shape=st_,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, margin=0)
        st_.rotation = -12
        text(s, x + 0.6, y0 + 4.74, pw - 0.7, 0.4, [[(p["ok"], {"size": 9, "bold": True, "color": BROWN})]],
             anchor=MSO_ANCHOR.MIDDLE)

        if i < len(PANELS) - 1:
            ch = s.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(x + pw - 0.02), Inches(y0 + 2.4),
                                    Inches(0.17), Inches(0.3))
            ch.fill.solid()
            ch.fill.fore_color.rgb = RGBColor(0xF0, 0xB4, 0x5A)
            ch.line.fill.background()

    rb = box(s, 0.32, 6.68, 12.7, 0.42, fill=RGBColor(0xFF, 0xE9, 0xB8), radius=0.5)
    text(s, 0, 0, 0, 0, [[("Claude on Amazon Bedrock  ·  in your own AWS account  ·  every number traced "
                          "to its source  ·  people approve every step", {"size": 11, "bold": True, "color": BROWN})]],
         shape=rb, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 0.32, 7.13, 12.7, 0.3, [[("Fictional company, people and data. Illustrations drawn for this demo. A pattern "
                                      "built on Amazon Bedrock, not Anthropic's Claude for Manufacturing plugin.",
                                      {"size": 8, "italic": True, "color": GREY})]], align=PP_ALIGN.CENTER)


def main() -> None:
    import sys
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    art = draw_all(HERE / "assets")
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    architecture(prs)
    storyboard(prs, art)
    prs.save(out)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
