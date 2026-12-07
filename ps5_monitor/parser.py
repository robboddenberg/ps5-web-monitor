"""Parser fuer JSON-LD-Produktdaten, HTML-Keywords und Bot-Block-Erkennung."""

from __future__ import annotations

import html as html_lib
import json
import re
from typing import Any

from ps5_monitor.config import format_cents_eur, parse_eur_to_cents
from ps5_monitor.models import CheckResult, ShopTarget, StockStatus

IN_STOCK_VALUES = frozenset({"instock", "limitedavailability", "onlineonly", "preorder"})
OUT_OF_STOCK_VALUES = frozenset(
    {"outofstock", "soldout", "discontinued", "backorder", "instoreonly"}
)

_LD_JSON_RE = re.compile(
    r"<script[^>]*type=[\"']application/ld\+json[\"'][^>]*>(.*?)</script>",
    re.IGNORECASE | re.DOTALL,
)
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)

_BOT_TITLE_MARKERS = (
    "access denied",
    "just a moment",
    "bot detected",
    "pardon our interruption",
    "client challenge",
    "sichere verbindung wird",
    "robot check",
    "attention required",
)

_BOT_BODY_MARKERS = (
    "pardon our interruption",
    "just a moment",
    "bot detected",
    "access denied",
    "cf-chl",
    "turnstile",
    "datadome",
    "captcha",
    "client challenge",
    "sichere verbindung wird",
    "robot check",
)


def parse_price_cents(raw: object) -> int | None:
    """Parst einen Preis in ganze Cent (ignoriert ungueltige oder <= 0 Werte)."""
    if raw is None or isinstance(raw, bool):
        return None
    try:
        cents = parse_eur_to_cents(raw)  # type: ignore[arg-type]
    except ValueError:
        return None
    if cents <= 0:
        return None
    return cents


def detect_bot_block(html: str, http_status: int) -> str | None:
    """Erkennt echte Anti-Bot- oder Zugriffsblockaden ohne Fehlalarme auf grossen Shops."""
    if http_status == 403:
        return "HTTP 403 Zugriff blockiert"

    title_match = _TITLE_RE.search(html)
    title_lower = (
        re.sub(r"\s+", " ", title_match.group(1)).strip().lower() if title_match else ""
    )
    for marker in _BOT_TITLE_MARKERS:
        if marker in title_lower:
            return f"Bot-Schutz im Seitentitel erkannt ({marker})"

    if http_status == 503 or len(html) < 25000:
        body_lower = html.lower()
        for marker in _BOT_BODY_MARKERS:
            if marker in body_lower:
                return f"Bot-Schutz oder Challenge erkannt ({marker})"

    return None


def _normalize_availability(raw: object) -> str | None:
    if not isinstance(raw, str):
        return None
    cleaned = raw.strip().rstrip("/")
    if not cleaned:
        return None
    last_segment = cleaned.rsplit("/", 1)[-1]
    return last_segment.strip().lower() or None


def _is_type(node: dict[str, Any], wanted: str) -> bool:
    raw_type = node.get("@type")
    if isinstance(raw_type, str):
        return raw_type.lower() == wanted.lower()
    if isinstance(raw_type, list):
        return any(isinstance(t, str) and t.lower() == wanted.lower() for t in raw_type)
    return False


def _collect_nodes(
    node: Any, out: list[tuple[dict[str, Any], bool]]
) -> None:
    """Sammelt JSON-LD-Knoten (ignoriert addOn-Service-Angebote) und markiert hasVariant-Kinder."""
    _walk_nodes(node, out, in_variant=False)


def _walk_nodes(
    node: Any, out: list[tuple[dict[str, Any], bool]], *, in_variant: bool
) -> None:
    if isinstance(node, dict):
        out.append((node, in_variant))
        for key, val in node.items():
            if key == "addOn":
                continue
            child_variant = in_variant or (key == "hasVariant")
            _walk_nodes(val, out, in_variant=child_variant)
    elif isinstance(node, list):
        for item in node:
            _walk_nodes(item, out, in_variant=in_variant)


def _extract_offer_fields(offer: dict[str, Any]) -> tuple[int | None, str | None]:
    price_cents = (
        parse_price_cents(offer.get("price"))
        or parse_price_cents(offer.get("lowPrice"))
        or parse_price_cents(offer.get("highPrice"))
    )
    if price_cents is None and isinstance(offer.get("priceSpecification"), dict):
        price_cents = parse_price_cents(offer["priceSpecification"].get("price"))
    elif price_cents is None and isinstance(offer.get("priceSpecification"), list):
        for spec in offer["priceSpecification"]:
            if isinstance(spec, dict):
                price_cents = parse_price_cents(spec.get("price"))
                if price_cents is not None:
                    break
    availability = _normalize_availability(offer.get("availability"))
    return price_cents, availability


def _resolve_offers_for_product(
    product: dict[str, Any],
    block_nodes: list[dict[str, Any]],
    global_offers_by_id: dict[str, dict[str, Any]],
    global_offers: list[dict[str, Any]],
    total_products: int,
) -> tuple[int | None, str | None]:
    offers_by_id: dict[str, dict[str, Any]] = dict(global_offers_by_id)
    sibling_offers: list[dict[str, Any]] = []
    for n in block_nodes:
        if _is_type(n, "Offer") or _is_type(n, "AggregateOffer"):
            sibling_offers.append(n)
            if isinstance(n.get("@id"), str):
                offers_by_id[n["@id"]] = n

    raw_offers = product.get("offers")
    candidates: list[dict[str, Any]] = []
    if isinstance(raw_offers, dict):
        ref_id = raw_offers.get("@id")
        if (
            isinstance(ref_id, str)
            and ref_id in offers_by_id
            and "availability" not in raw_offers
            and "price" not in raw_offers
        ):
            candidates.append(offers_by_id[ref_id])
        else:
            candidates.append(raw_offers)
    elif isinstance(raw_offers, list):
        for item in raw_offers:
            if isinstance(item, dict):
                ref_id = item.get("@id")
                if (
                    isinstance(ref_id, str)
                    and ref_id in offers_by_id
                    and "availability" not in item
                    and "price" not in item
                ):
                    candidates.append(offers_by_id[ref_id])
                else:
                    candidates.append(item)
            elif isinstance(item, str) and item in offers_by_id:
                candidates.append(offers_by_id[item])
    elif isinstance(raw_offers, str) and raw_offers in offers_by_id:
        candidates.append(offers_by_id[raw_offers])

    if not candidates:
        prod_id = product.get("@id")
        if isinstance(prod_id, str) and prod_id:
            if f"{prod_id}#offer" in offers_by_id:
                candidates.append(offers_by_id[f"{prod_id}#offer"])
            else:
                for oid, offer_node in offers_by_id.items():
                    if oid.startswith(f"{prod_id}#"):
                        candidates.append(offer_node)

    if not candidates and sibling_offers:
        candidates.extend(sibling_offers)

    if not candidates and total_products == 1 and global_offers:
        candidates.extend(global_offers)

    best_price: int | None = None
    best_avail: str | None = None
    for offer in candidates:
        price_cents, avail = _extract_offer_fields(offer)
        if best_avail is None and avail is not None:
            best_avail = avail
        if avail in IN_STOCK_VALUES:
            best_avail = avail
            if price_cents is not None:
                best_price = price_cents
            break
        if best_price is None and price_cents is not None:
            best_price = price_cents

    return best_price, best_avail


def _score_product_candidate(
    product: dict[str, Any],
    price_cents: int | None,
    availability: str | None,
    target: ShopTarget,
    in_variant: bool,
) -> int:
    score = 0
    if _is_type(product, "ProductGroup") and not in_variant:
        score += 30
    elif in_variant:
        score -= 25

    hint = (target.product_id_hint or "").strip().lower()
    if hint:
        id_fields = " ".join(
            str(product.get(k, ""))
            for k in ("url", "@id", "sku", "gtin", "gtin13", "mpn", "productID")
        ).lower()
        if hint in id_fields:
            score += 100

    name_lower = str(product.get("name", "")).lower()
    if "playstation" in name_lower or "ps5" in name_lower:
        score += 20
    if target.model == "pro" and "pro" in name_lower:
        score += 10
    if "slim" in target.model and "slim" in name_lower:
        score += 10
    if target.model == "slim_digital" and "digital" in name_lower:
        score += 10
    if availability is not None:
        score += 5
    if price_cents is not None:
        score += 2
    return score


def extract_jsonld_product(
    html: str, target: ShopTarget
) -> tuple[str | None, int | None, str | None]:
    """Extrahiert Titel, Preis in Cent und Verfuegbarkeit aus JSON-LD."""
    parsed_blocks: list[list[tuple[dict[str, Any], bool]]] = []
    global_offers_by_id: dict[str, dict[str, Any]] = {}
    global_offers: list[dict[str, Any]] = []
    product_entries: list[tuple[dict[str, Any], bool, list[dict[str, Any]]]] = []

    for match in _LD_JSON_RE.finditer(html):
        raw_block = match.group(1).strip()
        if not raw_block:
            continue
        try:
            parsed = json.loads(raw_block)
        except json.JSONDecodeError:
            continue

        block_pairs: list[tuple[dict[str, Any], bool]] = []
        _collect_nodes(parsed, block_pairs)
        parsed_blocks.append(block_pairs)

        for node, in_variant in block_pairs:
            if not in_variant and (_is_type(node, "Offer") or _is_type(node, "AggregateOffer")):
                global_offers.append(node)
                if isinstance(node.get("@id"), str):
                    global_offers_by_id[node["@id"]] = node

    for block_pairs in parsed_blocks:
        block_nodes = [n for n, _ in block_pairs]
        for node, in_variant in block_pairs:
            if _is_type(node, "Product") or _is_type(node, "ProductGroup"):
                product_entries.append((node, in_variant, block_nodes))

    if not product_entries:
        return None, None, None

    candidates: list[tuple[int, int, str | None, int | None, str | None]] = []
    total_products = len(product_entries)
    for idx, (node, in_variant, block_nodes) in enumerate(product_entries):
        title_raw = node.get("name")
        title = (
            re.sub(r"\s+", " ", str(title_raw)).strip()
            if title_raw is not None
            else None
        )
        price_cents, avail = _resolve_offers_for_product(
            node,
            block_nodes,
            global_offers_by_id,
            global_offers,
            total_products,
        )
        score = _score_product_candidate(node, price_cents, avail, target, in_variant)
        candidates.append((score, -idx, title, price_cents, avail))

    best = max(candidates, key=lambda item: (item[0], item[1]))
    return best[2], best[3], best[4]


def _evaluate_html_keywords(
    html: str, target: ShopTarget
) -> tuple[bool | None, str]:
    body_lower = html_lib.unescape(html).lower()
    for kw in target.out_of_stock_keywords:
        if kw and kw.lower() in body_lower:
            return False, f"HTML-Schluesselwort fuer nicht verfuegbar gefunden ({kw})"
    for kw in target.in_stock_keywords:
        if kw and kw.lower() in body_lower:
            return True, f"HTML-Schluesselwort fuer verfuegbar gefunden ({kw})"
    return None, "Keine eindeutige Verfuegbarkeits-Angabe gefunden"


def evaluate_response(
    target: ShopTarget,
    html: str,
    http_status: int,
    max_price_cents: int | None,
    checked_at: str,
) -> CheckResult:
    """Bewertet eine HTTP-Antwort eines Shops vollstaendig."""
    if http_status == 429:
        return CheckResult(
            target=target,
            status=StockStatus.RATE_LIMITED,
            in_stock=False,
            price_cents=None,
            max_price_cents=max_price_cents,
            raw_availability=None,
            detected_title=None,
            http_status=http_status,
            detail="HTTP 429 Rate-Limit aktiv, Domain pausiert voruebergehend",
            checked_at=checked_at,
        )

    if http_status == 403:
        return CheckResult(
            target=target,
            status=StockStatus.BLOCKED,
            in_stock=False,
            price_cents=None,
            max_price_cents=max_price_cents,
            raw_availability=None,
            detected_title=None,
            http_status=http_status,
            detail="HTTP 403 Zugriff durch Shop-Schutz blockiert",
            checked_at=checked_at,
        )

    if http_status >= 400:
        return CheckResult(
            target=target,
            status=StockStatus.ERROR,
            in_stock=False,
            price_cents=None,
            max_price_cents=max_price_cents,
            raw_availability=None,
            detected_title=None,
            http_status=http_status,
            detail=f"HTTP-Fehlerstatus {http_status}",
            checked_at=checked_at,
        )

    title: str | None = None
    price_cents: int | None = None
    raw_avail: str | None = None

    if target.parser != "html":
        title, price_cents, raw_avail = extract_jsonld_product(html, target)
        if raw_avail in OUT_OF_STOCK_VALUES:
            return CheckResult(
                target=target,
                status=StockStatus.OUT_OF_STOCK,
                in_stock=False,
                price_cents=price_cents,
                max_price_cents=max_price_cents,
                raw_availability=raw_avail,
                detected_title=title,
                http_status=http_status,
                detail=f"Ausverkauft laut JSON-LD ({raw_avail})",
                checked_at=checked_at,
            )
        if raw_avail in IN_STOCK_VALUES:
            return _build_in_stock_result(
                target=target,
                price_cents=price_cents,
                max_price_cents=max_price_cents,
                raw_avail=raw_avail,
                title=title,
                http_status=http_status,
                checked_at=checked_at,
                source_label="JSON-LD",
            )

    bot_reason = detect_bot_block(html, http_status)
    if bot_reason is not None:
        return CheckResult(
            target=target,
            status=StockStatus.BLOCKED,
            in_stock=False,
            price_cents=price_cents,
            max_price_cents=max_price_cents,
            raw_availability=raw_avail,
            detected_title=title,
            http_status=http_status,
            detail=bot_reason,
            checked_at=checked_at,
        )

    kw_in_stock, kw_detail = _evaluate_html_keywords(html, target)
    if kw_in_stock is False:
        return CheckResult(
            target=target,
            status=StockStatus.OUT_OF_STOCK,
            in_stock=False,
            price_cents=price_cents,
            max_price_cents=max_price_cents,
            raw_availability=raw_avail,
            detected_title=title,
            http_status=http_status,
            detail=kw_detail,
            checked_at=checked_at,
        )
    if kw_in_stock is True:
        return _build_in_stock_result(
            target=target,
            price_cents=price_cents,
            max_price_cents=max_price_cents,
            raw_avail=raw_avail,
            title=title,
            http_status=http_status,
            checked_at=checked_at,
            source_label="HTML",
        )

    return CheckResult(
        target=target,
        status=StockStatus.UNKNOWN,
        in_stock=False,
        price_cents=price_cents,
        max_price_cents=max_price_cents,
        raw_availability=raw_avail,
        detected_title=title,
        http_status=http_status,
        detail=kw_detail,
        checked_at=checked_at,
    )


def _build_in_stock_result(
    *,
    target: ShopTarget,
    price_cents: int | None,
    max_price_cents: int | None,
    raw_avail: str | None,
    title: str | None,
    http_status: int,
    checked_at: str,
    source_label: str,
) -> CheckResult:
    if (
        max_price_cents is not None
        and price_cents is not None
        and price_cents > max_price_cents
    ):
        return CheckResult(
            target=target,
            status=StockStatus.OVER_BUDGET,
            in_stock=True,
            price_cents=price_cents,
            max_price_cents=max_price_cents,
            raw_availability=raw_avail,
            detected_title=title,
            http_status=http_status,
            detail=(
                f"Verfuegbar ({source_label}), aber Preis {format_cents_eur(price_cents)} "
                f"ueber Limit {format_cents_eur(max_price_cents)}"
            ),
            checked_at=checked_at,
        )

    price_info = format_cents_eur(price_cents)
    return CheckResult(
        target=target,
        status=StockStatus.HIT,
        in_stock=True,
        price_cents=price_cents,
        max_price_cents=max_price_cents,
        raw_availability=raw_avail,
        detected_title=title,
        http_status=http_status,
        detail=f"Verfuegbar ({source_label}) zum Preis {price_info}",
        checked_at=checked_at,
    )
