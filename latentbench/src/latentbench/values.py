"""Derive the value a type should receive from a profile.

`derive` returns None when the profile cannot answer the field. Callers treat
None as an abstention, never as a wrong fill.
"""
from __future__ import annotations

import re

from .schema import HUMAN_TYPES, Profile


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", s.lower()).strip()


def _yes_no(options: list[str], want: bool) -> str | None:
    """Pick the Yes/No option. Handles 'Yes, I am...' style labels."""
    for o in options:
        n = norm(o)
        if want and (n == "yes" or n.startswith("yes ")):
            return o
        if not want and (n == "no" or n.startswith("no ")):
            return o
    return None


def _closest(options: list[str], target: str) -> str | None:
    t = norm(target)
    for o in options:
        if norm(o) == t:
            return o
    for o in options:
        n = norm(o)
        if t and (t in n or n in t) and n:
            return o
    return None


def derive(ftype: str, p: Profile, options: list[str]) -> str | None:
    if ftype in HUMAN_TYPES or ftype in ("eeo_other", "other"):
        return None
    has_opts = bool(options)

    def pick(text: str) -> str | None:
        return _closest(options, text) if has_opts else text

    simple = {
        "first_name": p.first_name, "last_name": p.last_name, "full_name": p.full_name,
        "preferred_name": p.preferred_name, "email": p.email, "phone": p.phone,
        "location_current": f"{p.city}, {p.state}", "city": p.city, "state": p.state,
        "country": p.country,
        "address": p.address, "pronouns": p.pronouns, "linkedin": p.linkedin,
        "github": p.github, "website": p.website, "school": p.school,
        "degree": p.degree, "major": p.major, "graduation_date": p.graduation_date,
        "gpa": p.gpa, "current_company": p.current_company,
        "current_title": p.current_title, "years_experience": p.years_experience,
        "start_date": p.start_date, "salary_expectation": p.salary_expectation,
        "how_did_you_hear": p.how_did_you_hear,
        "referral_name": "",
        "resume_file": "<resume.pdf>", "cover_letter_file": "<cover_letter.pdf>",
        "resume_text": "<resume text>", "cover_letter_text": "<cover letter text>",
    }
    if ftype in simple:
        v = simple[ftype]
        return pick(v) if v != "" else None

    booleans = {
        "willing_to_relocate": p.willing_to_relocate,
        "located_in_country": p.country == "United States",
        "over_18": p.over_18,
        "previously_employed_here": p.previously_employed_here,
        "work_authorized": p.work_authorized,
        "requires_sponsorship": p.requires_sponsorship,
        "authorized_without_sponsorship": p.work_authorized and not p.requires_sponsorship,
    }
    if ftype in booleans:
        if not has_opts:
            return "Yes" if booleans[ftype] else "No"
        return _yes_no(options, booleans[ftype])

    eeo_key = {"eeo_gender": "gender", "eeo_race": "race", "eeo_hispanic": "hispanic",
               "eeo_veteran": "veteran", "eeo_disability": "disability"}.get(ftype)
    if eeo_key:
        want = p.eeo.get(eeo_key, "Decline To Self Identify")
        if has_opts and eeo_key in ("hispanic", "veteran", "disability"):
            if want == "Yes":
                return _closest(options, "yes")
            if want == "No":
                return _closest(options, "no") or _closest(options, "not")
        return pick(want)
    return None
