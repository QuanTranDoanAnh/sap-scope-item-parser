from dataclasses import dataclass, field


@dataclass(frozen=True)
class SAPBusinessIntentRule:
    intent: str
    description: str

    # Terms that are strong enough to identify this business intent.
    core_terms: list[str] = field(default_factory=list)

    # Terms that support the intent but should not trigger it alone.
    supporting_terms: list[str] = field(default_factory=list)

    # Terms used for title recall.
    title_terms: list[str] = field(default_factory=list)

    # Terms used for final ranking boost.
    boost_terms: list[str] = field(default_factory=list)

    # Terms that reduce confidence for this intent.
    negative_terms: list[str] = field(default_factory=list)

    preferred_chunk_types: list[str] = field(default_factory=list)

    min_intent_score: float = 1.0
    max_boost: float = 0.20


SAP_BUSINESS_INTENT_RULES: list[SAPBusinessIntentRule] = [
    SAPBusinessIntentRule(
        intent="intercompany_sales",
        description="Intercompany sales where selling and delivering companies differ.",
        core_terms=[
            "intercompany",
            "intercompany sales",
            "intercompany sales order",
            "intercompany invoice",
            "affiliate company",
            "different company code",
            "another affiliate company",
            "supplying company",
            "ordering company",
            "delivering company",
        ],
        supporting_terms=[
            "sales order",
            "outbound delivery",
            "post goods issue",
            "customer invoice",
            "idoc",
            "invoice receipt",
            "accounts payable",
            "ap accounting document",
            "different country",
        ],
        title_terms=[
            "intercompany",
            "sales order",
        ],
        boost_terms=[
            "intercompany",
            "sales order",
            "outbound delivery",
            "picking",
            "post goods issue",
            "customer invoice",
            "intercompany invoice",
            "idoc",
            "invoice receipt",
            "accounts payable",
            "ap accounting",
            "journal entry",
        ],
        negative_terms=[
            "purchase requisition",
            "purchase order",
            "external supplier",
            "supplier invoice verification",
            "supplier payment",
            "procurement process",
        ],
        preferred_chunk_types=[
            "SCOPE_SUMMARY",
            "PURPOSE",
            "PROCESS_STEPS",
            "INTEGRATION_SIGNALS",
            "APPS",
        ],
        min_intent_score=1.0,
        max_boost=0.25,
    ),
    SAPBusinessIntentRule(
        intent="standard_order_to_cash",
        description="Standard sales order fulfillment from stock.",
        core_terms=[
            "sell from stock",
            "order to cash",
            "standard sales order",
            "customer order",
        ],
        supporting_terms=[
            "sales order",
            "outbound delivery",
            "picking",
            "post goods issue",
            "customer invoice",
            "billing document",
        ],
        title_terms=[
            "sell from stock",
            "sales order",
            "sales order processing",
        ],
        boost_terms=[
            "sales order",
            "delivery",
            "outbound delivery",
            "picking",
            "goods issue",
            "billing",
            "customer invoice",
        ],
        negative_terms=[
            "purchase order",
            "supplier invoice",
            "procurement",
        ],
        preferred_chunk_types=[
            "SCOPE_SUMMARY",
            "PURPOSE",
            "PROCESS_STEPS",
            "APPS",
        ],
        min_intent_score=1.0,
        max_boost=0.20,
    ),
    SAPBusinessIntentRule(
        intent="procure_to_pay",
        description="External procurement from purchase request to supplier invoice and payment.",
        core_terms=[
            "procure to pay",
            "procurement process",
            "purchase requisition",
            "purchase order",
            "supplier invoice",
            "invoice verification",
            "supplier payment",
            "external supplier",
        ],
        supporting_terms=[
            "goods receipt",
            "invoice receipt",
            "accounts payable",
            "accounts payable posting",
            "payment",
            "supplier",
        ],
        title_terms=[
            "procurement",
            "purchase order",
            "supplier invoice",
            "procure",
        ],
        boost_terms=[
            "purchase requisition",
            "purchase order",
            "supplier",
            "goods receipt",
            "invoice receipt",
            "supplier invoice",
            "invoice verification",
            "accounts payable",
            "supplier payment",
        ],
        negative_terms=[
            "customer invoice",
            "intercompany invoice",
            "sales order",
            "outbound delivery",
        ],
        preferred_chunk_types=[
            "SCOPE_SUMMARY",
            "PURPOSE",
            "PROCESS_STEPS",
            "MASTER_DATA",
            "APPS",
        ],
        min_intent_score=1.0,
        max_boost=0.25,
    ),
    SAPBusinessIntentRule(
        intent="stock_transfer",
        description="Stock transfer between plants or company codes.",
        core_terms=[
            "stock transfer",
            "stock transport order",
            "transfer stock",
            "intercompany stock transfer",
        ],
        supporting_terms=[
            "supplying plant",
            "receiving plant",
            "goods issue",
            "goods receipt",
            "delivery",
        ],
        title_terms=[
            "stock transfer",
            "stock transport",
        ],
        boost_terms=[
            "stock transfer",
            "stock transport order",
            "plant",
            "supplying plant",
            "receiving plant",
            "goods issue",
            "goods receipt",
            "delivery",
        ],
        negative_terms=[
            "supplier invoice",
            "customer invoice",
            "purchase requisition",
        ],
        preferred_chunk_types=[
            "SCOPE_SUMMARY",
            "PURPOSE",
            "PROCESS_STEPS",
            "MASTER_DATA",
            "APPS",
        ],
        min_intent_score=1.0,
        max_boost=0.20,
    ),
    SAPBusinessIntentRule(
        intent="make_to_stock",
        description="Production of goods for stock based on demand or planning.",
        core_terms=[
            "make to stock",
            "make-to-stock",
            "production order",
            "planned order",
            "material requirements planning",
            "mrp",
        ],
        supporting_terms=[
            "goods issue to production",
            "production confirmation",
            "goods receipt from production",
            "finished goods",
            "component",
        ],
        title_terms=[
            "make-to-stock",
            "make to stock",
            "production",
            "manufacturing",
        ],
        boost_terms=[
            "production order",
            "planned order",
            "mrp",
            "component",
            "goods issue",
            "confirmation",
            "goods receipt",
            "finished goods",
        ],
        negative_terms=[
            "sales order",
            "purchase order",
            "supplier invoice",
        ],
        preferred_chunk_types=[
            "SCOPE_SUMMARY",
            "PURPOSE",
            "PROCESS_STEPS",
            "MASTER_DATA",
            "APPS",
        ],
        min_intent_score=1.0,
        max_boost=0.20,
    ),
    SAPBusinessIntentRule(
        intent="accounts_payable",
        description="Supplier invoice, AP posting, and supplier payment processing.",
        core_terms=[
            "accounts payable",
            "supplier invoice",
            "vendor invoice",
            "payment run",
            "supplier payment",
            "pay suppliers",
        ],
        supporting_terms=[
            "invoice verification",
            "payment proposal",
            "open items",
            "journal entry",
        ],
        title_terms=[
            "accounts payable",
            "supplier invoice",
            "payment",
        ],
        boost_terms=[
            "supplier invoice",
            "accounts payable",
            "invoice verification",
            "payment proposal",
            "payment run",
            "journal entry",
            "open items",
        ],
        negative_terms=[
            "customer invoice",
            "intercompany sales",
            "sales order",
        ],
        preferred_chunk_types=[
            "SCOPE_SUMMARY",
            "PURPOSE",
            "PROCESS_STEPS",
            "APPS",
        ],
        min_intent_score=1.0,
        max_boost=0.18,
    ),
]


def normalize_text(text: str) -> str:
    return " ".join(text.lower().split())


def calculate_intent_score(
    requirement_text: str,
    rule: SAPBusinessIntentRule,
) -> float:
    requirement = normalize_text(requirement_text)

    score = 0.0

    core_hits = [term for term in rule.core_terms if term.lower() in requirement]

    supporting_hits = [
        term for term in rule.supporting_terms if term.lower() in requirement
    ]

    negative_hits = [
        term for term in rule.negative_terms if term.lower() in requirement
    ]

    # Core terms are required to trigger an intent.
    if not core_hits:
        return 0.0

    score += len(core_hits) * 1.0
    score += len(supporting_hits) * 0.25
    score -= len(negative_hits) * 0.75

    return max(score, 0.0)


def detect_business_intents(requirement_text: str) -> list[SAPBusinessIntentRule]:
    scored_rules: list[tuple[SAPBusinessIntentRule, float]] = []

    for rule in SAP_BUSINESS_INTENT_RULES:
        score = calculate_intent_score(requirement_text, rule)

        if score >= rule.min_intent_score:
            scored_rules.append((rule, score))

    scored_rules = sorted(
        scored_rules,
        key=lambda x: x[1],
        reverse=True,
    )

    return [rule for rule, score in scored_rules]


def collect_title_terms(requirement_text: str) -> list[str]:
    matched_rules = detect_business_intents(requirement_text)

    terms: list[str] = []

    for rule in matched_rules:
        terms.extend(rule.title_terms)

    return deduplicate_terms(terms)


def collect_lexical_terms(requirement_text: str) -> list[str]:
    matched_rules = detect_business_intents(requirement_text)

    terms: list[str] = []

    for rule in matched_rules:
        terms.extend(rule.core_terms)
        terms.extend(rule.supporting_terms)
        terms.extend(rule.boost_terms)

    if not terms:
        generic_terms = [
            "sales",
            "delivery",
            "invoice",
            "billing",
            "purchase",
            "supplier",
            "customer",
            "stock",
            "production",
            "accounting",
            "payment",
        ]

        requirement = normalize_text(requirement_text)
        terms = [term for term in generic_terms if term in requirement]

    return deduplicate_terms(terms)


def calculate_intent_rule_boost(
    requirement_text: str,
    title: str = "",
    evidence: str = "",
    chunk_type: str = "",
) -> tuple[float, list[str]]:
    requirement = normalize_text(requirement_text)
    combined = normalize_text(f"{title} {evidence}")
    chunk_type_upper = (chunk_type or "").upper()

    matched_rules = detect_business_intents(requirement_text)

    total_boost = 0.0
    matched_intents: list[str] = []

    for rule in matched_rules:
        rule_boost = 0.0

        matched_core_terms = [
            term
            for term in rule.core_terms
            if term.lower() in requirement and term.lower() in combined
        ]

        matched_boost_terms = [
            term
            for term in rule.boost_terms
            if term.lower() in requirement and term.lower() in combined
        ]

        matched_negative_terms = [
            term for term in rule.negative_terms if term.lower() in combined
        ]

        if matched_core_terms:
            rule_boost += 0.10

        if matched_boost_terms:
            rule_boost += min(len(matched_boost_terms) * 0.035, rule.max_boost)

        if chunk_type_upper in rule.preferred_chunk_types:
            rule_boost += 0.03

        if matched_negative_terms:
            rule_boost -= 0.10

        if rule_boost > 0:
            matched_intents.append(rule.intent)

        total_boost += min(rule_boost, rule.max_boost)

    return min(max(total_boost, 0.0), 0.30), matched_intents


def deduplicate_terms(terms: list[str]) -> list[str]:
    seen = set()
    result = []

    for term in terms:
        cleaned = normalize_text(term)

        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            result.append(cleaned)

    return result


def debug_intent_scores(requirement_text: str) -> list[dict]:
    rows = []

    for rule in SAP_BUSINESS_INTENT_RULES:
        requirement = normalize_text(requirement_text)

        core_hits = [term for term in rule.core_terms if term.lower() in requirement]

        supporting_hits = [
            term for term in rule.supporting_terms if term.lower() in requirement
        ]

        negative_hits = [
            term for term in rule.negative_terms if term.lower() in requirement
        ]

        score = calculate_intent_score(requirement_text, rule)

        rows.append(
            {
                "intent": rule.intent,
                "score": score,
                "core_hits": core_hits,
                "supporting_hits": supporting_hits,
                "negative_hits": negative_hits,
                "detected": score >= rule.min_intent_score,
            }
        )

    return sorted(rows, key=lambda x: x["score"], reverse=True)
