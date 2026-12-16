"""
Check the Gazebo worlds the sim can open: the drone is in each one, wired to our bridge.

Reads the .sdf files only; Gazebo is not started, so this takes about a second.

The worlds checked:
- every world in drone_bringup/worlds/ (outdoor_field.sdf comes with branch
  feature/153; before it there are none);
- sim.launch.py's default world, room_world.sdf, which is one of ours. If the
  default is ever one of Gazebo's own worlds, that is checked too: skipped in
  CI (no Gazebo there), checked by run_tests.sh in the dev container.

In each world:
- the physics system is loaded (without it nothing moves);
- exactly one model has a velocity controller on the topics gz_bridge.yaml
  sends to (/X3/gazebo/command/twist and /X3/enable): that is the drone. Its
  plugins are on its <include> or, for our own models (model://x3), in the
  model's .sdf, checked with every airframe (drone:=x3, drone:=brook);
- the drone publishes odometry on the topic gz_bridge.yaml reads, which becomes
  /X3/odom for fc_bridge and /sim/ground_truth for the tests;
- the drone starts on the ground, as the mission and the flight test expect,
  and its Fuel model is pinned to a version;
- every model:// it uses exists.
Every model in drone_bringup/models/ (and every airframes/<name>/x3) has its
.sdf and the textures and meshes it names, and worlds, models and airframes
are installed, or the launch can't find them.

Each airframe can stand in for the X3: a model named x3 with the X3's links,
joints and visuals (the worlds change it by those names, fc_telemetry reads its
rotor joints), whose velocity controller knows its motors' constants.

Catches: a new world where the drone ignores our commands, has no odometry
(fc_bridge never sees it move), or misses a model or texture. Today those show
up only when someone opens that world by hand.
"""

import glob
import importlib.util
import math
import os
from pathlib import Path
import re
from xml.etree import ElementTree

from ament_index_python.packages import get_package_prefix, get_package_share_directory
from drone_sim.inav_model import Settings
from launch import LaunchContext
from launch.actions import DeclareLaunchArgument
from launch.utilities import perform_substitutions
import pytest
import yaml

PACKAGE_DIR = Path(__file__).resolve().parents[1]
WORLDS_DIR = PACKAGE_DIR / 'worlds'
MODELS_DIR = PACKAGE_DIR / 'models'
AIRFRAMES_DIR = PACKAGE_DIR / 'airframes'
BRIDGE = PACKAGE_DIR / 'config' / 'gz_bridge.yaml'
SIM_YAML = PACKAGE_DIR / 'config' / 'sim.yaml'
# The drone's INAV settings, kept by whoever sets up its flight controller.
HARDWARE_FC_DIR = PACKAGE_DIR.parents[2] / 'hardware' / 'flight-controller'
FPV_GUI = PACKAGE_DIR / 'config' / 'gui' / 'fpv.config'
LAUNCH_FILE = PACKAGE_DIR / 'launch' / 'sim.launch.py'

# Gazebo names an <include> that has no <name> after the model inside it. For
# Fuel's "X3 UAV" that is x3: /model/x3/odometry, as gz_bridge.yaml reads it.
# A <name> on the include makes this table unnecessary.
FUEL_MODEL_NAMES = {'x3 uav': 'x3'}

# The drone's origin at start: on the ground, or just above it while it settles.
MAX_START_HEIGHT = 0.5


# ---------- reading SDF ----------

def norm(topic):
    """Write a Gazebo topic the way Gazebo resolves it: one leading slash, no doubles."""
    return '/' + '/'.join(part for part in topic.strip().split('/') if part)


def text(element, tag, default=None):
    child = element.find(tag)
    if child is None or child.text is None:
        return default
    return child.text.strip()


def kind(plugin):
    """Return the plugin's class: gz::sim::systems::Physics -> Physics."""
    return plugin.get('name', '').split('::')[-1]


def models_in(world):
    """Return every <model> and <include> in a world."""
    return list(world.iter('model')) + list(world.iter('include'))


def model_name(element):
    """Return the name Gazebo gives a <model> or <include>, or None if it can't be known here."""
    if element.tag == 'model':
        return element.get('name')
    name = text(element, 'name')
    if name:
        return name
    uri = text(element, 'uri', '')
    fuel = re.search(r'/models/([^/]+)', uri)
    if uri.startswith('http') and fuel:
        return FUEL_MODEL_NAMES.get(fuel.group(1).lower())
    if uri.startswith('model://'):
        sdf = model_sdf(find_model(uri, [MODELS_DIR]))
        if sdf is not None:
            return ElementTree.parse(sdf).getroot().find('model').get('name')
    return None


def airframes():
    """Return {drone:= value: the folders Gazebo looks in for model://, in order}."""
    found = {'x3': [MODELS_DIR]}
    if AIRFRAMES_DIR.is_dir():
        for folder in sorted(AIRFRAMES_DIR.iterdir()):
            if folder.is_dir():
                found[folder.name] = [folder, MODELS_DIR]
    return found


def find_model(uri, places):
    """Return the folder of a model://name: the first of places that has it."""
    name = uri[len('model://'):].split('/')[0]
    return next((p / name for p in places if (p / name / 'model.config').is_file()),
                places[-1] / name)


def model_sdf(model_dir):
    """Return the .sdf a model's model.config points to, or None."""
    config = model_dir / 'model.config'
    if not config.is_file():
        return None
    sdf = text(ElementTree.parse(config).getroot(), 'sdf')
    return model_dir / sdf if sdf else None


def plugins_of(element, places=(MODELS_DIR,)):
    """
    Return the plugins of a <model> or <include>.

    An <include> of one of our models (model://...) also brings the plugins in
    that model's .sdf: models/x3 carries its own motors and velocity controller.
    places: where Gazebo looks for model://, in order (an airframe first).
    """
    plugins = element.findall('plugin')
    uri = text(element, 'uri', '') if element.tag == 'include' else ''
    if uri.startswith('model://'):
        sdf = model_sdf(find_model(uri, list(places)))
        model = ElementTree.parse(sdf).getroot().find('model') if sdf and sdf.is_file() else None
        if model is not None:
            plugins += model.findall('plugin')
    return plugins


def velocity_topics(plugin):
    """Return (twist, enable) topics of a MulticopterVelocityControl plugin."""
    namespace = text(plugin, 'robotNamespace', '')
    return (norm(namespace + '/' + text(plugin, 'commandSubTopic', 'cmd_vel')),
            norm(namespace + '/' + text(plugin, 'enableSubTopic', 'enable')))


def bridge_topics():
    """Return the Gazebo side of gz_bridge.yaml: {twist, enable, odometry: set of topics}."""
    with open(BRIDGE) as f:
        entries = yaml.safe_load(f)

    def gz(direction, gz_type):
        return {norm(e['gz_topic_name']) for e in entries
                if e['direction'] == direction and e['gz_type_name'] == gz_type}
    return {'twist': gz('ROS_TO_GZ', 'gz.msgs.Twist'),
            'enable': gz('ROS_TO_GZ', 'gz.msgs.Boolean'),
            'odometry': gz('GZ_TO_ROS', 'gz.msgs.Odometry')}


# ---------- which worlds ----------

def default_world():
    spec = importlib.util.spec_from_file_location('sim_launch', LAUNCH_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for entity in module.generate_launch_description().entities:
        if isinstance(entity, DeclareLaunchArgument) and entity.name == 'world':
            return perform_substitutions(LaunchContext(), entity.default_value)
    raise AssertionError('sim.launch.py has no world argument')


def find_world(name):
    """Return the file gz sim opens for a world name: ours, GZ_SIM_RESOURCE_PATH, Gazebo's."""
    if os.path.isabs(name):
        return Path(name) if os.path.isfile(name) else None
    places = [WORLDS_DIR]
    places += [Path(d) for d in os.environ.get('GZ_SIM_RESOURCE_PATH', '').split(':') if d]
    try:
        gz = os.path.join(get_package_prefix('gz_sim_vendor'), 'opt', 'gz_sim_vendor')
        places += [Path(d) for d in sorted(glob.glob(f'{gz}/share/gz/gz-sim*/worlds'))]
    except LookupError:
        pass      # no Gazebo here (CI)
    return next((p / name for p in places if (p / name).is_file()), None)


def world_params():
    params = [pytest.param(p, id=p.name) for p in sorted(WORLDS_DIR.glob('*.sdf'))]
    name = default_world()
    if name not in [p.id for p in params]:
        path = find_world(name)
        if path is None:
            params.append(pytest.param(None, id=name, marks=pytest.mark.skip(
                reason=f"{name} is Gazebo's own world and Gazebo is not installed here "
                       '(CI); run_tests.sh in the dev container checks it')))
        else:
            params.append(pytest.param(path, id=name))
    return params


class World:
    def __init__(self, path):
        self.path = path
        root = ElementTree.parse(path).getroot()
        worlds = root.findall('world')
        assert root.tag == 'sdf' and len(worlds) == 1, f'{path}: not one <world> in <sdf>'
        self.element = worlds[0]


@pytest.fixture(params=world_params())
def world(request):
    return World(request.param)


@pytest.fixture(scope='module')
def bridge():
    return bridge_topics()


@pytest.fixture(params=list(airframes()))
def drone(request):
    """Where Gazebo looks for model:// with drone:=<this airframe>."""
    return airframes()[request.param]


def the_drone(world, bridge, places=(MODELS_DIR,)):
    """Return the <model> or <include> whose velocity controller takes our commands."""
    found = []
    for element in models_in(world.element):
        for plugin in plugins_of(element, places):
            if kind(plugin) == 'MulticopterVelocityControl':
                twist, _ = velocity_topics(plugin)
                if twist in bridge['twist']:
                    found.append((element, plugin))
    assert len(found) == 1, (
        f'{world.path.name}: {len(found)} models take commands on {bridge["twist"]}; '
        'need exactly one, the drone')
    return found[0]


# ---------- the tests ----------

def test_bridge_talks_to_one_drone(bridge):
    for what, topics in bridge.items():
        assert len(topics) == 1, f'gz_bridge.yaml: {what} on {topics}, expected one topic'


def test_world_loads_physics(world):
    # A world with no plugins gets Gazebo's defaults, physics included.
    plugins = world.element.findall('plugin')
    assert not plugins or any(kind(p) == 'Physics' for p in plugins), (
        f'{world.path.name}: no gz-sim-physics-system plugin, so nothing would move')


def test_drone_takes_our_commands(world, bridge, drone):
    _, plugin = the_drone(world, bridge, drone)
    _, enable = velocity_topics(plugin)
    assert enable in bridge['enable'], (
        f'{world.path.name}: the drone is enabled on {enable}, the bridge sends to '
        f'{bridge["enable"]}; it would never start its motors')


def test_drone_publishes_the_odometry_we_read(world, bridge):
    element, _ = the_drone(world, bridge)
    odometry = [p for p in plugins_of(element) if kind(p) == 'OdometryPublisher']
    assert odometry, (f'{world.path.name}: the drone has no OdometryPublisher, so no '
                      '/X3/odom: fc_bridge would never see it move')
    topic = text(odometry[0], 'odom_topic')
    if topic is None:
        name = model_name(element)
        assert name, (f"{world.path.name}: can't tell the drone's model name; "
                      'give its <include> a <name>')
        topic = f'/model/{name}/odometry'
    assert norm(topic) in bridge['odometry'], (
        f'{world.path.name}: the drone publishes odometry on {norm(topic)}, '
        f'the bridge reads {bridge["odometry"]}')


def test_drone_starts_on_the_ground(world, bridge):
    element, _ = the_drone(world, bridge)
    pose = (text(element, 'pose') or '0 0 0 0 0 0').split()
    assert 0.0 <= float(pose[2]) <= MAX_START_HEIGHT, (
        f'{world.path.name}: the drone starts at z = {pose[2]} m; the mission and '
        'test_sim_flight expect it on the ground')


def test_drone_fuel_model_is_pinned(world, bridge):
    # Without a version, a new upload to Fuel changes the drone under us.
    element, _ = the_drone(world, bridge)
    uri = text(element, 'uri', '')
    if uri.startswith('http'):
        assert re.search(r'/\d+/?$', uri), f'{world.path.name}: {uri} has no version'


def test_models_it_uses_exist(world):
    places = [MODELS_DIR] + [Path(d) for d in
                             os.environ.get('GZ_SIM_RESOURCE_PATH', '').split(':') if d]
    missing = []
    for element in world.element.iter('uri'):
        uri = (element.text or '').strip()
        if uri.startswith('model://'):
            name = uri[len('model://'):].split('/')[0]
            if not any((p / name / 'model.config').is_file() for p in places):
                missing.append(uri)
        elif uri and not uri.startswith(('http', 'file://', '/')) and '://' not in uri:
            if not (world.path.parent / uri).exists():
                missing.append(uri)
    assert not missing, f'{world.path.name}: not found: {missing}'


def test_drone_has_the_fpv_camera(world, bridge):
    # Ours only: Gazebo's default world has no camera on the drone (camera:=fpv
    # shows nothing there).
    if world.path.parent != WORLDS_DIR:
        pytest.skip("Gazebo's own world: no FPV camera")
    element, _ = the_drone(world, bridge)
    cameras = [s for s in element.iter('sensor') if s.get('name') == 'fpv_camera']
    assert len(cameras) == 1, f'{world.path.name}: the drone has no fpv_camera sensor'
    # A GUI config has several top-level elements: wrap them to read it as XML.
    gui = FPV_GUI.read_text().split('?>', 1)[-1]
    shown = text(ElementTree.fromstring(f'<gui>{gui}</gui>'), 'plugin/topic')
    assert norm(text(cameras[0], 'topic', '')) == norm(shown), (
        f'{world.path.name}: fpv_camera publishes on {text(cameras[0], "topic")}, '
        f'the camera:=fpv window shows {shown}')


def model_dirs():
    """Return every model folder: models/* and each airframe's x3."""
    models = sorted(d for d in MODELS_DIR.iterdir() if d.is_dir()) if MODELS_DIR.is_dir() else []
    return models + [places[0] / 'x3' for name, places in airframes().items() if name != 'x3']


def test_every_model_has_its_files():
    if not model_dirs():
        pytest.skip('no models in drone_bringup/models yet (they come with feature/153)')
    missing = []
    for model in model_dirs():
        sdf = model_sdf(model)
        if sdf is None or not sdf.is_file():
            missing.append(f'{model.name}: model.config or the .sdf it names')
            continue
        for element in ElementTree.parse(sdf).getroot().iter():
            if element.tag != 'uri' and not element.tag.endswith('_map'):
                continue
            ref = (element.text or '').strip()
            if ref.startswith('model://'):
                path = MODELS_DIR / ref[len('model://'):]
            elif ref and '://' not in ref and not ref.startswith('/'):
                path = sdf.parent / ref
            else:
                continue      # Fuel, absolute or empty: not ours to check
            if not path.exists():
                missing.append(f'{model.name}: {ref}')
    assert not missing, 'missing files:\n' + '\n'.join(missing)


def test_worlds_and_models_are_installed():
    ours = [Path('worlds') / p.name for p in sorted(WORLDS_DIR.glob('*.sdf'))]
    ours += [d.relative_to(PACKAGE_DIR) / 'model.config' for d in model_dirs()]
    if not ours:
        pytest.skip('no worlds or models in drone_bringup yet (they come with feature/153)')
    share = Path(get_package_share_directory('drone_bringup'))
    missing = [str(p) for p in ours if not (share / p).is_file()]
    assert not missing, (f'not installed to {share}: {missing}; add the folder to '
                         'install(DIRECTORY ...) in CMakeLists.txt')


# ---------- the airframes (drone:=) ----------

def airframe_sdf(name):
    return model_sdf(airframes()[name][0] / 'x3')


def names(sdf):
    """Return the model's name and the names of its links, joints and visuals."""
    model = ElementTree.parse(sdf).getroot().find('model')
    return {'model': {model.get('name')},
            'links': {e.get('name') for e in model.iter('link')},
            'joints': {e.get('name') for e in model.iter('joint')},
            'visuals': {e.get('name') for e in model.iter('visual')}}


@pytest.mark.parametrize('name', [n for n in airframes() if n != 'x3'])
def test_airframe_can_stand_in_for_the_x3(name):
    # The worlds include model://x3 and change it by element names
    # (experimental:params), fc_telemetry reads X3/rotor_N_joint, and the
    # topics are /model/x3/...: a renamed part breaks them without an error.
    x3, other = names(airframe_sdf('x3')), names(airframe_sdf(name))
    for what in x3:
        assert other[what] == x3[what], (
            f'airframes/{name}/x3: {what} differ from models/x3: '
            f'missing {sorted(x3[what] - other[what])}, extra {sorted(other[what] - x3[what])}')


@pytest.mark.parametrize('name', list(airframes()))
def test_controller_knows_its_motors(name):
    # The velocity controller turns forces into rotor speeds with its own copy of
    # each motor's constants; a different copy makes it push wrong.
    model = ElementTree.parse(airframe_sdf(name)).getroot().find('model')
    motors = {text(p, 'jointName'): (float(text(p, 'motorConstant')),
                                     float(text(p, 'momentConstant')))
              for p in model.findall('plugin') if kind(p) == 'MulticopterMotorModel'
              and float(text(p, 'motorConstant', '0')) > 0}     # drawn props: 0
    (control,) = [p for p in model.findall('plugin') if kind(p) == 'MulticopterVelocityControl']
    known = {text(r, 'jointName'): (float(text(r, 'forceConstant')),
                                    float(text(r, 'momentConstant')))
             for r in control.iter('rotor')}
    assert motors == known, f'{name}: motors {motors}, the controller thinks {known}'


def mass_and_velocity_gain(name):
    model = ElementTree.parse(airframe_sdf(name)).getroot().find('model')
    mass = sum(float(text(link, 'inertial/mass', '0')) for link in model.iter('link'))
    (control,) = [p for p in model.findall('plugin') if kind(p) == 'MulticopterVelocityControl']
    return mass, [float(g) for g in text(control, 'velocityGain').split()]


def inav_params(name):
    """Return the airframe's inav_model.yaml parameters, or None: it flies without INAV."""
    path = airframes()[name][0] / 'inav_model.yaml'
    if name == 'x3' or not path.is_file():
        return None
    with open(path) as f:
        return yaml.safe_load(f)['inav_model']['ros__parameters']


WITHOUT_INAV = [n for n in airframes() if n != 'x3' and inav_params(n) is None]
WITH_INAV = [n for n in airframes() if inav_params(n) is not None]


@pytest.mark.parametrize('name', WITHOUT_INAV)
def test_airframe_responds_like_the_x3(name):
    # Step 2 of #285: velocityGain is a force per m/s, so it scales with the
    # mass for the same response. Airframes flown by INAV are steered by it instead.
    x3_mass, x3_gain = mass_and_velocity_gain('x3')
    mass, gain = mass_and_velocity_gain(name)
    for axis in range(3):
        assert abs(gain[axis] / mass - x3_gain[axis] / x3_mass) < 0.01 * x3_gain[axis] / x3_mass, (
            f'{name}: velocityGain / mass = {gain[axis] / mass:.3f} /s, the X3 has '
            f'{x3_gain[axis] / x3_mass:.3f} /s')


def xyz(element):
    """Return the x, y, z of an element's <pose> (0 if it has none)."""
    pose = text(element, 'pose', '0 0 0 0 0 0').split()
    return [float(v) for v in pose[:3]]


def half_height(geometry):
    """Return how far an (upright) collision shape reaches below its centre."""
    shape = geometry[0]
    if shape.tag == 'box':
        return float(text(shape, 'size').split()[2]) / 2.0
    if shape.tag == 'cylinder':
        return float(text(shape, 'length')) / 2.0
    return float(text(shape, 'radius'))         # sphere


def body(name):
    """Return the airframe's mass, yaw inertia about its origin, and its lowest point (m)."""
    model = ElementTree.parse(airframe_sdf(name)).getroot().find('model')
    mass = izz = 0.0
    lowest = math.inf
    for link in model.iter('link'):
        x, y, z = xyz(link)
        m = float(text(link, 'inertial/mass', '0'))
        mass += m
        izz += float(text(link, 'inertial/inertia/izz', '0')) + m * (x * x + y * y)
        for collision in link.iter('collision'):
            bottom = z + xyz(collision)[2] - half_height(collision.find('geometry'))
            lowest = min(lowest, bottom)
    return mass, izz, lowest


@pytest.mark.parametrize('name', WITH_INAV)
def test_inav_knows_how_gazebo_follows(name):
    # inav_model steers Gazebo's velocity controller with these numbers
    # (drone_sim/inav_sim.py): wrong ones and the drone lags behind INAV, or
    # overshoots it, or INAV's ground is not Gazebo's.
    p = inav_params(name)
    model = ElementTree.parse(airframe_sdf(name)).getroot().find('model')
    mass, izz, lowest = body(name)
    (control,) = [c for c in model.findall('plugin') if kind(c) == 'MulticopterVelocityControl']
    for gain in mass_and_velocity_gain(name)[1]:
        assert gain / mass == pytest.approx(p['track_gain'], rel=0.01), 'track_gain'
    motors = [(float(text(m, 'motorConstant')), float(text(m, 'rotorDragCoefficient')))
              for m in model.findall('plugin') if kind(m) == 'MulticopterMotorModel'
              and float(text(m, 'motorConstant', '0')) > 0]
    hover = math.sqrt(mass * 9.80665 / sum(k for k, _ in motors))   # rad/s, every rotor
    drag = sum(c for _, c in motors) * hover / mass
    assert drag == pytest.approx(p['drag'], rel=0.02), 'drag'
    rate_gain = float(text(control, 'angularRateGain').split()[2])
    assert izz / rate_gain == pytest.approx(p['yaw_lag'], rel=0.02), 'yaw_lag'
    assert -lowest == pytest.approx(p['rest_height'], abs=0.001), 'rest_height'


def inav_files(name):
    """Return the airframe's INAV settings files: the drone's diff, then the proposal."""
    p = inav_params(name)
    return p['drone_settings'] + p.get('proposal_settings', [])


@pytest.mark.parametrize('name', WITH_INAV)
def test_inav_settings_are_the_drones(name):
    # Copies of project/hardware/flight-controller's files: a package installs
    # only its own. Change one without the other and the sim flies another INAV.
    for file in inav_files(name):
        ours = airframes()[name][0] / file
        assert ours.is_file(), f'airframes/{name}/{file}: missing'
        theirs = HARDWARE_FC_DIR / file
        if theirs.is_file():
            assert ours.read_text() == theirs.read_text(), (
                f'airframes/{name}/{file} differs from project/hardware/flight-controller/'
                f'{file}: copy the right one over the other')


@pytest.mark.parametrize('name', WITH_INAV)
def test_inav_flies_fc_bridges_sticks_as_speeds(name):
    # With POSHOLD in CRUISE a stick is a speed, full stick nav_manual_speed; and
    # full throttle and yaw are the climb and turn rates. They must be fc_bridge's
    # full stick, or the mission's speeds come out wrong (or, as a tilt, never stop).
    folder = airframes()[name][0]
    s = Settings.from_diff(*[(folder / f).read_text() for f in inav_files(name)])
    with open(SIM_YAML) as f:
        fc = yaml.safe_load(f)['fc_bridge']['ros__parameters']
    assert s.poshold and s.nav_user_control_mode == 'CRUISE'
    assert s.nav_manual_speed / 100.0 == pytest.approx(fc['max_speed_xy'])
    assert s.nav_mc_manual_climb_rate / 100.0 == pytest.approx(fc['max_speed_z'])
    assert math.radians(s.yaw_rate * 10.0) == pytest.approx(fc['max_yaw_rate'], rel=0.05)
