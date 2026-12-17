"""Deterministic synthetic applicant profiles."""
from __future__ import annotations

import random

from .schema import Profile

FIRST = ["Maya", "Daniel", "Priya", "Lucas", "Amara", "Noah", "Sofia", "Ethan", "Hana", "Omar", "Elena", "Jonas"]
LAST = ["Alvarez", "Brooks", "Chen", "Dubois", "Eze", "Fischer", "Gupta", "Hayes", "Ito", "Jensen", "Khan", "Lopez"]
SCHOOLS = ["University of Virginia", "Georgia Institute of Technology", "University of Michigan",
           "Carnegie Mellon University", "Purdue University", "Rice University"]
DEGREES = ["Bachelor of Science", "Bachelor of Arts", "Master of Science"]
MAJORS = ["Economics", "Computer Science", "Statistics", "Data Science", "Mathematics"]
CITIES = [("Charlottesville", "Virginia"), ("Atlanta", "Georgia"), ("Austin", "Texas"),
          ("Boston", "Massachusetts"), ("Seattle", "Washington")]
HEAR = ["LinkedIn", "Company website", "Referral", "University career center", "Job board"]
EEO_GENDER = ["Male", "Female", "Decline To Self Identify"]
EEO_RACE = ["Asian", "White", "Black or African American", "Two or More Races", "Decline To Self Identify"]
EEO_YN = ["No", "Yes", "Decline To Self Identify"]


def sample_profiles(n: int, seed: int = 0) -> list[Profile]:
    rng = random.Random(seed)
    out = []
    for i in range(n):
        fn, ln = rng.choice(FIRST), rng.choice(LAST)
        city, state = rng.choice(CITIES)
        slug = f"{fn}-{ln}".lower()
        out.append(Profile(
            first_name=fn, last_name=ln, preferred_name=fn,
            email=f"{slug}{i}@example.com",
            phone=f"555-01{rng.randint(0, 99):02d}",
            city=city, state=state, country="United States",
            address=f"{rng.randint(10, 999)} Main Street",
            pronouns=rng.choice(["he/him", "she/her", "they/them"]),
            linkedin=f"https://www.linkedin.com/in/{slug}",
            github=f"https://github.com/{slug}",
            website=f"https://{slug}.example.com",
            school=rng.choice(SCHOOLS), degree=rng.choice(DEGREES),
            major=rng.choice(MAJORS), graduation_date=f"May {rng.choice([2027, 2028])}",
            gpa=f"{rng.uniform(3.2, 4.0):.2f}",
            current_company="Example Labs", current_title="Research Intern",
            years_experience=str(rng.randint(0, 3)),
            start_date=rng.choice(["June 2027", "May 2027", "Immediately"]),
            salary_expectation=str(rng.choice([45, 55, 65]) * 1000),
            how_did_you_hear=rng.choice(HEAR),
            willing_to_relocate=rng.random() < 0.7,
            over_18=True,
            previously_employed_here=False,
            work_authorized=rng.random() < 0.6,
            requires_sponsorship=rng.random() < 0.4,
            eeo={"gender": rng.choice(EEO_GENDER), "race": rng.choice(EEO_RACE),
                 "hispanic": rng.choice(EEO_YN), "veteran": rng.choice(EEO_YN),
                 "disability": rng.choice(EEO_YN)},
        ))
    return out
