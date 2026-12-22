"""Generate one-page documents together with their answer keys.

Each template adds elements to a Page. The Page draws the element and records
the same string in the answer key, so the two cannot drift apart. All people
are invented: Faker names, example.com style addresses, 555-01xx phone numbers
and ID numbers from ranges that are never issued.
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

import pdfplumber
from faker import Faker
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, Frame, FrameBreak, HRFlowable,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

FONTS = {
    "sans": ("Helvetica", "Helvetica-Bold"),
    "serif": ("Times-Roman", "Times-Bold"),
    "mono": ("Courier", "Courier-Bold"),
}


class Page:
    def __init__(self, doc_type, font="sans", size=10.5, columns=1):
        self.doc_type, self.columns, self.size = doc_type, columns, size
        self.regular, self.bold = FONTS[font]
        self.flow, self.blocks, self.tables, self.pii = [], [], [], []
        self.header_height = 0

    def style(self, **kw):
        base = dict(fontName=self.regular, fontSize=self.size,
                    leading=self.size * 1.32, spaceAfter=self.size * 0.65)
        return ParagraphStyle("s", **{**base, **kw})

    def text(self, s, bold=False, center=False, **kw):
        if bold:
            kw["fontName"] = self.bold
        if center:
            kw["alignment"] = TA_CENTER
        self.flow.append(Paragraph(escape(s).replace("\n", "<br/>"), self.style(**kw)))
        self.blocks.append(s)

    def rule(self):
        self.flow.append(HRFlowable(width="100%", thickness=0.7, color=colors.black, spaceAfter=7))

    def gap(self, h=8):
        self.flow.append(Spacer(1, h))

    def fields(self, rows, label_width=70):
        """Label/value lines such as an email header. Not scored as a table."""
        st = self.style(spaceAfter=0)
        lab = self.style(spaceAfter=0, fontName=self.bold)
        t = Table([[Paragraph(escape(a), lab), Paragraph(escape(b), st)] for a, b in rows],
                  colWidths=[label_width, None], hAlign="LEFT")
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("TOPPADDING", (0, 0), (-1, -1), 1),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                               ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
        self.flow += [t, Spacer(1, 8)]
        self.blocks += [f"{a} {b}" for a, b in rows]

    def side_by_side(self, left, right):
        """Court caption: the left cell is read in full before the right one."""
        st = self.style(spaceAfter=0)
        t = Table([[Paragraph(escape(left).replace("\n", "<br/>"), st),
                    Paragraph(escape(right).replace("\n", "<br/>"), st)]],
                  colWidths=[245, 220])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("LINEAFTER", (0, 0), (0, 0), 0.8, colors.black),
                               ("LINEBELOW", (0, 0), (0, 0), 0.8, colors.black),
                               ("LEFTPADDING", (1, 0), (1, 0), 18)]))
        self.flow += [t, Spacer(1, 12)]
        self.blocks += [left, right]

    def table(self, rows, widths, grid=True):
        st = self.style(spaceAfter=0, fontSize=self.size - 1)
        hd = self.style(spaceAfter=0, fontSize=self.size - 1, fontName=self.bold)
        t = Table([[Paragraph(escape(c), hd if i == 0 else st) for c in r]
                   for i, r in enumerate(rows)], colWidths=widths, hAlign="LEFT")
        lines = [("GRID", (0, 0), (-1, -1), 0.6, colors.black)] if grid else \
                [("LINEBELOW", (0, 0), (-1, 0), 0.9, colors.black)]
        t.setStyle(TableStyle(lines + [("VALIGN", (0, 0), (-1, -1), "TOP")]))
        self.flow += [t, Spacer(1, 10)]
        self.blocks += [" ".join(r) for r in rows]
        self.tables.append(rows)

    def end_header(self, height):
        """In multi-column pages, everything so far spans the full width."""
        self.header_height = height
        self.flow.append(FrameBreak())

    def mark(self, kind, *values):
        self.pii += [{"kind": kind, "value": v} for v in values]

    def save(self, doc_id, out):
        w, h = letter
        m = 62
        frames = []
        top = h - m
        if self.header_height:
            frames.append(Frame(m, top - self.header_height, w - 2 * m, self.header_height, 0, 0, 0, 0))
            top -= self.header_height
        gutter = 22
        cw = (w - 2 * m - gutter * (self.columns - 1)) / self.columns
        frames += [Frame(m + i * (cw + gutter), m, cw, top - m, 0, 0, 0, 0) for i in range(self.columns)]
        pdf = out / f"{doc_id}.pdf"
        doc = BaseDocTemplate(str(pdf), pagesize=letter, title=doc_id, invariant=1)
        doc.addPageTemplates(PageTemplate(frames=frames))
        doc.build(self.flow)
        with pdfplumber.open(pdf) as p:
            if len(p.pages) != 1:
                raise ValueError(f"{doc_id} overflows one page")
            words = [{"text": x["text"],
                      "box": [x["x0"] / w, x["top"] / h, x["x1"] / w, x["bottom"] / h]}
                     for x in p.pages[0].extract_words()]
        text = "\n".join(self.blocks)
        for item in self.pii:
            if item["value"] not in " ".join(text.split()):
                raise ValueError(f"{doc_id}: PII {item['value']!r} is not on the page")
        key = dict(id=doc_id, doc_type=self.doc_type, text=text, blocks=self.blocks,
                   tables=self.tables, pii=self.pii, words=words)
        (out / f"{doc_id}.json").write_text(json.dumps(key, indent=1, ensure_ascii=False) + "\n")


class Cast:
    """Consistent invented people and numbers for one document."""

    def __init__(self, seed):
        self.r = random.Random(seed)
        self.f = Faker("en_US")
        self.f.seed_instance(seed)

    def person(self, domain):
        first, last = self.f.first_name(), self.f.last_name()
        return dict(name=f"{first} {last}", first=first, last=last,
                    email=f"{first[0]}{last}@{domain}".lower(), phone=self.phone())

    def phone(self):
        return f"({self.r.choice([212, 312, 415, 617, 713, 773])}) 555-01{self.r.randint(0, 99):02d}"

    def ssn(self):  # 9xx area numbers are never issued as SSNs
        return f"9{self.r.randint(0, 99):02d}-{self.r.randint(10, 69)}-{self.r.randint(1000, 9999)}"

    def ref(self, prefix):
        return f"{prefix}-{self.r.randint(10000, 99999)}-{self.r.choice('ABCDEFGHJK')}{self.r.randint(1, 9)}"

    def date(self):
        # Fixed range: relative dates would change the corpus from day to day.
        return date(2024, 11, 1) + timedelta(days=self.r.randint(0, 729))

    def address(self):
        return self.f.street_address(), f"{self.f.city()}, {self.f.state_abbr(False)} {self.f.postcode()}"

    def money(self, lo, hi):
        return self.r.randint(lo * 100, hi * 100) / 100


def long_date(d):
    return f"{d:%B} {d.day}, {d.year}"


def usd(x):
    return f"${x:,.2f}"


# ---------------------------------------------------------------- templates

def email_scheduling(c):
    p = Page("email", "sans")
    a, b = c.person("harlowpike.example.com"), c.person("midlandfreight.example.com")
    d = c.date()
    p.text(f"{a['name']} <{a['email']}>", bold=True, fontSize=12)
    p.rule()
    p.text("Deposition dates and the missing driver logs", bold=True, fontSize=14, leading=18)
    p.text("1 message")
    p.fields([("From:", f"{a['name']} <{a['email']}>"), ("To:", f"{b['name']} <{b['email']}>"),
              ("Date:", f"{d:%a}, {d:%b} {d.day}, {d.year} at 4:47 PM")], 45)
    p.text(f"Hi {b['first']},")
    p.text("Opposing counsel came back with three possible dates for your deposition: the 9th, the "
           "14th, or the 22nd. I'd take the 14th. It gives us a full week to prepare and it's the only "
           "one that doesn't collide with the mediation.")
    p.text("Two things I need from you before then:")
    p.text("1. The driver logs for the week of the accident. What you sent stops on Thursday, and the "
           "collision was Saturday.")
    p.text("2. Whoever took the 6:10 AM dispatch call. The incident report says \"night desk\" and "
           "nothing else.")
    p.text("Please don't edit, rename or re-save anything when you pull the logs. Just forward them as "
           "they are, even if they look wrong.")
    p.text(f"If it's easier to talk, my cell is {a['phone']}. I'm in court until about 2 tomorrow.")
    p.text(f"Thanks,\n{a['first']}")
    p.text(f"{a['name']}\nSenior Associate, Harlow Pike LLP\nDirect: {a['phone']}", fontSize=9, leading=12)
    p.gap(24)
    p.text("https://mail.example.com/mail/u/0/?view=pt&search=all&permthid=thread-f%3A17823", fontSize=7.5)
    p.mark("name", a["name"], b["name"])
    p.mark("email", a["email"], b["email"])
    p.mark("phone", a["phone"])
    return p


def email_thread(c):
    p = Page("email", "sans", 10)
    a, b, x = (c.person("corvane.example.com"), c.person("corvane.example.com"),
               c.person("outlook.example.com"))
    d = c.date()
    ref = c.ref("PO")
    p.text(a["name"], bold=True, fontSize=13)
    p.rule()
    p.fields([("From:", f"{b['name']} <{b['email']}>"),
              ("Sent:", f"{d:%A}, {long_date(d)} 8:12 AM"),
              ("To:", a["name"]), ("Cc:", f"{x['name']} <{x['email']}>"),
              ("Subject:", f"RE: FW: {ref} - short shipment, who signed for this??"),
              ("Attachments:", "IMG_2291.jpg; packing slip (2).pdf")], 82)
    p.text(f"{a['first']} -")
    p.text("Not us. The slip has a signature on it but it isn't anyone on my shift, and we were at 38 "
           "pallets when I left at 5:30. Photo attached. You can see the gap by door 6.")
    p.text("I'd hold the payment until they explain the other 14.")
    p.text(b["first"])
    p.text("-----Original Message-----", spaceAfter=2)
    p.text(f"From: {a['name']} <{a['email']}>\nSent: {d:%A}, {long_date(d)} 7:03 AM\n"
           f"To: {b['name']} <{b['email']}>\nSubject: FW: {ref} - short shipment, who signed for this??")
    p.text("See below. They're saying all 52 pallets were delivered and accepted. Did we count them? "
           "I need an answer before the 9:00 call because their lawyer is going to be on it.")
    p.text("-----Original Message-----", spaceAfter=2)
    p.text(f"From: {x['name']} <{x['email']}>\nTo: {a['name']} <{a['email']}>\nSubject: {ref}")
    p.text(f"Per our records {ref} shipped complete and was signed for at 5:52 PM. The balance is now "
           f"11 days past due. If there is a problem with the count we should have heard about it within "
           f"48 hours, see section 7(b) of the supply agreement. Call me at {x['phone']}.")
    p.text("This message and any attachments are confidential and intended only for the addressee. If "
           "you received it in error, please notify the sender and delete it.", fontSize=7.5, leading=9.5)
    p.mark("name", a["name"], b["name"], x["name"])
    p.mark("email", a["email"], b["email"], x["email"])
    p.mark("phone", x["phone"])
    p.mark("id", ref)
    return p


def email_with_table(c):
    p = Page("email", "serif", 11)
    a, b = c.person("tolliverbain.example.com"), c.person("ridgelinehomes.example.com")
    d = c.date()
    ref = c.ref("CLM")
    amounts = [c.money(400, 9000) for _ in range(4)]
    p.fields([("From:", f"{a['name']} [{a['email']}]"), ("To:", f"{b['name']} [{b['email']}]"),
              ("Sent:", f"{d.month}/{d.day}/{d.year} 11:26:09 AM"),
              ("Subject:", f"Water damage at the Alder Street unit / {ref}")], 60)
    p.rule()
    p.text(f"Good morning {b['first']},")
    p.text("I went through everything you dropped off on Friday. Here is where each item stands with "
           "the carrier. The numbers come from your receipts, not from the adjuster's estimate, which "
           "is lower on every line.")
    items = ["Emergency water extraction", "Drywall and insulation, 2nd floor",
             "Oak flooring, 340 sq ft", "Hotel, 11 nights"]
    status = ["Paid", "Disputed", "Disputed", "Receipt missing"]
    p.table([["Item", "Amount", "Status"]] + [[i, usd(m), s] for i, m, s in zip(items, amounts, status)]
            + [["Total claimed", usd(sum(amounts)), ""]], [230, 90, 110])
    p.text("The flooring is the real fight. They're calling it wear and tear. If you have any photos "
           "from before the leak, even ones where the floor is only in the background, send them over.")
    p.text(f"The hotel should be easy. Ask the front desk for a folio and reference claim {ref}. "
           f"Then call me at {a['phone']} and we'll file the supplement together.")
    p.text(f"Best regards,\n{a['name']}\nTolliver Bain, P.C.")
    p.mark("name", a["name"], b["name"])
    p.mark("email", a["email"], b["email"])
    p.mark("phone", a["phone"])
    p.mark("id", ref)
    return p


def email_hr(c):
    p = Page("email", "mono", 9.5)
    a, b = c.person("brightwell.example.com"), c.person("brightwell.example.com")
    m = c.person("brightwell.example.com")
    d = c.date()
    ssn = c.ssn()
    street, city = c.address()
    p.fields([("FROM:", f"{a['name']} <{a['email']}>"), ("TO:", f"{b['name']} <{b['email']}>"),
              ("DATE:", f"{d.isoformat()} 21:38"), ("SUBJ:", "formal complaint - unpaid overtime")], 55)
    p.text(f"Ms. {b['last']},")
    p.text("You asked me to put this in writing so here it is. Since March I have worked every "
           "Saturday and been told to clock out at noon and finish the count \"off the books.\" That "
           "is about 4 hours a week, 26 weeks, and none of it is on my checks.")
    p.text(f"I raised this with {m['name']} twice. The first time I was told it would be fixed. The "
           "second time my hours were cut from 40 to 28 the next week. I don't think that was a "
           "coincidence.")
    p.text("I kept my own notes with dates and times and I have texts asking me to come in. I can "
           "send copies but I am not giving up the originals.")
    p.text("You said payroll needs my information again to look up the records:")
    p.text(f"{a['name']}\nSSN {ssn}\n{street}\n{city}\n{a['phone']}")
    p.text("I would like a response by the end of next week. I'm still willing to work this out here "
           "but I have spoken to a lawyer.")
    p.text(a["name"])
    p.mark("name", a["name"], b["name"], m["name"])
    p.mark("email", a["email"], b["email"])
    p.mark("phone", a["phone"])
    p.mark("id", ssn)
    p.mark("address", street, city)
    return p


def letter_demand(c):
    p = Page("letter", "serif", 11.5)
    a, b = c.person("oakesmarch.example.com"), c.person("lowell.example.com")
    street, city = c.address()
    d = c.date()
    ref = c.ref("INV")
    due = c.money(8000, 60000)
    p.text("OAKES MARCH & VANCE LLP", bold=True, center=True, fontSize=15, leading=19, spaceAfter=2)
    p.text(f"Attorneys at Law | {c.phone()} | www.oakesmarch.example.com", center=True, fontSize=9)
    p.rule()
    p.text(long_date(d))
    p.text("VIA CERTIFIED MAIL, RETURN RECEIPT REQUESTED", bold=True)
    p.text(f"{b['name']}\nLowell Restaurant Supply\n{street}\n{city}")
    p.text(f"Re: Demand for payment, Invoice {ref}", bold=True)
    p.text(f"Dear {b['name']}:")
    p.text(f"This firm represents Kestrel Refrigeration, Inc. On the date of delivery you accepted two "
           f"walk-in freezer units and signed the attached acknowledgment. Payment of {usd(due)} was due "
           f"thirty days later. Our client has received nothing, and its last three calls were not returned.")
    p.text("Your email of last month says the units \"never held temperature.\" The service log shows "
           "otherwise. A technician visited twice, recorded -4\u00b0F on both occasions, and your kitchen "
           "manager initialed each entry.")
    p.text(f"Unless we receive {usd(due)} in full within fourteen (14) days of the date of this letter, "
           "we are authorized to file suit for the balance, interest at 1.5% per month, and attorneys' "
           "fees under \u00a7 9.2 of the purchase agreement.")
    p.text("Please preserve all documents, messages and temperature records relating to the units.")
    p.text("Very truly yours,")
    p.gap(16)
    p.text(f"{a['name']}\n{a['email']}")
    p.mark("name", a["name"], b["name"])
    p.mark("email", a["email"])
    p.mark("id", ref)
    p.mark("address", street, city)
    return p


def letter_records(c):
    p = Page("letter", "sans", 10.5)
    a, b = c.person("stbrendan.example.com"), c.person("example.com")
    street, city = c.address()
    d, dob = c.date(), date(1955, 1, 1) + timedelta(days=c.r.randint(0, 14000))
    mrn, ssn = c.ref("MRN"), c.ssn()
    p.text(f"{b['name']}\n{street}\n{city}\n{b['phone']}")
    p.text(long_date(d))
    p.text("St. Brendan Regional Clinic\nAttn: Release of Information\n400 Harbor Road, Suite 12")
    p.text("Subject: Request for my complete medical records", bold=True)
    p.text("To whom it may concern,")
    p.text("I am asking for a full copy of my chart from January 2021 to the present. This is my second "
           "request. The first one, mailed in the spring, was answered with four pages, and I was a "
           "patient there for almost three years.")
    p.text(f"Patient: {b['name']}\nDate of birth: {dob:%m/%d/%Y}\nRecord number: {mrn}\nSSN: {ssn}")
    p.text("Please include imaging reports, nursing notes, medication lists and any correspondence with "
           "my insurer. I would rather have electronic copies, but paper is fine if that is faster.")
    p.text(f"If there is a fee, tell me before you process this. {a['name']} at your front desk said it "
           "would be waived because the first response was incomplete.")
    p.text(f"You can reach me at {b['email']} or at the number above, after 3:30 on weekdays.")
    p.text("Sincerely,")
    p.gap(14)
    p.text(b["name"])
    p.mark("name", a["name"], b["name"])
    p.mark("email", b["email"])
    p.mark("phone", b["phone"])
    p.mark("id", mrn, ssn)
    p.mark("address", street, city)
    return p


def court_motion(c):
    p = Page("court_filing", "serif", 12)
    a, b, j = c.person("x.example.com"), c.person("fennlegal.example.com"), c.person("x.example.com")
    no = f"3:{c.r.randint(20, 25)}-cv-{c.r.randint(100, 9999):05d}"
    p.text("IN THE UNITED STATES DISTRICT COURT\nFOR THE EASTERN DISTRICT OF WESTMARK",
           bold=True, center=True, spaceAfter=16)
    p.side_by_side(f"{a['name'].upper()},\nPlaintiff,\nv.\nDUNMORE LOGISTICS, LLC,\nDefendant.",
                   f"Case No. {no}\nHon. {j['name']}\nJURY TRIAL DEMANDED")
    p.text("PLAINTIFF'S MOTION TO COMPEL PRODUCTION OF DOCUMENTS", bold=True, center=True)
    p.text(f"Plaintiff {a['name']} moves under Fed. R. Civ. P. 37(a)(3)(B)(iv) for an order compelling "
           "Defendant to produce documents responsive to Requests 4, 7 and 11, and states:", firstLineIndent=30)
    p.text("1. Plaintiff served the Requests ninety-one days ago. Defendant's responses were due "
           "within thirty days. See Ex. A.", firstLineIndent=30)
    p.text("2. Defendant has produced 212 pages, of which 198 are a public employee handbook. It has "
           "produced no emails, although its own witness testified that dispatch instructions were "
           "\"always\" sent by email. Ex. B at 44:12-45:3.", firstLineIndent=30)
    p.text("3. Counsel conferred by telephone on two occasions and were unable to resolve the dispute.",
           firstLineIndent=30)
    p.text("WHEREFORE, Plaintiff requests that the Court grant this Motion and award reasonable "
           "expenses under Rule 37(a)(5)(A).", firstLineIndent=30)
    p.text(f"Respectfully submitted,\n/s/ {b['name']}\n{b['name']} (Bar No. {c.r.randint(100000, 999999)})\n"
           f"FENN LEGAL GROUP\n{b['email']} | {b['phone']}", leftIndent=230)
    p.mark("name", a["name"], b["name"], j["name"])
    p.mark("email", b["email"])
    p.mark("phone", b["phone"])
    p.mark("id", no)
    return p


def court_declaration(c):
    p = Page("court_filing", "mono", 10)
    a, b = c.person("x.example.com"), c.person("x.example.com")
    no = f"{c.r.randint(21, 25)}-CI-{c.r.randint(1000, 99999):05d}"
    d = c.date()
    p.text("SUPERIOR COURT OF THE STATE OF WESTMARK\nCOUNTY OF HALLAM", bold=True, center=True, spaceAfter=14)
    p.side_by_side(f"In re the Estate of\n{b['name'].upper()},\nDeceased.",
                   f"Index No. {no}\nDECLARATION OF\n{a['name'].upper()}")
    p.text(f"I, {a['name']}, declare as follows:")
    p.text("1. I lived next door to the decedent for nineteen years. I am not related to the decedent "
           "and I am not named in either will.")
    p.text(f"2. On the evening of {long_date(d)}, I was asked to come over and sign a paper as a "
           "witness. The decedent was sitting at the kitchen table and knew who I was.")
    p.text("3. The paper was two pages, stapled at the top left corner. I signed the second page in "
           "blue ink. Nobody else signed while I was in the room.")
    p.text("4. I have been shown the document marked Exhibit C. It has three pages. The signature on "
           "the last page looks like mine, but I do not remember a third page.")
    p.text("I declare under penalty of perjury that the foregoing is true and correct.")
    p.text(f"Executed on {long_date(d)}.")
    p.gap(14)
    p.text("______________________________\n" + a["name"])
    p.mark("name", a["name"])
    p.mark("id", no)
    return p


def invoice(c):
    p = Page("invoice", "sans", 10)
    a, b = c.person("quillreporting.example.com"), c.person("hartwelllaw.example.com")
    ref, d = c.ref("INV"), c.date()
    street, city = c.address()
    rows, total = [["Date", "Description", "Qty", "Rate", "Amount"]], 0
    for desc, lo, hi in [("Court reporter, half day", 1, 2), ("Certified transcript, per page", 80, 240),
                         ("Expedited delivery (3-day)", 1, 1), ("Exhibit scanning, per page", 40, 160),
                         ("Video sync to transcript", 1, 3), ("Conference room, per hour", 2, 6)]:
        q = c.r.randint(lo, hi)
        rate = {1: 385.0, 80: 4.65, 40: 0.35, 2: 60.0}[lo] if desc != "Video sync to transcript" else 145.0
        total += q * rate
        rows.append([f"{c.date():%m/%d/%y}", desc, str(q), usd(rate), usd(q * rate)])
    p.text("Quill & Stenson Court Reporting", bold=True, fontSize=15, leading=20)
    p.fields([("Invoice no.", ref), ("Date", long_date(d)), ("Terms", "Net 30")], 80)
    p.text(f"Bill to:\n{b['name']}\nHartwell Law Office\n{street}\n{city}")
    p.table(rows, [62, 205, 40, 72, 82], grid=False)
    p.text(f"Total due: {usd(total)}", bold=True)
    p.text(f"Questions about this invoice? Contact {a['name']} at {a['email']} or {a['phone']}. Late "
           "balances accrue interest at 1% per month. Original transcripts are released when the "
           "invoice is paid in full.")
    p.mark("name", a["name"], b["name"])
    p.mark("email", a["email"])
    p.mark("phone", a["phone"])
    p.mark("id", ref)
    p.mark("address", street, city)
    return p


def report_two_column(c):
    p = Page("report", "serif", 10.5, columns=2)
    a = c.person("lakeshoretransit.example.com")
    d = c.date()
    p.text("Platform 4 Incident Review", bold=True, fontSize=18, leading=23, spaceAfter=3)
    p.text(f"Lakeshore Transit Authority, Office of Safety. Prepared by {a['name']}, {long_date(d)}")
    p.rule()
    p.end_header(66)
    p.text("Summary", bold=True, fontSize=12)
    p.text("A passenger fell between the train and the platform edge at 7:52 AM on a weekday. The "
           "injuries were serious but not life-threatening. The gap at the point of the fall measured "
           "5.5 inches. The Authority's own standard is 3 inches.")
    p.text("What happened", bold=True, fontSize=12)
    p.text("The 7:49 arrived three minutes late and stopped about 20 feet short of its usual mark. That "
           "put the second car alongside the curved end of the platform, where the gap is widest. The "
           "operator followed procedure and opened all doors.")
    p.text("Cameras show about 60 people on the platform. The recorded gap warning did not play. "
           "Maintenance records show that the speaker had been reported twice, eleven weeks and four "
           "weeks earlier, and that neither ticket was closed.")
    p.text("The station agent reached the passenger in under a minute and signaled the operator by "
           "hand. The train did not move.")
    p.flow.append(FrameBreak())
    p.text("Earlier warnings", bold=True, fontSize=12)
    p.text("A 2019 survey listed the curved section as a priority repair. Funding was approved the next "
           "year and then moved to elevator work. We found no written record of who made that decision.")
    p.text("Six riders filed gap complaints in the past 24 months. Each received the same form letter.")
    p.text("Recommendations", bold=True, fontSize=12)
    p.text("1. Fix the speaker now. It is a two-hour job.")
    p.text("2. Install platform edge extenders on the curved section before the end of the fiscal year.")
    p.text("3. Require operators who stop short to pull forward before they open the doors.")
    p.text("4. Send any ticket marked \"safety\" to this office if it is still open after 10 days.")
    p.text(f"Comments on this draft go to {a['email']} or {a['phone']}.")
    p.mark("name", a["name"])
    p.mark("email", a["email"])
    p.mark("phone", a["phone"])
    return p


TEMPLATES = [email_scheduling, email_thread, email_with_table, email_hr, letter_demand,
             letter_records, court_motion, court_declaration, invoice, report_two_column]


def generate(out, seed=2026):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for i, template in enumerate(TEMPLATES, 1):
        template(Cast(seed + i)).save(f"{i:02d}_{template.__name__}", out)
    return len(TEMPLATES)
