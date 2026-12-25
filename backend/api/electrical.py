"""Conservative electrical specification matching. Scores are text similarities."""

import json
import os
import re
from decimal import Decimal

from fastapi import HTTPException
from rapidfuzz.fuzz import token_sort_ratio

TERMS = {
    "lal": "red",
    "laal": "red",
    "kaala": "black",
    "kala": "black",
    "neela": "blue",
    "safed": "white",
    "taar": "wire",
    "wires": "wire",
    "cables": "cable",
    "bulbs": "bulb",
    "switches": "switch",
    "sockets": "socket",
    "single pole": "1p",
    "double pole": "2p",
    "triple pole": "3p",
    "four pole": "4p",
    "sp": "1p",
    "dp": "2p",
    "tp": "3p",
    "fp": "4p",
    "aluminum": "aluminium",
    "cu": "copper",
    "distribution board": "db",
    "modular plate": "plate",
}
UNITS = {
    "area": "sqmm",
    "diameter": "mm",
    "current": "a",
    "voltage": "v",
    "power": "w",
    "cores": "core",
    "poles": "p",
    "breaking": "ka",
    "length": "m",
}
PATTERNS = {
    "area": r"sq\.?\s*mm|mm(?:²|\^2|2)",
    "diameter": "mm",
    "current": r"amp(?:ere)?s?|a",
    "voltage": "volts?|v",
    "power": "watts?|w",
    "cores": "cores?",
    "poles": "poles?|p",
    "breaking": "ka",
    "length": "metres?|meters?|mtr|m",
}
NUM = re.compile(
    r"(?<![\w.])(\d+(?:\.\d+)?)\s*(" + "|".join(PATTERNS.values()) + r")(?!\w)"
)
REPLACE = re.compile(r"\b(" + "|".join(TERMS) + r")\b")
FIELDS = {
    "colour": r"red|black|white|blue|green|yellow|grey|gray|brown|orange",
    "category": "rccb|mcb|wire|cable|socket|switch|bulb|panel|db|conduit|plate|accessory|accessories|plug|holder",
    "material": "copper|aluminium|pvc|brass",
}
BRANDS = {
    "havells",
    "polycab",
    "schneider",
    "anchor",
    "legrand",
    "philips",
    "finolex",
    "syska",
    "wipro",
    "abb",
    "vguard",
    "gm",
    "crompton",
}


def number(n):
    value = format(Decimal(n), "f")
    return value.rstrip("0").rstrip(".") if "." in value else value


def normalize(value):
    s = " ".join(value.casefold().split())
    s = REPLACE.sub(lambda m: TERMS[m[0]], s)

    def unit(m):
        kind = next(k for k, pattern in PATTERNS.items() if re.fullmatch(pattern, m[2]))
        return number(m[1]) + UNITS[kind]

    s = NUM.sub(unit, s)
    return " ".join(re.sub(r"\b(wala|wali|ke|ki|ka)\b", " ", s).split())


def attributes(value, brands=()):
    s = normalize(value)
    fields = {}
    for key, suffix in UNITS.items():
        matches = set(re.findall(r"(?<![\w.])(\d+(?:\.\d+)?)" + suffix + r"\b", s))
        if matches:
            fields[key] = "/".join(sorted(matches))
    for key, pattern in FIELDS.items():
        hits = set(re.findall(r"\b(?:" + pattern + r")\b", s))
        if hits:
            fields[key] = "/".join(sorted(hits))
    matches = set(s.split()) & BRANDS
    for brand in brands:
        if brand and re.search(r"\b" + re.escape(brand.lower()) + r"\b", s):
            matches.add(brand.lower())
    if matches:
        fields["brand"] = "/".join(sorted(matches))
    for key, pattern in {
        "pack": r"\bpack(?: of)?\s*(\d+)\b",
        "curve": r"\b(?:curve\s*([bcd])|([bcd])\s*curve)\b",
        "series": r"\bseries\s+([\w.-]+)",
        "model": r"\bmodel\s+([\w.-]+)",
    }.items():
        match = re.search(pattern, s)
        if match:
            fields[key] = next(x for x in match.groups() if x)
    return fields


def product_specs(p):
    d = p.details or {}
    s = attributes(
        " ".join(x for x in (p.name, d.get("specs"), d.get("category"), p.brand) if x),
        [p.brand],
    )
    if d.get("pack"):
        s["pack"] = str(d["pack"])
    return s


def differences(query, target):
    missing = [k for k in target if k not in query]
    conflict = [
        f"{k} {v} vs {target[k]}"
        for k, v in query.items()
        if k in target and target[k] != v
    ]
    if ("diameter" in query and "area" in target) or (
        "area" in query and "diameter" in target
    ):
        conflict.append("mm and sqmm differ")
    conflict.extend("multiple " + k for k, v in query.items() if "/" in v)
    return missing, conflict


def conflicts(source, p):
    if source.casefold() in [v.casefold() for v in (p.sku, p.barcode) if v]:
        return []
    return differences(attributes(source, [p.brand]), product_specs(p))[1]


def explain(source, products, bid=None, customer_aliases=None):
    rules = json.loads(os.getenv("BUSINESS_MATCH_RULES", "{}")).get(str(bid), {})
    threshold = max(0, min(100, int(rules.get("similarity", 65))))
    margin = max(1, int(rules.get("margin", 6)))
    q = normalize(source)
    raw = source.casefold().strip()
    cust_map = customer_aliases or {}
    query = attributes(source, {p.brand for p in products if p.brand})
    candidates = []
    for p in products:
        if (p.details or {}).get("active") is False:
            continue
        name = normalize(p.name)
        aliases = [normalize(v) for v in p.aliases]
        cust_aliases = [normalize(v) for v in cust_map.get(p.id, [])]
        method = (
            "sku"
            if p.sku.casefold() == raw
            else "barcode"
            if p.barcode and p.barcode.casefold() == raw
            else "customer_alias"
            if q in cust_aliases
            else "aliases"
            if q in aliases
            else "name"
            if q == name
            else "fuzzy"
        )
        rank = (
            "sku",
            "barcode",
            "customer_alias",
            "aliases",
            "name",
            "fuzzy",
        ).index(method)
        all_terms = [name, *aliases, *cust_aliases]
        score = round(max(token_sort_ratio(q, x) for x in all_terms), 1)
        target = product_specs(p)
        missing, bad = differences(query, target)
        if rank < 2:
            bad = []
            missing = []
        overlap = [k for k in target if target[k] == query.get(k)]
        if rank == 5 and score < threshold and not (len(overlap) >= 2 and score >= 45):
            continue
        if (
            rank == 5
            and query.get("category")
            and target.get("category") != query.get("category")
            and score < threshold
        ):
            continue
        if rank == 5 and not bad and len(overlap) >= 2:
            method = "specification"
        candidates.append(
            {
                "id": p.id,
                "name": p.name,
                "sku": p.sku,
                "method": method,
                "rank": rank,
                "score": score,
                "missing": missing,
                "conflicts": bad,
                "matched": overlap,
            }
        )
    candidates.sort(
        key=lambda x: (
            x["rank"],
            bool(x["conflicts"]),
            -len(x["matched"]),
            -x["score"],
            x["id"],
        )
    )
    best = candidates[0] if candidates else None
    selected = None
    status = "Product Not Found"
    reason = "Unmatched"
    if (
        best
        and best["rank"] == 3
        and sum(raw in [v.casefold() for v in p.aliases] for p in products) > 1
    ):
        status = reason = "Ambiguous"
    elif best:
        second = candidates[1] if len(candidates) > 1 else None
        if best["conflicts"]:
            status = "Conflicting Specification"
        elif (
            second
            and not second["conflicts"]
            and second["rank"] == best["rank"]
            and (best["rank"] < 5 or best["score"] - second["score"] < margin)
        ):
            status = reason = "Ambiguous"
        elif best["rank"] < 5:
            reason = best["method"]
            selected = best["id"]
            status = (
                "Customer Alias"
                if reason == "customer_alias"
                else "Approved Alias"
                if reason == "aliases"
                else "Exact Match"
            )
        else:
            status = "Missing Specification" if best["missing"] else "Suggested Match"
            reason = "Suggestion"
    return {
        "product_id": selected,
        "suggestion": best["id"]
        if best and not selected and not best["conflicts"]
        else None,
        "status": status,
        "reason": reason,
        "attributes": query,
        "alternatives": candidates[:3],
    }


DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
HINDI_TRADE = {
    "डब्बे": "dabbe",
    "डब्बा": "dabba",
    "पेटी": "peti",
    "पीस": "pcs",
    "कोइल": "coil",
    "कॉइल": "coil",
    "बंडल": "bundle",
    "स्विच": "switch",
    "सॉकेट": "socket",
    "तार": "wire",
    "बल्ब": "bulb",
    "एम्पियर": "amp",
    "एम्पीयर": "amp",
    "लाल": "red",
    "काला": "black",
    "नीला": "blue",
    "सफेद": "white",
    "हरा": "green",
    "भाई": "bhai",
    "भेज देना": "bhej dena",
    "कर देना": "kar dena",
    "नहीं": "nahi",
    "और": "aur",
    "वाले": "wala",
}


def preprocess_hinglish(text: str) -> str:
    s = text.translate(DEVANAGARI_DIGITS)
    for hi, en in HINDI_TRADE.items():
        s = s.replace(hi, en)
    return s


LINE = re.compile(
    r"(.+?)\s+(\d+(?:\.\d+)?)\s*(coils?|bundles?|pcs?|pieces?|dabba|dabbe|peti|cartons?|packets?|boxes|box|rolls?|nos|metres?|meters?|mtr|m|sets?|pairs?|dozen)[.!\u0964]?",
    re.IGNORECASE,
)
SHARED_QTY = re.compile(
    r"^(.+?)\s+(\d+(?:\.\d+)?)\s*-\s*\2\s*(coils?|bundles?|pcs?|pieces?|dabba|dabbe|peti|cartons?|packets?|boxes|box|rolls?|nos|sets?|pairs?|dozen)[.!]?$",
    re.IGNORECASE,
)
CORRECTION_RE = re.compile(
    r"^(?:sorry\s+)?(\d+(?:\.\d+)?)\s+nahi\s+(\d+(?:\.\d+)?)\s*(?:karna|kar\s+dena|kardo|pcs?|coils?|nos)?[.!]?$",
    re.IGNORECASE,
)
CANCEL_RE = re.compile(
    r"^(.+?)\s+(?:cancel|hata|remove)\s*(?:kar\s*dena|karo|kardo|do)?[.!]?$",
    re.IGNORECASE,
)
SAME_RE = re.compile(
    r"^([a-z]+)\s+bhi\s+same[.!]?$",
    re.IGNORECASE,
)
NOTE_ONLY_RE = re.compile(
    r"^(?:rate\s+(?:purana|last\s+bill\s+wala)|same\s+brand\s+as\s+last\s+time)\b",
    re.IGNORECASE,
)


def split(raw):
    text = preprocess_hinglish(raw)
    emitted: list[dict] = []
    for part in re.split(
        r"[\n,;]+|\s+(?:aur|and|&)\s+|(?<!\S)\d+[.)]\s+", text, flags=re.IGNORECASE
    ):
        source = re.sub(
            r"^(?:bhai|aur|please)\s+|\s+(?:bhej\s+(?:dena|do)|de\s+dena|chahiye)[.!\u0964]?$",
            "",
            part.strip(),
            flags=re.IGNORECASE,
        ).strip()
        if not source:
            continue

        # Handle correction of previous line quantity: "sorry 10 nahi 15 karna"
        corr = CORRECTION_RE.fullmatch(source)
        if corr and emitted:
            old_q, new_q = float(corr.group(1)), float(corr.group(2))
            if emitted[-1]["quantity"] == old_q and 0 < new_q <= 1e9:
                emitted[-1]["quantity"] = new_q
                emitted[-1]["original"] += f" ({source})"
                continue

        # Handle cancellation of a previous line: "12W cancel kar dena"
        canc = CANCEL_RE.fullmatch(source)
        if canc and emitted:
            target_kw = canc.group(1).strip().casefold()
            kept = [
                row
                for row in emitted
                if target_kw not in row["source"].casefold()
            ]
            if len(kept) < len(emitted):
                emitted = kept
                continue

        # Handle "blue bhi same" inheriting previous line
        same = SAME_RE.fullmatch(source)
        if same and emitted:
            new_colour = same.group(1).lower()
            prev = emitted[-1]
            prev_src = prev["source"]
            replaced = re.sub(
                r"\b(?:red|black|white|blue|green|yellow|grey|gray|brown|orange)\b",
                new_colour,
                prev_src,
                flags=re.IGNORECASE,
            )
            if replaced == prev_src:
                replaced = f"{prev_src} {new_colour}"
            emitted.append(
                {
                    "source": replaced[:200],
                    "quantity": prev["quantity"],
                    "unit": prev["unit"],
                    "original": part.strip(),
                    "revision": 0,
                }
            )
            continue

        # Skip pure rate/instruction notes if we already have product lines
        if emitted and NOTE_ONLY_RE.search(source):
            continue

        # Handle shared quantities: "Polycab 2.5 red black blue 5-5 coil"
        shared = SHARED_QTY.fullmatch(source)
        if shared:
            prefix, val, unit = shared.groups()
            colours = re.findall(
                r"\b(red|black|white|blue|green|yellow|grey|gray|brown|orange)\b",
                prefix,
                flags=re.IGNORECASE,
            )
            if len(colours) >= 2:
                base = re.sub(
                    r"\b(red|black|white|blue|green|yellow|grey|gray|brown|orange)\b",
                    "",
                    prefix,
                    flags=re.IGNORECASE,
                )
                base = " ".join(base.split())
                amount = float(val)
                for col_name in colours:
                    desc = f"{base} {col_name}".strip()
                    if len(desc) > 200:
                        raise HTTPException(
                            422, "Shorten each product description to 200 characters"
                        )
                    emitted.append(
                        {
                            "source": desc,
                            "quantity": amount if 0 < amount <= 1e9 else None,
                            "unit": unit,
                            "original": part.strip(),
                            "revision": 0,
                        }
                    )
                continue

        match = LINE.fullmatch(source)
        qty = None
        unit = None
        if match and not re.search(r"\d+m[.!]?$", source, re.IGNORECASE):
            source, value, unit = match.groups()
            amount = float(value)
            if 0 < amount <= 1e9:
                qty = amount
        if len(source) > 200:
            raise HTTPException(
                422, "Shorten each product description to 200 characters"
            )
        emitted.append(
            {
                "source": source,
                "quantity": qty,
                "unit": unit,
                "original": part.strip(),
                "revision": 0,
            }
        )
    yield from emitted
