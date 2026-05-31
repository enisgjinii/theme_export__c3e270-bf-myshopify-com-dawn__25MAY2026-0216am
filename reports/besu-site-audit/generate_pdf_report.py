#!/usr/bin/env python3
"""Generate Besu Customs site audit PDF with embedded screenshots."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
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
OUTPUT_PDF = BASE_DIR / "Besu_Customs_Site_Audit_Report.pdf"

BRAND_NAVY = colors.HexColor("#0D47A1")
BRAND_BLUE = colors.HexColor("#1565C0")
BRAND_DARK = colors.HexColor("#1C1C1C")
BRAND_GRAY = colors.HexColor("#616161")
BRAND_LIGHT = colors.HexColor("#F5F7FA")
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
            fontSize=34,
            leading=40,
            textColor=colors.white,
            alignment=TA_CENTER,
            spaceAfter=12,
        ),
        "cover_sub": ParagraphStyle(
            "CoverSub",
            parent=base["Normal"],
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#E3F2FD"),
            alignment=TA_CENTER,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontSize=22,
            leading=26,
            textColor=BRAND_NAVY,
            spaceBefore=6,
            spaceAfter=10,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontSize=15,
            leading=18,
            textColor=BRAND_DARK,
            spaceBefore=14,
            spaceAfter=6,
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
            bulletIndent=0,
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
            spaceAfter=14,
        ),
        "url": ParagraphStyle(
            "URL",
            parent=base["Normal"],
            fontSize=9,
            textColor=BRAND_BLUE,
        ),
    }


def cover_page(styles):
    date_str = datetime.now().strftime("%B %d, %Y")
    elements = [
        Spacer(1, 1.6 * inch),
        Paragraph("Besu Customs", styles["cover_title"]),
        Paragraph("Website &amp; 3D Configurator Audit", styles["cover_sub"]),
        Spacer(1, 0.35 * inch),
        Paragraph(
            "Live exploration report with screenshots<br/>"
            f"<font size='11'>{date_str}</font>",
            styles["cover_sub"],
        ),
        Spacer(1, 0.5 * inch),
        Table(
            [
                ["Store URL", "https://c3e270-bf.myshopify.com/"],
                ["Configurator", "https://c3e270-bf.myshopify.com/pages/configurator"],
                ["3D App (iframe)", "https://besu-customs.vercel.app/"],
                ["Theme", "Shopify Dawn (customized)"],
            ],
            colWidths=[1.5 * inch, 4.5 * inch],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#102A43")),
                    ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#90CAF9")),
                    ("TEXTCOLOR", (1, 0), (1, -1), colors.white),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ALIGN", (0, 0), (0, -1), "RIGHT"),
                    ("ALIGN", (1, 0), (1, -1), "LEFT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOX", (0, 0), (-1, -1), 0.5, BRAND_BLUE),
                    ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#1E3A5F")),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ]
            ),
        ),
        Spacer(1, 0.4 * inch),
        Paragraph(
            "Prepared by automated site walkthrough — homepage, catalog, school collections, "
            "product pages, contact, and full configurator workflow.",
            ParagraphStyle(
                "CoverNote",
                parent=styles["body"],
                textColor=colors.HexColor("#B0BEC5"),
                alignment=TA_CENTER,
                fontSize=9,
            ),
        ),
    ]
    return elements


def section(styles, title: str, intro: str, bullets: list[str] | None = None):
    els = [Paragraph(title, styles["h1"]), Paragraph(intro, styles["body"])]
    if bullets:
        for b in bullets:
            els.append(Paragraph(f"• {b}", styles["bullet"]))
    els.append(Spacer(1, 6))
    return els


def screenshot_block(
    styles,
    filename: str,
    caption: str,
    max_w: float = 6.8 * inch,
    max_h: float = 4.2 * inch,
    page_break_before: bool = False,
):
    path = SCREENSHOTS / filename
    if not path.exists():
        return [
            Paragraph(f"<i>Missing screenshot: {filename}</i>", styles["caption"]),
            Spacer(1, 8),
        ]
    els = []
    if page_break_before:
        els.append(PageBreak())
    els.append(scaled_image(path, max_w, max_h))
    els.append(Paragraph(caption, styles["caption"]))
    return els


def on_first_page(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(BRAND_NAVY)
    canvas.rect(0, 0, w, h, fill=1, stroke=0)
    canvas.setFillColor(BRAND_BLUE)
    canvas.rect(0, h * 0.32, w, h * 0.12, fill=1, stroke=0)
    canvas.setFillColor(ACCENT)
    canvas.circle(w - 40, h - 40, 28, fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor("#42A5F5"))
    canvas.circle(50, 80, 18, fill=1, stroke=0)
    canvas.restoreState()


def on_later_pages(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setStrokeColor(BRAND_BLUE)
    canvas.setLineWidth(2)
    canvas.line(40, h - 42, w - 40, h - 42)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(BRAND_GRAY)
    canvas.drawString(40, 24, "Besu Customs — Site Audit Report")
    canvas.drawRightString(w - 40, 24, f"Page {doc.page}")
    canvas.restoreState()


def build_story(styles):
    story = []

    # Executive summary
    story += section(
        styles,
        "Executive Summary",
        "Besu Customs operates a Shopify storefront tailored to Miami-area middle schools and academies. "
        "The store combines standard e-commerce (66 catalog products, school-specific collections, pickup locations) "
        "with a embedded 3D product configurator that runs on Vercel and communicates with Shopify checkout via a custom bridge script.",
        [
            "Primary audience: students, parents, and teachers ordering school apparel and custom team uniforms.",
            "Hero messaging on the homepage promotes a back-to-school theme with a “Shop all” call to action.",
            "The configurator supports 25+ base products across bags, caps, baseball, basketball, soccer, track, volleyball, and more.",
            "Nine-step customization flow: Jerseys/Apparel → AI Design → Colors → Style → Logo → Patterns → Text → Images → Review.",
            "Printing options include sublimated ($49) and embroidered/tackle twill ($69) for sample basketball sets.",
        ],
    )

    story.append(PageBreak())

    # Site map table
    story += section(
        styles,
        "Site Structure & Navigation",
        "The main navigation links school collections, a full product catalog, contact, a teachers collection, and the configurator.",
    )
    nav_data = [
        ["Section", "URL", "Notes"],
        ["Home", "https://c3e270-bf.myshopify.com/", "Hero + featured products"],
        ["Complete Catalog", "/collections/all", "66 products, filterable"],
        ["Configurator", "/pages/configurator", "Embeds besu-customs.vercel.app"],
        ["Contact", "/pages/contact", "Name, email, phone, comment form"],
        ["Rockway Middle School", "/collections/rockway-middle-school", "2 products (polo, sweater)"],
        ["Henry H. Filer Middle School", "/collections/henry-h-filer-middle-school", "School collection"],
        ["Shenandoah Middle", "/collections/shenandoah-middle", "School collection"],
        ["True North Classical Academy", "/collections/true-north-classical-academy", "School collection"],
        ["Teachers Shenandoah", "/collections/teachers-shenandoah-middle", "Teacher-specific items"],
    ]
    t = Table(nav_data, colWidths=[1.6 * inch, 2.8 * inch, 2.2 * inch])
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
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 16))

    # Homepage
    story += section(
        styles,
        "1. Homepage",
        "The homepage uses the Dawn theme with announcement bar, multi-row navigation, hero image (“Back to School”), "
        "and a featured products grid (backpack, caps, jerseys, basketball apparel). Footer includes email signup and social links.",
    )
    story += screenshot_block(
        styles,
        "01-homepage.png",
        "Figure 1 — Homepage hero and primary navigation at c3e270-bf.myshopify.com",
        max_h=3.8 * inch,
    )

    # Configurator
    story += section(
        styles,
        "2. Shopify Configurator Page",
        "The configurator page disables the default page content and injects a responsive iframe (80–160% aspect ratio by breakpoint) "
        "pointing to the Vercel-hosted app. The theme loads configurator-bridge.js to relay postMessage events for add-to-cart and checkout.",
    )
    story += screenshot_block(
        styles,
        "02-configurator-embedded.png",
        "Figure 2 — Configurator embedded in Shopify (initial state before product selection)",
        page_break_before=True,
    )

    story += section(
        styles,
        "3. 3D Configurator Application",
        "The standalone app (besu-customs.vercel.app) provides real-time 3D previews, step-based customization, school logo library, "
        "AI texture generation, per-part color controls, and a review step with roster/quantity forms.",
    )
    story += screenshot_block(
        styles,
        "03-configurator-app-home.png",
        "Figure 3 — Configurator step 1: choose base apparel from categorized product list",
    )
    story += screenshot_block(
        styles,
        "04-configurator-product-list.png",
        "Figure 4 — Product dropdown: Bags, Caps, Baseball, Basketball, and additional sport categories",
        page_break_before=True,
    )
    story += screenshot_block(
        styles,
        "05-configurator-jersey-selected.png",
        "Figure 5 — Basketball Jersey and Shorts selected with live 3D model preview",
    )
    story += screenshot_block(
        styles,
        "06-configurator-ai-design.png",
        "Figure 6 — AI Design step: natural-language texture generation with quick-style presets",
        page_break_before=True,
    )
    story += screenshot_block(
        styles,
        "07-configurator-logo-placement.png",
        "Figure 7 — Logo placement with school library asset (e.g. Auburndale ES) on garment",
    )
    story += screenshot_block(
        styles,
        "08-configurator-review-colors.png",
        "Figure 8 — Review step: contact fields, team roster, design thumbnails, and order summary",
        page_break_before=True,
    )

    # Catalog & product
    story += section(
        styles,
        "4. Product Catalog",
        "The complete catalog lists 66 in-stock products ($0–$70 filter range) with availability and price filters. "
        "Configurator-linked products use handles prefixed with configurator- (e.g. configurator-backpack).",
    )
    story += screenshot_block(
        styles,
        "09-complete-catalog.png",
        "Figure 9 — Complete catalog grid with sort and filter controls",
        page_break_before=True,
    )

    story += section(
        styles,
        "5. Sample Product Page",
        "Product pages support Shop Pay installments, quantity selection, add to cart, and local pickup at four school locations.",
    )
    story += screenshot_block(
        styles,
        "11-product-backpack.png",
        "Figure 10 — Backpack product page ($50) with pickup and configurator product description",
    )

    # School collection
    story += section(
        styles,
        "6. School Collections",
        "Each partner school has a dedicated collection. Rockway Middle School currently shows 2 items including a sale polo ($16, was $25) and a sweater ($20).",
    )
    story += screenshot_block(
        styles,
        "12-rockway-school-collection.png",
        "Figure 11 — Rockway Middle School collection with school-branded apparel",
        page_break_before=True,
    )

    # Contact
    story += section(
        styles,
        "7. Contact Page",
        "Customers can reach the store via a standard Shopify contact form (name, email, phone, comment) plus footer newsletter signup.",
    )
    story += screenshot_block(
        styles,
        "10-contact.png",
        "Figure 12 — Contact form page",
    )

    # Technical & recommendations
    story.append(PageBreak())
    story += section(
        styles,
        "Technical Integration",
        "The Shopify theme embeds the configurator iframe and uses configurator-bridge.js to handle postMessage communication. "
        "Checkout events (besu:checkout, besu:add-to-cart) map configurator product IDs to Shopify variant IDs. "
        "Pickup is enabled at Henry H. Filer, Rockway, Shenandoah, and True North locations.",
    )
    story += section(
        styles,
        "Configurator Workflow (9 Steps)",
        "",
        [
            "Jerseys / Apparel — Select product and printing method (sublimated vs embroidered).",
            "AI Design — Generate full-garment textures from text; optional player name/number on back.",
            "Colors — Per-part color pickers (jersey front/back, trim, shorts, etc.).",
            "Style — Garment style options (product-dependent).",
            "Logo — Library search, upload, placement chips, size/rotation controls.",
            "Patterns — Pattern overlays on UV layout.",
            "Text — Custom text layers.",
            "Images — Additional image uploads.",
            "Review — 3D views, roster, contact info, order total, Done/checkout handoff.",
        ],
    )

    story += section(
        styles,
        "Observations & Recommendations",
        "",
        [
            "Many catalog products use the brand logo as placeholder imagery — adding product photos would improve conversion.",
            "Configurator products are clearly labeled and tied to 3D customization; ensure variant mappings in configurator-bridge.js stay in sync.",
            "School collections provide focused shopping paths; consider cross-linking from configurator review to school stores.",
            "Review step collects roster data with a spelling warning — good UX for print accuracy.",
            "Payment options include Shop Pay, PayPal, and major cards; pickup reduces shipping friction for local schools.",
        ],
    )

    story.append(Spacer(1, 20))
    story.append(
        Paragraph(
            "<b>End of report.</b> Screenshots captured May 31, 2026 from live production URLs.",
            styles["body"],
        )
    )
    return story


def main():
    styles = build_styles()
    doc = SimpleDocTemplate(
        str(OUTPUT_PDF),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=52,
        bottomMargin=48,
        title="Besu Customs Site Audit",
        author="Besu Customs Automated Audit",
    )

    story = []
    # Cover content drawn on first page callback; add invisible spacer for flow
    story.append(Spacer(1, 4.5 * inch))
    story.extend(cover_page(styles))
    story.append(PageBreak())
    story.extend(build_story(styles))

    doc.build(story, onFirstPage=on_first_page, onLaterPages=on_later_pages)
    print(f"Generated: {OUTPUT_PDF}")


if __name__ == "__main__":
    main()
