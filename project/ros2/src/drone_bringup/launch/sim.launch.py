import math
import os
import subprocess
from xml.etree import ElementTree

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    AppendEnvironmentVariable,
    DeclareLaunchArgument,
    ExecuteProcess,
    IncludeLaunchDescription,
    LogInfo,
    OpaqueFunction,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import yaml

# Every source publishes on its own topic; safety_manager picks one for fc_bridge.
TO_MISSION = [('setpoint_velocity', '/cmd/mission')]
TO_RADIO = [('setpoint_velocity', '/cmd/radio')]
# The watchdog listens to what fc_bridge gets: safety_manager's output.
TO_WATCHDOG = [('setpoint_velocity', '/fc/setpoint_velocity')]

PACKAGES = ['ros_gz_sim', 'ros_gz_bridge', 'drone_fc_bridge', 'drone_safety', 'drone_mission',
            'drone_monitoring', 'joy', 'drone_sim', 'drone_teleop']
REAL_PACKAGES = ['drone_fc_bridge', 'drone_safety', 'drone_mission', 'drone_monitoring']
DASHBOARD_PACKAGES = ['foxglove_bridge', 'drone_dashboard', 'image_transport']   # foxglove:=true

# drone:= (sim only). x3: models/x3, the X3 as it has always flown. Any other
# name: airframes/<name>/x3, a model also called x3 (same links, joints and
# topics), which Gazebo finds first. brook: our drone's size, weight and thrust.
DRONES = ['x3', 'brook']
# An airframe with this file flies through INAV, like the real drone: inav_model
# (drone_sim) gets fc_bridge's Twist here and passes Gazebo what INAV would fly.
INAV_PARAMS = 'inav_model.yaml'
INAV_COMMAND = '/sim/inav/command'
# inav:= (drone:=brook only). Not a launch `choices` list, checked in setup()
# instead: test_launch_files tries every combination of choices, and one more
# argument doubles them (past its time limit).
INAV_SETTINGS = ['ros', 'today']

# camera:=follow. The window loads before the drone is in its scene, so its config
# cannot start following (offset and smoothing do come from follow.config).
# Ask the window to follow x3 (the drone in every world) once it answers.
FOLLOW_DRONE = ('until gz service -s /gui/follow --reqtype gz.msgs.StringMsg '
                '--reptype gz.msgs.Boolean --timeout 1000 --req \'data: "x3"\' '
                '| grep -q true; do sleep 1; done')


# person:=true (sim only): a person walking in the world. An invisible guide takes
# /person/cmd_vel and bumps into things; an animated actor walks after it (see
# models/person_guide). Both are spawned once Gazebo answers, the guide first: the
# actor follows it by name. Their origin is the actor's torso, 1.0 m up.
# The actor is spawned at the world origin, unturned: Gazebo draws it at its spawn
# pose composed with the path FollowActor gives it, and that path is already in world
# coordinates. Spawned where the guide is, it showed up mirrored elsewhere. It walks
# from the origin to the guide in the first seconds (it has no collision).
PERSON_ROOT_HEIGHT = 1.0

# foxglove:=true: foxglove_bridge starts this long after the rest (see setup).
BRIDGE_DELAY_S = 4.0


def spawn_person(world, x, y, yaw):
    """Return a bash command that spawns the person's guide, then the actor."""
    models = os.path.join(get_package_share_directory('drone_bringup'), 'models')
    guide = (f'pose: {{position: {{x: {x}, y: {y}, z: {PERSON_ROOT_HEIGHT}}}, '
             f'orientation: {{z: {math.sin(yaw / 2):.6f}, w: {math.cos(yaw / 2):.6f}}}}}')
    actor = f'pose: {{position: {{z: {PERSON_ROOT_HEIGHT}}}}}'
    steps = []
    for name, pose in (('person_guide', guide), ('person', actor)):
        sdf = os.path.join(models, name, 'model.sdf')
        steps.append(f'until gz service -s /world/{world}/create --reqtype gz.msgs.EntityFactory '
                     f'--reptype gz.msgs.Boolean --timeout 2000 '
                     f'--req \'sdf_filename: "{sdf}", name: "{name}", {pose}\' '
                     f'| grep -q true; do sleep 1; done')
    return ' && '.join(steps)


def mission_names(path):
    """Return the missions in a person_missions.yaml."""
    with open(path) as f:
        return list((yaml.safe_load(f) or {}).get('missions') or {})


def world_name(path):
    """Return the name inside a world file (<world name=...>), which Gazebo's services use."""
    try:
        return ElementTree.parse(path).getroot().find('world').get('name')
    except (OSError, ElementTree.ParseError, AttributeError):
        return os.path.splitext(os.path.basename(path))[0]


def gz_servers_in_my_partition():
    """Return the PIDs of Gazebo processes already running in this shell's GZ_PARTITION."""
    mine = os.environ.get('GZ_PARTITION', '')
    # 'gz sim ...', 'gz sim server', 'gz sim gui'; with -s there is no separate server.
    found = subprocess.run(['pgrep', '-f', '^gz sim'], capture_output=True, text=True)
    pids = []
    for pid in found.stdout.split():
        try:
            with open(f'/proc/{pid}/environ', 'rb') as f:
                env = dict(v.split(b'=', 1) for v in f.read().split(b'\0') if b'=' in v)
        except OSError:
            continue   # exited meanwhile, or not ours to read
        if env.get(b'GZ_PARTITION', b'').decode() == mine:
            pids.append(pid)
    return pids


def check_before_starting(sim, foxglove):
    # Both run before any process starts. A missing package found later, mid-launch,
    # used to leave the already-started Gazebo orphaned; a second launch then ran
    # two sims in one partition and fc_bridge read both drones in turn (flicker).
    # The dashboard's only when asked for: an image built before foxglove_bridge
    # was added still launches.
    for package in (PACKAGES if sim else REAL_PACKAGES) + DASHBOARD_PACKAGES * foxglove:
        try:
            get_package_share_directory(package)
        except LookupError:
            raise RuntimeError(f"Package '{package}' not found: run colcon build, then "
                               'source install/setup.bash in this terminal') from None
    running = gz_servers_in_my_partition() if sim else []
    if running:
        raise RuntimeError(f'Gazebo is already running (PID {", ".join(running)}): two sims '
                           'would share topics. Stop it first: pkill -f "gz sim"')


def check_world_flies(world, drone):
    """
    Refuse a world whose drone drone:= can't replace.

    Only worlds that include model://x3 get the airframe; wall_world.sdf has
    Fuel's X3 directly and would fly the X3 without a word.
    """
    try:
        with open(world) as f:
            ours = 'model://x3' in f.read()
    except OSError:
        ours = False      # Gazebo's own worlds, or a name gz sim resolves itself
    if not ours:
        raise RuntimeError(f'drone:={drone} needs a world that includes model://x3, and '
                           f'{world} does not: it would fly the X3. Use one of ours, '
                           'e.g. room_world.sdf, or drone:=x3')


def setup(context):
    def arg(name):
        return LaunchConfiguration(name).perform(context)
    sim = arg('backend') == 'sim'
    msp = arg('msp')
    if msp and (sim or msp.count(':') != 1 or not msp.split(':')[1].isdigit()):
        raise RuntimeError(f'msp:={msp}: give host:port (e.g. 127.0.0.1:5760), '
                           'with backend:=inav only')
    radio = arg('radio') == 'true'
    if arg('inav') not in INAV_SETTINGS:
        raise RuntimeError(f"inav:={arg('inav')}: give one of {', '.join(INAV_SETTINGS)}")
    source = arg('source')
    foxglove = arg('foxglove') == 'true'
    if arg('person') not in ('true', 'false'):
        raise RuntimeError(f"person:={arg('person')}: give true or false")
    person = sim and arg('person') == 'true'
    missions = os.path.join(get_package_share_directory('drone_bringup'), 'config',
                            'person_missions.yaml')
    mission = arg('person_mission')
    if person and mission and mission not in mission_names(missions):
        raise RuntimeError(f'person_mission:={mission}: not in {missions} '
                           f"({', '.join(mission_names(missions))})")
    check_before_starting(sim, foxglove)

    config = os.path.join(get_package_share_directory('drone_bringup'), 'config')
    params = os.path.join(config, 'sim.yaml')
    clock = {'use_sim_time': sim}
    # link:=true (sim only): what is on the drone publishes on sim/onboard/*, and
    # link_model passes it on to fc/* at the real link's rate and delay, and the
    # commands to Gazebo the same way (drone_sim/link.py).
    link = sim and arg('link') == 'true'
    onboard = [(f'fc/{name}', f'sim/onboard/{name}') for name in (
        'odom', 'attitude', 'range', 'optical_flow', 'motors', 'battery', 'rc')]
    # Like the real drone, only the radio arms. Without it (radio:=false, sim only),
    # fc_bridge starts armed and the mission arms on Takeoff and disarms after a Land.
    radio_arms = radio or not sim

    actions = []
    inav = False      # drone:= flies through INAV (inav_model): decided below
    if sim:
        share = get_package_share_directory('drone_bringup')
        # model://grass_ground, model://textured_floor, ... live in our package
        actions.append(AppendEnvironmentVariable(
            'GZ_SIM_RESOURCE_PATH', os.path.join(share, 'models')))
        # drone:=brook: airframes/brook goes first, so the worlds' model://x3 is
        # airframes/brook/x3 (Gazebo takes the first folder that has it).
        drone = arg('drone')
        airframe = os.path.join(share, 'models' if drone == 'x3' else 'airframes/' + drone)
        if drone != 'x3':
            actions.append(AppendEnvironmentVariable(
                'GZ_SIM_RESOURCE_PATH', airframe, prepend=True))
        inav_params = os.path.join(airframe, INAV_PARAMS)
        inav = drone != 'x3' and os.path.isfile(inav_params)
        actions.append(LogInfo(msg=f'drone:={drone}: {os.path.join(airframe, "x3")}'
                               + (', flown by INAV (inav_model)' if inav else '')))
        # A bare name that exists in our worlds/ wins; otherwise pass it through
        # (full paths and Gazebo's own worlds, like multicopter_velocity_control.sdf)
        world = arg('world')
        ours = os.path.join(share, 'worlds', world)
        # The world's surfaces file, if it has one (worlds/<world>_surfaces.yaml):
        # flow quality then depends on the floor under the drone.
        stem = os.path.splitext(os.path.basename(world))[0]
        surfaces = os.path.join(share, 'worlds', stem + '_surfaces.yaml')
        surfaces = surfaces if os.path.exists(surfaces) else ''
        if os.path.isfile(ours):
            world = ours
        if drone != 'x3':
            check_world_flies(world, drone)
        # The server (-s) and the window (-g) run as two processes. In one process
        # the window and the server's FPV camera rendering deadlock on software
        # rendering (llvmpipe, the dev container): Gazebo hangs and shows nothing.
        # headless:=true: server only, no window, for CI and the nightly flight tests.
        gz_sim = PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py'))
        actions.append(IncludeLaunchDescription(
            gz_sim, launch_arguments={'gz_args': '-s -r ' + world}.items(),
        ))
        if arg('headless') != 'true':
            # camera: the window's main view, from config/gui/<camera>.config;
            # free is Gazebo's own. Closing the window ends the launch.
            gui = '-g'
            if arg('camera') != 'free':
                gui += ' --gui-config ' + os.path.join(config, 'gui', arg('camera') + '.config')
            actions.append(IncludeLaunchDescription(
                gz_sim, launch_arguments={'gz_args': gui, 'on_exit_shutdown': 'true'}.items(),
            ))
            if arg('camera') == 'follow':
                actions.append(ExecuteProcess(cmd=['bash', '-c', FOLLOW_DRONE]))
        actions.append(Node(
            package='ros_gz_bridge', executable='parameter_bridge',
            parameters=[{'config_file': os.path.join(config, 'gz_bridge.yaml')}],
            output='screen',
        ))
        if person:
            actions.append(ExecuteProcess(cmd=['bash', '-c', spawn_person(
                world_name(world), float(arg('person_x')), float(arg('person_y')),
                float(arg('person_yaw')))]))
            actions.append(Node(
                package='ros_gz_bridge', executable='parameter_bridge', name='person_bridge',
                parameters=[{'config_file': os.path.join(config, 'person_bridge.yaml')}],
                output='screen',
            ))
            # Walks the person to /person/goal, or a mission (person_missions.yaml)
            actions.append(Node(
                package='drone_sim', executable='person_walker',
                parameters=[clock, {'missions_file': missions, 'mission': mission}],
                output='screen',
            ))
        # Synthetic optical flow from ground truth; tuned in sim.yaml (flow_model).
        actions.append(Node(
            package='drone_sim', executable='flow_model',
            parameters=[params, clock, {'surfaces_file': surfaces}], output='screen',
            remappings=onboard if link else [],
        ))
        # What INAV sends and Gazebo has no part for: fc/motors from the rotor
        # speeds, fc/battery from a battery model, fc/rc from the radio (drone_sim).
        actions.append(Node(
            package='drone_sim', executable='fc_telemetry',
            parameters=[params, clock], output='screen',
            remappings=onboard if link else [],
        ))
        # Estimator v1: fc/odom from flow, range and attitude (drone_sim).
        actions.append(Node(
            package='drone_sim', executable='estimator',
            parameters=[params, clock], output='screen',
            remappings=onboard if link else [],
        ))
        # paths:=true: path_viz draws where the drone was told to go, thinks it is and
        # really is (viz/path/* for RViz, and lines in the Gazebo window unless headless).
        # Off by default: redrawing the lines costs CPU on slower machines.
        if arg('paths') == 'true':
            actions.append(Node(
                package='drone_sim', executable='path_viz', output='screen',
                parameters=[params, clock, {'gazebo': arg('headless') != 'true'}],
            ))
        if link:
            actions.append(Node(
                package='drone_sim', executable='link_model',
                parameters=[params, clock] + ([{'gz_twist_topic': INAV_COMMAND}] if inav else []),
                output='screen',
            ))
        # INAV between fc_bridge (or link_model) and Gazebo's velocity controller:
        # the sticks, the modes and settings of the airframe's INAV (its diff all
        # files, named in inav_model.yaml), and what fc_bridge does on a timeout.
        if inav:
            actions.append(Node(
                package='drone_sim', executable='inav_model',
                parameters=[params, inav_params, clock,
                            {'airframe_dir': airframe, 'command_topic': INAV_COMMAND,
                             'proposal': arg('inav') == 'ros'}],
                output='screen',
            ))

    bridge = {'backend': arg('backend'), 'armed_at_start': not radio_arms}
    if link:
        bridge['gz_twist_topic'] = '/sim/onboard/command'   # link_model passes it on
    elif inav:
        bridge['gz_twist_topic'] = INAV_COMMAND
    actions.append(Node(
        package='drone_fc_bridge', executable='fc_bridge', output='screen',
        parameters=[params, clock, bridge]
        # msp:=host:port, e.g. fake_fc.py (make fake-drone); else the drone's ESP.
        + ([{'msp_host': msp.split(':')[0], 'msp_port': int(msp.split(':')[1])}] if msp else []),
        remappings=onboard if link else [],
    ))
    # Watches the setpoint stream into fc_bridge: warns when it stops for timeout_s
    # and when it comes back. Mandatory; only logs (fc_bridge's timeout sends zero).
    actions.append(Node(
        package='drone_fc_bridge', executable='watchdog', output='screen',
        remappings=TO_WATCHDOG, parameters=[params, clock],
    ))
    # The only publisher of /fc/setpoint_velocity: radio > manual > mission.
    actions.append(Node(
        package='drone_safety', executable='safety_manager',
        parameters=[params, clock], output='screen',
    ))
    # Prometheus metrics on localhost:9105 for the Grafana dashboard (make monitor).
    # Only listens; if it fails, the rest flies on.
    actions.append(Node(
        package='drone_monitoring', executable='metrics_exporter',
        parameters=[params, clock], output='screen',
    ))

    # foxglove:=true: the Foxglove dashboard (ws://<this machine>:8765), read-only:
    # sim.yaml gives viewers no publishing, services or parameters, so fc_bridge's
    # inputs stay with safety_manager. No login: private networks only.
    if foxglove:
        # After the rest: a Lichtblick tab left open reconnects at once, and
        # topics announced a moment later were often never subscribed (blank panels).
        actions.append(TimerAction(period=BRIDGE_DELAY_S, actions=[Node(
            package='foxglove_bridge', executable='foxglove_bridge',
            parameters=[params, clock], output='screen',
        )]))
        # What the dashboard shows: labels with NO DATA when stale, battery
        # percent, the drone with its motor bars. Only listens.
        actions.append(Node(
            package='drone_dashboard', executable='dashboard',
            parameters=[params, clock], output='screen',
        ))
        # The FPV video as JPEG on one topic for both backends, so the layout
        # needs no change: Gazebo's camera, or the receiver (perception.launch.py).
        actions.append(Node(
            package='image_transport', executable='republish', name='fpv_republish',
            parameters=[params, clock, {'in_transport': 'raw', 'out_transport': 'compressed',
                                        'out.jpeg_quality': 70}],
            # The transport's own topic: remapping 'out' does not carry over to it.
            remappings=[('in', '/camera/image' if sim else '/image_raw'),
                        ('out/compressed', '/dashboard/fpv/compressed')],
            output='screen',
        ))

    # demo:=true runs a scripted flight for the source; without it nothing flies
    # until someone sends a goal or takes the sticks.
    demo = arg('demo') == 'true'
    if source == 'mission':
        # Takeoff, Goto and Land action servers on the rangefinder, always; with
        # demo:=true also demo_flight: takeoff, a square, land. demo_flight retries
        # Takeoff until the rangefinder is up and the drone is armed.
        actions.append(Node(
            package='drone_mission', executable='mission',
            remappings=TO_MISSION, output='screen',
            parameters=[params, clock, {'radio_arms': radio_arms}],
        ))
        if demo:
            actions.append(Node(
                package='drone_mission', executable='demo_flight',
                parameters=[params, clock], output='screen',
            ))

    if sim and radio:
        # The RadioMaster Pocket over USB, playing the part INAV plays on the real
        # drone: arm switch arms, takeover switch overrides any source. Not plugged
        # in: joy_node waits quietly and picks it up when it appears. On the real
        # drone the radio talks ELRS to INAV, so neither node runs with backend:=inav.
        actions.append(Node(
            package='joy', executable='joy_node', parameters=[params], output='screen',
        ))

        actions.append(Node(
            package='drone_teleop', executable='radio_teleop',
            remappings=TO_RADIO, parameters=[params, clock], output='screen',
        ))
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('backend', default_value='sim', choices=['sim', 'inav'],
                              description='sim: Gazebo. inav: the real drone over MSP '
                                          '(listen-only: reads state, sends no commands)'),
        DeclareLaunchArgument('source', default_value='mission',
                              choices=['mission', 'none'],
                              description='What commands the drone besides the radio: '
                                          'mission (action servers) or none'),
        DeclareLaunchArgument('radio', default_value='true', choices=['true', 'false'],
                              description='Sim only. false: no RadioMaster (someone else has '
                                          'it); the mission arms the drone itself'),
        DeclareLaunchArgument('demo', default_value='false', choices=['true', 'false'],
                              description='Fly a scripted demo with source:=mission: '
                                          'takeoff, a square, land'),
        DeclareLaunchArgument('world', default_value='room_world.sdf',
                              description='Sim only: SDF world file name or full path'),
        DeclareLaunchArgument('camera', default_value='free',
                              choices=['free', 'follow', 'fpv'],
                              description="Sim only: the Gazebo window's main view. free: "
                                          "Gazebo's own, follow: behind the drone, fpv: "
                                          "the drone's front camera (our worlds only)"),
        DeclareLaunchArgument('foxglove', default_value='false', choices=['true', 'false'],
                              description='true: the Foxglove dashboard on port 8765, '
                                          'read-only and without login (private networks '
                                          'only)'),
        DeclareLaunchArgument('msp', default_value='',
                              description='backend:=inav only: host:port of the flight '
                                          "controller's MSP, e.g. 127.0.0.1:5760 for "
                                          "fake_fc.py. Empty: the drone's ESP"),
        DeclareLaunchArgument('headless', default_value='false', choices=['true', 'false'],
                              description='Sim only. true: Gazebo without its window '
                              '(server only), for CI and the nightly tests'),
        DeclareLaunchArgument('paths', default_value='false', choices=['true', 'false'],
                              description='Sim only. true: path_viz draws the planned, '
                              'estimated and true paths (Gazebo window, RViz)'),
        DeclareLaunchArgument('link', default_value='true', choices=['true', 'false'],
                              description="Sim only. true: the real Wi-Fi link's rate and "
                              'delay between the drone and ROS (link_model). '
                              'false: everything at 50 Hz, instantly'),
        # No choices on purpose: the launch tests try every combination of choices,
        # and person doubles them for a node of its own; test_person checks it instead.
        DeclareLaunchArgument('person', default_value='false',
                              description='Sim only. true: a person walking in the world, '
                              'driven on /person/cmd_vel (make sim-person: the keyboard)'),
        DeclareLaunchArgument('person_x', default_value='-1.0',
                              description='person:=true: where it starts (m, world frame). '
                              "Default: room_world, 2.6 m in front of the drone's start"),
        DeclareLaunchArgument('person_y', default_value='3.3',
                              description='person:=true: where it starts (m, world frame)'),
        DeclareLaunchArgument('person_yaw', default_value='3.14159',
                              description='person:=true: its heading at the start (rad); '
                              'the default faces the drone'),
        DeclareLaunchArgument('person_mission', default_value='',
                              description='person:=true: a mission from '
                              'config/person_missions.yaml to walk from the start '
                              '(e.g. tour). Empty: it waits for /person/goal or '
                              '/person/mission'),
        DeclareLaunchArgument('drone', default_value='x3', choices=DRONES,
                              description='Sim only. x3: the X3 (models/x3). brook: our '
                              "drone's size, weight and thrust, flown by its INAV "
                              '(airframes/brook), in worlds that include model://x3'),
        DeclareLaunchArgument('inav', default_value='ros',
                              description='Sim, drone:=brook only: which INAV settings. '
                              "ros: the drone's diff all plus INAV_for_ROS_flight.txt, what "
                              "our stack needs. today: the drone's diff all alone, as it "
                              'is set up now (the mission cannot take off to 1.2 m)'),
        # (checked in setup(): INAV_SETTINGS)
        # Everything else is decided once the arguments are known, and checked
        # before any process starts.
        OpaqueFunction(function=setup),
    ])
