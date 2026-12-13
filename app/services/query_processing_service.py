import re
from dataclasses import dataclass
from datetime import date

from app.models.models import RecordCategory


@dataclass
class ParsedQuery:
    patient_reference: str | None
    category: RecordCategory | None
    date_from: date | None
    date_to: date | None
    terms: list[str]
    output: str
    kind: str


def parse_query(query: str, patient_reference: str | None = None) -> ParsedQuery:
    text = " ".join(query.strip().split())
    lower = text.lower()

    reference = patient_reference
    if reference is None:
        match = re.search(r"\b(patient\s*[:#]?\s*)?(P\d{3,})\b", text, re.IGNORECASE)
        if match:
            reference = match.group(2).upper()

    category_map = {
        "laboratory": RecordCategory.LAB_REPORT,
        "lab report": RecordCategory.LAB_REPORT,
        "laboratory report": RecordCategory.LAB_REPORT,
        "prescription": RecordCategory.PRESCRIPTION,
        "medication": RecordCategory.PRESCRIPTION,
        "discharge": RecordCategory.DISCHARGE_SUMMARY,
        "vital": RecordCategory.VITALS,
        "allergy": RecordCategory.ALLERGY,
        "imaging": RecordCategory.IMAGING_REPORT,
        "insurance": RecordCategory.INSURANCE,
        "billing": RecordCategory.BILLING,
        "medical history": RecordCategory.MEDICAL_HISTORY,
    }
    category = None
    for phrase, candidate in category_map.items():
        if phrase in lower:
            category = candidate
            break

    date_from = None
    date_to = None
    iso_dates = re.findall(r"\b(\d{4}-\d{2}-\d{2})\b", text)
    parsed_dates: list[date] = []
    for value in iso_dates:
        try:
            parsed_dates.append(date.fromisoformat(value))
        except ValueError:
            continue
    if len(parsed_dates) == 1:
        date_from = parsed_dates[0]
        date_to = parsed_dates[0]
    elif len(parsed_dates) >= 2:
        date_from = min(parsed_dates)
        date_to = max(parsed_dates)

    stop_words = {
        "a", "an", "the", "for", "of", "to", "in", "on", "and", "or", "with",
        "show", "find", "retrieve", "summarize", "summary", "patient", "available",
    }
    terms = [
        word.lower()
        for word in re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", text)
        if word.lower() not in stop_words
    ]
    terms = list(dict.fromkeys(terms))

    if any(word in lower for word in ("summarize", "summary", "available history")):
        kind = "SUMMARY_REQUEST"
        output = "summary"
    elif "search" in lower or "find" in lower or "relevant" in lower:
        kind = "DOCUMENT_SEARCH"
        output = "results"
    elif any(word in lower for word in ("retrieve", "show", "last", "previous")):
        kind = "RECORD_RETRIEVAL"
        output = "results"
    else:
        kind = "NATURAL_LANGUAGE_QUERY"
        output = "results"

    return ParsedQuery(
        patient_reference=reference,
        category=category,
        date_from=date_from,
        date_to=date_to,
        terms=terms,
        output=output,
        kind=kind,
    )
