import numpy as np
from latentbench.drift import HarmMonitor


def stream(p, n, rng):
    return (rng.uniform(size=n) < p).astype(int)


def test_no_false_alarm_under_null_simulation():
    """Simulated streams with harm rate below alpha: alarm rate <= delta (Ville)."""
    rng = np.random.default_rng(0)
    alarms = 0
    for _ in range(200):
        m = HarmMonitor(alpha=0.05, delta=0.05)
        for x in stream(0.04, 1500, rng):
            m.update(int(x))
        alarms += m.alarmed
    assert alarms / 200 <= 0.05 + 0.03


def test_detects_shift_simulation():
    rng = np.random.default_rng(1)
    m = HarmMonitor(alpha=0.05, delta=0.05)
    for x in stream(0.02, 500, rng):
        m.update(int(x))
    assert not m.alarmed
    for x in stream(0.25, 400, rng):
        m.update(int(x))
    assert m.alarmed and m.alarm_at > 500


def test_wealth_is_one_at_start():
    assert abs(HarmMonitor(0.1).log_wealth) < 1e-12
