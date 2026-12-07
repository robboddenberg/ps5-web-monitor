"""Tests fuer JSON-LD-, HTML-, Bot-Block- und Cent-Preis-Parsing."""

from __future__ import annotations

from decimal import Decimal

import pytest

from ps5_monitor.config import format_cents_eur, parse_eur_to_cents
from ps5_monitor.models import ShopTarget, StockStatus
from ps5_monitor.parser import detect_bot_block, evaluate_response, extract_jsonld_product


def _make_target(**overrides) -> ShopTarget:
    base = dict(
        id="test_target",
        shop="TestShop",
        domain="testshop.de",
        name="PS5 Slim",
        model="slim_disc",
        url="https://testshop.de/ps5",
        parser="jsonld",
        product_id_hint="2907071",
        in_stock_keywords=("in den warenkorb",),
        out_of_stock_keywords=("ausverkauft", "nicht mehr verfügbar"),
        enabled=True,
    )
    base.update(overrides)
    return ShopTarget(**base)


def test_decimal_cent_parsing_and_formatting():
    assert parse_eur_to_cents("549,99") == 54999
    assert parse_eur_to_cents("899.99") == 89999
    assert parse_eur_to_cents("1.299,00 EUR") == 129900
    assert parse_eur_to_cents(Decimal("549.995")) == 55000
    assert format_cents_eur(54999) == "549,99 EUR"
    assert format_cents_eur(129900) == "1.299,00 EUR"
    assert format_cents_eur(None) == "k. A."


def test_jsonld_single_product_hit_and_over_budget():
    html = """
    <html><head>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "Product",
      "name": "Sony PlayStation 5 Slim 1 TB",
      "sku": "2907071",
      "offers": {
        "@type": "Offer",
        "price": "539.99",
        "priceCurrency": "EUR",
        "availability": "https://schema.org/InStock"
      }
    }
    </script></head><body></body></html>
    """
    target = _make_target()
    hit = evaluate_response(target, html, 200, 62000, "2026-12-07T01:50:00+01:00")
    assert hit.status == StockStatus.HIT
    assert hit.in_stock is True
    assert hit.price_cents == 53999

    over = evaluate_response(target, html, 200, 50000, "2026-12-07T01:50:00+01:00")
    assert over.status == StockStatus.OVER_BUDGET
    assert over.in_stock is True
    assert over.price_cents == 53999

    no_limit = evaluate_response(target, html, 200, None, "2026-12-07T01:50:00+01:00")
    assert no_limit.status == StockStatus.HIT


def test_voelkner_graph_sibling_offer_resolution():
    html = """
    <html><head>
    <script type="application/ld+json">
    {
      "@context": {"@vocab": "https://schema.org/"},
      "@graph": [
        {
          "@type": "Product",
          "@id": "V853653",
          "name": "Sony PlayStation 5 Slim Standard Edition 1.02 TB",
          "sku": "9521560"
        }
      ]
    }
    </script>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@graph": [
        {
          "@type": "Offer",
          "@id": "V853653#offer",
          "price": "617.99",
          "priceCurrency": "EUR",
          "availability": "http://schema.org/OutOfStock"
        }
      ]
    }
    </script></head><body></body></html>
    """
    target = _make_target(id="voelkner", product_id_hint="9521560")
    res = evaluate_response(target, html, 200, 68000, "2026-12-07T01:50:00+01:00")
    assert res.status == StockStatus.OUT_OF_STOCK
    assert res.price_cents == 61799
    assert res.raw_availability == "outofstock"


def test_mediamarkt_product_group_ignores_variant_and_addon_instock():
    html = """
    <html><head>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org/",
      "@type": "BuyAction",
      "object": {
        "@type": "ProductGroup",
        "name": "SONY PlayStation 5 Pro - 2 TB",
        "sku": "3018022",
        "url": "https://www.saturn.de/de/product/_sony-playstationr5-pro-2-tb-konsole-3018022.html",
        "offers": {
          "@type": "Offer",
          "price": 899.99,
          "availability": "https://schema.org/OutOfStock",
          "addOn": [
            {
              "@type": "Offer",
              "name": "Ersteinrichtung",
              "price": 19.99,
              "availability": "https://schema.org/InStock"
            }
          ]
        },
        "hasVariant": [
          {
            "@type": "Product",
            "name": "SONY PlayStation 5 Pro - 2 TB",
            "sku": "3018022",
            "offers": {
              "@type": "Offer",
              "price": 899.99,
              "availability": "https://schema.org/InStock"
            }
          }
        ]
      }
    }
    </script></head><body></body></html>
    """
    target = _make_target(id="sat_pro", model="pro", product_id_hint="3018022")
    res = evaluate_response(target, html, 200, 95000, "2026-12-07T01:50:00+01:00")
    assert res.status == StockStatus.OUT_OF_STOCK
    assert res.price_cents == 89999
    assert res.raw_availability == "outofstock"


def test_mediamarkt_multi_product_carousel_picks_hint():
    html = """
    <html><head>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "Product",
      "name": "DualSense Wireless Controller",
      "sku": "9999999",
      "offers": {"@type": "Offer", "price": "69.99", "availability": "https://schema.org/InStock"}
    }
    </script>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "Product",
      "name": "SONY PlayStation 5 (Modellgruppe: Slim)",
      "url": "https://www.mediamarkt.de/de/product/_sony-playstationr5-slim-d-chassis-2907071.html",
      "offers": {"@type": "Offer", "price": "539.99", "availability": "https://schema.org/OutOfStock"}
    }
    </script>
    </head><body></body></html>
    """
    target = _make_target(product_id_hint="2907071")
    title, price_cents, avail = extract_jsonld_product(html, target)
    assert title is not None and "PlayStation 5" in title
    assert price_cents == 53999
    assert avail == "outofstock"


@pytest.mark.parametrize(
    "raw_avail,expected_status",
    [
        ("OutOfStock", StockStatus.OUT_OF_STOCK),
        ("https://schema.org/SoldOut", StockStatus.OUT_OF_STOCK),
        ("http://schema.org/InStock", StockStatus.HIT),
    ],
)
def test_availability_variants(raw_avail: str, expected_status: StockStatus):
    html = f"""
    <script type="application/ld+json">
    {{"@type":"Product","name":"PS5","offers":{{"@type":"Offer","price":"549.00","availability":"{raw_avail}"}}}}
    </script>
    """
    res = evaluate_response(
        _make_target(product_id_hint=None),
        html,
        200,
        62000,
        "2026-12-07T01:50:00+01:00",
    )
    assert res.status == expected_status


def test_html_fallback_out_of_stock_beats_in_stock():
    html = """
    <html><body>
      <nav><a href="/cart">Warenkorb</a><button>In den Warenkorb</button></nav>
      <main><h1>PS5 Pro</h1><p>Dieser Artikel ist leider neu nicht mehr verf&uuml;gbar.</p></main>
    </body></html>
    """
    target = _make_target(
        parser="html",
        out_of_stock_keywords=("nicht mehr verfügbar", "ausverkauft"),
        in_stock_keywords=("in den warenkorb", "auf lager"),
    )
    res = evaluate_response(target, html, 200, 95000, "2026-12-07T01:50:00+01:00")
    assert res.status == StockStatus.OUT_OF_STOCK


def test_bot_block_detection_short_vs_long_product_page():
    short_challenge = "<html><head><title>Just a moment...</title></head><body>cf-chl captcha</body></html>"
    assert detect_bot_block(short_challenge, 200) is not None
    assert detect_bot_block("<html><body>forbidden</body></html>", 403) is not None

    long_product = (
        '<script type="application/ld+json">'
        '{"@type":"Product","name":"PS5","offers":{"@type":"Offer","price":"539.99","availability":"https://schema.org/OutOfStock"}}'
        "</script>"
        + ("<!-- captcha helper script in bundle -->" * 1000)
    )
    res = evaluate_response(
        _make_target(product_id_hint=None),
        long_product,
        200,
        62000,
        "2026-12-07T01:50:00+01:00",
    )
    assert res.status == StockStatus.OUT_OF_STOCK
