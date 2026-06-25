"""
generate_deck.py — build the Risiti pitch deck as a .pptx.

    pip install python-pptx
    python generate_deck.py        ->  Risiti-Pitch.pptx

Edit TEAM / CONTRACT / DEMO_LINK below, then re-run to regenerate.
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

# --- fill these in -----------------------------------------------------------
TEAM = "<your names here>"
CONTRACT = "<ADD_YOUR_CONTRACT_ADDRESS>"
REPO = "https://github.com/magesa133/risiti"
DEMO_LINK = "<add demo video link>"

# --- theme -------------------------------------------------------------------
BG     = RGBColor(0x0D, 0x11, 0x17)   # dark navy
PANEL  = RGBColor(0x16, 0x1B, 0x22)
TEXT   = RGBColor(0xE6, 0xED, 0xF3)   # near-white
MUTED  = RGBColor(0x9A, 0xA7, 0xB4)
ACCENT = RGBColor(0xE8, 0x41, 0x42)   # Avalanche red
GOOD   = RGBColor(0x3F, 0xB9, 0x50)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = prs.slide_width, prs.slide_height


def _fill(shape, color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def bg(slide, color=BG):
    r = slide.shapes.add_shape(1, 0, 0, SW, SH)
    _fill(r, color)
    slide.shapes._spTree.remove(r._element)
    slide.shapes._spTree.insert(2, r._element)


def textbox(slide, left, top, width, height, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    return tf


def set_run(run, text, size, color, bold=False, italic=False, font="Segoe UI"):
    run.text = text
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = font


def footer(slide, n):
    tf = textbox(slide, Inches(0.6), Inches(7.0), Inches(12.1), Inches(0.4))
    p = tf.paragraphs[0]
    set_run(p.add_run(), "Risiti · Avalanche Student Hackathon — Tanzania", 10, MUTED)
    p2 = tf.add_paragraph()
    # slide number on the right via a second box
    nb = textbox(slide, Inches(12.4), Inches(7.0), Inches(0.6), Inches(0.4))
    pr = nb.paragraphs[0]
    pr.alignment = PP_ALIGN.RIGHT
    set_run(pr.add_run(), str(n), 10, MUTED)


def accent_bar(slide, top=Inches(1.35)):
    bar = slide.shapes.add_shape(1, Inches(0.6), top, Inches(0.9), Inches(0.09))
    _fill(bar, ACCENT)


def content_slide(n, title, bullets, notes=""):
    """bullets: list of (text, level) or plain strings (level 0)."""
    s = prs.slides.add_slide(BLANK)
    bg(s)
    # title
    tf = textbox(s, Inches(0.6), Inches(0.5), Inches(12.1), Inches(0.9))
    set_run(tf.paragraphs[0].add_run(), title, 32, TEXT, bold=True)
    accent_bar(s)
    # body
    body = textbox(s, Inches(0.7), Inches(1.7), Inches(11.9), Inches(5.0))
    first = True
    for b in bullets:
        text, level = (b if isinstance(b, tuple) else (b, 0))
        p = body.paragraphs[0] if first else body.add_paragraph()
        first = False
        p.level = level
        p.space_after = Pt(10)
        bullet = "•   " if level == 0 else "–   "
        run = p.add_run()
        set_run(run, bullet + text, 20 if level == 0 else 17,
                TEXT if level == 0 else MUTED, bold=False)
        if level == 0:
            run.font.color.rgb = TEXT
    footer(s, n)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def title_slide():
    s = prs.slides.add_slide(BLANK)
    bg(s)
    # red dot
    dot = s.shapes.add_shape(9, Inches(0.6), Inches(2.5), Inches(0.32), Inches(0.32))
    _fill(dot, ACCENT)
    tf = textbox(s, Inches(1.1), Inches(2.2), Inches(11.5), Inches(2.0))
    set_run(tf.paragraphs[0].add_run(), "Risiti", 60, TEXT, bold=True)
    p = tf.add_paragraph()
    set_run(p.add_run(),
            "Verifiable receipts for every sale — settled in USDC on Avalanche.", 24, MUTED)
    # meta
    meta = textbox(s, Inches(1.1), Inches(4.7), Inches(11.5), Inches(2.0))
    for label, val, col in [
        ("Track", "Financial Inclusion & Payments", TEXT),
        ("Network", "Avalanche Fuji (C-Chain) · Core wallet", TEXT),
        ("Team", TEAM, TEXT),
    ]:
        p = meta.add_paragraph() if meta.paragraphs[0].runs else meta.paragraphs[0]
        r1 = p.add_run(); set_run(r1, label + ":  ", 16, ACCENT, bold=True)
        r2 = p.add_run(); set_run(r2, val, 16, col)
        p.space_after = Pt(6)
    s.notes_slide.notes_text_frame.text = (
        "Risiti means 'receipt' in Swahili. We give every small vendor a receipt "
        "the bank will believe.")
    footer(s, 1)


# --- build -------------------------------------------------------------------
title_slide()

content_slide(2, "The problem", [
    "Millions of Tanzanian vendors (mama lishe, duka, bodaboda) trade in cash.",
    "Cash leaves no record; paper receipts are easily faked.",
    "No record → no proof of income → no access to credit.",
    "They are creditworthy, but invisible to formal finance.",
], "A mama lishe sells lunch every day for years and still can't get a loan — "
   "because she can't prove a single shilling of it.")

content_slide(3, "Why it matters in Africa", [
    "Tanzania has a huge informal economy; most micro-traders are unbanked.",
    "Credit unlocks growth — stock, equipment, a second stall.",
    "The missing piece isn't money — it's a trustworthy, ownable record.",
], "Ground it in a real person the judges can picture.")

content_slide(4, "Target users", [
    "Primary: micro-vendors who need to prove income.",
    "Secondary: lenders / SACCOs / microfinance who need trustworthy records.",
    "Customer: anyone buying from the vendor (pays, gets a receipt too).",
])

content_slide(5, "The solution", [
    "Risiti turns each sale into a receipt anyone can verify — forever.",
    ("Vendor creates a charge.", 1),
    ("Customer pays USDC on Avalanche (Core wallet, x402 flow).", 1),
    ("Server verifies the transfer on-chain → issues a SHA-256 receipt.", 1),
    ("Verified sales build a credit report a lender can trust.", 1),
])

content_slide(6, "Demo flow — show, don't tell", [
    ("New sale → vendor address + 2,600 TZS.", 1),
    ("Pay with Core → confirm USDC transfer on Fuji (~2s finality).", 1),
    ("Receipt → open the real transaction on Snowtrace.", 1),
    ("Verify → 'Authentic'; edit one byte → 'Tampered'.", 1),
    ("Vendor credit report → score, trend, printable & shareable.", 1),
], "Have this running live. A working demo beats any slide.")

content_slide(7, "Avalanche / blockchain implementation", [
    "Payment: real USDC (ERC-20) transferred on Avalanche Fuji C-Chain.",
    "Wallet: Core, Avalanche's native wallet (EIP-1193).",
    "Verification: server reads the chain — token, recipient, amount, no reuse.",
    "Smart contract: ReceiptRegistry anchors each receipt fingerprint on-chain.",
    "Why Avalanche: ~1–2s finality, near-zero fees, native USDC, EVM tooling.",
], "We didn't bolt blockchain on — the payment, the proof, and the verification "
   "all live on Avalanche.")

content_slide(8, "Impact", [
    "Each vendor gets an ownable, tamper-proof sales history.",
    "Lenders get verifiable income data → can extend credit safely.",
    "Receipts are public & verifiable — fraud is caught by a hash mismatch.",
    "A path from informal cash to formal creditworthiness.",
])

content_slide(9, "Roadmap", [
    "Mobile-money on-ramp (M-Pesa/Tigo/Airtel → USDC) — pay in TZS.",
    "Vendor accounts + exportable credit report for SACCOs.",
    "Offline queue + SMS/USSD for feature phones.",
    "Hosted deployment so customers pay from their own phones; mainnet.",
])

content_slide(10, "Risiti: every sale becomes proof.", [
    "Every vendor becomes bankable. Built on Avalanche, for Africa.",
    "We're looking for: pilot vendors, a microfinance partner, and mentorship.",
    ("Repo: " + REPO, 1),
    ("Contract (Fuji): " + CONTRACT, 1),
    ("Demo: " + DEMO_LINK, 1),
], "Thank you — Risiti: verifiable receipts, real credit.")

prs.save("Risiti-Pitch.pptx")
print("Saved Risiti-Pitch.pptx  (%d slides)" % len(prs.slides._sldIdLst))
