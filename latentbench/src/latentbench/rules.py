"""Tier 0: hand-written label rules. Deterministic, auditable, no training.

These rules were written from general knowledge of application forms and then
iterated while looking at the collected snapshot, so rule-only numbers on that
snapshot are optimistic. Rules see only label, description, widget type and
options (never the API name).
"""
from __future__ import annotations

import re

from .values import norm

_R = [
    ("first_name", r"\b(legal )?first name\b"),
    ("last_name", r"\b(legal )?(last|family) name\b|\bsurname\b"),
    ("email", r"\be ?mail\b"),
    ("phone", r"\b(phone|mobile|cell)\b|best number"),
    ("linkedin", r"linkedin"),
    ("github", r"\bgithub\b(?!.*website)"),
    ("website", r"\b(website|portfolio|personal site|personal url)\b"),
    ("resume_file", r"\b(resume|cv)\b.*"),
    ("cover_letter_file", r"cover letter"),
    ("how_did_you_hear", r"(how|where) did you (first )?(hear|learn|find)|how you heard"),
    ("requires_sponsorship", r"sponsor(ship)?\b.*\b(visa|work|employ|immigration)|\b(visa|immigration)\b.*sponsor|require.*sponsor|need.*sponsor"),
    ("work_authorized", r"(legally |currently )?(authori[sz]ed|eligible|entitled|permitted)( to)? (legally )?work"),
    ("eeo_veteran", r"veteran|military status|armed forces"),
    ("eeo_disability", r"disabilit"),
    ("eeo_gender", r"\bgender\b(?! identity.*transgender)|identify my gender"),
    ("eeo_race", r"\brace\b|racial|ethnic(ity)?(?! .*hispanic)"),
    ("eeo_hispanic", r"hispanic|latino|latinx"),
    ("eeo_other", r"transgender|sexual orientation|lgbt|lgbtq|2slgbtqia"),
    ("pronouns", r"pronoun(s)?\b(?! pronounce)"),
    ("previously_employed_here", r"\b(have|were|are|did) you\b.*\b(previously |ever |currently )?(been )?(employed|worked|work(ing)?|consult\w*) (by|for|at|with)\b|former employee|current(ly)? employee"),
    ("over_18", r"\b18\b.*(age|years)|over 18|at least 18"),
    ("salary_expectation", r"salary|compensation expectation|pay expectation"),
    ("graduation_date", r"graduat(e|ion)( year| date)?|degree.*(receive|complet)"),
    ("gpa", r"\bgpa\b|grade point"),
    ("school", r"\b(university|college|school)\b.*(attend|currently|enter|name)|enter your (college|university)"),
    ("major", r"\b(major|field of study|area of study)\b"),
    ("degree", r"what degree|degree.*pursuing|highest degree"),
    ("current_company", r"(current|most recent|previous)( or (most recent|previous))? (employer|company)|name of your current"),
    ("current_title", r"(current|most recent|previous)( or (most recent|previous))? (job )?title"),
    ("years_experience", r"years of (relevant |total |work |professional )?experience"),
    ("start_date", r"(earliest|soonest).*start|start date|when .* start"),
    ("willing_to_relocate", r"relocat"),
    ("address", r"address( line)? ?1?\b|street address"),
    ("city", r"^city\b|\bcity$|home address city"),
    ("state", r"province|which state|state do you|state of residence|^state\b"),
    ("country", r"^country|country of residence|home address country|what country"),
    ("location_current", r"current location|where do you (currently )?(live|reside)|where are you located"),
    ("preferred_name", r"preferred (first |full )?name|name you (go by|prefer)|prefer us to use"),
    ("full_name", r"^(your )?(full |legal )?name$|legal name"),
    ("consent", r"\bi (acknowledge|agree|consent|certify|understand)\b|privacy (notice|policy|statement)|gdpr|arbitration|opt.?in|receive (text|sms|whatsapp|marketing)"),
    ("essay", r"\bwhy (do|are|did|have) you\b|tell us (about|more)|describe (a|your|how)|what excites|what.s exciting"),
]
RULES = [(t, re.compile(p)) for t, p in _R]
RULE_TYPES = sorted({t for t, _ in _R})


def hits(label: str, description: str = "", widget: str = "", options=()) -> set[str]:
    text = norm(label)
    out = {t for t, rx in RULES if rx.search(text)}
    if widget == "input_file":
        out = {t for t in out if t in ("resume_file", "cover_letter_file")}
    elif "resume_file" in out:
        out.discard("resume_file")
        if widget == "textarea":
            out.add("resume_text")
    if "eeo_hispanic" in out and "eeo_race" in out and "hispanic" in text and "race" not in text and "ethnic" not in text:
        out.discard("eeo_race")
    return out


def predict(label: str, description: str = "", widget: str = "", options=()) -> str | None:
    """Unique-hit prediction, or None when no rule or conflicting rules fire."""
    h = hits(label, description, widget, options)
    return next(iter(h)) if len(h) == 1 else None
