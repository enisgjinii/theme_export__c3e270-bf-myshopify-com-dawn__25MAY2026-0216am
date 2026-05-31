#!/usr/bin/env python3
"""Generate three client-ready PDFs: Store, Configurator, and End-to-End flow."""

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
DATE_STR = datetime.now().strftime("%B %d, %Y")

BRAND_NAVY = colors.HexColor("#0D47A1")
BRAND_BLUE = colors.HexColor("#1565C0")
BRAND_DARK = colors.HexColor("#1C1C1C")
BRAND_GRAY = colors.HexColor("#616161")
BRAND_LIGHT = colors.HexColor("#F5F7FA")
ACCENT = colors.HexColor("#FF4081")

STORE_URL = "https://c3e270-bf.myshopify.com/"
CONFIGURATOR_URL = f"{STORE_URL}pages/configurator"
APP_URL = "https://besu-customs.vercel.app/"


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
            fontSize=28,
            leading=34,
            textColor=colors.white,
            alignment=TA_CENTER,
        ),
        "cover_sub": ParagraphStyle(
            "CoverSub",
            parent=base["Normal"],
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#E3F2FD"),
            alignment=TA_CENTER,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontSize=18,
            leading=22,
            textColor=BRAND_NAVY,
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontSize=13,
            leading=16,
            textColor=BRAND_DARK,
            spaceBefore=8,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontSize=10,
            leading=13,
            alignment=TA_JUSTIFY,
            textColor=BRAND_DARK,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["BodyText"],
            fontSize=9.5,
            leading=12,
            leftIndent=12,
            textColor=BRAND_DARK,
        ),
        "caption": ParagraphStyle(
            "Caption",
            parent=base["Normal"],
            fontSize=8.5,
            leading=10,
            textColor=BRAND_GRAY,
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
    }


def cover_block(styles, title: str, subtitle: str, doc_label: str) -> list:
    return [
        Spacer(1, 1.35 * inch),
        Paragraph(title, styles["cover_title"]),
        Paragraph(subtitle, styles["cover_sub"]),
        Spacer(1, 0.2 * inch),
        Paragraph(f"<font size='10'>{doc_label}</font>", styles["cover_sub"]),
        Paragraph(f"<font size='10'>{DATE_STR}</font>", styles["cover_sub"]),
        Spacer(1, 0.35 * inch),
        Table(
            [
                ["Live store", STORE_URL],
                ["Configurator page", CONFIGURATOR_URL],
                ["3D application", APP_URL],
            ],
            colWidths=[1.4 * inch, 4.8 * inch],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#102A43")),
                    ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#90CAF9")),
                    ("TEXTCOLOR", (1, 0), (1, -1), colors.white),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ]
            ),
        ),
        PageBreak(),
    ]


def section(styles, title: str, body: str, bullets: list[str] | None = None) -> list:
    els = [Paragraph(title, styles["h1"]), Paragraph(body, styles["body"])]
    if bullets:
        for b in bullets:
            els.append(Paragraph(f"• {b}", styles["bullet"]))
    els.append(Spacer(1, 6))
    return els


def shot(
    styles,
    filename: str,
    caption: str,
    page_break: bool = False,
    max_h: float = 3.8 * inch,
) -> list:
    path = SCREENSHOTS / filename
    els = [PageBreak()] if page_break else []
    if path.exists():
        els.append(scaled_image(path, 6.5 * inch, max_h))
    else:
        els.append(Paragraph(f"<i>Screenshot missing: {filename}</i>", styles["caption"]))
    els.append(Paragraph(caption, styles["caption"]))
    return els


def flow_table(styles, rows: list[list[str]]) -> list:
    t = Table(rows, colWidths=[1.35 * inch, 5.0 * inch])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CFD8DC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return [t, Spacer(1, 10)]


def make_doc(
    output_path: Path,
    footer: str,
    story: list,
    cover_draw: bool = True,
) -> None:
    styles = build_styles()

    def on_first(canvas, doc):
        if not cover_draw:
            on_later(canvas, doc, footer)
            return
        canvas.saveState()
        w, h = A4
        canvas.setFillColor(BRAND_NAVY)
        canvas.rect(0, 0, w, h, fill=1, stroke=0)
        canvas.setFillColor(BRAND_BLUE)
        canvas.rect(0, h * 0.28, w, h * 0.14, fill=1, stroke=0)
        canvas.setFillColor(ACCENT)
        canvas.circle(w - 36, h - 36, 22, fill=1, stroke=0)
        canvas.restoreState()

    def on_later(canvas, doc, label=footer):
        canvas.saveState()
        w, h = A4
        canvas.setStrokeColor(BRAND_BLUE)
        canvas.setLineWidth(1.5)
        canvas.line(36, h - 38, w - 36, h - 38)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(BRAND_GRAY)
        canvas.drawString(36, 22, label)
        canvas.drawRightString(w - 36, 22, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=44,
        bottomMargin=40,
    )
    doc.build(
        story,
        onFirstPage=on_first,
        onLaterPages=lambda c, d: on_later(c, d, footer),
    )
    print(f"  → {output_path.name} ({output_path.stat().st_size // 1024} KB)")


def build_pdf_1_store(styles) -> list:
    story = cover_block(
        styles,
        "Besu Customs",
        "Shopify Store Guide",
        "Document 1 of 3 — For client review",
    )
    story += section(
        styles,
        "Overview",
        "Besu Customs is a Shopify storefront (Dawn theme) serving Miami-area schools. Customers browse school "
        "collections, the full catalog, or open the 3D configurator to design custom team apparel before checkout.",
        [
            "66+ products in the complete catalog, including configurator-linked variants.",
            "School-specific navigation: Rockway, Henry H. Filer, Shenandoah, True North Classical Academy.",
            "Pickup at school locations (typically ready in 24 hours).",
            "Express checkout: Shop Pay and PayPal on cart and checkout pages.",
        ],
    )
    story += shot(styles, "01-homepage.png", "Homepage — Back to School hero and featured products.")
    story += shot(
        styles,
        "12-rockway-school-collection.png",
        "School collection example — Rockway Middle School product listing.",
        page_break=True,
    )
    story += shot(
        styles,
        "09-complete-catalog.png",
        "Complete Catalog — all store products with filtering.",
    )
    story += shot(
        styles,
        "11-product-backpack.png",
        "Standard product page — Sports Backpack with size options and Add to cart.",
        page_break=True,
    )
    story += shot(
        styles,
        "shopify-product-basketball-jersey.png",
        "Configurator product — Basketball Jersey and Shorts ($49) used after custom design.",
    )
    story += shot(
        styles,
        "10-contact.png",
        "Contact page — customer inquiry form.",
        page_break=True,
    )
    story += shot(
        styles,
        "shopify-cart-with-item.png",
        "Shopping cart — line item, student name instructions field, estimated total.",
    )
    story += shot(
        styles,
        "shopify-checkout-page.png",
        "Shopify checkout — contact, school pickup, payment, order summary with tax.",
        page_break=True,
    )
    story += section(
        styles,
        "Store URLs (quick reference)",
        "Share these links with your client for live testing.",
    )
    story += flow_table(
        styles,
        [
            ["Page", "URL"],
            ["Home", STORE_URL],
            ["Catalog", f"{STORE_URL}collections/all"],
            ["Configurator", CONFIGURATOR_URL],
            ["Contact", f"{STORE_URL}pages/contact"],
            ["Cart", f"{STORE_URL}cart"],
        ],
    )
    return story


def build_pdf_2_configurator(styles) -> list:
    steps = [
        (
            "00-shopify-configurator-page.png",
            "Shopify embed — configurator page with 3D app iframe.",
            "Step 0 — Open configurator on the store",
            "Navigate to Configurator in the main menu. The Vercel-hosted 3D app loads inside the Shopify page.",
        ),
        (
            "step-01-jerseys.png",
            "Step 1 — Select product (e.g. Basketball Jersey) and printing method (Sublimated).",
            "Step 1 — Jerseys &amp; apparel",
            "Choose the garment type and decoration method. Pricing updates based on product and print type.",
        ),
        (
            "step-02-ai-design.png",
            "Step 2 — AI Design assistant for concept generation.",
            "Step 2 — AI design",
            "Optional AI-assisted concepts to accelerate the design process.",
        ),
        (
            "step-03-colors.png",
            "Step 3 — Primary, secondary, and accent colors on the 3D model.",
            "Step 3 — Colors",
            "Live color application across jersey zones with instant 3D preview.",
        ),
        (
            "step-04-style.png",
            "Step 4 — Style presets (stripes, panels, gradients).",
            "Step 4 — Style",
            "Apply template layouts to speed up common team looks.",
        ),
        (
            "step-05-logo.png",
            "Step 5 — Logo upload and placement on the garment.",
            "Step 5 — Logo",
            "Upload school or team logos; position on front, back, or sleeves.",
        ),
        (
            "step-06-patterns.png",
            "Step 6 — Pattern library overlays.",
            "Step 6 — Patterns",
            "Camo, geometric, and other pattern overlays with scale controls.",
        ),
        (
            "step-07-text.png",
            "Step 7 — Custom text (team name, mascot).",
            "Step 7 — Text",
            "Add typography with font, size, color, and placement controls.",
        ),
        (
            "step-08-images.png",
            "Step 8 — Additional image uploads.",
            "Step 8 — Images",
            "Upload custom graphics beyond standard logos.",
        ),
        (
            "step-09-review-initial.png",
            "Step 9 — Review order form (contact, roster, address).",
            "Step 9 — Review (before submit)",
            "Enter customer details, team roster (name + number + sizes), shipping, and confirm accuracy.",
        ),
        (
            "step-09-review-filled.png",
            "Step 9 — Completed review with roster and confirmation checkbox.",
            "Step 9 — Review (completed)",
            "All required fields filled; ready to submit.",
        ),
        (
            "step-10-order-submitted.png",
            "Order submitted — confirmation message; Shopify checkout follows on embedded store.",
            "Step 10 — Submit",
            "Submit sends production files by email and triggers Shopify cart + checkout when embedded on the store.",
        ),
    ]

    story = cover_block(
        styles,
        "Besu Customs",
        "3D Configurator Guide",
        "Document 2 of 3 — Nine-step customization walkthrough",
    )
    story += section(
        styles,
        "Configurator summary",
        "The Besu Customs 3D configurator is a nine-step wizard plus review. The same interface runs at "
        f"{APP_URL} and inside Shopify at {CONFIGURATOR_URL}.",
        [
            "Steps: Jerseys → AI Design → Colors → Style → Logo → Patterns → Text → Images → Review.",
            "3D preview updates in real time for colors, logos, text, and patterns.",
            "Review captures roster, sizes, contact info, and shipping address.",
            "Submit emails production assets (UV map, tech pack, SVG, PDF spec) to the customer and Besu Customs.",
        ],
    )
    for i, (fname, cap, title, body) in enumerate(steps):
        story += section(styles, title, body)
        story += shot(styles, fname, cap, page_break=i > 0)
    return story


def build_pdf_3_end_to_end(styles) -> list:
    story = cover_block(
        styles,
        "Besu Customs",
        "Complete End-to-End Flow",
        "Document 3 of 3 — Store + configurator + checkout + production",
    )
    story += section(
        styles,
        "Executive summary",
        "This document describes the full customer journey from browsing the Shopify store through 3D customization, "
        "order submission, production file delivery, and Shopify payment. Use all three PDFs together for a complete "
        "client handoff.",
        [
            "PDF 1 — Shopify store navigation, catalog, cart, and checkout.",
            "PDF 2 — Nine-step 3D configurator with screenshots for each step.",
            "PDF 3 (this document) — Integrated flow, production outputs, and technical integration.",
        ],
    )
    story += section(
        styles,
        "End-to-end flow (8 phases)",
        "The typical custom uniform order follows this path:",
    )
    story += flow_table(
        styles,
        [
            ["Phase", "What happens"],
            ["1. Discover", "Customer visits store homepage or school collection."],
            ["2. Configure", "Opens Configurator → completes 9 customization steps."],
            ["3. Review", "Enters contact, roster, sizes, address; confirms design."],
            ["4. Submit", "System captures 3D views, UV map, tech pack, SVG, PDF spec."],
            ["5. Email", "Production package emailed to customer + Besu Customs team."],
            ["6. Cart", "Shopify bridge adds matching product variant to cart."],
            ["7. Checkout", "Customer pays on Shopify (pickup + tax calculated)."],
            ["8. Fulfill", "Besu Customs produces from attached UV/SVG/PDF files."],
        ],
    )
    story += shot(
        styles,
        "02-configurator-embedded.png",
        "Phase 2 — Configurator embedded on Shopify store page.",
    )
    story += shot(
        styles,
        "08-configurator-review-colors.png",
        "Mid-flow — Colors and materials visible during customization.",
        page_break=True,
    )
    story += shot(
        styles,
        "step-09-review-filled.png",
        "Phase 3–4 — Review step with roster before submit.",
    )
    story += shot(
        styles,
        "step-10-order-submitted.png",
        "Phase 4 — Order submitted successfully.",
        page_break=True,
    )
    story += section(
        styles,
        "Production files emailed on submit",
        "Each order automatically generates and emails the following production assets:",
    )
    story += flow_table(
        styles,
        [
            ["File", "Purpose"],
            ["Design-front/back/left/right.jpg", "3D preview angles for approval"],
            ["Design-UV-Map.png", "Flat UV texture for sublimation print"],
            ["Design-UV-Wireframe.png", "Panel outlines for production alignment"],
            ["Design-2D-Tech-Pack.png", "Texture + wireframe composite"],
            ["Design-Production-Pattern.svg", "Vector production pattern"],
            ["Order-Specs.pdf", "Roster, Pantone colors, shipping, pricing"],
        ],
    )
    story += shot(
        styles,
        "shopify-cart-with-item.png",
        "Phase 6 — Cart after configurator (Basketball Jersey, Youth Small, $49).",
        page_break=True,
    )
    story += shot(
        styles,
        "shopify-checkout-page.png",
        "Phase 7 — Shopify checkout ($52.43 incl. tax, school pickup).",
    )
    story += section(
        styles,
        "Technical integration (for developers)",
        "The Shopify theme embeds the configurator iframe and loads configurator-bridge.js on /pages/configurator. "
        "When the app posts besu:checkout, the bridge clears the cart, adds the correct variant via /cart/add.js, "
        "and redirects to /checkout?skip_shop_pay=true.",
        [
            "3D app: besu-customs.vercel.app (Next.js on Vercel).",
            "Variant mapping: product ID → configurator-{id} Shopify handle + size option.",
            "SMTP required for live order emails (otherwise API simulates send).",
        ],
    )
    story += section(
        styles,
        "Client checklist",
        "Use this checklist when presenting the platform to your client:",
    )
    for item in [
        "Walk through PDF 1 on the live store (homepage → catalog → product → cart).",
        "Walk through PDF 2 on /pages/configurator (complete one demo design).",
        "Submit a test order with a real email to verify production attachments.",
        "Complete checkout on Shopify to confirm payment flow.",
        "Confirm school pickup location and pricing with the client.",
    ]:
        story.append(Paragraph(f"☐ {item}", styles["bullet"]))
    story.append(Spacer(1, 20))
    story.append(
        Paragraph(
            f"<i>Generated {DATE_STR} — Besu Customs platform documentation for client delivery.</i>",
            styles["caption"],
        )
    )
    return story


def main():
    styles = build_styles()
    print("Generating client PDF package...")
    make_doc(
        BASE_DIR / "Besu_Customs_01_Shopify_Store_Guide.pdf",
        "Besu Customs — Doc 1: Shopify Store",
        build_pdf_1_store(styles),
    )
    make_doc(
        BASE_DIR / "Besu_Customs_02_3D_Configurator_Guide.pdf",
        "Besu Customs — Doc 2: 3D Configurator",
        build_pdf_2_configurator(styles),
    )
    make_doc(
        BASE_DIR / "Besu_Customs_03_Complete_End_to_End_Flow.pdf",
        "Besu Customs — Doc 3: End-to-End Flow",
        build_pdf_3_end_to_end(styles),
    )
    print(f"\nDone. Output folder:\n  {BASE_DIR}")


if __name__ == "__main__":
    main()
