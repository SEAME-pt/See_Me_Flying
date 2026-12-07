"""config/sweep.yaml must hold every setting of sweep.py, with the same value and type."""
from dataclasses import asdict
import os

from drone_colision.sweep import Camera, Config
import yaml  # type: ignore[import-untyped]

YAML = os.path.join(os.path.dirname(__file__), '..', 'config', 'sweep.yaml')


def params():
    with open(YAML) as f:
        return yaml.safe_load(f)['sweep_view']['ros__parameters']


def same(value, default):
    """Equal and of the type ROS will accept (a tuple is a list in YAML)."""
    if isinstance(default, tuple):
        return list(default) == value and all(type(v) is float for v in value)
    return value == default and type(value) is type(default)


def test_every_config_setting_is_in_the_yaml_with_its_default():
    p = params()
    wrong = {k: p.get(k) for k, v in asdict(Config()).items() if not same(p.get(k), v)}
    assert not wrong


def test_every_camera_setting_is_in_the_yaml_with_its_default():
    p = params()['camera']
    wrong = {k: p.get(k) for k, v in asdict(Camera()).items() if not same(p.get(k), v)}
    assert not wrong


def test_the_yaml_has_no_setting_sweep_py_does_not_know():
    p = params()
    known = set(asdict(Config())) | {'camera', 'silence_s'}
    assert set(p) <= known
    assert set(p['camera']) <= set(asdict(Camera()))
