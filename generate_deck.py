"""
generate_deck.py — build the Risiti pitch deck as a polished .pptx.

    pip install python-pptx
    python generate_deck.py        ->  Risiti-Pitch.pptx

Edit TEAM / CONTRACT / DEMO_LINK below, then re-run to regenerate.
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# --- fill these in -----------------------------------------------------------
TEAM = "Team Risiti"
CONTRACT = "<ADD_YOUR_CONTRACT_ADDRESS>"
REPO = "https://github.com/magesa133/risiti"
DEMO_LINK = "<add demo video link>"

# --- theme -------------------------------------------------------------------
BG     = RGBColor(0x0D, 0x11, 0x17)   # dark navy
TEXT   = RGBColor(0xF0, 0xF4, 0xF8)   # near-white
MUTED  = RGBColor(0x9A, 0xA7, 0xB4)
ACCENT = RGBColor(0xE8, 0x41, 0x42)   # Avalanche red

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = prs.slide_width, prs.slide_height


def background(slide, color=BG):
    """Set the slide background via native fill (robust in PowerPoint)."""
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def textbox(slide, left, top, width, height, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    return tf


def run(p, text, size, color, bold=False, italic=False):
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.color.rgb = color
    r.font.bold = bold
    r.font.italic = italic
    r.font.name = "Segoe UI"
    return r


def rect(slide, left, top, width, height, color):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def footer(slide, n):
    tf = textbox(slide, Inches(0.6), Inches(7.02), Inches(11.0), Inches(0.4))
    run(tf.paragraphs[0], "Risiti · Avalanche Student Hackathon — Tanzania", 10, MUTED)
    nb = textbox(slide, Inches(12.3), Inches(7.02), Inches(0.7), Inches(0.4))
    nb.paragraphs[0].alignment = PP_ALIGN.RIGHT
    run(nb.paragraphs[0], str(n), 10, MUTED)


def content_slide(n, title, bullets, notes=""):
    """bullets: list of plain strings (top level) or (text, 1) for sub-bullets."""
    s = prs.slides.add_slide(BLANK)
    background(s)
    rect(s, 0, 0, Inches(0.18), SH, ACCENT)            # left accent strip

    tf = textbox(s, Inches(0.6), Inches(0.55), Inches(12.1), Inches(0.9))
    run(tf.paragraphs[0], title, 32, TEXT, bold=True)
    rect(s, Inches(0.62), Inches(1.45), Inches(1.0), Inches(0.06), ACCENT)  # underline

    body = textbox(s, Inches(0.7), Inches(1.95), Inches(11.9), Inches(4.8))
    first = True
    for b in bullets:
        text, level = (b if isinstance(b, tuple) else (b, 0))
        p = body.paragraphs[0] if first else body.add_paragraph()
        first = False
        p.space_after = Pt(12)
        if level == 0:
            run(p, "•  ", 20, ACCENT, bold=True)
            run(p, text, 20, TEXT)
        else:
            p.level = 1
            run(p, "–  ", 17, MUTED)
            run(p, text, 17, MUTED)
    footer(s, n)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def title_slide():
    s = prs.slides.add_slide(BLANK)
    background(s)
    rect(s, 0, 0, Inches(0.18), SH, ACCENT)

    # brand row
    dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.7), Inches(2.35), Inches(0.34), Inches(0.34))
    dot.fill.solid(); dot.fill.fore_color.rgb = ACCENT; dot.line.fill.background()
    dot.shadow.inherit = False

    tf = textbox(s, Inches(1.2), Inches(2.0), Inches(11.4), Inches(2.2))
    run(tf.paragraphs[0], "Risiti", 60, TEXT, bold=True)
    p = tf.add_paragraph()
    run(p, "Verifiable receipts for every sale — settled in USDC on Avalanche.", 23, MUTED)

    meta = textbox(s, Inches(1.2), Inches(4.6), Inches(11.4), Inches(2.0))
    for i, (label, val) in enumerate([
        ("Track", "Financial Inclusion & Payments"),
        ("Network", "Avalanche Fuji (C-Chain) · Core wallet"),
        ("Team", TEAM),
    ]):
        p = meta.paragraphs[0] if i == 0 else meta.add_paragraph()
        p.space_after = Pt(8)
        run(p, label + ":   ", 16, ACCENT, bold=True)
        run(p, val, 16, TEXT)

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

out = "Risiti-Pitch.pptx"
try:
    prs.save(out)
except PermissionError:
    out = "Risiti-Pitch-new.pptx"
    prs.save(out)
    print("NOTE: 'Risiti-Pitch.pptx' is open in PowerPoint (locked). Saved to '%s'." % out)
    print("      Close PowerPoint and re-run to overwrite the original.")
print("Saved %s  (%d slides)" % (out, len(prs.slides._sldIdLst)))
