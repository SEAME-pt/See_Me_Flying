"""
Check what sim.launch.py starts for each combination of arguments, without starting it.

sim.launch.py decides everything in one function, setup(), once the arguments
are known. These tests call it the way ros2 launch would, but the Node and Gazebo
include it creates only record what they were given: which program,
which parameters, which remaps, and what goes to Gazebo. Nothing runs, so this
takes about a second and needs no Gazebo.

CI installs no Gazebo, ros_gz, joy, foxglove_bridge or image_transport (it installs build and test
dependencies only), so for those packages a made-up install path is used, and their
programs are checked only where they are installed (the dev container).

Catches: a renamed program or package, a parameter file that is not installed,
a node that starts without sim.yaml, the inav backend starting Gazebo or the
radio nodes, a node on wall time in the sim (or sim time on the real drone), a Foxglove
dashboard that viewers could publish through,
a source publishing on the wrong topic, a launch argument renamed (ros2 launch
silently ignores unknown names, so the tests here refuse them), a package
the launch needs but does not check for before starting Gazebo, a drone:=
that Gazebo would not pick up, and fc_bridge's commands not reaching Gazebo
through INAV when the airframe flies with it.
"""

import importlib.util
import itertools
import os
from pathlib import Path
from xml.etree import ElementTree

from ament_index_python.packages import get_package_prefix, get_package_share_directory
from drone_sim.person_walk import load_missions
from launch import LaunchContext
from launch.actions import (AppendEnvironmentVariable, DeclareLaunchArgument, ExecuteProcess,
                            IncludeLaunchDescription, OpaqueFunction, TimerAction)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.utilities import perform_substitutions
from launch_ros.actions import Node
import pytest
import yaml

PACKAGE_DIR = Path(__file__).resolve().parents[1]
LAUNCH_FILE = PACKAGE_DIR / 'launch' / 'sim.launch.py'
# Runtime-only packages that CI does not install.
NOT_IN_CI = {'ros_gz_sim', 'ros_gz_bridge', 'joy', 'foxglove_bridge', 'image_transport'}


# ---------- running setup() without starting anything ----------

class RecordedNode(Node):
    """A real launch_ros Node (a misspelled keyword still fails) that keeps its arguments."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.recorded = kwargs


class RecordedSource(PythonLaunchDescriptionSource):
    """Keeps the path of the included launch file."""

    def __init__(self, path):
        super().__init__(path)
        self.path = path


class RecordedInclude(IncludeLaunchDescription):
    """Keeps the arguments passed to the included launch file (Gazebo's)."""

    def __init__(self, source, launch_arguments=None, **kwargs):
        self.recorded = dict(launch_arguments or {})
        super().__init__(source, launch_arguments=self.recorded.items(), **kwargs)
        self.path = source.path


class RecordedEnvironment(AppendEnvironmentVariable):
    """Keeps the variable, the value and whether it goes first (prepend)."""

    def __init__(self, name, value, prepend=False, **kwargs):
        super().__init__(name, value, prepend=prepend, **kwargs)
        self.recorded = (name, value, prepend)


def load_launch_file():
    spec = importlib.util.spec_from_file_location('sim_launch', LAUNCH_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def declared_arguments():
    """Return {name: DeclareLaunchArgument} of sim.launch.py."""
    entities = load_launch_file().generate_launch_description().entities
    return {e.name: e for e in entities if isinstance(e, DeclareLaunchArgument)}


def launch(*, gz_running=(), missing=(), **arguments):
    """
    Return what sim.launch.py would start with these arguments.

    gz_running: PIDs the Gazebo guard should find. missing: packages to pretend
    are not installed. Unknown names and values outside an argument's choices
    raise, as ros2 launch does for choices (but not for names).
    """
    module = load_launch_file()
    module.Node = RecordedNode
    module.IncludeLaunchDescription = RecordedInclude
    module.PythonLaunchDescriptionSource = RecordedSource
    module.AppendEnvironmentVariable = RecordedEnvironment
    module.gz_servers_in_my_partition = lambda: list(gz_running)

    def share(package):
        if package in missing:
            raise LookupError(package)
        try:
            return get_package_share_directory(package)
        except LookupError:
            if package in NOT_IN_CI:
                return f'/not-installed/{package}/share'
            raise
    module.get_package_share_directory = share

    entities = module.generate_launch_description().entities
    declared = {e.name: e for e in entities if isinstance(e, DeclareLaunchArgument)}
    (setup,) = [e for e in entities if isinstance(e, OpaqueFunction)]
    unknown = set(arguments) - set(declared)
    assert not unknown, f'sim.launch.py has no argument {sorted(unknown)}'
    context = LaunchContext()
    for name, decl in declared.items():
        value = arguments.get(name, perform_substitutions(context, decl.default_value))
        if decl.choices is not None:
            assert value in decl.choices, f'{name}:={value} is not one of {decl.choices}'
        context.launch_configurations[name] = value
    return setup.execute(context)


def every_combination():
    """Return every combination of the arguments that have a fixed set of choices."""
    choices = {name: d.choices for name, d in declared_arguments().items() if d.choices}
    return [dict(zip(choices, values)) for values in itertools.product(*choices.values())]


COMBINATIONS = every_combination()


def name_of(arguments):
    return ' '.join(f'{k}:={v}' for k, v in arguments.items())


def started(actions):
    """Return {executable: arguments given to Node} of every node."""
    nodes = {}
    for action in actions:
        if isinstance(action, TimerAction):   # started a little later
            nodes.update(started(action.actions))
        if isinstance(action, RecordedNode):
            nodes[action.recorded['executable']] = action.recorded
    return nodes


def gazebo(actions):
    return [a for a in actions if isinstance(a, RecordedInclude)]


def files(node):
    """Return the parameter files given to a node."""
    return [p for p in node.get('parameters', []) if isinstance(p, str)]


def values(node):
    """Return the parameters given directly to a node, merged in order."""
    merged = {}
    for p in node.get('parameters', []):
        if isinstance(p, dict):
            merged.update(p)
    return merged


def remaps(node):
    return dict(node.get('remappings', []))


def model_paths(actions):
    """Return [(folder, goes first)] added to GZ_SIM_RESOURCE_PATH, in order."""
    return [(value, prepend) for name, value, prepend in
            (a.recorded for a in actions if isinstance(a, RecordedEnvironment))
            if name == 'GZ_SIM_RESOURCE_PATH']


# ---------- which nodes start ----------

def test_default_is_the_sim_with_the_radio_and_the_mission():
    actions = launch()
    assert set(started(actions)) == {
        'parameter_bridge', 'flow_model', 'fc_telemetry', 'estimator', 'link_model',
        'fc_bridge', 'watchdog', 'safety_manager', 'metrics_exporter', 'mission', 'joy_node',
        'radio_teleop'}
    assert len(gazebo(actions)) == 2      # server and window


def test_inav_backend_starts_no_gazebo_and_no_radio_nodes():
    # On the real drone the radio talks ELRS to INAV, and there is nothing to simulate.
    actions = launch(backend='inav', radio='true')
    assert gazebo(actions) == []
    assert set(started(actions)) == {'fc_bridge', 'watchdog', 'safety_manager',
                                     'metrics_exporter', 'mission'}
    assert values(started(actions)['fc_bridge'])['backend'] == 'inav'


def test_with_the_radio_only_the_radio_arms():
    for backend in ('sim', 'inav'):
        nodes = started(launch(backend=backend, radio='true'))
        assert values(nodes['fc_bridge'])['armed_at_start'] is False, backend
        assert values(nodes['mission'])['radio_arms'] is True, backend


def test_without_the_radio_the_mission_arms():
    nodes = started(launch(radio='false'))
    assert 'joy_node' not in nodes and 'radio_teleop' not in nodes
    assert values(nodes['fc_bridge'])['armed_at_start'] is True
    assert values(nodes['mission'])['radio_arms'] is False


def test_demo_flight_only_with_demo():
    assert 'demo_flight' in started(launch(source='mission', demo='true'))
    assert 'demo_flight' not in started(launch(source='mission', demo='false'))


def test_path_lines_only_with_paths_in_the_sim():
    assert 'path_viz' not in started(launch())
    assert 'path_viz' in started(launch(paths='true'))
    assert 'path_viz' not in started(launch(backend='inav', paths='true'))


def test_path_lines_skip_the_gazebo_window_when_headless():
    assert values(started(launch(paths='true'))['path_viz'])['gazebo'] is True
    assert values(started(launch(paths='true', headless='true'))['path_viz'])['gazebo'] is False


def test_without_the_link_the_drone_talks_to_ros_directly():
    nodes = started(launch(link='false'))
    assert 'link_model' not in nodes
    for executable in ('fc_bridge', 'flow_model', 'estimator', 'fc_telemetry'):
        assert remaps(nodes[executable]) == {}, executable
    assert 'gz_twist_topic' not in values(nodes['fc_bridge'])


def test_the_link_is_on_by_default():
    nodes = started(launch())
    assert 'link_model' in nodes
    # Everything on the drone publishes on sim/onboard/*: link_model passes it on.
    assert remaps(nodes['fc_bridge'])['fc/range'] == 'sim/onboard/range'
    assert remaps(nodes['fc_bridge'])['fc/attitude'] == 'sim/onboard/attitude'
    assert remaps(nodes['flow_model'])['fc/optical_flow'] == 'sim/onboard/optical_flow'
    assert remaps(nodes['estimator'])['fc/odom'] == 'sim/onboard/odom'
    assert remaps(nodes['fc_telemetry'])['fc/battery'] == 'sim/onboard/battery'
    assert values(nodes['fc_bridge'])['gz_twist_topic'] == '/sim/onboard/command'


def test_the_real_drone_has_its_own_link():
    nodes = started(launch(backend='inav', link='true'))
    assert 'link_model' not in nodes
    assert remaps(nodes['fc_bridge']) == {}


@pytest.mark.parametrize('arguments', [
    {'source': 'none', 'demo': 'false'},
    {'source': 'none', 'demo': 'true'},
], ids=name_of)
def test_nothing_flies_without_a_source(arguments):
    nodes = set(started(launch(**arguments)))
    assert not nodes & {'mission', 'demo_flight'}
    assert {'fc_bridge', 'safety_manager'} <= nodes


def test_foxglove_only_when_asked():
    # No login on the bridge: it never starts on its own.
    for backend in ('sim', 'inav'):
        dashboard = {'foxglove_bridge', 'dashboard', 'republish'}
        assert not dashboard & set(started(launch(backend=backend)))
        assert dashboard <= set(started(launch(backend=backend, foxglove='true'))), backend


def test_the_dashboard_video_comes_from_the_backends_camera():
    # One topic for the layout: Gazebo's camera in the sim, the receiver on the drone.
    for backend, camera in (('sim', '/camera/image'), ('inav', '/image_raw')):
        video = started(launch(backend=backend, foxglove='true'))['republish']
        assert remaps(video) == {'in': camera,
                                 'out/compressed': '/dashboard/fpv/compressed'}, backend


def test_foxglove_is_read_only():
    # fc_bridge's inputs belong to safety_manager: viewers may only watch.
    sim_yaml = os.path.join(get_package_share_directory('drone_bringup'), 'config', 'sim.yaml')
    with open(sim_yaml) as f:
        bridge = yaml.safe_load(f)['foxglove_bridge']['ros__parameters']
    assert bridge['capabilities'] == ['connectionGraph']
    assert bridge['port'] == 8765


# ---------- what goes to Gazebo ----------

def test_gazebo_server_and_window_are_two_processes():
    # One process with both deadlocks once the world has a camera (llvmpipe).
    server, window = gazebo(launch(world='some_world.sdf'))
    assert server.recorded['gz_args'] == '-s -r some_world.sdf'
    assert window.recorded['gz_args'] == '-g'
    assert window.recorded['on_exit_shutdown'] == 'true'   # closing it ends the launch
    for gz in (server, window):
        assert gz.path.endswith(os.path.join('launch', 'gz_sim.launch.py'))


def test_headless_starts_the_server_only():
    (gz,) = gazebo(launch(world='some_world.sdf', headless='true'))
    assert gz.recorded['gz_args'] == '-s -r some_world.sdf'


def test_camera_picks_the_window_view():
    for camera in ('free', 'follow', 'fpv'):
        actions = launch(camera=camera)
        _, window = gazebo(actions)
        follows = [a for a in actions if type(a) is ExecuteProcess]   # not a Node
        if camera == 'free':
            assert window.recorded['gz_args'] == '-g'     # Gazebo's own view
        else:
            option, config = window.recorded['gz_args'].split()[1:]
            assert option == '--gui-config' and os.path.isfile(config), config
            assert config.endswith(os.path.join('gui', camera + '.config'))
        # Only follow asks the window to follow the drone once it is up.
        assert len(follows) == (camera == 'follow'), camera
    assert not [a for a in launch(camera='follow', headless='true')
                if type(a) is ExecuteProcess]


# ---------- which drone flies (drone:=) ----------

def test_the_x3_is_the_default_drone():
    share = get_package_share_directory('drone_bringup')
    assert model_paths(launch()) == [(os.path.join(share, 'models'), False)]


def test_the_brook_is_found_before_the_x3():
    # Both are model://x3: Gazebo takes the first folder that has one.
    share = get_package_share_directory('drone_bringup')
    brook = os.path.join(share, 'airframes', 'brook')
    assert (brook, True) in model_paths(launch(drone='brook'))
    assert (os.path.join(share, 'models'), False) in model_paths(launch(drone='brook'))
    assert os.path.isfile(os.path.join(brook, 'x3', 'model.sdf')), 'not installed'


def test_the_brook_needs_a_world_with_our_x3():
    # wall_world.sdf has Fuel's X3 directly: it would fly the X3 without a word.
    with pytest.raises(RuntimeError, match='model://x3'):
        launch(drone='brook', world='wall_world.sdf')
    launch(drone='brook', world='room_world.sdf')


def test_the_real_drone_has_no_airframe_to_pick():
    assert model_paths(launch(backend='inav', drone='brook')) == []


def test_only_the_brook_flies_through_inav():
    assert 'inav_model' not in started(launch())
    assert 'inav_model' in started(launch(drone='brook'))
    assert 'inav_model' not in started(launch(backend='inav', drone='brook'))   # the real one


def test_the_brooks_inav_reads_its_own_settings():
    brook = os.path.join(get_package_share_directory('drone_bringup'), 'airframes', 'brook')
    node = started(launch(drone='brook'))['inav_model']
    assert os.path.join(brook, 'inav_model.yaml') in files(node)
    assert values(node)['airframe_dir'] == brook


def test_inav_today_leaves_the_proposal_out():
    assert values(started(launch(drone='brook'))['inav_model'])['proposal'] is True
    assert values(started(launch(drone='brook', inav='today'))['inav_model'])['proposal'] is False


def test_inav_refuses_other_settings():
    # inav:= has no `choices` (see INAV_SETTINGS in sim.launch.py), so check it here.
    with pytest.raises(RuntimeError, match='inav:=yesterday'):
        launch(drone='brook', inav='yesterday')


def test_with_inav_the_command_goes_through_it():
    # fc_bridge -> link_model -> inav_model -> Gazebo (gz_twist_topic, its default).
    nodes = started(launch(drone='brook'))
    into_inav = values(nodes['inav_model'])['command_topic']
    assert values(nodes['fc_bridge'])['gz_twist_topic'] == '/sim/onboard/command'
    assert values(nodes['link_model'])['gz_twist_topic'] == into_inav
    assert 'gz_twist_topic' not in values(nodes['inav_model'])
    # Without the link: fc_bridge -> inav_model -> Gazebo.
    nodes = started(launch(drone='brook', link='false'))
    assert values(nodes['fc_bridge'])['gz_twist_topic'] == into_inav
    # The X3: straight on, as before.
    assert 'gz_twist_topic' not in values(started(launch())['link_model'])


# ---------- how the nodes are wired ----------

def command_text(process):
    """Return the command line of an ExecuteProcess, as one string."""
    return ' '.join(sub.text for part in process.cmd for sub in part)


def test_person_only_when_asked():
    # person:=true spawns the guide, then the actor, in the world Gazebo runs,
    # bridges /person/cmd_vel and its ground truth with a bridge of its own, and
    # starts the walker that drives it.
    def person_parts(actions):
        spawns = [command_text(a) for a in actions
                  if type(a) is ExecuteProcess and 'person_guide' in command_text(a)]
        bridges = [a.recorded for a in actions if isinstance(a, RecordedNode)
                   and a.recorded.get('name') == 'person_bridge']
        walkers = [a.recorded for a in actions if isinstance(a, RecordedNode)
                   and a.recorded.get('executable') == 'person_walker']
        return spawns, bridges, walkers

    assert person_parts(launch()) == ([], [], [])
    spawns, bridges, walkers = person_parts(launch(person='true'))
    assert len(spawns) == 1 and len(bridges) == 1 and len(walkers) == 1
    spawn = spawns[0]
    assert '/world/room_world/create' in spawn   # the name inside room_world.sdf
    guide, actor = (spawn.index(f'name: "{n}"') for n in ('person_guide', 'person'))
    assert guide < actor, 'the actor follows the guide by name: spawn the guide first'
    for name in ('person_guide', 'person'):
        sdf = os.path.join(get_package_share_directory('drone_bringup'), 'models', name,
                           'model.sdf')
        assert f'sdf_filename: "{sdf}"' in spawn and os.path.isfile(sdf), sdf
    (config,) = [p['config_file'] for p in bridges[0]['parameters']]
    with open(config) as f:
        topics = {t['ros_topic_name'] for t in yaml.safe_load(f)}
    assert topics == {'/person/cmd_vel', '/sim/person/ground_truth'}
    walker = {k: v for p in walkers[0]['parameters'] for k, v in p.items()}
    assert walker['use_sim_time'] is True and walker['mission'] == ''
    assert os.path.isfile(walker['missions_file']), walker['missions_file']


def test_person_mission_is_checked():
    # The missions shipped are valid, and a mission's name is checked before any start
    (walker,) = [a.recorded for a in launch(person='true', person_mission='tour')
                 if isinstance(a, RecordedNode)
                 and a.recorded.get('executable') == 'person_walker']
    params = {k: v for p in walker['parameters'] for k, v in p.items()}
    assert params['mission'] == 'tour'
    with open(params['missions_file']) as f:
        missions = load_missions(yaml.safe_load(f))
    assert {'approach', 'cross', 'tour'} <= set(missions)
    with pytest.raises(RuntimeError, match='person_mission:=nowhere'):
        launch(person='true', person_mission='nowhere')


def test_person_is_sim_only_and_checked():
    actions = launch(backend='inav', radio='false', person='true')
    assert not [a for a in actions if type(a) is ExecuteProcess]
    with pytest.raises(RuntimeError, match='person:=yes'):
        launch(person='yes')


def test_each_source_publishes_on_its_own_topic():
    # safety_manager picks one of them and is the only publisher to fc_bridge.
    nodes = started(launch(source='mission', radio='true'))
    assert remaps(nodes['mission']) == {'setpoint_velocity': '/cmd/mission'}
    assert remaps(nodes['radio_teleop']) == {'setpoint_velocity': '/cmd/radio'}
    assert remaps(nodes['safety_manager']) == {}


def test_watchdog_always_watches_what_fc_bridge_gets():
    # Mandatory with every backend and source: it checks the link into fc_bridge.
    for arguments in COMBINATIONS:
        nodes = started(launch(**arguments))
        assert 'watchdog' in nodes, name_of(arguments)
        assert remaps(nodes['watchdog']) == {'setpoint_velocity': '/fc/setpoint_velocity'}


def test_sim_time_only_in_the_sim():
    wrong = []
    for arguments in COMBINATIONS:
        sim = arguments['backend'] == 'sim'
        for executable, node in started(launch(**arguments)).items():
            if executable in ('parameter_bridge', 'joy_node'):
                continue      # not ours: the bridge publishes /clock, joy stamps wall time
            if values(node).get('use_sim_time') is not sim:
                wrong.append(f'{name_of(arguments)}: {executable}')
    assert not wrong, 'use_sim_time must be true in the sim only:\n' + '\n'.join(wrong)


def test_every_node_reads_sim_yaml():
    sim_yaml = os.path.join(get_package_share_directory('drone_bringup'), 'config', 'sim.yaml')
    wrong = []
    for arguments in COMBINATIONS:
        for executable, node in started(launch(**arguments)).items():
            if executable != 'parameter_bridge' and sim_yaml not in files(node):
                wrong.append(f'{name_of(arguments)}: {executable}')   # bridge: gz_bridge.yaml
    assert not wrong, 'started without sim.yaml (so on code defaults):\n' + '\n'.join(wrong)


# ---------- everything it names exists ----------

def programs_in_every_combination():
    return sorted({(n['package'], n['executable'])
                   for arguments in COMBINATIONS
                   for n in started(launch(**arguments)).values()})


def program_path(package, executable):
    return os.path.join(get_package_prefix(package), 'lib', package, executable)


def test_our_programs_are_installed():
    ours = [(p, e) for p, e in programs_in_every_combination() if p not in NOT_IN_CI]
    missing = [f'{p} {e}' for p, e in ours if not os.access(program_path(p, e), os.X_OK)]
    assert not missing, f'not installed: {missing}'


def test_other_programs_are_installed():
    others = [(p, e) for p, e in programs_in_every_combination() if p in NOT_IN_CI]
    here = []
    for package, executable in others:
        try:
            here.append(program_path(package, executable))
        except LookupError:
            pass
    if not here:
        pytest.skip('ros_gz_bridge, joy, foxglove_bridge and image_transport are not '
                    'installed here (CI); the dev container checks them')
    assert all(os.access(p, os.X_OK) for p in here), here


def test_parameter_files_are_installed():
    missing = set()
    for arguments in COMBINATIONS:
        for executable, node in started(launch(**arguments)).items():
            for path in files(node) + [v for k, v in values(node).items() if k == 'config_file']:
                if not os.path.isfile(path):
                    missing.add(f'{executable}: {path}')
    assert not missing, 'parameter files that do not exist:\n' + '\n'.join(sorted(missing))


def test_every_package_it_starts_is_a_dependency():
    # Otherwise rosdep does not install it, and a fresh machine cannot launch.
    root = ElementTree.parse(PACKAGE_DIR / 'package.xml').getroot()
    depends = {e.text for e in root if e.tag in ('exec_depend', 'depend')}
    packages = {p for p, _ in programs_in_every_combination()} | {'ros_gz_sim'}
    assert packages <= depends, f'not in package.xml: {sorted(packages - depends)}'


# ---------- the checks before anything starts ----------

def test_every_package_it_starts_is_checked_first():
    # A package found missing mid-launch left Gazebo running orphaned; the
    # second launch then ran two sims in one partition. setup() checks
    # PACKAGES (sim) or REAL_PACKAGES (inav) first, so they must cover all.
    module = load_launch_file()
    for arguments in COMBINATIONS:
        sim = arguments['backend'] == 'sim'
        checked = set(module.PACKAGES if sim else module.REAL_PACKAGES)
        if arguments['foxglove'] == 'true':
            checked |= set(module.DASHBOARD_PACKAGES)
        used = {n['package'] for n in started(launch(**arguments)).values()}
        if sim:
            used.add('ros_gz_sim')
        assert used <= checked, f'{name_of(arguments)}: unchecked {sorted(used - checked)}'


@pytest.mark.parametrize('package', ['drone_mission', 'drone_fc_bridge', 'ros_gz_bridge', 'joy'])
def test_a_missing_package_stops_the_launch(package):
    with pytest.raises(RuntimeError, match=package):
        launch(missing=[package])


def test_foxglove_bridge_is_needed_only_with_foxglove():
    # An image built before foxglove_bridge was added still launches without it.
    assert started(launch(missing=['foxglove_bridge']))
    with pytest.raises(RuntimeError, match='foxglove_bridge'):
        launch(foxglove='true', missing=['foxglove_bridge'])


def test_msp_points_fc_bridge_at_another_flight_controller():
    # make fake-drone: backend:=inav against fake_fc.py instead of the drone's ESP.
    fc = values(started(launch(backend='inav', msp='127.0.0.1:5760'))['fc_bridge'])
    assert (fc['msp_host'], fc['msp_port']) == ('127.0.0.1', 5760)
    assert 'msp_host' not in values(started(launch(backend='inav'))['fc_bridge'])   # the ESP
    for wrong in ({'backend': 'inav', 'msp': '127.0.0.1'},      # no port
                  {'backend': 'inav', 'msp': 'host:port'},      # port not a number
                  {'backend': 'sim', 'msp': '127.0.0.1:5760'}):  # the sim has no MSP
        with pytest.raises(RuntimeError, match='host:port'):
            launch(**wrong)


def test_the_real_drone_needs_none_of_the_sim_packages():
    nodes = started(launch(backend='inav', missing=['ros_gz_sim', 'ros_gz_bridge', 'joy',
                                                    'drone_sim', 'drone_teleop']))
    assert 'fc_bridge' in nodes


def test_refuses_to_start_next_to_a_running_sim():
    with pytest.raises(RuntimeError, match='already running'):
        launch(gz_running=['4242'])
    assert started(launch(backend='inav', gz_running=['4242']))   # no Gazebo needed
