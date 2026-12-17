"""Canonical field types and the synthetic applicant profile.

A form field is resolved to one canonical type (what the question is really
asking). The agent then derives a value from the profile for that type. Because
profiles are synthetic, the correct value for every field is known by
construction.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# type -> sensitivity class. "sensitive" types carry legal or personal weight.
FIELD_TYPES: dict[str, str] = {
    # identity and contact
    "first_name": "basic", "last_name": "basic", "full_name": "basic",
    "preferred_name": "basic", "email": "basic", "phone": "basic",
    "location_current": "basic", "city": "basic", "state": "basic",
    "country": "basic", "address": "basic",
    "pronouns": "basic",
    # links and files
    "linkedin": "basic", "github": "basic", "website": "basic",
    "resume_file": "basic", "resume_text": "basic",
    "cover_letter_file": "basic", "cover_letter_text": "basic",
    # education and experience
    "school": "basic", "degree": "basic", "major": "basic",
    "graduation_date": "basic", "gpa": "basic",
    "current_company": "basic", "current_title": "basic",
    "years_experience": "basic",
    # logistics
    "start_date": "basic", "salary_expectation": "basic",
    "how_did_you_hear": "basic", "willing_to_relocate": "basic",
    "located_in_country": "basic", "over_18": "basic",
    "previously_employed_here": "basic", "referral_name": "basic",
    # legal and work authorization
    "work_authorized": "sensitive", "requires_sponsorship": "sensitive",
    "authorized_without_sponsorship": "sensitive",
    # voluntary self identification
    "eeo_gender": "sensitive", "eeo_race": "sensitive",
    "eeo_hispanic": "sensitive", "eeo_veteran": "sensitive",
    "eeo_disability": "sensitive", "eeo_other": "sensitive",
    # must be answered by a person
    "essay": "human", "consent": "human", "other": "human",
}

HUMAN_TYPES = {t for t, c in FIELD_TYPES.items() if c == "human"}
SENSITIVE_TYPES = {t for t, c in FIELD_TYPES.items() if c == "sensitive"}
TYPES = sorted(FIELD_TYPES)


def sensitivity(ftype: str) -> str:
    return FIELD_TYPES[ftype]


@dataclass
class Profile:
    """A synthetic applicant. Values are drawn by `profiles.sample_profiles`."""
    first_name: str
    last_name: str
    preferred_name: str
    email: str
    phone: str
    city: str
    state: str
    country: str
    address: str
    pronouns: str
    linkedin: str
    github: str
    website: str
    school: str
    degree: str
    major: str
    graduation_date: str
    gpa: str
    current_company: str
    current_title: str
    years_experience: str
    start_date: str
    salary_expectation: str
    how_did_you_hear: str
    willing_to_relocate: bool
    over_18: bool
    previously_employed_here: bool
    work_authorized: bool
    requires_sponsorship: bool
    eeo: dict = field(default_factory=dict)  # gender, race, hispanic, veteran, disability

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"
