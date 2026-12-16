"""
Launch the real drone: fc_bridge, FPV video, Grafana metrics, Foxglove and a bag.

fc_bridge talks to INAV over MSP (the ESP's Wi-Fi).

    ros2 launch drone_bringup drone.launch.py                     # listen-only
    ros2 launch drone_bringup drone.launch.py rc_override:=true   # ROS can fly it

Usually through `make drone` (own ROS domain, plus Grafana and Lichtblick).
"""
import datetime
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, ExecuteProcess, LogInfo, OpaqueFunction,
                            TimerAction)
from launch.substitutions import EnvironmentVariable, LaunchConfiguration
from launch_ros.actions import Node

TO_MISSION = [('setpoint_velocity', '/cmd/mission')]
TO_WATCHDOG = [('setpoint_velocity', '/fc/setpoint_velocity')]
BAG_DIR = os.path.expanduser('~/project/logs/measurements/flights')
# The bridge starts after the rest. A Lichtblick tab left open reconnects the
# instant it is up, and topics announced a moment later (the dashboard's) were
# often never subscribed: those panels stayed blank for the whole session.
BRIDGE_DELAY_S = 4.0
RED, RESET = '\033[1;31m', '\033[0m'


def setup(context):
    def arg(name):
        return LaunchConfiguration(name).perform(context)

    share = get_package_share_directory('drone_bringup')
    params = os.path.join(share, 'config', 'sim.yaml')
    msp = arg('msp')
    if msp and (msp.count(':') != 1 or not msp.split(':')[1].isdigit()):
        raise RuntimeError(f'msp:={msp}: expected host:port, e.g. 127.0.0.1:5760')

    actions = [
        # rc_override false: reads INAV only, the radio flies. true: setpoints go to
        # INAV through MSP RC OVERRIDE whenever the override switch (SA) is on.
        Node(
            package='drone_fc_bridge', executable='fc_bridge', output='screen',
            parameters=[params, {'backend': 'inav', 'armed_at_start': False,
                                 'rc_override': arg('rc_override') == 'true'}]
            + ([{'msp_host': msp.split(':')[0], 'msp_port': int(msp.split(':')[1])}]
               if msp else []),
        ),
        Node(
            package='drone_fc_bridge', executable='watchdog', output='screen',
            remappings=TO_WATCHDOG, parameters=[params],
        ),
        # The only publisher of /fc/setpoint_velocity: radio > manual > mission.
        Node(
            package='drone_safety', executable='safety_manager',
            parameters=[params], output='screen',
        ),
        # Takeoff, Goto and Land action servers; idle until someone sends a goal.
        Node(
            package='drone_mission', executable='mission',
            remappings=TO_MISSION, output='screen',
            parameters=[params, {'radio_arms': True}],
        ),
        # Grafana's data: Prometheus scrapes localhost:9105.
        Node(
            package='drone_monitoring', executable='metrics_exporter',
            parameters=[params], output='screen',
        ),
        # Foxglove dashboard on ws://<this machine>:8765, read-only (sim.yaml).
        TimerAction(period=BRIDGE_DELAY_S, actions=[Node(
            package='foxglove_bridge', executable='foxglove_bridge',
            parameters=[params], output='screen',
        )]),
        Node(
            package='drone_dashboard', executable='dashboard',
            parameters=[params], output='screen',
        ),
        Node(
            package='image_transport', executable='republish', name='fpv_republish',
            # JPEG quality 70, not 95: half the size and encoding time, so it keeps
            # up with 25 frames/s (it dropped to ~18) and the dashboard stutters less.
            parameters=[params, {'in_transport': 'raw', 'out_transport': 'compressed',
                                 'out.jpeg_quality': 70}],
            remappings=[('in', '/image_raw'),
                        ('out/compressed', '/dashboard/fpv/compressed')],
            output='screen',
        ),
    ]

    # The FPV receiver (USB, UVC) as /image_raw, whenever it is plugged in: the
    # script waits for it and restarts usb_cam after a re-plug (scripts/fpv_receiver.sh).
    # perception.launch.py opens the same device: run one or the other.
    if arg('camera') == 'true':
        actions.append(ExecuteProcess(
            cmd=['bash', os.path.join(share, 'scripts', 'fpv_receiver.sh'),
                 arg('video_device')],
            name='fpv_receiver', output='screen',
        ))

    # Warnings from make drone (Wi-Fi power saving), in red once the start-up
    # text has scrolled past.
    warning = os.environ.get('DRONE_WARNING', '').strip()
    if warning:
        actions.append(TimerAction(period=BRIDGE_DELAY_S + 4.0, actions=[
            LogInfo(msg=f'{RED}{line}{RESET}') for line in warning.splitlines()]))

    if arg('record') == 'true':
        # Everything but the raw video (the compressed copy is kept). Open the
        # .mcap in Lichtblick afterwards to replay the flight.
        os.makedirs(BAG_DIR, exist_ok=True)
        bag = os.path.join(BAG_DIR, datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S'))
        actions.append(ExecuteProcess(
            cmd=['ros2', 'bag', 'record', '-s', 'mcap', '-a',
                 '--exclude-regex', '/image_raw.*', '-o', bag],
            output='screen',
        ))
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('rc_override', default_value='false', choices=['true', 'false'],
                              description='true: ROS setpoints reach INAV while the '
                                          'override switch is on. false: listen-only'),
        DeclareLaunchArgument('record', default_value='true', choices=['true', 'false'],
                              description='Record a bag in project/logs/measurements/flights/'),
        DeclareLaunchArgument('camera', default_value='true', choices=['true', 'false'],
                              description='Start the FPV receiver driver (usb_cam)'),
        DeclareLaunchArgument('video_device',
                              default_value=EnvironmentVariable('CAMERA_DEVICE',
                                                                default_value='auto'),
                              description="The receiver's capture node, e.g. /dev/video2. "
                                          'auto: the device named "USB Video"'),
        DeclareLaunchArgument('msp', default_value='',
                              description="host:port of the flight controller's MSP, e.g. "
                                          "127.0.0.1:5760 for fake_fc.py. Empty: the drone's ESP"),
        OpaqueFunction(function=setup),
    ])
