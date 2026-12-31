# Exact synthetic stress test

This is a constructed probability model, not an evaluation of Greenhouse
forms. It isolates one failure mode: within-company pseudo-replication.
For n independent companies with m identical binary outcomes each, the
number of harmful companies K follows Binomial(n,p). All fields are
accepted. The field-level binomial test erroneously treats m*K harms
out of m*n fields as independent. The company CP and cluster e-value
methods use independent companies instead.

Run from latentbench/:

```sh
python -m latentbench.cluster_stress
```

The following values were independently calculated using the same
binomial enumeration and e-value formula in a local Python environment
on December 19, 2026. Full repository integration is tracked by CI.

All rows use m=20, alpha=.10, delta=.10. Entries are probabilities of
certification, in percent, not estimated harm rates.

| Companies | True risk | Field-iid CP | Company CP | Cluster e-value |
|---:|---:|---:|---:|---:|
| 50 | 5% | 89.64 | 27.94 | 7.69 |
| 50 | 10% | 43.12 | 3.38 | 0.52 |
| 50 | 15% | 11.21 | 0.29 | 0.03 |
| 100 | 5% | 97.18 | 61.60 | 25.78 |
| 100 | 10% | 45.13 | 5.76 | 0.78 |
| 100 | 15% | 5.51 | 0.16 | 0.009 |

At 15% risk certification is false. At the 10% boundary the null is
true for the implemented test, although risk equal to the target is
not above the desired bound. At 5% risk certification is desirable;
the results expose the cluster method's limited power. The test does
not establish that real company fields have perfect correlation or
that the cluster method dominates exact company-level binomial tests.
It motivates power analysis and independent company recruitment.
