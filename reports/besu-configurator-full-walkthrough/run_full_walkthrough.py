#!/usr/bin/env python3
"""Full configurator walkthrough on Shopify embed + checkout capture."""

from __future__ import annotations

import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

BASE = Path(__file__).resolve().parent
SHOTS = BASE / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
LOG_PATH = BASE / "walkthrough_log.json"

SHOPIFY_URL = "https://c3e270-bf.myshopify.com/pages/configurator"
STEPS = [
    ("01-jerseys", "1"),
    ("02-ai-design", "2"),
    ("03-colors", "3"),
    ("04-style", "4"),
    ("05-logo", "5"),
    ("06-patterns", "6"),
    ("07-text", "7"),
    ("08-images", "8"),
    ("09-review", "9"),
]


def shot(page, name: str, full_page: bool = True):
    path = SHOTS / f"{name}.png"
    page.screenshot(path=str(path), full_page=full_page)
    return str(path)


def get_frame(page, timeout_ms: int = 30000):
    page.wait_for_selector("iframe.besu-configurator-frame", timeout=timeout_ms)
    iframe = page.frame_locator("iframe.besu-configurator-frame")
    page.wait_for_timeout(4000)
    return iframe


def click_step(iframe, step_num: str):
    iframe.get_by_role("button", name=f"{step_num} ", exact=False).first.click(timeout=15000)
    page_wait = 1500
    return page_wait


def main():
    log: dict = {"steps": [], "checkout": None, "errors": []}

    with sync_playwright() as p:
        chrome_paths = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
        browser = None
        for exe in chrome_paths:
            if Path(exe).exists():
                browser = p.chromium.launch(headless=True, executable_path=exe)
                break
        if browser is None:
            browser = p.chromium.launch(headless=True, channel="chrome")
        context = browser.new_context(viewport={"width": 1440, "height": 1000})
        page = context.new_page()

        page.goto(SHOPIFY_URL, wait_until="networkidle", timeout=60000)
        shot(page, "00-shopify-configurator-loaded")
        log["steps"].append({"id": "00", "title": "Shopify configurator page loaded", "url": page.url})

        try:
            iframe = get_frame(page)
        except PlaywrightTimeout as e:
            log["errors"].append(f"iframe load failed: {e}")
            browser.close()
            LOG_PATH.write_text(json.dumps(log, indent=2))
            return

        # Reset if possible
        try:
            iframe.get_by_role("button", name="Reset all customization").click(timeout=5000)
            page.wait_for_timeout(1500)
        except Exception:
            pass

        shot(page, "00b-after-reset")

        # Step 1: Select product
        try:
            iframe.get_by_role("combobox").click(timeout=10000)
            page.wait_for_timeout(500)
            iframe.get_by_role("option", name="Baseball Caps").click(timeout=10000)
            page.wait_for_timeout(2000)
            shot(page, "01-step-jerseys-product-selected")
            log["steps"].append({"id": "01", "title": "Step 1 – Baseball Caps selected"})
        except Exception as e:
            log["errors"].append(f"step1 product: {e}")
            try:
                iframe.get_by_role("combobox").click(timeout=5000)
                iframe.get_by_role("option").first.click(timeout=5000)
                page.wait_for_timeout(2000)
            except Exception as e2:
                log["errors"].append(f"step1 fallback: {e2}")

        # Printing method if visible
        try:
            iframe.get_by_role("button", name="Sublimated", exact=False).click(timeout=8000)
            page.wait_for_timeout(1000)
        except Exception:
            pass

        # Navigate steps 2-8 via step pills
        for slug, num in STEPS[1:8]:
            try:
                buttons = iframe.locator(f"button:has-text('{num} ')")
                buttons.first.click(timeout=12000)
                page.wait_for_timeout(2000)
                shot(page, f"{slug}")
                log["steps"].append({"id": slug, "title": f"Step {num} captured"})
            except Exception as e:
                log["errors"].append(f"{slug}: {e}")
                try:
                    iframe.get_by_role("button", name="Next", exact=False).click(timeout=5000)
                    page.wait_for_timeout(1500)
                    shot(page, f"{slug}-via-next")
                except Exception:
                    pass

        # Step 9 Review
        try:
            iframe.locator("button:has-text('9 ')").first.click(timeout=12000)
            page.wait_for_timeout(2500)
            shot(page, "09-step-review-initial")
        except Exception as e:
            log["errors"].append(f"review nav: {e}")

        # Fill contact + roster in iframe
        try:
            iframe.get_by_placeholder("First name").fill("Test", timeout=10000)
            iframe.get_by_placeholder("Last name").fill("Customer", timeout=5000)
            iframe.get_by_placeholder("example@example.com").fill("test@besucustoms.demo", timeout=5000)
            iframe.get_by_placeholder("Phone number").fill("3055550100", timeout=5000)
            iframe.get_by_placeholder("e.g., Cobras").fill("Demo Team", timeout=5000)
            iframe.get_by_role("button", name="Add Player").click(timeout=10000)
            page.wait_for_timeout(800)
            iframe.get_by_placeholder("Name on jersey").first.fill("SMITH", timeout=5000)
            iframe.get_by_placeholder("00").first.fill("12", timeout=5000)
            shot(page, "09b-review-form-filled")
            log["steps"].append({"id": "09b", "title": "Review form filled"})
        except Exception as e:
            log["errors"].append(f"review form: {e}")

        # Shipping address fields if present
        try:
            street = iframe.get_by_placeholder("Street address")
            if street.count() > 0:
                street.first.fill("123 Demo St", timeout=3000)
                iframe.get_by_placeholder("City").first.fill("Miami", timeout=3000)
                iframe.get_by_placeholder("State").first.fill("FL", timeout=3000)
                iframe.get_by_placeholder("ZIP").first.fill("33101", timeout=3000)
        except Exception:
            pass

        shot(page, "09c-review-ready-to-submit")

        # Confirm checkbox + submit
        try:
            iframe.locator("#confirmation").click(timeout=8000)
            page.wait_for_timeout(500)
            shot(page, "09d-review-confirmed")
        except Exception:
            try:
                iframe.get_by_label("Confirm your order and design").click(timeout=5000)
            except Exception as e:
                log["errors"].append(f"confirm checkbox: {e}")

        checkout_reached = False
        try:
            with page.expect_navigation(timeout=90000, wait_until="domcontentloaded"):
                iframe.get_by_role("button", name="Submit Order").click(timeout=15000)
        except PlaywrightTimeout:
            page.wait_for_timeout(8000)
        except Exception as e:
            log["errors"].append(f"submit order: {e}")
            try:
                iframe.get_by_role("button", name="Submit Order").click(timeout=10000)
                page.wait_for_timeout(10000)
            except Exception as e2:
                log["errors"].append(f"submit retry: {e2}")

        current_url = page.url
        log["checkout"] = {"url_after_submit": current_url}
        shot(page, "10-after-submit")

        if "checkout" in current_url.lower() or "cart" in current_url.lower():
            checkout_reached = True
            shot(page, "11-shopify-checkout")
            log["checkout"]["reached"] = True
            log["steps"].append({"id": "10", "title": "Checkout/cart reached", "url": current_url})
        else:
            page.wait_for_timeout(5000)
            if "checkout" in page.url.lower():
                checkout_reached = True
                shot(page, "11-shopify-checkout")
                log["checkout"]["reached"] = True
                log["checkout"]["url_after_wait"] = page.url
            else:
                log["checkout"]["reached"] = False
                log["errors"].append(f"Did not reach checkout; final URL: {page.url}")
                shot(page, "11-final-state")

        # Cart page fallback
        if not checkout_reached:
            try:
                page.goto("https://c3e270-bf.myshopify.com/cart", wait_until="networkidle", timeout=30000)
                shot(page, "12-cart-page")
                log["steps"].append({"id": "12", "title": "Cart page", "url": page.url})
            except Exception as e:
                log["errors"].append(f"cart: {e}")

        browser.close()

    LOG_PATH.write_text(json.dumps(log, indent=2))
    print(f"Log: {LOG_PATH}")
    print(f"Screenshots: {len(list(SHOTS.glob('*.png')))} files")


if __name__ == "__main__":
    main()
