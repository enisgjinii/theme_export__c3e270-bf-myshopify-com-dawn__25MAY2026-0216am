#!/usr/bin/env python3
"""Generate Besu Customs configurator full walkthrough PDF with screenshots."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = Path(__file__).resolve().parent
SCREENSHOTS = BASE_DIR / "screenshots"
OUTPUT_PDF = BASE_DIR / "Besu_Customs_Configurator_Full_Walkthrough.pdf"

BRAND_NAVY = colors.HexColor("#0D47A1")
BRAND_BLUE = colors.HexColor("#1565C0")
BRAND_DARK = colors.HexColor("#1C1C1C")
BRAND_GRAY = colors.HexColor("#616161")
ACCENT = colors.HexColor("#FF4081")


def scaled_image(path: Path, max_width: float, max_height: float) -> Image:
    pil = PILImage.open(path)
    w, h = pil.size
    ratio = min(max_width / w, max_height / h, 1.0)
    return Image(str(path), width=w * ratio, height=h * ratio)


def build_styles():
    base = getSampleStyleSheet()
    return {
        "cover_title": ParagraphStyle(
            "CoverTitle",
            parent=base["Title"],
            fontSize=30,
            leading=36,
            textColor=colors.white,
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
        "cover_sub": ParagraphStyle(
            "CoverSub",
            parent=base["Normal"],
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#E3F2FD"),
            alignment=TA_CENTER,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontSize=20,
            leading=24,
            textColor=BRAND_NAVY,
            spaceBefore=4,
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontSize=14,
            leading=17,
            textColor=BRAND_DARK,
            spaceBefore=10,
            spaceAfter=5,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontSize=10.5,
            leading=14,
            alignment=TA_JUSTIFY,
            textColor=BRAND_DARK,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["BodyText"],
            fontSize=10,
            leading=13,
            leftIndent=14,
            textColor=BRAND_DARK,
        ),
        "caption": ParagraphStyle(
            "Caption",
            parent=base["Normal"],
            fontSize=9,
            leading=11,
            textColor=BRAND_GRAY,
            alignment=TA_CENTER,
            spaceBefore=4,
            spaceAfter=12,
        ),
        "note": ParagraphStyle(
            "Note",
            parent=base["Normal"],
            fontSize=9.5,
            leading=12,
            textColor=BRAND_GRAY,
            backColor=colors.HexColor("#FFF8E1"),
            borderPadding=8,
        ),
    }


STEPS = [
    (
        "Step 0 — Shopify configurator page",
        "00-shopify-configurator-page.png",
        "The configurator lives at /pages/configurator on the Besu Customs Shopify store. "
        "It embeds the 3D app (besu-customs.vercel.app) in a full-width iframe via the Dawn theme "
        "and configurator-bridge.js.",
    ),
    (
        "Step 1 — Jerseys &amp; apparel",
        "step-01-jerseys.png",
        "Select product type (e.g. Basketball Jersey and Shorts) and printing method "
        "(Sublimated). The 3D preview updates in the center panel.",
    ),
    (
        "Step 2 — AI design",
        "step-02-ai-design.png",
        "Optional AI-assisted design suggestions. User can describe a look or pick generated concepts.",
    ),
    (
        "Step 3 — Colors",
        "step-03-colors.png",
        "Primary, secondary, and accent colors applied to jersey zones. Live preview on the 3D model.",
    ),
    (
        "Step 4 — Style",
        "step-04-style.png",
        "Preset style templates (stripes, panels, gradients) applied to the garment.",
    ),
    (
        "Step 5 — Logo",
        "step-05-logo.png",
        "Upload or place team/school logos on front, back, or sleeves with drag positioning.",
    ),
    (
        "Step 6 — Patterns",
        "step-06-patterns.png",
        "Pattern library overlays (camo, geometric, etc.) with scale and opacity controls.",
    ),
    (
        "Step 7 — Text",
        "step-07-text.png",
        "Custom text (team name, mascot) with font, size, color, and placement on the jersey.",
    ),
    (
        "Step 8 — Images",
        "step-08-images.png",
        "Additional image uploads for custom graphics beyond standard logos.",
    ),
    (
        "Step 9 — Review (empty)",
        "step-09-review-initial.png",
        "Order summary: contact info, team name, roster (player name + number), shipping address, "
        "and confirmation checkbox before submit.",
    ),
    (
        "Step 9 — Review (completed)",
        "step-09-review-filled.png",
        "Demo order filled: Demo Customer, demo.order@besucustoms.test, team Demo Cobras, "
        "player JOHNSON #23, Miami FL address, confirmation checked.",
    ),
    (
        "Step 10 — Order submitted",
        "step-10-order-submitted.png",
        "Success screen: “Order submitted successfully.” On Shopify embed, the app posts "
        "besu:checkout to the parent, which adds the configured variant to cart and redirects to checkout.",
    ),
]

SHOPIFY_FLOW = [
    (
        "Shopify product page",
        "shopify-product-basketball-jersey.png",
        "Matching Shopify product: Basketball Jersey and Shorts ($49). Size variants Youth/Adult. "
        "Pickup at school locations. Add to cart completes the bridge when not using iframe checkout.",
    ),
    (
        "Shopping cart",
        "shopify-cart-with-item.png",
        "Cart shows configured line item, size Youth Small, estimated total $49.00 USD. "
        "Special instructions field for student name. Express checkout: Shop Pay, PayPal.",
    ),
    (
        "Shopify checkout",
        "shopify-checkout-page.png",
        "Checkout reached after Check out: contact, pickup at Henry H Filer Middle School (free), "
        "payment options (card, Shop Pay, PayPal). Order summary: subtotal $49.00, tax $3.43, "
        "total USD $52.43. Payment not completed in this test (no card entered).",
    ),
]


def screenshot_block(styles, filename: str, caption: str, page_break: bool = False):
    path = SCREENSHOTS / filename
    els = []
    if page_break:
        els.append(PageBreak())
    if path.exists():
        els.append(scaled_image(path, 6.6 * inch, 4.0 * inch))
    else:
        els.append(Paragraph(f"<i>Missing: {filename}</i>", styles["caption"]))
    els.append(Paragraph(caption, styles["caption"]))
    return els


def on_first_page(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(BRAND_NAVY)
    canvas.rect(0, 0, w, h, fill=1, stroke=0)
    canvas.setFillColor(BRAND_BLUE)
    canvas.rect(0, h * 0.30, w, h * 0.14, fill=1, stroke=0)
    canvas.setFillColor(ACCENT)
    canvas.circle(w - 36, h - 36, 24, fill=1, stroke=0)
    canvas.restoreState()


def on_later_pages(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setStrokeColor(BRAND_BLUE)
    canvas.setLineWidth(1.5)
    canvas.line(36, h - 38, w - 36, h - 38)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(BRAND_GRAY)
    canvas.drawString(36, 22, "Besu Customs — Configurator Full Walkthrough")
    canvas.drawRightString(w - 36, 22, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf():
    styles = build_styles()
    date_str = datetime.now().strftime("%B %d, %Y")
    story = []

    story.append(Spacer(1, 1.4 * inch))
    story.append(Paragraph("Besu Customs", styles["cover_title"]))
    story.append(
        Paragraph("3D Configurator — Full 9-Step Walkthrough &amp; Checkout", styles["cover_sub"])
    )
    story.append(Spacer(1, 0.25 * inch))
    story.append(Paragraph(f"<font size='11'>{date_str}</font>", styles["cover_sub"]))
    story.append(Spacer(1, 0.35 * inch))
    story.append(
        Table(
            [
                ["Configurator URL", "https://c3e270-bf.myshopify.com/pages/configurator"],
                ["3D app", "https://besu-customs.vercel.app/"],
                ["Test product", "configurator-basketball-jersey ($49)"],
            ],
            colWidths=[1.55 * inch, 4.45 * inch],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#102A43")),
                    ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#90CAF9")),
                    ("TEXTCOLOR", (1, 0), (1, -1), colors.white),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ]
            ),
        )
    )
    story.append(PageBreak())

    story.append(Paragraph("Executive summary", styles["h1"]))
    story.append(
        Paragraph(
            "This document records an end-to-end walkthrough of the Besu Customs 3D product configurator "
            "and the Shopify cart/checkout flow. All nine customization steps were completed on the live "
            "configurator app, a demo order was submitted, and the matching Shopify product was added to "
            "cart and taken through checkout (payment fields shown only; no live charge).",
            styles["body"],
        )
    )
    story.append(Spacer(1, 8))
    for b in [
        "9 wizard steps: Jerseys → AI Design → Colors → Style → Logo → Patterns → Text → Images → Review",
        "Review requires name, email, at least one roster player, and confirmation checkbox",
        "Embedded on Shopify: submit triggers cart add + redirect to /checkout via configurator-bridge.js",
        "Standalone Vercel app shows success message but does not open Shopify checkout without parent frame",
    ]:
        story.append(Paragraph(f"• {b}", styles["bullet"]))
    story.append(PageBreak())

    story.append(Paragraph("Configurator steps (with screenshots)", styles["h1"]))
    story.append(
        Paragraph(
            "Screenshots captured during live browser session. The same UI appears inside the Shopify "
            "iframe on /pages/configurator.",
            styles["body"],
        )
    )
    story.append(Spacer(1, 6))

    for i, (title, fname, desc) in enumerate(STEPS):
        story.append(Paragraph(title, styles["h2"]))
        story.append(Paragraph(desc, styles["body"]))
        story.extend(screenshot_block(styles, fname, fname.replace(".png", "").replace("-", " "), page_break=i > 0))

    story.append(PageBreak())
    story.append(Paragraph("Shopify cart &amp; checkout", styles["h1"]))
    story.append(
        Paragraph(
            "After configurator submit (or direct product add), the Shopify storefront handles cart and "
            "checkout. Documented below with live store screenshots.",
            styles["body"],
        )
    )
    for title, fname, desc in SHOPIFY_FLOW:
        story.append(Paragraph(title, styles["h2"]))
        story.append(Paragraph(desc, styles["body"]))
        story.extend(screenshot_block(styles, fname, fname, page_break=True))

    story.append(PageBreak())
    story.append(Paragraph("Technical notes", styles["h1"]))
    story.append(
        Paragraph(
            "<b>configurator-bridge.js</b> listens for postMessage type <i>besu:checkout</i>, clears the cart, "
            "POSTs to /cart/add.js with variant ID and line item properties from the design, then redirects to "
            "/checkout?skip_shop_pay=true.",
            styles["body"],
        )
    )
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "<b>Limitation:</b> Automated iframe interaction inside Shopify is blocked by cross-origin policy; "
            "the 9-step flow was documented on besu-customs.vercel.app (identical UI). Checkout was verified "
            "separately by adding configurator-basketball-jersey to cart on the live store.",
            styles["note"],
        )
    )

    doc = SimpleDocTemplate(
        str(OUTPUT_PDF),
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=48,
        bottomMargin=42,
        title="Besu Customs Configurator Walkthrough",
        author="Automated walkthrough",
    )
    doc.build(story, onFirstPage=on_first_page, onLaterPages=on_later_pages)
    print(f"Wrote {OUTPUT_PDF} ({OUTPUT_PDF.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    build_pdf()
