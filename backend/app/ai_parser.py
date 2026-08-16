"""
Section 3 -- Required, keyless baseline mock parser.

Deterministic, rule-based simulation of what an LLM response would
contain. Zero network calls, zero API keys. Any two correct
implementations of this exact algorithm produce identical output for
any given input.
"""
import re
from typing import Optional, TypedDict


class ParsedTask(TypedDict):
    title: str
    priority: str
    due_date_hint: Optional[str]


# Keyword groups checked in this exact order (Section 3, Task 3b)
HIGH_PRIORITY_KEYWORDS = ["urgent", "asap"]
LOW_PRIORITY_KEYWORDS = ["whenever", "low priority"]

# Date-phrase keywords checked in this exact order (Section 3, Task 3c)
SIMPLE_DATE_KEYWORDS = ["today", "tomorrow", "next week"]
NEXT_WEEKDAY_PHRASES = [
    "next monday",
    "next tuesday",
    "next wednesday",
    "next thursday",
    "next friday",
    "next saturday",
    "next sunday",
]
BARE_WEEKDAYS = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]


def mock_parse_task(description: str) -> ParsedTask:
    # (a) lower-cased working copy for keyword matching only
    lower_text = description.lower()

    # (b) Priority -- first matching group wins
    matched_high = [kw for kw in HIGH_PRIORITY_KEYWORDS if kw in lower_text]
    matched_low = [kw for kw in LOW_PRIORITY_KEYWORDS if kw in lower_text]

    if matched_high:
        priority = "high"
    elif matched_low:
        priority = "low"
    else:
        priority = "medium"

    # Title-stripping note: strip EVERY occurrence of EVERY group (i)/(ii)
    # keyword found anywhere, not just the one that decided priority.
    strip_keywords = matched_high + matched_low

    # (c) Due-date hint -- first matching phrase wins, in this exact order
    due_date_hint: Optional[str] = None
    matched_date_phrase: Optional[str] = None

    for kw in SIMPLE_DATE_KEYWORDS:
        if kw in lower_text:
            due_date_hint = kw
            matched_date_phrase = kw
            break

    if due_date_hint is None:
        for phrase in NEXT_WEEKDAY_PHRASES:
            if phrase in lower_text:
                due_date_hint = phrase
                matched_date_phrase = phrase
                break

    if due_date_hint is None:
        for day in BARE_WEEKDAYS:
            if day in lower_text:
                due_date_hint = day
                matched_date_phrase = day
                break

    # (d) Title -- remove every matched span from the ORIGINAL-cased text
    title = description
    spans_to_remove = list(strip_keywords)
    if matched_date_phrase:
        spans_to_remove.append(matched_date_phrase)

    for span in spans_to_remove:
        title = re.sub(re.escape(span), "", title, flags=re.IGNORECASE)

    # collapse whitespace left behind by removed spans, then strip
    title = re.sub(r"\s+", " ", title).strip()

    if not title:
        title = "Untitled task"

    return {
        "title": title,
        "priority": priority,
        "due_date_hint": due_date_hint,
    }
