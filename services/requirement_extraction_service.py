import json
import re

from openai import OpenAI

from core.config import config
from models.requirement import ExtractedRequirement
from services.requirement_windowing_service import create_overlapping_windows


BUSINESS_AREA_KEYWORDS = {
    "Procurement": [
        "procurement",
        "purchase",
        "purchasing",
        "supplier",
        "goods receipt",
        "invoice verification",
        "contract",
        "scheduling agreement",
        "central requisition",
    ],
    "Sales": [
        "sales",
        "customer",
        "order-to-cash",
        "order to cash",
        "billing",
        "delivery",
        "credit memo",
        "debit memo",
        "returns",
        "warranty",
    ],
    "Manufacturing": [
        "manufacturing",
        "production",
        "mrp",
        "assembly",
        "plan-to-product",
        "quality",
        "calibration",
        "shop floor",
    ],
    "Finance": [
        "finance",
        "treasury",
        "liquidity",
        "financial planning",
        "consolidation",
        "group reporting",
        "payment",
        "cash",
        "close",
        "accounts payable",
        "accounts receivable",
    ],
    "Service": [
        "service order",
        "repair",
        "installation",
        "warranty",
        "claim",
        "field service",
    ],
    "Supply Chain": [
        "stock",
        "warehouse",
        "inventory",
        "logistics",
        "transportation",
        "shipment",
        "distribution center",
    ],
}


REQUIREMENT_ACTION_TERMS = [
    "support",
    "manage",
    "process",
    "enable",
    "handle",
    "integrate",
    "create",
    "post",
    "approve",
    "plan",
    "monitor",
    "track",
    "visibility",
    "centralized",
    "directly",
    "invoice",
    "payment",
    "contract",
    "purchase",
    "sales",
    "delivery",
    "production",
    "stock",
    "cash",
    "treasury",
]


def extract_requirements_deterministic(text: str) -> list[ExtractedRequirement]:
    """
    Fast, no-LLM extraction.
    Good for bullet lists, tables, and semi-structured RFP text.
    """

    windows = create_overlapping_windows(text)
    raw_items: list[str] = []

    for window in windows:
        lines = [line.strip() for line in window.splitlines() if line.strip()]

        for line in lines:
            cleaned = clean_requirement_line(line)

            if is_requirement_like(cleaned):
                raw_items.append(cleaned)

    if not raw_items:
        raw_items = extract_sentence_requirements(text)

    deduped = deduplicate_texts(raw_items)

    requirements: list[ExtractedRequirement] = []

    for index, item in enumerate(deduped, start=1):
        business_area = infer_business_area(item)

        requirements.append(
            ExtractedRequirement(
                requirement_code=f"REQ-{index:03d}",
                business_area=business_area,
                process_name=infer_process_name(item),
                requirement_text=normalize_atomic_requirement(item),
                keywords=extract_keywords(item),
                priority="MEDIUM",
                source_excerpt=item[:500],
                extraction_method="DETERMINISTIC",
                confidence=0.65,
            )
        )

    return requirements


def clean_requirement_line(line: str) -> str:
    line = line.strip()

    # Remove bullets / numbering
    line = re.sub(r"^[\-\*\u2022·•\d\.\)\s]+", "", line)

    # Remove decorative markers
    line = re.sub(r"^[🔹▪️■●◦‣⁃]+\s*", "", line)

    line = re.sub(r"\s+", " ", line)

    return line.strip()


def is_requirement_like(text: str) -> bool:
    if len(text) < 10:
        return False

    lower = text.lower()

    if len(text) > 250:
        return False

    keyword_hit = any(
        keyword in lower
        for keywords in BUSINESS_AREA_KEYWORDS.values()
        for keyword in keywords
    )

    action_hit = any(term in lower for term in REQUIREMENT_ACTION_TERMS)

    return keyword_hit or action_hit


def extract_sentence_requirements(text: str) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text)

    return [
        clean_requirement_line(sentence)
        for sentence in sentences
        if is_requirement_like(sentence)
    ]


def deduplicate_texts(items: list[str]) -> list[str]:
    seen = set()
    result = []

    for item in items:
        key = item.lower().strip()

        if not key:
            continue

        if key not in seen:
            seen.add(key)
            result.append(item)

    return result


def infer_business_area(text: str) -> str | None:
    lower = text.lower()

    scores = {}

    for area, keywords in BUSINESS_AREA_KEYWORDS.items():
        scores[area] = sum(1 for keyword in keywords if keyword in lower)

    best_area = max(scores, key=scores.get)

    if scores[best_area] == 0:
        return None

    return best_area


def infer_process_name(text: str) -> str:
    return text[:120]


def extract_keywords(text: str) -> list[str]:
    lower = text.lower()
    keywords: list[str] = []

    for area_keywords in BUSINESS_AREA_KEYWORDS.values():
        for keyword in area_keywords:
            if keyword in lower:
                keywords.append(keyword)

    return sorted(set(keywords))


def normalize_atomic_requirement(text: str) -> str:
    text = text.strip()

    if text.lower().startswith("the solution"):
        return text

    return f"The solution should support {text[0].lower() + text[1:]}."


class LLMRequirementExtractionService:
    def __init__(self):
        if not config.openai_api_key:
            raise ValueError("OPENAI_API_KEY is missing.")

        self.client = OpenAI(api_key=config.openai_api_key)

    def extract_requirements(
        self,
        text: str,
        max_windows: int = 20,
    ) -> list[ExtractedRequirement]:
        windows = create_overlapping_windows(text)

        all_requirements: list[ExtractedRequirement] = []

        for window_index, window in enumerate(windows[:max_windows], start=1):
            extracted = self.extract_requirements_from_window(
                window_text=window,
                window_index=window_index,
            )

            all_requirements.extend(extracted)

        return self.deduplicate_requirements(all_requirements)

    def extract_requirements_from_window(
        self,
        window_text: str,
        window_index: int,
    ) -> list[ExtractedRequirement]:
        prompt = f"""
Extract atomic SAP business process requirements from the text below.

Rules:
- Extract business process requirements only.
- Ignore document titles, generic introduction text, and marketing statements.
- Split combined requirements into separate atomic requirements.
- Preserve business meaning even if formatting is messy.
- Infer business_area using one of:
  Procurement, Sales, Manufacturing, Finance, Supply Chain, Service, Project, Integration, Cross-Application.
- Return JSON only.
- JSON format:
[
  {{
    "business_area": "...",
    "process_name": "...",
    "requirement_text": "...",
    "keywords": ["..."],
    "priority": "HIGH|MEDIUM|LOW",
    "source_excerpt": "..."
  }}
]

Text:
{window_text}
"""

        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.1,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an SAP S/4HANA presales business analyst. "
                        "You extract atomic business process requirements from messy RFP text."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )

        content = response.choices[0].message.content or "[]"
        parsed = parse_json_array_safely(content)

        requirements: list[ExtractedRequirement] = []

        for index, item in enumerate(parsed, start=1):
            requirement_text = str(item.get("requirement_text") or "").strip()

            if not requirement_text:
                continue

            requirements.append(
                ExtractedRequirement(
                    requirement_code=f"W{window_index:03d}-REQ-{index:03d}",
                    business_area=item.get("business_area"),
                    process_name=item.get("process_name"),
                    requirement_text=requirement_text,
                    keywords=item.get("keywords") or [],
                    priority=item.get("priority") or "MEDIUM",
                    source_excerpt=item.get("source_excerpt") or requirement_text[:500],
                    extraction_method="LLM_ASSISTED",
                    confidence=0.85,
                )
            )

        return requirements

    def deduplicate_requirements(
        self,
        requirements: list[ExtractedRequirement],
    ) -> list[ExtractedRequirement]:
        seen = set()
        result: list[ExtractedRequirement] = []

        for req in requirements:
            key = req.requirement_text.lower().strip()

            if key not in seen:
                seen.add(key)
                result.append(req)

        for index, req in enumerate(result, start=1):
            req.requirement_code = f"REQ-{index:03d}"

        return result


def parse_json_array_safely(text: str) -> list[dict]:
    text = text.strip()

    if text.startswith("```"):
        text = text.strip("`")
        text = text.replace("json", "", 1).strip()

    start = text.find("[")
    end = text.rfind("]")

    if start >= 0 and end >= 0:
        text = text[start : end + 1]

    try:
        data = json.loads(text)
        if isinstance(data, list):
            return data
        return []
    except Exception:
        return []
