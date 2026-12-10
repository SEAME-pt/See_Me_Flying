"""
The plane sweep on the real drone, carried by hand: nothing flies.

  fc_bridge     backend inav, listen-only (rc_override false): reads INAV over MSP
                through esp-link, sends nothing that moves the drone
  estimator     odom:=estimator (default): fc/odom from fc/optical_flow, fc/range and
                fc/attitude, as in the sim. Height is the rangefinder's, whatever
                INAV makes of it while disarmed. fc_bridge always publishes INAV's
                pose with backend inav: it goes to INAV_ODOM instead, to compare.
                odom:=inav: no estimator, fc/odom is INAV's pose
  v4l2_camera   the FPV receiver (video_device) on camera/image
  sweep_view    is the way ahead clear, with its window (show)
  ros2 bag      record:=true: the camera, the FC's sensors, both odometries and the
                sweep's answers, to bag_dir/<time>/bag (MCAP, zstd), to study after:
                the laptop is on the drone's Wi-Fi during the test, with no internet

The camera's field of view comes from its calibration file (fx of camera_matrix):
the sweep takes a centred pinhole camera, and the barrel distortion is left in.
Wall time everywhere (no Gazebo clock).

make drone-sweep VIDEO=/dev/videoN starts it. Laptop on the drone's Wi-Fi.
"""
from datetime import datetime
import glob
import math
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction
from launch.substitutions import EnvironmentVariable, LaunchConfiguration
from launch_ros.actions import Node
import yaml

CALIBRATION = '/home/dev/ros2_ws/config/camera/ratel2.yaml'   # project/ros2/config, mounted
INAV_ODOM = 'fc/inav_odom'
# What record:=true keeps. Not obstacle/depth: sweep_view only makes it for listeners.
RECORDED = ['/camera/image', '/camera/camera_info', '/fc/optical_flow', '/fc/range',
            '/fc/attitude', '/fc/odom', '/' + INAV_ODOM, '/fc/status', '/obstacle/state',
            '/obstacle/front_range', '/rosout']


def video_devices():
    """Return {'/dev/videoN': name} of the video devices plugged in now."""
    found = {}
    for path in sorted(glob.glob('/sys/class/video4linux/video*')):
        with open(os.path.join(path, 'name')) as f:
            found['/dev/' + os.path.basename(path)] = f.read().strip()
    return found


def hfov_from(calibration):
    """Return the horizontal field of view (rad) of a ROS camera calibration file."""
    with open(calibration) as f:
        c = yaml.safe_load(f)
    fx = c['camera_matrix']['data'][0]
    return 2 * math.atan(c['image_width'] / 2 / fx)


def setup(context):
    def arg(name):
        return LaunchConfiguration(name).perform(context)
    video = arg('video_device')
    devices = video_devices()
    if video not in devices:
        plugged = ', '.join(f'{d} ({n})' for d, n in devices.items()) or 'none'
        raise RuntimeError(f'video_device:={video or "?"}: not plugged in. Give the FPV '
                           f'receiver, video_device:=/dev/videoN. Plugged in: {plugged}')
    calibration = arg('calibration')
    if not os.path.isfile(calibration):
        raise RuntimeError(f'calibration:={calibration}: no such file')
    msp = arg('msp')
    if msp and (msp.count(':') != 1 or not msp.split(':')[1].isdigit()):
        raise RuntimeError(f'msp:={msp}: give host:port (e.g. 127.0.0.1:5760)')

    params = os.path.join(get_package_share_directory('drone_bringup'), 'config', 'sim.yaml')
    sweep = os.path.join(get_package_share_directory('drone_colision'), 'config', 'sweep.yaml')
    clock = {'use_sim_time': False}
    show = arg('show') == 'true' or (arg('show') == 'auto' and bool(os.environ.get('DISPLAY')))
    camera = {'camera.hfov': hfov_from(calibration),
              'camera.forward': float(arg('camera_forward'))}
    if arg('camera_pitch_up'):
        camera['camera.pitch_up'] = float(arg('camera_pitch_up'))

    estimator = arg('odom') == 'estimator'
    # publish_odom: sim.yaml's false is for the sim; inav would ignore it with a warning.
    bridge = {'backend': 'inav', 'rc_override': False, 'publish_odom': True}
    if msp:
        bridge.update(msp_host=msp.split(':')[0], msp_port=int(msp.split(':')[1]))
    nodes = [Node(package='drone_fc_bridge', executable='fc_bridge', output='screen',
                  parameters=[params, clock, bridge],
                  remappings=[('fc/odom', INAV_ODOM)] if estimator else [])]
    if estimator:
        nodes.append(Node(package='drone_sim', executable='estimator', output='screen',
                          parameters=[params, clock]))
    if arg('record') == 'true':
        bag = os.path.join(os.path.expanduser(arg('bag_dir')),
                           datetime.now().strftime('%Y%m%d-%H%M%S'), 'bag')
        os.makedirs(os.path.dirname(bag), exist_ok=True)
        nodes.append(ExecuteProcess(
            cmd=['ros2', 'bag', 'record', '-s', 'mcap', '--storage-preset-profile',
                 'zstd_fast', '-o', bag] + RECORDED, output='screen'))
    return nodes + [
        Node(package='v4l2_camera', executable='v4l2_camera_node', output='screen',
             parameters=[clock, {'video_device': video, 'image_size': [640, 480],
                                 'pixel_format': 'YUYV',
                                 'camera_info_url': 'file://' + calibration}],
             remappings=[('image_raw', 'camera/image')]),
        Node(package='drone_colision', executable='sweep_view', output='screen',
             parameters=[sweep, clock, camera, {'show': show}]),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('video_device',
                              default_value=EnvironmentVariable('CAMERA_DEVICE',
                                                                default_value=''),
                              description='The FPV receiver, /dev/videoN (or CAMERA_DEVICE)'),
        DeclareLaunchArgument('calibration', default_value=CALIBRATION,
                              description="The camera's calibration (its hfov is used)"),
        DeclareLaunchArgument('camera_forward', default_value='0.07',
                              description='m, the lens ahead of the body centre (measured)'),
        DeclareLaunchArgument('camera_pitch_up', default_value='',
                              description="rad, the camera's tilt up; empty: sweep.yaml's"),
        DeclareLaunchArgument('odom', default_value='estimator',
                              choices=['estimator', 'inav'],
                              description="fc/odom from our estimator, or INAV's pose"),
        DeclareLaunchArgument('msp', default_value='',
                              description="host:port of the FC; empty: fc_bridge's (esp-link)"),
        DeclareLaunchArgument('show', default_value='auto', choices=['auto', 'true', 'false'],
                              description="sweep_view's window. auto: only with a screen"),
        DeclareLaunchArgument('record', default_value='false', choices=['true', 'false'],
                              description='true: record a bag of the test (bag_dir)'),
        DeclareLaunchArgument('bag_dir', default_value='~/project/logs/measurements/drone_sweep',
                              description='record:=true: each run in <time>/bag here'),
        OpaqueFunction(function=setup),
    ])
