"""
Fly circuit_flight's route in the room and measure the sweep's depth map on the way.

sim.launch.py with room_world.sdf and no radio (the mission arms the drone), plus:
  sweep_view      the plane sweep, publishing its depth map (obstacle/depth)
  depth_check     compares it with Gazebo's true depth, writes a CSV (out_dir)
  circuit_flight  takes off, flies the route, lands; everything stops when it ends

Simulation only: the true depth comes from a sensor the real drone does not have.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction,
                            Shutdown)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def setup(context):
    def arg(name):
        return LaunchConfiguration(name).perform(context)
    share = get_package_share_directory('drone_bringup')
    world = arg('world')
    actions = [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(share, 'launch', 'sim.launch.py')),
        launch_arguments={
            'world': world, 'camera': arg('camera'), 'headless': arg('headless'),
            'source': 'mission', 'radio': 'false', 'demo': 'false'}.items())]
    clock = {'use_sim_time': True}
    show = arg('show') == 'true' or (arg('show') == 'auto' and bool(os.environ.get('DISPLAY')))
    sweep = os.path.join(get_package_share_directory('drone_colision'), 'config', 'sweep.yaml')
    actions.append(Node(package='drone_colision', executable='sweep_view', output='screen',
                        parameters=[sweep, clock, {'show': show}]))
    name = 'circuit_' + os.path.splitext(os.path.basename(world))[0]
    actions.append(Node(package='drone_colision', executable='depth_check', output='screen',
                        parameters=[clock, {'out_dir': arg('out_dir'), 'name': name}]))
    actions.append(Node(package='drone_mission', executable='circuit_flight', output='screen',
                        parameters=[clock], on_exit=Shutdown(reason='circuit_flight ended')))
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('world', default_value='room_world.sdf',
                              description="World to fly in; the route must fit in it"),
        DeclareLaunchArgument('camera', default_value='follow',
                              description="The Gazebo window's view: free, follow or fpv"),
        DeclareLaunchArgument('headless', default_value='false',
                              description='true: no Gazebo window'),
        DeclareLaunchArgument('show', default_value='auto', choices=['auto', 'true', 'false'],
                              description="sweep_view's window. auto: only with a screen"),
        DeclareLaunchArgument('out_dir',
                              default_value='~/project/logs/measurements/sweep_depth',
                              description="depth_check's CSV files go here"),
        OpaqueFunction(function=setup),
    ])
