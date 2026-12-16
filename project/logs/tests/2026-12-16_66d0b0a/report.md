# Test run 2026-12-16_66d0b0a: FAILED

- **When:** 2026-12-16T09:07:21+00:00, on matheus-HP
- **Code:** `66d0b0a` on `feature/sim-person`: Merge remote-tracking branch 'origin/main' into feature/sim-person
- **Environment:** ROS jazzy, Ubuntu 24.04.5 LTS, Python 3.12.3, dev container; clean build, the same commands as CI
- **Build:** exit 0, 40 s. **ROS tests:** exit 0, 220 s. **Telemetry tests:** exit 0, 8 s

## Result

| | Test cases | Passed | Skipped | Failed |
| --- | --- | --- | --- | --- |
| Behaviour tests | 621 | 617 | 3 | 1 |
| Lint and style checks | 42 | 41 | 1 | 0 |
| **Total** | 663 | 658 | 4 | 1 |

colcon's own summary counts 683 "tests": the 663 test cases plus 20 CTest entries (one per C++ test file or linter), which wrap cases already counted.

## Failures

| Package | File | Test | Message |
| --- | --- | --- | --- |
| `drone_bringup` | `test_launch_files` | `test_launch_files.xunit.missing_result` | The test did not generate a result file. |

The full output of each failure is in `console.log.gz`.

## Compared with the previous run

Previous: `2026-12-08_036f407-dirty` (`036f407`): 623 cases, 0 failed. Now: 663 cases, 1 failed.

**New tests:**
- `drone_bringup` `pep257` `./launch/drone.launch.py`: passed
- `drone_bringup` `test_config` `test_inav_model_reads_the_sticks_fc_bridge_sends[max_speed_xy]`: passed
- `drone_bringup` `test_config` `test_inav_model_reads_the_sticks_fc_bridge_sends[max_speed_z]`: passed
- `drone_bringup` `test_config` `test_inav_model_reads_the_sticks_fc_bridge_sends[max_yaw_rate]`: passed
- `drone_bringup` `test_config` `test_inav_model_reads_the_sticks_fc_bridge_sends[setpoint_timeout_s]`: passed
- `drone_bringup` `test_launch_files` `test_launch_files.xunit.missing_result`: error
- `drone_bringup` `test_worlds` `test_airframe_can_stand_in_for_the_x3[brook]`: passed
- `drone_bringup` `test_worlds` `test_airframe_responds_like_the_x3[name0]`: skipped
- `drone_bringup` `test_worlds` `test_controller_knows_its_motors[brook]`: passed
- `drone_bringup` `test_worlds` `test_controller_knows_its_motors[x3]`: passed
- `drone_bringup` `test_worlds` `test_drone_takes_our_commands[outdoor_field.sdf-brook]`: passed
- `drone_bringup` `test_worlds` `test_drone_takes_our_commands[outdoor_field.sdf-x3]`: passed
- `drone_bringup` `test_worlds` `test_drone_takes_our_commands[room_world.sdf-brook]`: passed
- `drone_bringup` `test_worlds` `test_drone_takes_our_commands[room_world.sdf-x3]`: passed
- `drone_bringup` `test_worlds` `test_drone_takes_our_commands[wall_world.sdf-brook]`: passed
- `drone_bringup` `test_worlds` `test_drone_takes_our_commands[wall_world.sdf-x3]`: passed
- `drone_bringup` `test_worlds` `test_inav_flies_fc_bridges_sticks_as_speeds[brook]`: passed
- `drone_bringup` `test_worlds` `test_inav_knows_how_gazebo_follows[brook]`: passed
- `drone_bringup` `test_worlds` `test_inav_settings_are_the_drones[brook]`: passed
- `drone_fc_bridge` `test_inav_rc` `test_a_no_setpoint_sends_idle_throttle`: passed
- `drone_fc_bridge` `test_inav_rc` `test_d_setpoint_timeout_idles_the_throttle`: passed
- `drone_fc_bridge` `test_inav_rc` `test_j_short_status_gap_keeps_the_gate_open`: passed
- `drone_sim` `test_floor_map` `test_a_negative_height_is_an_error`: passed
- `drone_sim` `test_floor_map` `test_a_table_top_has_its_height`: passed
- `drone_sim` `test_floor_map` `test_an_area_without_height_lies_on_the_floor`: passed
- `drone_sim` `test_floor_map` `test_the_floor_has_no_height`: passed
- `drone_sim` `test_floor_map` `test_the_later_area_also_wins_for_height`: passed
- `drone_sim` `test_floor_map` `test_the_room_tables_are_where_the_sensor_test_crosses`: passed
- `drone_sim` `test_inav_model` `test_a_diff_without_althold_is_refused`: passed
- `drone_sim` `test_inav_model` `test_a_stick_is_a_speed_in_cruise`: passed
- `drone_sim` `test_inav_model` `test_centred_throttle_is_not_inavs_hold_point`: passed
- `drone_sim` `test_inav_model` `test_climbs_at_the_stick_rate`: passed
- `drone_sim` `test_inav_model` `test_expo_is_inavs`: passed
- `drone_sim` `test_inav_model` `test_forward_is_where_the_drone_faces`: passed
- `drone_sim` `test_inav_model` `test_heading_hold_brings_it_back`: passed
- `drone_sim` `test_inav_model` `test_holding_a_stick_flies_its_speed`: passed
- `drone_sim` `test_inav_model` `test_holds_the_height_from_the_start`: passed
- `drone_sim` `test_inav_model` `test_in_atti_only_centred_sticks_hold`: passed
- `drone_sim` `test_inav_model` `test_in_surface_mode_the_throttle_is_a_height`: passed
- `drone_sim` `test_inav_model` `test_it_never_asks_for_more_than_inavs_limits`: passed
- `drone_sim` `test_inav_model` `test_letting_go_glides_on_then_holds`: passed
- `drone_sim` `test_inav_model` `test_response_command_runs`: passed
- `drone_sim` `test_inav_model` `test_rests_on_the_ground`: passed
- `drone_sim` `test_inav_model` `test_small_speeds_are_lost_in_the_deadband`: passed
- `drone_sim` `test_inav_model` `test_sticks_are_fc_bridges`: passed
- `drone_sim` `test_inav_model` `test_surface_mode_goes_to_the_sticks_height`: passed
- `drone_sim` `test_inav_model` `test_the_diff_gives_the_drones_settings_and_modes`: passed
- `drone_sim` `test_inav_model` `test_thr_mid_44_puts_the_hold_point_at_centred`: passed
- `drone_sim` `test_inav_model` `test_todays_yaw_settings_turn_too_fast_or_not_at_all`: passed
- `drone_sim` `test_inav_model` `test_with_thr_mid_44_small_climbs_and_descents_are_lost_alike`: passed
- `drone_sim` `test_inav_model` `test_with_thr_mid_50_small_climbs_are_lost_but_not_small_descents`: passed
- `drone_sim` `test_inav_model` `test_without_poshold_a_stick_is_a_tilt_and_nothing_stops_it`: passed
- `drone_sim` `test_inav_model` `test_yaw_stick_is_a_turn_rate`: passed
- `drone_sim` `test_inav_sim` `test_climbs_from_the_ground_and_holds`: passed
- `drone_sim` `test_inav_sim` `test_disarmed_it_sends_zero_and_waits_where_the_drone_is`: passed
- `drone_sim` `test_inav_sim` `test_forward_is_where_the_drone_faces`: passed
- `drone_sim` `test_inav_sim` `test_gazebo_follows_inavs_glide_and_stop`: passed
- `drone_sim` `test_inav_sim` `test_inav_goes_where_the_drone_is_when_gazebo_is_blocked`: passed
- `drone_sim` `test_inav_sim` `test_nothing_until_it_knows_where_the_drone_and_the_ground_are`: passed
- `drone_sim` `test_inav_sim` `test_rests_on_a_table_too`: passed
- `drone_sim` `test_inav_sim` `test_rotations`: passed
- `drone_sim` `test_inav_sim` `test_sticks_are_fc_bridges_and_the_timeout_is_throttle_1000`: passed
- `drone_sim` `test_inav_sim` `test_timeout_from_fc_bridges_status`: passed
- `drone_sim` `test_inav_sim` `test_turns_with_inav`: passed
- `drone_sim` `test_inav_sim` `test_without_setpoints_it_comes_down_to_the_ground`: passed
- `drone_sim` `test_person_walk` `test_blocked_by_a_wall`: passed
- `drone_sim` `test_person_walk` `test_load_missions`: passed
- `drone_sim` `test_person_walk` `test_loop_starts_again`: passed
- `drone_sim` `test_person_walk` `test_mission_waits_and_faces`: passed
- `drone_sim` `test_person_walk` `test_stop`: passed
- `drone_sim` `test_person_walk` `test_turns_in_place_when_facing_away`: passed
- `drone_sim` `test_person_walk` `test_walks_to_a_point_behind_it`: passed
- `drone_sim` `test_person_walk` `test_wrap`: passed
- `telemetry` `test_mtf_still` `test_flow_all_zero_only_bounds_the_noise`: passed
- `telemetry` `test_mtf_still` `test_flow_spread_in_rad_s`: passed
- `telemetry` `test_mtf_still` `test_needs_height_and_surface`: passed
- `telemetry` `test_mtf_still` `test_no_distance_at_all`: passed
- `telemetry` `test_mtf_still` `test_rangefinder_noise_bias_and_new_readings`: passed
- `telemetry` `test_mtf_still` `test_run_against_the_fake_fc_is_kept_and_summarised`: passed
- `telemetry` `test_mtf_still` `test_uncertainty_shrinks_with_readings`: passed

**Tests no longer there:**
- `drone_bringup` `test_launch_files` `test_a_missing_package_stops_the_launch[drone_fc_bridge]`: was passed
- `drone_bringup` `test_launch_files` `test_a_missing_package_stops_the_launch[drone_mission]`: was passed
- `drone_bringup` `test_launch_files` `test_a_missing_package_stops_the_launch[joy]`: was passed
- `drone_bringup` `test_launch_files` `test_a_missing_package_stops_the_launch[ros_gz_bridge]`: was passed
- `drone_bringup` `test_launch_files` `test_camera_picks_the_window_view`: was passed
- `drone_bringup` `test_launch_files` `test_default_is_the_sim_with_the_radio_and_the_mission`: was passed
- `drone_bringup` `test_launch_files` `test_demo_flight_only_with_demo`: was passed
- `drone_bringup` `test_launch_files` `test_each_source_publishes_on_its_own_topic`: was passed
- `drone_bringup` `test_launch_files` `test_every_node_reads_sim_yaml`: was passed
- `drone_bringup` `test_launch_files` `test_every_package_it_starts_is_a_dependency`: was passed
- `drone_bringup` `test_launch_files` `test_every_package_it_starts_is_checked_first`: was passed
- `drone_bringup` `test_launch_files` `test_foxglove_bridge_is_needed_only_with_foxglove`: was passed
- `drone_bringup` `test_launch_files` `test_foxglove_is_read_only`: was passed
- `drone_bringup` `test_launch_files` `test_foxglove_only_when_asked`: was passed
- `drone_bringup` `test_launch_files` `test_gazebo_server_and_window_are_two_processes`: was passed
- `drone_bringup` `test_launch_files` `test_headless_starts_the_server_only`: was passed
- `drone_bringup` `test_launch_files` `test_inav_backend_starts_no_gazebo_and_no_radio_nodes`: was passed
- `drone_bringup` `test_launch_files` `test_msp_points_fc_bridge_at_another_flight_controller`: was passed
- `drone_bringup` `test_launch_files` `test_nothing_flies_without_a_source[source:=none demo:=false]`: was passed
- `drone_bringup` `test_launch_files` `test_nothing_flies_without_a_source[source:=none demo:=true]`: was passed
- `drone_bringup` `test_launch_files` `test_other_programs_are_installed`: was passed
- `drone_bringup` `test_launch_files` `test_our_programs_are_installed`: was passed
- `drone_bringup` `test_launch_files` `test_parameter_files_are_installed`: was passed
- `drone_bringup` `test_launch_files` `test_path_lines_only_with_paths_in_the_sim`: was passed
- `drone_bringup` `test_launch_files` `test_path_lines_skip_the_gazebo_window_when_headless`: was passed
- `drone_bringup` `test_launch_files` `test_refuses_to_start_next_to_a_running_sim`: was passed
- `drone_bringup` `test_launch_files` `test_sim_time_only_in_the_sim`: was passed
- `drone_bringup` `test_launch_files` `test_the_dashboard_video_comes_from_the_backends_camera`: was passed
- `drone_bringup` `test_launch_files` `test_the_link_is_off_by_default`: was passed
- `drone_bringup` `test_launch_files` `test_the_real_drone_has_its_own_link`: was passed
- `drone_bringup` `test_launch_files` `test_the_real_drone_needs_none_of_the_sim_packages`: was passed
- `drone_bringup` `test_launch_files` `test_watchdog_always_watches_what_fc_bridge_gets`: was passed
- `drone_bringup` `test_launch_files` `test_with_the_link_the_drone_talks_to_ros_through_link_model`: was passed
- `drone_bringup` `test_launch_files` `test_with_the_radio_only_the_radio_arms`: was passed
- `drone_bringup` `test_launch_files` `test_without_the_radio_the_mission_arms`: was passed
- `drone_bringup` `test_worlds` `test_drone_takes_our_commands[outdoor_field.sdf]`: was passed
- `drone_bringup` `test_worlds` `test_drone_takes_our_commands[room_world.sdf]`: was passed
- `drone_bringup` `test_worlds` `test_drone_takes_our_commands[wall_world.sdf]`: was passed
- `drone_fc_bridge` `test_inav_rc` `test_a_no_setpoint_sends_centred_sticks`: was passed
- `drone_fc_bridge` `test_inav_rc` `test_d_setpoint_timeout_centres`: was passed

## By package

| Package | Behaviour | Lint | Passed | Skipped | Failed | Time |
| --- | --- | --- | --- | --- | --- | --- |
| `drone_bringup` | 62 | 15 | 75 | 1 | 1 | 132.0 s |
| `drone_dashboard` | 17 | 4 | 21 | 0 | 0 | 9.39 s |
| `drone_fc_bridge` | 117 | 0 | 117 | 0 | 0 | 87.0 s |
| `drone_mission` | 64 | 4 | 68 | 0 | 0 | 10.2 s |
| `drone_monitoring` | 9 | 4 | 12 | 1 | 0 | 10.2 s |
| `drone_perception` | 0 | 3 | 2 | 1 | 0 | 1.17 s |
| `drone_safety` | 9 | 4 | 13 | 0 | 0 | 10.0 s |
| `drone_sim` | 157 | 4 | 160 | 1 | 0 | 28.9 s |
| `drone_teleop` | 24 | 4 | 28 | 0 | 0 | 10.6 s |
| `telemetry` | 162 | 0 | 162 | 0 | 0 | 8 s |

## Every test

### `drone_bringup` · `flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `flake8` | pass | 0.000 |  |

### `drone_bringup` · `lint_cmake` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `CMakeLists.txt` | pass | 0.000 |  |

### `drone_bringup` · `pep257` (12)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `./launch/drone.launch.py` | pass | 0.000 |  |
| `./launch/perception.launch.py` | pass | 0.000 |  |
| `./launch/sim.launch.py` | pass | 0.000 |  |
| `./launch/wall_mission.launch.py` | pass | 0.000 |  |
| `./test/fake_drone.py` | pass | 0.000 |  |
| `./test/test_config.py` | pass | 0.000 |  |
| `./test/test_launch_files.py` | pass | 0.000 |  |
| `./test/test_sim_flight.py` | pass | 0.000 |  |
| `./test/test_sim_sensors.py` | pass | 0.000 |  |
| `./test/test_sim_test_limits.py` | pass | 0.000 |  |
| `./test/test_stack.py` | pass | 0.000 |  |
| `./test/test_worlds.py` | pass | 0.000 |  |

### `drone_bringup` · `test_config` (19)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mission_climb_speed_equals_fc_limit` | pass | 0.008 |  |
| `test_safety_timeout_equals_fc_timeout` | pass | 0.000 |  |
| `test_inav_model_reads_the_sticks_fc_bridge_sends[max_speed_xy]` | pass | 0.000 |  |
| `test_inav_model_reads_the_sticks_fc_bridge_sends[max_speed_z]` | pass | 0.000 |  |
| `test_inav_model_reads_the_sticks_fc_bridge_sends[max_yaw_rate]` | pass | 0.000 |  |
| `test_inav_model_reads_the_sticks_fc_bridge_sends[setpoint_timeout_s]` | pass | 0.000 |  |
| `test_command_within_fc_limit[mission-speed-max_speed_xy]` | pass | 0.000 |  |
| `test_command_within_fc_limit[mission-land_speed-max_speed_z]` | pass | 0.000 |  |
| `test_command_within_fc_limit[mission-yaw_rate-max_yaw_rate]` | pass | 0.000 |  |
| `test_command_within_fc_limit[radio_teleop-max_xy-max_speed_xy]` | pass | 0.000 |  |
| `test_command_within_fc_limit[radio_teleop-max_z-max_speed_z]` | pass | 0.000 |  |
| `test_command_within_fc_limit[radio_teleop-max_yaw-max_yaw_rate]` | pass | 0.000 |  |
| `test_heights_inside_rangefinder` | pass | 0.000 |  |
| `test_demo_height_inside_rangefinder` | pass | 0.000 |  |
| `test_flow_works_once_airborne` | pass | 0.000 |  |
| `test_radio_has_top_priority` | pass | 0.000 |  |
| `test_times_and_rates_positive` | pass | 0.000 |  |
| `test_decimals_are_floats` | pass | 0.000 |  |
| `test_every_section_is_a_launched_node` | pass | 0.001 |  |

### `drone_bringup` · `test_launch_files` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_launch_files.xunit.missing_result` | **ERROR** | 0.000 | The test did not generate a result file. |

### `drone_bringup` · `test_sim_test_limits` (3)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_every_limit_is_there` | pass | 0.002 |  |
| `test_limits_are_positive` | pass | 0.002 |  |
| `test_bands_are_ordered_shares` | pass | 0.002 |  |

### `drone_bringup` · `test_stack` (5)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_disarm_mid_flight` | pass | 8.842 |  |
| `test_disarm_while_the_radio_flies` | pass | 7.643 |  |
| `test_full_flight` | pass | 26.837 |  |
| `test_radio_takes_over_and_gives_back` | pass | 18.346 |  |
| `test_takeoff_refused_until_armed` | pass | 1.325 |  |

### `drone_bringup` · `test_worlds` (34)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_bridge_talks_to_one_drone` | pass | 0.003 |  |
| `test_world_loads_physics[outdoor_field.sdf]` | pass | 0.003 |  |
| `test_world_loads_physics[room_world.sdf]` | pass | 0.001 |  |
| `test_world_loads_physics[wall_world.sdf]` | pass | 0.001 |  |
| `test_drone_takes_our_commands[outdoor_field.sdf-x3]` | pass | 0.005 |  |
| `test_drone_takes_our_commands[outdoor_field.sdf-brook]` | pass | 0.023 |  |
| `test_drone_takes_our_commands[room_world.sdf-x3]` | pass | 0.001 |  |
| `test_drone_takes_our_commands[room_world.sdf-brook]` | pass | 0.001 |  |
| `test_drone_takes_our_commands[wall_world.sdf-x3]` | pass | 0.002 |  |
| `test_drone_takes_our_commands[wall_world.sdf-brook]` | pass | 0.002 |  |
| `test_drone_publishes_the_odometry_we_read[outdoor_field.sdf]` | pass | 0.006 |  |
| `test_drone_publishes_the_odometry_we_read[room_world.sdf]` | pass | 0.003 |  |
| `test_drone_publishes_the_odometry_we_read[wall_world.sdf]` | pass | 0.002 |  |
| `test_drone_starts_on_the_ground[outdoor_field.sdf]` | pass | 0.004 |  |
| `test_drone_starts_on_the_ground[room_world.sdf]` | pass | 0.001 |  |
| `test_drone_starts_on_the_ground[wall_world.sdf]` | pass | 0.002 |  |
| `test_drone_fuel_model_is_pinned[outdoor_field.sdf]` | pass | 0.004 |  |
| `test_drone_fuel_model_is_pinned[room_world.sdf]` | pass | 0.001 |  |
| `test_drone_fuel_model_is_pinned[wall_world.sdf]` | pass | 0.002 |  |
| `test_models_it_uses_exist[outdoor_field.sdf]` | pass | 0.003 |  |
| `test_models_it_uses_exist[room_world.sdf]` | pass | 0.001 |  |
| `test_models_it_uses_exist[wall_world.sdf]` | pass | 0.001 |  |
| `test_drone_has_the_fpv_camera[outdoor_field.sdf]` | pass | 0.005 |  |
| `test_drone_has_the_fpv_camera[room_world.sdf]` | pass | 0.001 |  |
| `test_drone_has_the_fpv_camera[wall_world.sdf]` | pass | 0.002 |  |
| `test_every_model_has_its_files` | pass | 0.005 |  |
| `test_worlds_and_models_are_installed` | pass | 0.001 |  |
| `test_airframe_can_stand_in_for_the_x3[brook]` | pass | 0.002 |  |
| `test_controller_knows_its_motors[x3]` | pass | 0.001 |  |
| `test_controller_knows_its_motors[brook]` | pass | 0.002 |  |
| `test_airframe_responds_like_the_x3[name0]` | skipped | 0.000 | got empty parameter set ['name'], function test_airframe_responds_like_the_x3 at /home/dev/ros2_ws/src/drone_bringup/test/test_worlds.py:448 |
| `test_inav_knows_how_gazebo_follows[brook]` | pass | 0.004 |  |
| `test_inav_settings_are_the_drones[brook]` | pass | 0.002 |  |
| `test_inav_flies_fc_bridges_sticks_as_speeds[brook]` | pass | 0.009 |  |

### `drone_bringup` · `xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `package.xml` | pass | 0.000 |  |

### `drone_dashboard` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.221 |  |

### `drone_dashboard` · `test_mypy` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mypy` | pass | 5.935 |  |

### `drone_dashboard` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.041 |  |

### `drone_dashboard` · `test_view` (17)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_fc_state[st0-0.1-1-ARMED]` | pass | 0.001 |  |
| `test_fc_state[st1-0.1-1-READY]` | pass | 0.001 |  |
| `test_fc_state[st2-0.1-1-BLOCKED]` | pass | 0.001 |  |
| `test_fc_state[st3-2.5-1-NO DATA]` | pass | 0.001 |  |
| `test_fc_state[st4-0.1-1-NO DATA]` | pass | 0.001 |  |
| `test_fc_state[None-None-0-NO DATA]` | pass | 0.000 |  |
| `test_fc_state[st6-0.1-2-TWO FC_BRIDGES]` | pass | 0.000 |  |
| `test_link_needs_a_fresh_status` | pass | 0.000 |  |
| `test_cell_voltage` | pass | 0.001 |  |
| `test_battery_percent_prefers_inav_and_stays_in_range` | pass | 0.000 |  |
| `test_battery_state[3.9-True-OK]` | pass | 0.000 |  |
| `test_battery_state[3.45-True-LOW]` | pass | 0.000 |  |
| `test_battery_state[3.2-True-CRITICAL]` | pass | 0.000 |  |
| `test_battery_state[3.9-False-NO DATA]` | pass | 0.001 |  |
| `test_battery_state[nan-True-NO DATA]` | pass | 0.001 |  |
| `test_motor_bars_follow_the_outputs` | pass | 0.000 |  |
| `test_motor_colors` | pass | 0.000 |  |

### `drone_dashboard` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 0.624 |  |

### `drone_fc_bridge` · `test_inav_decode` (22)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `ApiVersion` | pass | 0.000 |  |
| `FcVariant` | pass | 0.000 |  |
| `FcVersion` | pass | 0.000 |  |
| `RangefinderFromCaptures` | pass | 0.000 |  |
| `RangefinderStates` | pass | 0.000 |  |
| `RcFromCaptures` | pass | 0.007 |  |
| `RcHandBuilt` | pass | 0.000 |  |
| `MotorsFromCapture` | pass | 0.000 |  |
| `MotorsHandBuilt` | pass | 0.000 |  |
| `BoxNamesFromCapture` | pass | 0.001 |  |
| `BoxNamesHandBuilt` | pass | 0.000 |  |
| `Attitude` | pass | 0.000 |  |
| `AttitudeLimits` | pass | 0.000 |  |
| `Status` | pass | 0.000 |  |
| `StatusInEveryCapture` | pass | 0.005 |  |
| `StatusHandBuilt` | pass | 0.000 |  |
| `OpticalFlow` | pass | 0.000 |  |
| `OpticalFlowHandBuilt` | pass | 0.000 |  |
| `Analog` | pass | 0.000 |  |
| `AnalogHandBuilt` | pass | 0.000 |  |
| `LocalPose` | pass | 0.000 |  |
| `LocalPoseHandBuilt` | pass | 0.000 |  |

### `drone_fc_bridge` · `test_inav_link` (14)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `PollsAndDecodes` | pass | 0.273 |  |
| `AsksForTheModeListUntilItHasOne` | pass | 1.607 |  |
| `SendsTheSticksEveryCycleWhileTheyAreFresh` | pass | 1.126 |  |
| `StopsSendingWhenTheSticksGoStale` | pass | 0.624 |  |
| `StopsSendingAtOnceOnNullopt` | pass | 0.453 |  |
| `NoSticksWhileTheLinkIsDown` | pass | 0.554 |  |
| `ModeOnFromTheStatusBit` | pass | 0.000 |  |
| `AltholdFromItsOwnBit` | pass | 0.000 |  |
| `SendsTheCycleAtOnce` | pass | 0.372 |  |
| `SurvivesDroppedRepliesAndRubbish` | pass | 1.673 |  |
| `ReconnectsWhenTheLinkGoesSilent` | pass | 0.924 |  |
| `ReconnectsWhenTheBridgeHangsUp` | pass | 0.303 |  |
| `StopsWhenTheFcIsNotInav` | pass | 0.254 |  |
| `StopIsPromptWithNothingListening` | pass | 0.103 |  |

### `drone_fc_bridge` · `test_inav_sticks` (10)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `ZeroIsCentred` | pass | 0.000 |  |
| `EachSign` | pass | 0.000 |  |
| `FullScaleIsFullStick` | pass | 0.000 |  |
| `FasterIsClampedToFullStick` | pass | 0.000 |  |
| `FullScaleComesFromTheConfig` | pass | 0.000 |  |
| `RoundsToTheNearestMicrosecond` | pass | 0.000 |  |
| `AlwaysInsideWhatTheBuilderTakes` | pass | 0.001 |  |
| `NonFiniteSetpointIsCentred` | pass | 0.000 |  |
| `RefusesABadConfig` | pass | 0.000 |  |
| `ThrottleGate` | pass | 0.000 |  |

### `drone_fc_bridge` · `test_msp` (24)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `StandardCheckValue` | pass | 0.000 |  |
| `MatchesCapturedFrames` | pass | 0.000 |  |
| `SameBytesAsPython` | pass | 0.000 |  |
| `OnlyReadCommands` | pass | 0.000 |  |
| `PayloadAndItsLimit` | pass | 0.000 |  |
| `SameBytesAsPython` | pass | 0.000 |  |
| `ExactlyFourChannelsInAetrOrder` | pass | 0.000 |  |
| `RefusesValuesOutsideTheStickRange` | pass | 0.000 |  |
| `EveryGoodFrameParses` | pass | 0.010 |  |
| `DamagedFramesAreNotReturned` | pass | 0.005 |  |
| `WholeFileAsOneStream` | pass | 0.022 |  |
| `RecoversFrameEmbeddedInDamagedOne` | pass | 0.007 |  |
| `SkipsGarbageBetweenFrames` | pass | 0.000 |  |
| `FrameSplitAtEveryPoint` | pass | 0.000 |  |
| `IgnoresRequestFrames` | pass | 0.000 |  |
| `ErrorFrame` | pass | 0.000 |  |
| `RejectsBadCrc` | pass | 0.000 |  |
| `OversizedSizeDoesNotStall` | pass | 0.000 |  |
| `LargestPayloadIsAccepted` | pass | 0.000 |  |
| `BufferStaysBoundedOnGarbage` | pass | 0.000 |  |
| `ResetDropsHalfFrame` | pass | 0.000 |  |
| `SkipPendingReleasesTheRepliesBehindIt` | pass | 0.001 |  |
| `DrainsABigBacklogInLinearTime` | pass | 0.078 |  |
| `FeedAfterPartialDrainKeepsOrder` | pass | 0.000 |  |

### `drone_fc_bridge` · `test_failsafes` (9)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_fresh_setpoint_is_forwarded` | pass | 1.815 |  |
| `test_horizontal_clamp_keeps_direction` | pass | 1.819 |  |
| `test_inf_is_rejected` | pass | 1.810 |  |
| `test_nan_is_rejected_and_times_out` | pass | 2.329 |  |
| `test_roll_and_pitch_rates_are_zeroed` | pass | 1.810 |  |
| `test_sim_enable_is_published` | pass | 2.301 |  |
| `test_timeout_sends_zero` | pass | 2.820 |  |
| `test_vertical_and_yaw_clamp` | pass | 2.819 |  |
| `test_zero_without_setpoints` | pass | 1.821 |  |

### `drone_fc_bridge` · `test_inav` (3)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_arm_is_refused` | pass | 0.001 |  |
| `test_nothing_reaches_the_sim` | pass | 0.000 |  |
| `test_status_says_inav_and_disarmed` | pass | 0.000 |  |

### `drone_fc_bridge` · `test_inav_rc` (10)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_a_no_setpoint_sends_idle_throttle` | pass | 1.000 |  |
| `test_b_each_axis_in_aetr_order_with_ros_signs` | pass | 4.150 |  |
| `test_c_clamped_to_the_speed_limits` | pass | 1.049 |  |
| `test_d_setpoint_timeout_idles_the_throttle` | pass | 2.001 |  |
| `test_e_hold_centres` | pass | 1.051 |  |
| `test_f_fc_rc_and_status_follow_the_override_switch` | pass | 2.099 |  |
| `test_g_only_reads_and_sticks` | pass | 0.000 |  |
| `test_h_no_althold_holds_the_throttle_at_idle` | pass | 3.149 |  |
| `test_i_throttle_without_althold_sends_it_raw` | pass | 2.051 |  |
| `test_j_short_status_gap_keeps_the_gate_open` | pass | 5.350 |  |

### `drone_fc_bridge` · `test_inav_state` (13)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_a_status_armed_and_link_ok` | pass | 0.000 |  |
| `test_b_attitude_in_ros_convention` | pass | 0.000 |  |
| `test_c_odom_position_north_west_up` | pass | 0.000 |  |
| `test_d_odom_velocity_in_the_body_frame` | pass | 0.000 |  |
| `test_e_range` | pass | 0.000 |  |
| `test_f_optical_flow_passes_through` | pass | 0.000 |  |
| `test_g_battery` | pass | 0.000 |  |
| `test_h_only_reads_were_asked` | pass | 0.000 |  |
| `test_i_rc_read_back_and_no_sticks_sent` | pass | 0.000 |  |
| `test_j_motors` | pass | 0.000 |  |
| `test_x_range_limits_as_in_the_sim` | pass | 2.548 |  |
| `test_y_no_rangefinder_bit_means_no_range` | pass | 1.500 |  |
| `test_z_silence_marks_the_link_down` | pass | 2.001 |  |

### `drone_fc_bridge` · `test_services` (4)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_disarm_and_rearm` | pass | 3.021 |  |
| `test_hold_sends_zero_despite_setpoints` | pass | 1.529 |  |
| `test_starts_armed` | pass | 0.000 |  |
| `test_status_reports_setpoint_age` | pass | 1.450 |  |

### `drone_fc_bridge` · `test_state` (7)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_body_velocity_rotated_by_heading` | pass | 1.523 |  |
| `test_height_and_orientation_from_sim` | pass | 0.412 |  |
| `test_position_is_integrated_not_copied` | pass | 1.516 |  |
| `test_range_level` | pass | 0.410 |  |
| `test_range_out_of_range_is_inf` | pass | 1.237 |  |
| `test_range_reads_longer_when_tilted` | pass | 0.407 |  |
| `test_velocity_passes_through` | pass | 0.607 |  |

### `drone_fc_bridge` · `test_watchdog` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_warns_when_the_stream_stops_and_when_it_is_back` | pass | 2.009 |  |

### `drone_mission` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.418 |  |

### `drone_mission` · `test_forward` (18)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_clear_way_never_stops` | pass | 0.001 |  |
| `test_far_things_do_not_stop` | pass | 0.001 |  |
| `test_stops_for_an_obstacle` | pass | 0.000 |  |
| `test_one_or_two_wrong_results_do_not_stop` | pass | 0.001 |  |
| `test_mostly_near_results_stop_even_if_never_three_in_a_row` | pass | 0.000 |  |
| `test_unknown_between_near_results_does_not_hide_the_obstacle` | pass | 0.001 |  |
| `test_obstacle_counts_from_the_start` | pass | 0.000 |  |
| `test_unknown_at_the_start_is_excused` | pass | 0.000 |  |
| `test_unknown_from_start_to_end_stops` | pass | 0.000 |  |
| `test_going_blind_in_flight_stops` | pass | 0.001 |  |
| `test_silence_stops_too` | pass | 0.000 |  |
| `test_nothing_happens_before_the_start` | pass | 0.000 |  |
| `test_results_from_before_the_start_do_not_count` | pass | 0.000 |  |
| `test_remembers_the_wall_when_the_camera_goes_blind` | pass | 0.001 |  |
| `test_remembers_the_wall_when_near_readings_are_wrong` | pass | 0.001 |  |
| `test_a_few_wrong_results_do_not_make_a_memory` | pass | 0.001 |  |
| `test_something_that_goes_away_is_forgotten` | pass | 0.001 |  |
| `test_memory_is_cleared_at_the_start` | pass | 0.001 |  |

### `drone_mission` · `test_logic` (46)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_starts_grounded_and_silent` | pass | 0.001 |  |
| `test_takeoff_hold_land` | pass | 0.002 |  |
| `test_takeoff_to_a_given_height` | pass | 0.001 |  |
| `test_takeoff_refused_without_range` | pass | 0.001 |  |
| `test_takeoff_refused_above_range_max` | pass | 0.001 |  |
| `test_takeoff_refused_in_the_air` | pass | 0.001 |  |
| `test_takeoff_timeout_lands` | pass | 0.002 |  |
| `test_cancel_takeoff_holds_where_it_is` | pass | 0.001 |  |
| `test_goto_forward` | pass | 0.001 |  |
| `test_goto_is_relative_to_heading` | pass | 0.002 |  |
| `test_goto_square_comes_back` | pass | 0.004 |  |
| `test_goto_refused_on_the_ground_and_during_takeoff` | pass | 0.001 |  |
| `test_goto_refused_without_odometry` | pass | 0.001 |  |
| `test_goto_aborts_when_odometry_stops` | pass | 0.001 |  |
| `test_goto_timeout` | pass | 0.002 |  |
| `test_cancel_goto_holds` | pass | 0.001 |  |
| `test_land_preempts_goto` | pass | 0.002 |  |
| `test_land_cannot_be_cancelled` | pass | 0.001 |  |
| `test_land_refused_on_the_ground` | pass | 0.001 |  |
| `test_hold_corrects_sag` | pass | 0.003 |  |
| `test_tilt_correction` | pass | 0.000 |  |
| `test_minus_inf_is_the_ground` | pass | 0.000 |  |
| `test_range_lost_hovers_then_resumes_hold` | pass | 0.002 |  |
| `test_range_lost_aborts_goto` | pass | 0.001 |  |
| `test_range_lost_too_long_lands_blind` | pass | 0.002 |  |
| `test_land_goal_during_autonomous_landing` | pass | 0.002 |  |
| `test_goto_feedback` | pass | 0.001 |  |
| `test_takeoff_refused_until_range_is_steady` | pass | 0.001 |  |
| `test_range_gap_restarts_the_steady_time` | pass | 0.001 |  |
| `test_range_lost_on_the_ground_during_takeoff_stays_grounded` | pass | 0.001 |  |
| `test_range_lost_mid_takeoff_holds_the_height_reached` | pass | 0.001 |  |
| `test_override_aborts_the_goal_and_goes_quiet` | pass | 0.001 |  |
| `test_goals_refused_while_overridden` | pass | 0.001 |  |
| `test_control_back_in_the_air_holds_where_it_is` | pass | 0.002 |  |
| `test_control_back_on_the_ground_stays_grounded` | pass | 0.002 |  |
| `test_override_during_land_aborts_it` | pass | 0.002 |  |
| `test_repeated_control_messages_change_nothing` | pass | 0.001 |  |
| `test_takeoff_refused_until_armed` | pass | 0.001 |  |
| `test_takeoff_refused_before_any_status` | pass | 0.001 |  |
| `test_without_radio_arming_takeoff_needs_no_arm` | pass | 0.001 |  |
| `test_stale_disarmed_status_does_not_abort_takeoff` | pass | 0.001 |  |
| `test_disarm_in_the_air_aborts_and_goes_quiet` | pass | 0.001 |  |
| `test_disarm_while_overridden_is_not_forgotten` | pass | 0.002 |  |
| `test_disarm_on_the_ground_changes_nothing` | pass | 0.001 |  |
| `test_planned_target_of_each_goal` | pass | 0.002 |  |
| `test_plan_chains_the_commanded_moves` | pass | 0.006 |  |

### `drone_mission` · `test_mypy` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mypy` | pass | 6.306 |  |

### `drone_mission` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.119 |  |

### `drone_mission` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 0.400 |  |

### `drone_monitoring` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.215 |  |

### `drone_monitoring` · `test_metrics` (9)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_nothing_received_means_no_values` | pass | 0.001 |  |
| `test_status_values` | pass | 0.053 |  |
| `test_no_age_yet_is_no_sample` | pass | 0.001 |  |
| `test_quiet_topic_drops_its_values_but_keeps_its_counter` | pass | 0.000 |  |
| `test_range_out_of_limits_is_no_sample` | pass | 0.000 |  |
| `test_battery` | pass | 0.001 |  |
| `test_active_source_switches` | pass | 0.000 |  |
| `test_counts_messages_per_topic` | pass | 0.001 |  |
| `test_every_metric_the_dashboard_queries_exists` | skipped | 0.001 | /home/monitoring/grafana/dashboards/drone.json not here (the dev container mounts only project/) |

### `drone_monitoring` · `test_mypy` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mypy` | pass | 6.261 |  |

### `drone_monitoring` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.036 |  |

### `drone_monitoring` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 0.310 |  |

### `drone_perception` · `test_copyright` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_copyright` | skipped | 0.000 | No copyright header has been placed in the generated source file. |

### `drone_perception` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.202 |  |

### `drone_perception` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.028 |  |

### `drone_safety` · `test_arbiter` (9)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_nothing_active_at_start` | pass | 0.000 |  |
| `test_single_source_is_forwarded` | pass | 0.000 |  |
| `test_radio_takes_over_from_mission` | pass | 0.000 |  |
| `test_manual_beats_mission_but_not_radio` | pass | 0.000 |  |
| `test_control_returns_when_the_radio_goes_quiet` | pass | 0.000 |  |
| `test_everything_quiet_is_none` | pass | 0.000 |  |
| `test_unknown_source_is_never_forwarded` | pass | 0.000 |  |
| `test_update_reports_changes_once` | pass | 0.000 |  |
| `test_time_going_backwards_is_not_fresh` | pass | 0.000 |  |

### `drone_safety` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.160 |  |

### `drone_safety` · `test_mypy` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mypy` | pass | 6.483 |  |

### `drone_safety` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.030 |  |

### `drone_safety` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 0.700 |  |

### `drone_sim` · `test_checks` (6)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mean_std` | pass | 0.001 |  |
| `test_perfect_flow_has_no_error` | pass | 0.000 |  |
| `test_flow_reading_low_gives_negative_error` | pass | 0.000 |  |
| `test_unusable_flow_is_skipped` | pass | 0.000 |  |
| `test_drift_compares_movement_not_positions` | pass | 0.000 |  |
| `test_drift_keeps_the_largest_error` | pass | 0.000 |  |

### `drone_sim` · `test_depth` (12)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_floor_straight_down_the_bottom_row` | pass | 0.003 |  |
| `test_no_floor_above_the_horizon` | pass | 0.001 |  |
| `test_higher_drone_sees_the_floor_further_away` | pass | 0.001 |  |
| `test_fit_recovers_scale_and_offset` | pass | 0.012 |  |
| `test_fit_refuses_too_few_pixels` | pass | 0.005 |  |
| `test_metres_round_trip` | pass | 1.118 |  |
| `test_ahead_finds_a_wall_in_the_centre` | pass | 0.004 |  |
| `test_ahead_ignores_a_few_odd_pixels` | pass | 0.003 |  |
| `test_distance_ahead_scales_from_the_floor` | pass | 0.009 |  |
| `test_no_answer_on_the_ground_until_a_scale_was_found` | pass | 0.005 |  |
| `test_keeps_the_last_scale_when_landing` | pass | 0.014 |  |
| `test_real_model_runs_on_a_camera_sized_image` | skipped | 0.000 | model file not downloaded |

### `drone_sim` · `test_estimator` (11)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_forward_flow_gives_forward_velocity` | pass | 0.001 |  |
| `test_left_flow_gives_left_velocity` | pass | 0.000 |  |
| `test_rotation_in_place_gives_no_velocity` | pass | 0.000 |  |
| `test_yaw_turns_body_forward_into_world_left` | pass | 0.000 |  |
| `test_integrates_position` | pass | 0.001 |  |
| `test_height_corrects_for_tilt` | pass | 0.001 |  |
| `test_too_close_reads_as_ground` | pass | 0.000 |  |
| `test_out_of_range_keeps_last_height` | pass | 0.000 |  |
| `test_lost_flow_holds_briefly_then_stops` | pass | 0.000 |  |
| `test_vertical_speed_follows_a_climb` | pass | 0.002 |  |
| `test_vertical_speed_stays_calm_in_noisy_hover` | pass | 0.006 |  |

### `drone_sim` · `test_fc_telemetry` (12)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_motor_outputs_in_inavs_order` | pass | 0.000 |  |
| `test_rotor_speeds_by_joint_name_scaled_back` | pass | 0.000 |  |
| `test_motor_us[0.0-1000]` | pass | 0.001 |  |
| `test_motor_us[400.0-1500]` | pass | 0.000 |  |
| `test_motor_us[800.0-2000]` | pass | 0.000 |  |
| `test_motor_us[900.0-2000]` | pass | 0.000 |  |
| `test_motor_us[-400.0-1500]` | pass | 0.000 |  |
| `test_ocv_covers_full_to_empty` | pass | 0.000 |  |
| `test_battery_drains_faster_with_the_motors` | pass | 0.004 |  |
| `test_battery_ignores_clock_jumps` | pass | 0.000 |  |
| `test_rc_channels_in_inavs_units_and_order` | pass | 0.000 |  |
| `test_rc_missing_axes` | pass | 0.000 |  |

### `drone_sim` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.705 |  |

### `drone_sim` · `test_floor_map` (12)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_default_surface_outside_every_area` | pass | 0.001 |  |
| `test_inside_an_area` | pass | 0.001 |  |
| `test_later_area_wins_where_they_overlap` | pass | 0.001 |  |
| `test_edges_count_as_inside` | pass | 0.001 |  |
| `test_unknown_surface_is_an_error` | pass | 0.001 |  |
| `test_the_room_map_loads` | pass | 0.016 |  |
| `test_the_floor_has_no_height` | pass | 0.001 |  |
| `test_a_table_top_has_its_height` | pass | 0.001 |  |
| `test_an_area_without_height_lies_on_the_floor` | pass | 0.001 |  |
| `test_the_later_area_also_wins_for_height` | pass | 0.001 |  |
| `test_a_negative_height_is_an_error` | pass | 0.001 |  |
| `test_the_room_tables_are_where_the_sensor_test_crosses` | pass | 0.010 |  |

### `drone_sim` · `test_flow_model` (13)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_hover_gives_no_flow` | pass | 0.000 |  |
| `test_forward_gives_negative_flow_y` | pass | 0.000 |  |
| `test_left_gives_positive_flow_x` | pass | 0.000 |  |
| `test_rotation_in_place_equals_body_rate` | pass | 0.000 |  |
| `test_tilt_lengthens_the_distance` | pass | 0.000 |  |
| `test_unusable_geometry_gives_none` | pass | 0.000 |  |
| `test_whole_degrees_truncate_toward_zero` | pass | 0.000 |  |
| `test_measure_passes_ideal_flow_when_clean` | pass | 0.000 |  |
| `test_measure_too_low_has_no_quality` | pass | 0.000 |  |
| `test_measure_too_fast_has_no_quality` | pass | 0.000 |  |
| `test_noise_has_the_requested_spread` | pass | 0.005 |  |
| `test_surface_quality_is_reported` | pass | 0.000 |  |
| `test_plain_surface_gives_no_flow` | pass | 0.000 |  |

### `drone_sim` · `test_inav_model` (25)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_the_diff_gives_the_drones_settings_and_modes` | pass | 0.000 |  |
| `test_a_diff_without_althold_is_refused` | pass | 0.001 |  |
| `test_sticks_are_fc_bridges` | pass | 0.000 |  |
| `test_expo_is_inavs` | pass | 0.000 |  |
| `test_a_stick_is_a_speed_in_cruise` | pass | 0.000 |  |
| `test_small_speeds_are_lost_in_the_deadband` | pass | 0.000 |  |
| `test_centred_throttle_is_not_inavs_hold_point` | pass | 0.000 |  |
| `test_thr_mid_44_puts_the_hold_point_at_centred` | pass | 0.000 |  |
| `test_in_surface_mode_the_throttle_is_a_height` | pass | 0.000 |  |
| `test_holding_a_stick_flies_its_speed` | pass | 0.037 |  |
| `test_letting_go_glides_on_then_holds` | pass | 0.077 |  |
| `test_without_poshold_a_stick_is_a_tilt_and_nothing_stops_it` | pass | 0.018 |  |
| `test_in_atti_only_centred_sticks_hold` | pass | 0.045 |  |
| `test_it_never_asks_for_more_than_inavs_limits` | pass | 0.016 |  |
| `test_forward_is_where_the_drone_faces` | pass | 0.056 |  |
| `test_climbs_at_the_stick_rate` | pass | 0.009 |  |
| `test_with_thr_mid_50_small_climbs_are_lost_but_not_small_descents` | pass | 0.035 |  |
| `test_with_thr_mid_44_small_climbs_and_descents_are_lost_alike` | pass | 0.048 |  |
| `test_holds_the_height_from_the_start` | pass | 0.021 |  |
| `test_surface_mode_goes_to_the_sticks_height` | pass | 0.055 |  |
| `test_rests_on_the_ground` | pass | 0.012 |  |
| `test_yaw_stick_is_a_turn_rate` | pass | 0.016 |  |
| `test_todays_yaw_settings_turn_too_fast_or_not_at_all` | pass | 0.011 |  |
| `test_heading_hold_brings_it_back` | pass | 0.020 |  |
| `test_response_command_runs` | pass | 0.026 |  |

### `drone_sim` · `test_inav_sim` (12)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_rotations` | pass | 0.001 |  |
| `test_timeout_from_fc_bridges_status` | pass | 0.000 |  |
| `test_sticks_are_fc_bridges_and_the_timeout_is_throttle_1000` | pass | 0.000 |  |
| `test_nothing_until_it_knows_where_the_drone_and_the_ground_are` | pass | 0.001 |  |
| `test_disarmed_it_sends_zero_and_waits_where_the_drone_is` | pass | 0.001 |  |
| `test_climbs_from_the_ground_and_holds` | pass | 0.029 |  |
| `test_gazebo_follows_inavs_glide_and_stop` | pass | 0.044 |  |
| `test_forward_is_where_the_drone_faces` | pass | 0.012 |  |
| `test_turns_with_inav` | pass | 0.021 |  |
| `test_without_setpoints_it_comes_down_to_the_ground` | pass | 0.035 |  |
| `test_rests_on_a_table_too` | pass | 0.011 |  |
| `test_inav_goes_where_the_drone_is_when_gazebo_is_blocked` | pass | 0.035 |  |

### `drone_sim` · `test_link` (6)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_one_message_per_cycle` | pass | 0.001 |  |
| `test_messages_arrive_late` | pass | 0.000 |  |
| `test_jitter_keeps_the_order_and_its_bounds` | pass | 0.001 |  |
| `test_time_going_back_starts_over` | pass | 0.000 |  |
| `test_new_settings_apply_to_the_next_message` | pass | 0.000 |  |
| `test_impossible_settings_are_refused` | pass | 0.000 |  |

### `drone_sim` · `test_mypy` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mypy` | pass | 6.203 |  |

### `drone_sim` · `test_path_viz` (7)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_trail_skips_points_closer_than_a_step` | pass | 0.000 |  |
| `test_trail_keeps_the_newest_points` | pass | 0.000 |  |
| `test_estimate_waits_for_the_truth` | pass | 0.000 |  |
| `test_estimate_starts_where_the_truth_starts` | pass | 0.000 |  |
| `test_shift_is_set_once` | pass | 0.000 |  |
| `test_planned_line_joins_the_targets` | pass | 0.000 |  |
| `test_target_waits_for_the_line_up` | pass | 0.000 |  |

### `drone_sim` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.308 |  |

### `drone_sim` · `test_person_walk` (8)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_wrap` | pass | 0.000 |  |
| `test_turns_in_place_when_facing_away` | pass | 0.000 |  |
| `test_walks_to_a_point_behind_it` | pass | 0.001 |  |
| `test_mission_waits_and_faces` | pass | 0.001 |  |
| `test_loop_starts_again` | pass | 0.001 |  |
| `test_blocked_by_a_wall` | pass | 0.001 |  |
| `test_stop` | pass | 0.000 |  |
| `test_load_missions` | pass | 0.000 |  |

### `drone_sim` · `test_sweep` (25)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_close_wall_is_an_obstacle[0.7]` | pass | 0.982 |  |
| `test_close_wall_is_an_obstacle[1.0]` | pass | 0.910 |  |
| `test_close_wall_is_an_obstacle[1.4]` | pass | 0.904 |  |
| `test_plain_pillar_is_found_by_its_edges[0.7]` | pass | 0.936 |  |
| `test_plain_pillar_is_found_by_its_edges[1.0]` | pass | 0.912 |  |
| `test_plain_pillar_is_found_by_its_edges[1.3]` | pass | 0.913 |  |
| `test_wall_further_than_the_warning_is_clear_with_a_distance` | pass | 0.824 |  |
| `test_far_scene_is_clear` | pass | 0.718 |  |
| `test_blank_wall_is_unknown_never_clear` | pass | 0.779 |  |
| `test_nothing_visible_is_unknown_never_clear` | pass | 0.685 |  |
| `test_hovering_is_unknown` | pass | 0.313 |  |
| `test_unknown_distance_is_nan` | pass | 0.094 |  |
| `test_tilting_while_flying_forward` | pass | 0.947 |  |
| `test_turning_while_flying_forward` | pass | 0.946 |  |
| `test_low_over_the_floor_is_unknown` | pass | 0.321 |  |
| `test_odometry_jump_starts_over` | pass | 0.915 |  |
| `test_odometry_between_two_messages` | pass | 0.000 |  |
| `test_no_pose_outside_the_odometry_or_across_a_gap` | pass | 0.000 |  |
| `test_opposite_quaternions_are_the_same_attitude` | pass | 0.000 |  |
| `test_restarted_sim_forgets_old_odometry` | pass | 0.000 |  |
| `test_corridor_box_is_around_the_flight_direction` | pass | 0.001 |  |
| `test_climbing_is_not_flying_forward` | pass | 0.318 |  |
| `test_height_noise_is_smoothed` | pass | 0.001 |  |
| `test_blank_wall_with_a_visible_outline_is_an_obstacle` | pass | 0.949 |  |
| `test_blank_sky_above_far_things_is_no_obstacle` | pass | 0.827 |  |

### `drone_sim` · `test_ttc` (8)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_growth_of_a_known_flow_field` | pass | 0.001 |  |
| `test_approaching_a_wall` | pass | 0.142 |  |
| `test_closer_wall_gives_shorter_time` | pass | 0.274 |  |
| `test_hovering_is_never` | pass | 0.140 |  |
| `test_backing_away_is_never` | pass | 0.144 |  |
| `test_sideways_drift_is_not_an_obstacle` | pass | 0.140 |  |
| `test_plain_wall_gives_no_answer` | pass | 0.005 |  |
| `test_first_frame_gives_no_answer` | pass | 0.001 |  |

### `drone_sim` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 0.686 |  |

### `drone_teleop` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.277 |  |

### `drone_teleop` · `test_mypy` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mypy` | pass | 5.997 |  |

### `drone_teleop` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.044 |  |

### `drone_teleop` · `test_radio_teleop` (24)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_switch_off_publishes_nothing` | pass | 0.114 |  |
| `test_engage_after_hold` | pass | 0.069 |  |
| `test_no_engage_before_hold` | pass | 0.014 |  |
| `test_bounce_while_arming_does_not_engage` | pass | 0.013 |  |
| `test_engages_once_bounce_settles` | pass | 0.013 |  |
| `test_off_is_immediate` | pass | 0.015 |  |
| `test_bounce_while_disarming_does_not_reengage` | pass | 0.014 |  |
| `test_engage_refused_with_throttle_off_centre` | pass | 0.014 |  |
| `test_throttle_moves_freely_once_engaged` | pass | 0.014 |  |
| `test_sticks_scaled_to_limits` | pass | 0.016 |  |
| `test_deadband_gives_zero` | pass | 0.014 |  |
| `test_reengage_needs_throttle_centred_again` | pass | 0.017 |  |
| `test_switch_at_threshold_is_off` | pass | 0.012 |  |
| `test_missing_arm_axis_is_off` | pass | 0.015 |  |
| `test_arm_switch_arms_the_fc_once` | pass | 0.016 |  |
| `test_arm_switch_off_disarms_even_in_flight` | pass | 0.019 |  |
| `test_arm_switch_on_at_start_must_be_cycled` | pass | 0.017 |  |
| `test_arming_refused_with_throttle_off_centre` | pass | 0.020 |  |
| `test_arm_alone_does_not_take_over` | pass | 0.018 |  |
| `test_takeover_alone_does_nothing` | pass | 0.018 |  |
| `test_takeover_with_arm_on_engages_after_hold` | pass | 0.018 |  |
| `test_takeover_off_releases_at_once` | pass | 0.019 |  |
| `test_arm_off_releases_even_with_takeover_on` | pass | 0.019 |  |
| `test_missing_takeover_axis_is_off` | pass | 0.016 |  |

### `drone_teleop` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 0.253 |  |

### `telemetry` · `test_capture_copies` (2)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_recordings_are_where_this_test_looks` | pass | 0.001 |  |
| `test_copies_in_ros2_match_the_recordings` | pass | 0.005 |  |

### `telemetry` · `test_captures` (47)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_recording_header[flat_still]` | pass | 0.001 |  |
| `test_recording_header[tilted]` | pass | 0.001 |  |
| `test_recording_header[radio_off]` | pass | 0.001 |  |
| `test_recording_header[flow_moving]` | pass | 0.001 |  |
| `test_timeouts_have_no_frame[flat_still]` | pass | 0.001 |  |
| `test_timeouts_have_no_frame[tilted]` | pass | 0.001 |  |
| `test_timeouts_have_no_frame[radio_off]` | pass | 0.001 |  |
| `test_timeouts_have_no_frame[flow_moving]` | pass | 0.001 |  |
| `test_every_good_reply_is_whole_with_a_valid_crc[flat_still]` | pass | 0.005 |  |
| `test_every_good_reply_is_whole_with_a_valid_crc[tilted]` | pass | 0.005 |  |
| `test_every_good_reply_is_whole_with_a_valid_crc[radio_off]` | pass | 0.005 |  |
| `test_every_good_reply_is_whole_with_a_valid_crc[flow_moving]` | pass | 0.005 |  |
| `test_parser_reads_every_good_reply[flat_still]` | pass | 0.006 |  |
| `test_parser_reads_every_good_reply[tilted]` | pass | 0.005 |  |
| `test_parser_reads_every_good_reply[radio_off]` | pass | 0.005 |  |
| `test_parser_reads_every_good_reply[flow_moving]` | pass | 0.005 |  |
| `test_parser_rejects_every_damaged_reply[flat_still]` | pass | 0.002 |  |
| `test_parser_rejects_every_damaged_reply[tilted]` | pass | 0.001 |  |
| `test_parser_rejects_every_damaged_reply[radio_off]` | pass | 0.001 |  |
| `test_parser_rejects_every_damaged_reply[flow_moving]` | pass | 0.001 |  |
| `test_every_good_reply_decodes_fully[flat_still]` | pass | 0.002 |  |
| `test_every_good_reply_decodes_fully[tilted]` | pass | 0.001 |  |
| `test_every_good_reply_decodes_fully[radio_off]` | pass | 0.002 |  |
| `test_every_good_reply_decodes_fully[flow_moving]` | pass | 0.002 |  |
| `test_flat_still_is_level` | pass | 0.002 |  |
| `test_tilted_rolls_about_46_degrees[tilted]` | pass | 0.004 |  |
| `test_radio_off_is_failsafe[radio_off]` | pass | 0.003 |  |
| `test_flow_moving_sees_motion` | pass | 0.001 |  |
| `test_still_states_have_little_flow[flat_still]` | pass | 0.001 |  |
| `test_still_states_have_little_flow[tilted]` | pass | 0.001 |  |
| `test_still_states_have_little_flow[radio_off]` | pass | 0.001 |  |
| `test_identity[flat_still]` | pass | 0.003 |  |
| `test_identity[tilted]` | pass | 0.003 |  |
| `test_identity[radio_off]` | pass | 0.003 |  |
| `test_identity[flow_moving]` | pass | 0.003 |  |
| `test_mode_names[flat_still]` | pass | 0.001 |  |
| `test_mode_names[tilted]` | pass | 0.001 |  |
| `test_mode_names[radio_off]` | pass | 0.001 |  |
| `test_mode_names[flow_moving]` | pass | 0.001 |  |
| `test_disarmed_on_the_bench_without_a_rangefinder[flat_still]` | pass | 0.003 |  |
| `test_disarmed_on_the_bench_without_a_rangefinder[tilted]` | pass | 0.003 |  |
| `test_disarmed_on_the_bench_without_a_rangefinder[radio_off]` | pass | 0.003 |  |
| `test_disarmed_on_the_bench_without_a_rangefinder[flow_moving]` | pass | 0.003 |  |
| `test_battery[flat_still]` | pass | 0.001 |  |
| `test_battery[tilted]` | pass | 0.001 |  |
| `test_battery[radio_off]` | pass | 0.001 |  |
| `test_battery[flow_moving]` | pass | 0.001 |  |

### `telemetry` · `test_decoders` (59)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_attitude_tenths_of_a_degree` | pass | 0.000 |  |
| `test_altitude_cm_to_m` | pass | 0.000 |  |
| `test_raw_imu_axis_order` | pass | 0.000 |  |
| `test_opflow_signed_rates` | pass | 0.000 |  |
| `test_msp_analog_scaling` | pass | 0.000 |  |
| `test_inav_analog_scaling_and_flags` | pass | 0.000 |  |
| `test_every_battery_state[0-ok]` | pass | 0.000 |  |
| `test_every_battery_state[1-warning]` | pass | 0.000 |  |
| `test_every_battery_state[2-critical]` | pass | 0.000 |  |
| `test_every_battery_state[3-not_present]` | pass | 0.000 |  |
| `test_rangefinder_cm_to_m` | pass | 0.000 |  |
| `test_rangefinder_minus_one_is_out_of_range` | pass | 0.000 |  |
| `test_raw_gps_degrees_and_optional_hdop` | pass | 0.000 |  |
| `test_comp_gps` | pass | 0.000 |  |
| `test_u16_list_ignores_a_trailing_odd_byte` | pass | 0.000 |  |
| `test_text_strips_padding` | pass | 0.000 |  |
| `test_box_names_split` | pass | 0.000 |  |
| `test_sensor_bits` | pass | 0.000 |  |
| `test_armed_bit_is_not_a_blocker` | pass | 0.000 |  |
| `test_arming_blockers_named_in_bit_order` | pass | 0.000 |  |
| `test_flight_modes_from_names` | pass | 0.000 |  |
| `test_flight_mode_without_a_name` | pass | 0.000 |  |
| `test_inav_status_fields` | pass | 0.000 |  |
| `test_inav_status_without_mixer_profile` | pass | 0.000 |  |
| `test_status_and_status_ex` | pass | 0.000 |  |
| `test_identity` | pass | 0.000 |  |
| `test_drone_mode_names` | pass | 0.000 |  |
| `test_real_attitude[24583e006c000600f7ffc0ff300089--0.9--6.4-48]` | pass | 0.000 |  |
| `test_real_attitude[24583e006c000600d20188ff650184-46.6--12.0-357]` | pass | 0.000 |  |
| `test_real_attitude[24583e006c000600ddffbfff01001d--3.5--6.5-1]` | pass | 0.000 |  |
| `test_real_imu_agrees_with_the_tilt` | pass | 0.000 |  |
| `test_real_status_flat` | pass | 0.000 |  |
| `test_real_status_tilted_is_not_level` | pass | 0.000 |  |
| `test_real_battery` | pass | 0.000 |  |
| `test_real_optical_flow_while_moving` | pass | 0.000 |  |
| `test_only_real_arming_blockers_are_listed` | pass | 0.000 |  |
| `test_rangefinder_zero_is_not_a_distance` | pass | 0.000 |  |
| `test_inav_analog_negative_power_and_drawn` | pass | 0.000 |  |
| `test_real_rc_and_motors` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[attitude]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[altitude]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[imu_raw]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[rc_channels]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[motors]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[inav_status]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[inav_analog]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[opflow]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[rangefinder]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[local_pose]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[nav_status]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[link_stats]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[api_version]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[fc_variant]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[fc_version]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[board_info]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[craft_name]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[mode_names]` | pass | 0.000 |  |
| `test_command_numbers` | pass | 0.000 |  |
| `test_raw_payload_is_hex_in_json_and_decimal_on_screen` | pass | 0.000 |  |

### `telemetry` · `test_msp_bench` (15)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_raw_imu_matches_reference` | pass | 0.004 |  |
| `test_attitude_matches_reference` | pass | 0.004 |  |
| `test_altitude_matches_reference` | pass | 0.004 |  |
| `test_analog_matches_reference` | pass | 0.004 |  |
| `test_status_and_arming_match_reference` | pass | 0.004 |  |
| `test_rangefinder_matches_reference` | pass | 0.004 |  |
| `test_local_pose_matches_reference` | pass | 0.004 |  |
| `test_rc_matches_reference` | pass | 0.004 |  |
| `test_frame_round_trip_and_crc` | pass | 0.000 |  |
| `test_error_reply_is_flagged` | pass | 0.000 |  |
| `test_bench_run_writes_csv` | pass | 2.848 |  |
| `test_logbook_run_keeps_the_wifi_rtt_columns` | pass | 0.253 |  |
| `test_capture_replays_like_the_real_recordings` | pass | 0.225 |  |
| `test_capture_refreshes_copies_with_the_same_name` | pass | 0.002 |  |
| `test_busy_serial_port_is_detected` | pass | 0.055 |  |

### `telemetry` · `test_msp_frame` (32)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_crc_standard_check_value` | pass | 0.000 |  |
| `test_crc_of_nothing_is_zero` | pass | 0.000 |  |
| `test_crc_matches_real_drone_frames[24583e0001000300000205a6]` | pass | 0.000 |  |
| `test_crc_matches_real_drone_frames[24583e0002000400494e415694]` | pass | 0.000 |  |
| `test_crc_matches_real_drone_frames[24583e006c000600f7ffc0ff300089]` | pass | 0.000 |  |
| `test_crc_matches_real_drone_frames[24583e0000201600ff013200a3000d00000002041000000200000000000007]` | pass | 0.000 |  |
| `test_crc_matches_real_drone_frames[24583e00022018004050063e00e90300000c000000cf0000000000000052000072]` | pass | 0.000 |  |
| `test_crc_matches_real_drone_frames[24583e00012009005c2e00090000000000c3]` | pass | 0.000 |  |
| `test_crc_detects_a_single_flipped_bit` | pass | 0.001 |  |
| `test_request_frame_layout` | pass | 0.000 |  |
| `test_request_frame_with_payload` | pass | 0.000 |  |
| `test_v2_command_ids_are_two_bytes_little_endian[1-1-0]` | pass | 0.000 |  |
| `test_v2_command_ids_are_two_bytes_little_endian[8192-0-32]` | pass | 0.000 |  |
| `test_v2_command_ids_are_two_bytes_little_endian[8193-1-32]` | pass | 0.000 |  |
| `test_v2_command_ids_are_two_bytes_little_endian[8736-32-34]` | pass | 0.000 |  |
| `test_request_matches_the_reply_header` | pass | 0.000 |  |
| `test_parses_a_real_reply` | pass | 0.000 |  |
| `test_back_to_back_replies_come_out_in_order` | pass | 0.000 |  |
| `test_garbage_before_a_frame_is_skipped` | pass | 0.000 |  |
| `test_bad_crc_is_dropped_and_the_next_frame_still_parses` | pass | 0.000 |  |
| `test_error_reply_is_reported_not_ok` | pass | 0.000 |  |
| `test_own_request_echoed_back_is_ignored` | pass | 0.000 |  |
| `test_impossible_size_is_skipped` | pass | 0.000 |  |
| `test_incomplete_frame_waits_for_the_rest` | pass | 0.000 |  |
| `test_marker_split_across_two_reads` | pass | 0.000 |  |
| `test_valid_reply_inside_a_corrupt_one_is_recovered` | pass | 0.000 |  |
| `test_request_sends_the_frame_and_returns_the_payload` | pass | 0.000 |  |
| `test_reply_split_over_several_reads` | pass | 0.000 |  |
| `test_stale_reply_to_another_command_is_skipped` | pass | 0.000 |  |
| `test_error_reply_returns_not_ok` | pass | 0.000 |  |
| `test_no_reply_times_out` | pass | 0.201 |  |
| `test_closed_connection_raises` | pass | 0.000 |  |

### `telemetry` · `test_mtf_still` (7)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_rangefinder_noise_bias_and_new_readings` | pass | 0.000 |  |
| `test_no_distance_at_all` | pass | 0.000 |  |
| `test_flow_all_zero_only_bounds_the_noise` | pass | 0.000 |  |
| `test_flow_spread_in_rad_s` | pass | 0.000 |  |
| `test_uncertainty_shrinks_with_readings` | pass | 0.000 |  |
| `test_needs_height_and_surface` | pass | 0.001 |  |
| `test_run_against_the_fake_fc_is_kept_and_summarised` | pass | 4.242 |  |

## Warnings in the output

Lines mentioning a warning (node log lines at WARN level left out: those are the behaviour under test):

```text
../project/telemetry/tests/test_decoders.py::test_every_battery_state[1-warning] PASSED [ 35%]
Warning: This process (pid=2455) is multi-threaded, use of fork() may lead to deadlocks in the child.
Warning: This process (pid=2581) is multi-threaded, use of fork() may lead to deadlocks in the child.
```

## Console summary lines

Packages are tested in parallel, so these lines interleave.

```text
Finished <<< drone_interfaces [0.67s]
========================= 2 passed, 1 skipped in 0.34s =========================
Finished <<< drone_perception [1.17s]
============================== 13 passed in 7.52s ==============================
============================== 21 passed in 6.98s ==============================
======================= 28 passed, 16 warnings in 7.71s ========================
======================== 12 passed, 1 skipped in 7.29s =========================
============================== 68 passed in 7.62s ==============================
Finished <<< drone_safety [10.0s]
Finished <<< drone_dashboard [9.39s]
Finished <<< drone_teleop [10.6s]
Finished <<< drone_mission [10.2s]
Finished <<< drone_monitoring [10.2s]
================= 160 passed, 1 skipped, 16 warnings in 26.20s =================
Finished <<< drone_sim [28.9s]
100% tests passed, 0 tests failed out of 11
89% tests passed, 1 tests failed out of 9
Summary: 10 packages finished [3min 41s]
Summary: 521 tests, 1 error, 1 failure, 4 skipped
```

Full output: `console.log.gz` (`zcat console.log.gz | less`). Every test case, with any failure message: `results.json`.
