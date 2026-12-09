"""Tests for the sim's Wi-Fi link model: plain Python, no ROS needed."""

import random

from drone_sim.link import Link
import pytest


def run(link, rate_hz=50.0, seconds=1.0):
    """Offer a message every 1/rate_hz s, numbered; return (time, message) received."""
    got = []
    steps = int(seconds * rate_hz)
    for i in range(steps + 50):
        t = i / rate_hz
        if i < steps:
            link.send(t, i)
        got += [(t, m) for m in link.receive(t)]
    return got


def test_one_message_per_cycle():
    got = run(Link(rate_hz=10.0, delay_s=0.0))
    assert [m for _, m in got] == [0, 5, 10, 15, 20, 25, 30, 35, 40, 45]


def test_messages_arrive_late():
    got = run(Link(rate_hz=10.0, delay_s=0.1))
    sent_at = {m: m / 50.0 for _, m in got}
    # received at the first 20 ms step after it arrives
    assert all(0.1 - 1e-9 <= t - sent_at[m] < 0.12 for t, m in got)


def test_jitter_keeps_the_order_and_its_bounds():
    link = Link(rate_hz=10.0, delay_s=0.05, jitter_s=0.04, rng=random.Random(1))
    got = run(link, seconds=5.0)
    messages = [m for _, m in got]
    assert messages == sorted(messages)
    lates = [t - m / 50.0 for t, m in got]
    assert min(lates) >= 0.05 - 1e-9 and max(lates) <= 0.09 + 0.02 + 1e-9


def test_time_going_back_starts_over():
    link = Link(rate_hz=10.0, delay_s=1.0)
    assert link.send(5.0, 'old')
    assert link.send(0.0, 'new')    # sim reset: the old message is dropped
    assert link.receive(10.0) == ['new']


def test_new_settings_apply_to_the_next_message():
    link = Link(rate_hz=10.0, delay_s=0.5)
    link.send(0.0, 'slow')
    link.configure(rate_hz=10.0, delay_s=0.0, jitter_s=0.0)
    link.send(0.1, 'fast')
    assert link.receive(0.1) == []                  # in order: waits for 'slow'
    assert link.receive(0.5) == ['slow', 'fast']


def test_impossible_settings_are_refused():
    with pytest.raises(ValueError):
        Link(rate_hz=0.0, delay_s=0.05)
    with pytest.raises(ValueError):
        Link(rate_hz=10.0, delay_s=-0.01)
