"""
The Wi-Fi link between the drone and ROS, for the sim: no ROS here, so it runs in unit tests.

On the real drone, fc_bridge polls INAV over esp-link: one cycle every 100 ms
reads the drone's state and sends the latest sticks, and each message crosses
the Wi-Fi with some delay. So ROS sees the state at about 10 Hz, a little late,
and a command reaches INAV after waiting for the next cycle and the Wi-Fi.

A Link is one direction of that: it lets through one message per cycle (the
first one offered once the cycle starts) and hands it over `delay_s` plus a
random 0 to `jitter_s` later. Messages stay in order, as over TCP.
"""

from collections import deque
import random

# s: times this close count as equal (rounding in t + period)
EPSILON = 1e-9


class Link:
    """One direction of the link: at most `rate_hz` messages through, each late."""

    def __init__(self, rate_hz, delay_s, jitter_s=0.0, rng=None):
        self.configure(rate_hz, delay_s, jitter_s)
        self.rng = rng or random.Random()
        self.queue = deque()       # (time it arrives, message), in order
        self.next_cycle = None     # when the next message can go through
        self.last_arrival = None

    def configure(self, rate_hz, delay_s, jitter_s):
        """Change the rate and delays; messages already on the way keep theirs."""
        if rate_hz <= 0.0 or delay_s < 0.0 or jitter_s < 0.0:
            raise ValueError(f'rate_hz must be > 0, delays >= 0: got {rate_hz}, '
                             f'{delay_s}, {jitter_s}')
        self.period = 1.0 / rate_hz
        self.delay_s = delay_s
        self.jitter_s = jitter_s

    def send(self, t, msg):
        """Offer a message at time t; True if it goes through this cycle."""
        if self.next_cycle is not None and t < self.next_cycle - self.period:
            self.reset()               # time went back: the sim was reset
        if self.next_cycle is not None and t < self.next_cycle - EPSILON:
            return False               # this cycle already sent one
        if self.next_cycle is not None and t - self.next_cycle < self.period:
            self.next_cycle += self.period   # steady cycles, like the bridge's poll
        else:
            self.next_cycle = t + self.period
        arrival = t + self.delay_s + self.rng.uniform(0.0, self.jitter_s)
        if self.last_arrival is not None:
            arrival = max(arrival, self.last_arrival)   # in order, like TCP
        self.last_arrival = arrival
        self.queue.append((arrival, msg))
        return True

    def receive(self, t):
        """Return the messages that have arrived by time t, oldest first."""
        out = []
        while self.queue and self.queue[0][0] <= t + EPSILON:
            out.append(self.queue.popleft()[1])
        return out

    def reset(self):
        self.queue.clear()
        self.next_cycle = None
        self.last_arrival = None
