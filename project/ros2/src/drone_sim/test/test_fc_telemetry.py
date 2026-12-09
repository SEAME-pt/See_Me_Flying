"""
fc_telemetry.py without ROS: Gazebo rotor speeds and joystick axes in, INAV's units out.

Catches: motors in Gazebo's order instead of INAV's (the dashboard's bars on the
wrong corners), outputs outside 1000-2000, a battery that does not drain with
the motors or reads impossible voltages, and RC channels with a reversed sign.
"""
from drone_sim import fc_telemetry as t
import pytest


def test_motor_outputs_in_inavs_order():
    # rotor_0 front right, 1 rear left, 2 front left, 3 rear right (Fuel's X3)
    rotors = [100.0, 200.0, 300.0, 400.0]
    m = t.inav_motors(rotors, 800.0)
    assert m == [t.motor_us(400.0, 800.0),   # M1 rear right = rotor_3
                 t.motor_us(100.0, 800.0),   # M2 front right = rotor_0
                 t.motor_us(200.0, 800.0),   # M3 rear left = rotor_1
                 t.motor_us(300.0, 800.0)]   # M4 front left = rotor_2


def test_rotor_speeds_by_joint_name_scaled_back():
    names = ['X3/rotor_2_joint', 'X3/rotor_0_joint', 'X3/rotor_1_joint']
    speeds = t.rotor_speeds(names, [30.0, 10.0, -20.0], slowdown=10.0)
    assert speeds == [100.0, -200.0, 300.0, None]    # rotor_3 not in this message


@pytest.mark.parametrize('rad_s, us', [(0.0, 1000), (400.0, 1500), (800.0, 2000),
                                       (900.0, 2000), (-400.0, 1500)])
def test_motor_us(rad_s, us):
    assert t.motor_us(rad_s, 800.0) == us


def test_ocv_covers_full_to_empty():
    assert t.ocv_per_cell(1.0) == pytest.approx(4.2)
    assert t.ocv_per_cell(0.0) == pytest.approx(3.3)
    assert t.ocv_per_cell(1.5) == pytest.approx(4.2)
    values = [t.ocv_per_cell(c / 20) for c in range(21)]
    assert values == sorted(values)          # never rises as it empties


def test_battery_drains_faster_with_the_motors():
    idle, flying = t.Battery(), t.Battery()
    for _ in range(600):                     # a minute at 10 Hz
        idle.step(0.1, [1000] * 4)
        flying.step(0.1, [1500] * 4)
    assert 1.0 > idle.charge > flying.charge
    assert flying.current_a > idle.current_a
    assert flying.voltage_v < idle.voltage_v   # sags under load and empties faster
    assert 4 * 3.0 < flying.voltage_v < 4 * 4.2


def test_battery_ignores_clock_jumps():
    b = t.Battery()
    b.step(-1.0, [2000] * 4)                 # sim reset
    b.step(4700.0, [2000] * 4)               # another sim's /clock on our domain
    assert b.charge == 1.0
    b.step(t.MAX_STEP_S, [2000] * 4)         # a real (slow) step still counts
    assert b.charge < 1.0


def test_rc_channels_in_inavs_units_and_order():
    # RadioMaster over USB: roll 0, pitch 1, throttle 2, yaw 3, SA (arm) 4, takeover 6
    axes = [-1.0, 0.0, 1.0, 0.5, -1.0, 0.0, 1.0, 0.0]
    ch = t.rc_channels(axes, roll=0, pitch=1, yaw=3, throttle=2, arm=4, takeover=6)
    assert ch[:4] == [2000, 1500, 1250, 1000]   # roll full right, yaw, throttle down
    assert ch[4] == 2000                        # arm switch on (-1 on the joystick)
    assert ch[5] == 1000                        # no prearm on the sim's radio
    assert ch[6] == 1000                        # takeover off (+1)


def test_rc_missing_axes():
    ch = t.rc_channels([0.0, 0.0], roll=0, pitch=1, yaw=3, throttle=2, arm=4, takeover=6)
    assert ch == [1500, 1500, 1500, 1500, 1000, 1000, 1000, 1000]
