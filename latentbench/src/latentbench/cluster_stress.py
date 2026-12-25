"""Exact synthetic stress test: perfect within-company dependence.

All fields in a company have identical binary harm, all are accepted, and
companies are independent Bernoulli(p). This isolates pseudo-replication.
The exact certification probability is computed over the binomial distribution
of the number of harmful companies, not estimated by Monte Carlo.
Run: python -m latentbench.cluster_stress
"""
from __future__ import annotations

import json
import math

import numpy as np
from scipy.stats import binom

from .cluster_risk import log_evidence


def stress(n_companies, fields_per_company, p, alpha=.1, delta=.1):
    if not (n_companies >= 1 and fields_per_company >= 1 and 0 <= p <= 1
            and 0 < alpha < 1 and 0 < delta < 1):
        raise ValueError("invalid stress parameters")
    k = np.arange(n_companies + 1)
    mass = binom.pmf(k, n_companies, p)
    naive = binom.cdf(k * fields_per_company, n_companies * fields_per_company, alpha) <= delta
    company = binom.cdf(k, n_companies, alpha) <= delta
    a = np.ones(n_companies)
    cluster = np.array([
        log_evidence(a, np.r_[np.ones(i), np.zeros(n_companies-i)], alpha)
        >= math.log(1/delta) for i in k
    ])
    return dict(companies=n_companies, fields_per_company=fields_per_company,
                true_risk=p, alpha=alpha, delta=delta,
                field_iid_certificate_probability=float(mass @ naive),
                company_cp_certificate_probability=float(mass @ company),
                cluster_e_certificate_probability=float(mass @ cluster))


def main():
    rows = [stress(n, m, p) for n in (20, 50, 100, 200)
            for m in (1, 20) for p in (.025, .05, .1, .15)]
    print(json.dumps({"kind": "exact synthetic stress test, not real-world data",
                      "rows": rows}, indent=2))


if __name__ == "__main__":
    main()
