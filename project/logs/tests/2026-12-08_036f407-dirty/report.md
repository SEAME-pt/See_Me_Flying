# Test run 2026-12-08_036f407-dirty: PASSED

- **When:** 2026-12-08T16:51:49+00:00, on albertoPC
- **Code:** `036f407` on `feature/yolo11n`: Merge pull request #300 from SEAME-pt/sim_link
- **Uncommitted code changes were part of this run** (1 file(s)), so the commit alone does not say what ran: `project/ros2/src/drone_bringup/launch/perception.launch.py`
- Other uncommitted files (not code, don't affect the tests): `docs/Computer_Vision_Ratel2.md`, `docs/YOLO_Model_Comparison.md`, `project/ros2/logs_yolo11n_replay.txt`, `project/ros2/logs_yolov8n_replay.txt`, `project/ros2/tools/compare_models.py`
- **Environment:** ROS jazzy, Ubuntu 24.04.5 LTS, Python 3.12.3, dev container; clean build, the same commands as CI
- **Build:** exit 0, 42 s. **ROS tests:** exit 0, 192 s. **Telemetry tests:** exit 0, 4 s

## Result

| | Test cases | Passed | Skipped | Failed |
| --- | --- | --- | --- | --- |
| Behaviour tests | 582 | 580 | 2 | 0 |
| Lint and style checks | 41 | 40 | 1 | 0 |
| **Total** | 623 | 620 | 3 | 0 |

colcon's own summary counts 643 "tests": the 623 test cases plus 20 CTest entries (one per C++ test file or linter), which wrap cases already counted.

## Compared with the previous run

Previous: `2026-11-26_10205a2-dirty` (`10205a2`): 490 cases, 0 failed. Now: 623 cases, 0 failed.

**New tests:**
- `drone_bringup` `pep257` `./launch/wall_mission.launch.py`: passed
- `drone_bringup` `test_launch_files` `test_foxglove_bridge_is_needed_only_with_foxglove`: passed
- `drone_bringup` `test_launch_files` `test_foxglove_is_read_only`: passed
- `drone_bringup` `test_launch_files` `test_foxglove_only_when_asked`: passed
- `drone_bringup` `test_launch_files` `test_msp_points_fc_bridge_at_another_flight_controller`: passed
- `drone_bringup` `test_launch_files` `test_path_lines_only_with_paths_in_the_sim`: passed
- `drone_bringup` `test_launch_files` `test_path_lines_skip_the_gazebo_window_when_headless`: passed
- `drone_bringup` `test_launch_files` `test_the_dashboard_video_comes_from_the_backends_camera`: passed
- `drone_bringup` `test_launch_files` `test_the_link_is_off_by_default`: passed
- `drone_bringup` `test_launch_files` `test_the_real_drone_has_its_own_link`: passed
- `drone_bringup` `test_launch_files` `test_with_the_link_the_drone_talks_to_ros_through_link_model`: passed
- `drone_bringup` `test_worlds` `test_drone_fuel_model_is_pinned[wall_world.sdf]`: passed
- `drone_bringup` `test_worlds` `test_drone_has_the_fpv_camera[wall_world.sdf]`: passed
- `drone_bringup` `test_worlds` `test_drone_publishes_the_odometry_we_read[wall_world.sdf]`: passed
- `drone_bringup` `test_worlds` `test_drone_starts_on_the_ground[wall_world.sdf]`: passed
- `drone_bringup` `test_worlds` `test_drone_takes_our_commands[wall_world.sdf]`: passed
- `drone_bringup` `test_worlds` `test_models_it_uses_exist[wall_world.sdf]`: passed
- `drone_bringup` `test_worlds` `test_world_loads_physics[wall_world.sdf]`: passed
- `drone_dashboard` `test_flake8` `test_flake8`: passed
- `drone_dashboard` `test_mypy` `test_mypy`: passed
- `drone_dashboard` `test_pep257` `test_pep257`: passed
- `drone_dashboard` `test_view` `test_battery_percent_prefers_inav_and_stays_in_range`: passed
- `drone_dashboard` `test_view` `test_battery_state[3.2-True-CRITICAL]`: passed
- `drone_dashboard` `test_view` `test_battery_state[3.45-True-LOW]`: passed
- `drone_dashboard` `test_view` `test_battery_state[3.9-False-NO DATA]`: passed
- `drone_dashboard` `test_view` `test_battery_state[3.9-True-OK]`: passed
- `drone_dashboard` `test_view` `test_battery_state[nan-True-NO DATA]`: passed
- `drone_dashboard` `test_view` `test_cell_voltage`: passed
- `drone_dashboard` `test_view` `test_fc_state[None-None-0-NO DATA]`: passed
- `drone_dashboard` `test_view` `test_fc_state[st0-0.1-1-ARMED]`: passed
- `drone_dashboard` `test_view` `test_fc_state[st1-0.1-1-READY]`: passed
- `drone_dashboard` `test_view` `test_fc_state[st2-0.1-1-BLOCKED]`: passed
- `drone_dashboard` `test_view` `test_fc_state[st3-2.5-1-NO DATA]`: passed
- `drone_dashboard` `test_view` `test_fc_state[st4-0.1-1-NO DATA]`: passed
- `drone_dashboard` `test_view` `test_fc_state[st6-0.1-2-TWO FC_BRIDGES]`: passed
- `drone_dashboard` `test_view` `test_link_needs_a_fresh_status`: passed
- `drone_dashboard` `test_view` `test_motor_bars_follow_the_outputs`: passed
- `drone_dashboard` `test_view` `test_motor_colors`: passed
- `drone_dashboard` `test_xmllint` `test_xmllint`: passed
- `drone_fc_bridge` `test_inav_link` `AltholdFromItsOwnBit`: passed
- `drone_fc_bridge` `test_inav_rc` `test_h_no_althold_holds_the_throttle_at_idle`: passed
- `drone_fc_bridge` `test_inav_rc` `test_i_throttle_without_althold_sends_it_raw`: passed
- `drone_fc_bridge` `test_inav_sticks` `ThrottleGate`: passed
- `drone_mission` `test_forward` `test_a_few_wrong_results_do_not_make_a_memory`: passed
- `drone_mission` `test_forward` `test_clear_way_never_stops`: passed
- `drone_mission` `test_forward` `test_far_things_do_not_stop`: passed
- `drone_mission` `test_forward` `test_going_blind_in_flight_stops`: passed
- `drone_mission` `test_forward` `test_memory_is_cleared_at_the_start`: passed
- `drone_mission` `test_forward` `test_mostly_near_results_stop_even_if_never_three_in_a_row`: passed
- `drone_mission` `test_forward` `test_nothing_happens_before_the_start`: passed
- `drone_mission` `test_forward` `test_obstacle_counts_from_the_start`: passed
- `drone_mission` `test_forward` `test_one_or_two_wrong_results_do_not_stop`: passed
- `drone_mission` `test_forward` `test_remembers_the_wall_when_near_readings_are_wrong`: passed
- `drone_mission` `test_forward` `test_remembers_the_wall_when_the_camera_goes_blind`: passed
- `drone_mission` `test_forward` `test_results_from_before_the_start_do_not_count`: passed
- `drone_mission` `test_forward` `test_silence_stops_too`: passed
- `drone_mission` `test_forward` `test_something_that_goes_away_is_forgotten`: passed
- `drone_mission` `test_forward` `test_stops_for_an_obstacle`: passed
- `drone_mission` `test_forward` `test_unknown_at_the_start_is_excused`: passed
- `drone_mission` `test_forward` `test_unknown_between_near_results_does_not_hide_the_obstacle`: passed
- `drone_mission` `test_forward` `test_unknown_from_start_to_end_stops`: passed
- `drone_mission` `test_logic` `test_plan_chains_the_commanded_moves`: passed
- `drone_mission` `test_logic` `test_planned_target_of_each_goal`: passed
- `drone_sim` `test_depth` `test_ahead_finds_a_wall_in_the_centre`: passed
- `drone_sim` `test_depth` `test_ahead_ignores_a_few_odd_pixels`: passed
- `drone_sim` `test_depth` `test_distance_ahead_scales_from_the_floor`: passed
- `drone_sim` `test_depth` `test_fit_recovers_scale_and_offset`: passed
- `drone_sim` `test_depth` `test_fit_refuses_too_few_pixels`: passed
- `drone_sim` `test_depth` `test_floor_straight_down_the_bottom_row`: passed
- `drone_sim` `test_depth` `test_higher_drone_sees_the_floor_further_away`: passed
- `drone_sim` `test_depth` `test_keeps_the_last_scale_when_landing`: passed
- `drone_sim` `test_depth` `test_metres_round_trip`: passed
- `drone_sim` `test_depth` `test_no_answer_on_the_ground_until_a_scale_was_found`: passed
- `drone_sim` `test_depth` `test_no_floor_above_the_horizon`: passed
- `drone_sim` `test_depth` `test_real_model_runs_on_a_camera_sized_image`: skipped
- `drone_sim` `test_fc_telemetry` `test_battery_drains_faster_with_the_motors`: passed
- `drone_sim` `test_fc_telemetry` `test_battery_ignores_clock_jumps`: passed
- `drone_sim` `test_fc_telemetry` `test_motor_outputs_in_inavs_order`: passed
- `drone_sim` `test_fc_telemetry` `test_motor_us[-400.0-1500]`: passed
- `drone_sim` `test_fc_telemetry` `test_motor_us[0.0-1000]`: passed
- `drone_sim` `test_fc_telemetry` `test_motor_us[400.0-1500]`: passed
- `drone_sim` `test_fc_telemetry` `test_motor_us[800.0-2000]`: passed
- `drone_sim` `test_fc_telemetry` `test_motor_us[900.0-2000]`: passed
- `drone_sim` `test_fc_telemetry` `test_ocv_covers_full_to_empty`: passed
- `drone_sim` `test_fc_telemetry` `test_rc_channels_in_inavs_units_and_order`: passed
- `drone_sim` `test_fc_telemetry` `test_rc_missing_axes`: passed
- `drone_sim` `test_fc_telemetry` `test_rotor_speeds_by_joint_name_scaled_back`: passed
- `drone_sim` `test_link` `test_impossible_settings_are_refused`: passed
- `drone_sim` `test_link` `test_jitter_keeps_the_order_and_its_bounds`: passed
- `drone_sim` `test_link` `test_messages_arrive_late`: passed
- `drone_sim` `test_link` `test_new_settings_apply_to_the_next_message`: passed
- `drone_sim` `test_link` `test_one_message_per_cycle`: passed
- `drone_sim` `test_link` `test_time_going_back_starts_over`: passed
- `drone_sim` `test_path_viz` `test_estimate_starts_where_the_truth_starts`: passed
- `drone_sim` `test_path_viz` `test_estimate_waits_for_the_truth`: passed
- `drone_sim` `test_path_viz` `test_planned_line_joins_the_targets`: passed
- `drone_sim` `test_path_viz` `test_shift_is_set_once`: passed
- `drone_sim` `test_path_viz` `test_target_waits_for_the_line_up`: passed
- `drone_sim` `test_path_viz` `test_trail_keeps_the_newest_points`: passed
- `drone_sim` `test_path_viz` `test_trail_skips_points_closer_than_a_step`: passed
- `drone_sim` `test_sweep` `test_blank_sky_above_far_things_is_no_obstacle`: passed
- `drone_sim` `test_sweep` `test_blank_wall_is_unknown_never_clear`: passed
- `drone_sim` `test_sweep` `test_blank_wall_with_a_visible_outline_is_an_obstacle`: passed
- `drone_sim` `test_sweep` `test_climbing_is_not_flying_forward`: passed
- `drone_sim` `test_sweep` `test_close_wall_is_an_obstacle[0.7]`: passed
- `drone_sim` `test_sweep` `test_close_wall_is_an_obstacle[1.0]`: passed
- `drone_sim` `test_sweep` `test_close_wall_is_an_obstacle[1.4]`: passed
- `drone_sim` `test_sweep` `test_corridor_box_is_around_the_flight_direction`: passed
- `drone_sim` `test_sweep` `test_far_scene_is_clear`: passed
- `drone_sim` `test_sweep` `test_height_noise_is_smoothed`: passed
- `drone_sim` `test_sweep` `test_hovering_is_unknown`: passed
- `drone_sim` `test_sweep` `test_low_over_the_floor_is_unknown`: passed
- `drone_sim` `test_sweep` `test_no_pose_outside_the_odometry_or_across_a_gap`: passed
- `drone_sim` `test_sweep` `test_nothing_visible_is_unknown_never_clear`: passed
- `drone_sim` `test_sweep` `test_odometry_between_two_messages`: passed
- `drone_sim` `test_sweep` `test_odometry_jump_starts_over`: passed
- `drone_sim` `test_sweep` `test_opposite_quaternions_are_the_same_attitude`: passed
- `drone_sim` `test_sweep` `test_plain_pillar_is_found_by_its_edges[0.7]`: passed
- `drone_sim` `test_sweep` `test_plain_pillar_is_found_by_its_edges[1.0]`: passed
- `drone_sim` `test_sweep` `test_plain_pillar_is_found_by_its_edges[1.3]`: passed
- `drone_sim` `test_sweep` `test_restarted_sim_forgets_old_odometry`: passed
- `drone_sim` `test_sweep` `test_tilting_while_flying_forward`: passed
- `drone_sim` `test_sweep` `test_turning_while_flying_forward`: passed
- `drone_sim` `test_sweep` `test_unknown_distance_is_nan`: passed
- `drone_sim` `test_sweep` `test_wall_further_than_the_warning_is_clear_with_a_distance`: passed
- `drone_sim` `test_ttc` `test_approaching_a_wall`: passed
- `drone_sim` `test_ttc` `test_backing_away_is_never`: passed
- `drone_sim` `test_ttc` `test_closer_wall_gives_shorter_time`: passed
- `drone_sim` `test_ttc` `test_first_frame_gives_no_answer`: passed
- `drone_sim` `test_ttc` `test_growth_of_a_known_flow_field`: passed
- `drone_sim` `test_ttc` `test_hovering_is_never`: passed
- `drone_sim` `test_ttc` `test_plain_wall_gives_no_answer`: passed
- `drone_sim` `test_ttc` `test_sideways_drift_is_not_an_obstacle`: passed

## By package

| Package | Behaviour | Lint | Passed | Skipped | Failed | Time |
| --- | --- | --- | --- | --- | --- | --- |
| `drone_bringup` | 82 | 14 | 96 | 0 | 0 | 108.0 s |
| `drone_dashboard` | 17 | 4 | 21 | 0 | 0 | 10.6 s |
| `drone_fc_bridge` | 116 | 0 | 116 | 0 | 0 | 82.0 s |
| `drone_mission` | 64 | 4 | 68 | 0 | 0 | 10.7 s |
| `drone_monitoring` | 9 | 4 | 12 | 1 | 0 | 10.9 s |
| `drone_perception` | 0 | 3 | 2 | 1 | 0 | 2.02 s |
| `drone_safety` | 9 | 4 | 13 | 0 | 0 | 11.5 s |
| `drone_sim` | 106 | 4 | 109 | 1 | 0 | 29.8 s |
| `drone_teleop` | 24 | 4 | 28 | 0 | 0 | 11.5 s |
| `telemetry` | 155 | 0 | 155 | 0 | 0 | 4 s |

## Every test

### `drone_bringup` · `flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `flake8` | pass | 0.000 |  |

### `drone_bringup` · `lint_cmake` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `CMakeLists.txt` | pass | 0.000 |  |

### `drone_bringup` · `pep257` (11)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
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

### `drone_bringup` · `test_config` (15)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mission_climb_speed_equals_fc_limit` | pass | 0.007 |  |
| `test_safety_timeout_equals_fc_timeout` | pass | 0.000 |  |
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

### `drone_bringup` · `test_launch_files` (35)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_default_is_the_sim_with_the_radio_and_the_mission` | pass | 0.025 |  |
| `test_inav_backend_starts_no_gazebo_and_no_radio_nodes` | pass | 0.004 |  |
| `test_with_the_radio_only_the_radio_arms` | pass | 0.011 |  |
| `test_without_the_radio_the_mission_arms` | pass | 0.006 |  |
| `test_demo_flight_only_with_demo` | pass | 0.015 |  |
| `test_path_lines_only_with_paths_in_the_sim` | pass | 0.018 |  |
| `test_path_lines_skip_the_gazebo_window_when_headless` | pass | 0.015 |  |
| `test_the_link_is_off_by_default` | pass | 0.007 |  |
| `test_with_the_link_the_drone_talks_to_ros_through_link_model` | pass | 0.008 |  |
| `test_the_real_drone_has_its_own_link` | pass | 0.004 |  |
| `test_nothing_flies_without_a_source[source:=none demo:=false]` | pass | 0.007 |  |
| `test_nothing_flies_without_a_source[source:=none demo:=true]` | pass | 0.007 |  |
| `test_foxglove_only_when_asked` | pass | 0.025 |  |
| `test_the_dashboard_video_comes_from_the_backends_camera` | pass | 0.014 |  |
| `test_foxglove_is_read_only` | pass | 0.007 |  |
| `test_gazebo_server_and_window_are_two_processes` | pass | 0.007 |  |
| `test_headless_starts_the_server_only` | pass | 0.007 |  |
| `test_camera_picks_the_window_view` | pass | 0.028 |  |
| `test_each_source_publishes_on_its_own_topic` | pass | 0.007 |  |
| `test_watchdog_always_watches_what_fc_bridge_gets` | pass | 4.531 |  |
| `test_sim_time_only_in_the_sim` | pass | 4.482 |  |
| `test_every_node_reads_sim_yaml` | pass | 4.698 |  |
| `test_our_programs_are_installed` | pass | 4.976 |  |
| `test_other_programs_are_installed` | pass | 4.470 |  |
| `test_parameter_files_are_installed` | pass | 4.595 |  |
| `test_every_package_it_starts_is_a_dependency` | pass | 4.618 |  |
| `test_every_package_it_starts_is_checked_first` | pass | 4.641 |  |
| `test_a_missing_package_stops_the_launch[drone_mission]` | pass | 0.002 |  |
| `test_a_missing_package_stops_the_launch[drone_fc_bridge]` | pass | 0.001 |  |
| `test_a_missing_package_stops_the_launch[ros_gz_bridge]` | pass | 0.001 |  |
| `test_a_missing_package_stops_the_launch[joy]` | pass | 0.002 |  |
| `test_foxglove_bridge_is_needed_only_with_foxglove` | pass | 0.009 |  |
| `test_msp_points_fc_bridge_at_another_flight_controller` | pass | 0.008 |  |
| `test_the_real_drone_needs_none_of_the_sim_packages` | pass | 0.004 |  |
| `test_refuses_to_start_next_to_a_running_sim` | pass | 0.005 |  |

### `drone_bringup` · `test_sim_test_limits` (3)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_every_limit_is_there` | pass | 0.002 |  |
| `test_limits_are_positive` | pass | 0.002 |  |
| `test_bands_are_ordered_shares` | pass | 0.001 |  |

### `drone_bringup` · `test_stack` (5)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_disarm_mid_flight` | pass | 7.814 |  |
| `test_disarm_while_the_radio_flies` | pass | 7.646 |  |
| `test_full_flight` | pass | 26.837 |  |
| `test_radio_takes_over_and_gives_back` | pass | 18.349 |  |
| `test_takeoff_refused_until_armed` | pass | 1.303 |  |

### `drone_bringup` · `test_worlds` (24)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_bridge_talks_to_one_drone` | pass | 0.003 |  |
| `test_world_loads_physics[outdoor_field.sdf]` | pass | 0.004 |  |
| `test_world_loads_physics[room_world.sdf]` | pass | 0.001 |  |
| `test_world_loads_physics[wall_world.sdf]` | pass | 0.001 |  |
| `test_drone_takes_our_commands[outdoor_field.sdf]` | pass | 0.005 |  |
| `test_drone_takes_our_commands[room_world.sdf]` | pass | 0.001 |  |
| `test_drone_takes_our_commands[wall_world.sdf]` | pass | 0.001 |  |
| `test_drone_publishes_the_odometry_we_read[outdoor_field.sdf]` | pass | 0.004 |  |
| `test_drone_publishes_the_odometry_we_read[room_world.sdf]` | pass | 0.001 |  |
| `test_drone_publishes_the_odometry_we_read[wall_world.sdf]` | pass | 0.001 |  |
| `test_drone_starts_on_the_ground[outdoor_field.sdf]` | pass | 0.003 |  |
| `test_drone_starts_on_the_ground[room_world.sdf]` | pass | 0.001 |  |
| `test_drone_starts_on_the_ground[wall_world.sdf]` | pass | 0.001 |  |
| `test_drone_fuel_model_is_pinned[outdoor_field.sdf]` | pass | 0.003 |  |
| `test_drone_fuel_model_is_pinned[room_world.sdf]` | pass | 0.001 |  |
| `test_drone_fuel_model_is_pinned[wall_world.sdf]` | pass | 0.001 |  |
| `test_models_it_uses_exist[outdoor_field.sdf]` | pass | 0.003 |  |
| `test_models_it_uses_exist[room_world.sdf]` | pass | 0.001 |  |
| `test_models_it_uses_exist[wall_world.sdf]` | pass | 0.001 |  |
| `test_drone_has_the_fpv_camera[outdoor_field.sdf]` | pass | 0.004 |  |
| `test_drone_has_the_fpv_camera[room_world.sdf]` | pass | 0.001 |  |
| `test_drone_has_the_fpv_camera[wall_world.sdf]` | pass | 0.001 |  |
| `test_every_model_has_its_files` | pass | 0.004 |  |
| `test_worlds_and_models_are_installed` | pass | 0.001 |  |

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
| `test_mypy` | pass | 6.463 |  |

### `drone_dashboard` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.045 |  |

### `drone_dashboard` · `test_view` (17)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_fc_state[st0-0.1-1-ARMED]` | pass | 0.001 |  |
| `test_fc_state[st1-0.1-1-READY]` | pass | 0.001 |  |
| `test_fc_state[st2-0.1-1-BLOCKED]` | pass | 0.001 |  |
| `test_fc_state[st3-2.5-1-NO DATA]` | pass | 0.001 |  |
| `test_fc_state[st4-0.1-1-NO DATA]` | pass | 0.001 |  |
| `test_fc_state[None-None-0-NO DATA]` | pass | 0.001 |  |
| `test_fc_state[st6-0.1-2-TWO FC_BRIDGES]` | pass | 0.001 |  |
| `test_link_needs_a_fresh_status` | pass | 0.000 |  |
| `test_cell_voltage` | pass | 0.001 |  |
| `test_battery_percent_prefers_inav_and_stays_in_range` | pass | 0.001 |  |
| `test_battery_state[3.9-True-OK]` | pass | 0.001 |  |
| `test_battery_state[3.45-True-LOW]` | pass | 0.001 |  |
| `test_battery_state[3.2-True-CRITICAL]` | pass | 0.001 |  |
| `test_battery_state[3.9-False-NO DATA]` | pass | 0.001 |  |
| `test_battery_state[nan-True-NO DATA]` | pass | 0.000 |  |
| `test_motor_bars_follow_the_outputs` | pass | 0.000 |  |
| `test_motor_colors` | pass | 0.000 |  |

### `drone_dashboard` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 0.976 |  |

### `drone_fc_bridge` · `test_inav_decode` (22)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `ApiVersion` | pass | 0.000 |  |
| `FcVariant` | pass | 0.000 |  |
| `FcVersion` | pass | 0.000 |  |
| `RangefinderFromCaptures` | pass | 0.000 |  |
| `RangefinderStates` | pass | 0.000 |  |
| `RcFromCaptures` | pass | 0.008 |  |
| `RcHandBuilt` | pass | 0.000 |  |
| `MotorsFromCapture` | pass | 0.000 |  |
| `MotorsHandBuilt` | pass | 0.000 |  |
| `BoxNamesFromCapture` | pass | 0.001 |  |
| `BoxNamesHandBuilt` | pass | 0.000 |  |
| `Attitude` | pass | 0.000 |  |
| `AttitudeLimits` | pass | 0.000 |  |
| `Status` | pass | 0.000 |  |
| `StatusInEveryCapture` | pass | 0.006 |  |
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
| `AsksForTheModeListUntilItHasOne` | pass | 1.632 |  |
| `SendsTheSticksEveryCycleWhileTheyAreFresh` | pass | 1.178 |  |
| `StopsSendingWhenTheSticksGoStale` | pass | 0.607 |  |
| `StopsSendingAtOnceOnNullopt` | pass | 0.475 |  |
| `NoSticksWhileTheLinkIsDown` | pass | 0.556 |  |
| `ModeOnFromTheStatusBit` | pass | 0.000 |  |
| `AltholdFromItsOwnBit` | pass | 0.000 |  |
| `SendsTheCycleAtOnce` | pass | 0.355 |  |
| `SurvivesDroppedRepliesAndRubbish` | pass | 1.676 |  |
| `ReconnectsWhenTheLinkGoesSilent` | pass | 0.897 |  |
| `ReconnectsWhenTheBridgeHangsUp` | pass | 0.305 |  |
| `StopsWhenTheFcIsNotInav` | pass | 0.255 |  |
| `StopIsPromptWithNothingListening` | pass | 0.104 |  |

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
| `DamagedFramesAreNotReturned` | pass | 0.006 |  |
| `WholeFileAsOneStream` | pass | 0.024 |  |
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
| `SkipPendingReleasesTheRepliesBehindIt` | pass | 0.002 |  |
| `DrainsABigBacklogInLinearTime` | pass | 0.089 |  |
| `FeedAfterPartialDrainKeepsOrder` | pass | 0.000 |  |

### `drone_fc_bridge` · `test_failsafes` (9)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_fresh_setpoint_is_forwarded` | pass | 1.818 |  |
| `test_horizontal_clamp_keeps_direction` | pass | 1.812 |  |
| `test_inf_is_rejected` | pass | 1.821 |  |
| `test_nan_is_rejected_and_times_out` | pass | 2.319 |  |
| `test_roll_and_pitch_rates_are_zeroed` | pass | 1.810 |  |
| `test_sim_enable_is_published` | pass | 2.311 |  |
| `test_timeout_sends_zero` | pass | 2.811 |  |
| `test_vertical_and_yaw_clamp` | pass | 2.810 |  |
| `test_zero_without_setpoints` | pass | 1.819 |  |

### `drone_fc_bridge` · `test_inav` (3)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_arm_is_refused` | pass | 0.003 |  |
| `test_nothing_reaches_the_sim` | pass | 0.000 |  |
| `test_status_says_inav_and_disarmed` | pass | 0.000 |  |

### `drone_fc_bridge` · `test_inav_rc` (9)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_a_no_setpoint_sends_centred_sticks` | pass | 1.050 |  |
| `test_b_each_axis_in_aetr_order_with_ros_signs` | pass | 4.150 |  |
| `test_c_clamped_to_the_speed_limits` | pass | 1.000 |  |
| `test_d_setpoint_timeout_centres` | pass | 2.100 |  |
| `test_e_hold_centres` | pass | 1.051 |  |
| `test_f_fc_rc_and_status_follow_the_override_switch` | pass | 2.049 |  |
| `test_g_only_reads_and_sticks` | pass | 0.000 |  |
| `test_h_no_althold_holds_the_throttle_at_idle` | pass | 3.149 |  |
| `test_i_throttle_without_althold_sends_it_raw` | pass | 1.049 |  |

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
| `test_x_range_limits_as_in_the_sim` | pass | 2.599 |  |
| `test_y_no_rangefinder_bit_means_no_range` | pass | 1.500 |  |
| `test_z_silence_marks_the_link_down` | pass | 2.001 |  |

### `drone_fc_bridge` · `test_services` (4)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_disarm_and_rearm` | pass | 3.020 |  |
| `test_hold_sends_zero_despite_setpoints` | pass | 1.529 |  |
| `test_starts_armed` | pass | 0.000 |  |
| `test_status_reports_setpoint_age` | pass | 1.450 |  |

### `drone_fc_bridge` · `test_state` (7)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_body_velocity_rotated_by_heading` | pass | 1.523 |  |
| `test_height_and_orientation_from_sim` | pass | 0.418 |  |
| `test_position_is_integrated_not_copied` | pass | 1.524 |  |
| `test_range_level` | pass | 0.411 |  |
| `test_range_out_of_range_is_inf` | pass | 1.229 |  |
| `test_range_reads_longer_when_tilted` | pass | 0.408 |  |
| `test_velocity_passes_through` | pass | 0.613 |  |

### `drone_fc_bridge` · `test_watchdog` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_warns_when_the_stream_stops_and_when_it_is_back` | pass | 2.001 |  |

### `drone_mission` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.445 |  |

### `drone_mission` · `test_forward` (18)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_clear_way_never_stops` | pass | 0.001 |  |
| `test_far_things_do_not_stop` | pass | 0.001 |  |
| `test_stops_for_an_obstacle` | pass | 0.001 |  |
| `test_one_or_two_wrong_results_do_not_stop` | pass | 0.001 |  |
| `test_mostly_near_results_stop_even_if_never_three_in_a_row` | pass | 0.001 |  |
| `test_unknown_between_near_results_does_not_hide_the_obstacle` | pass | 0.001 |  |
| `test_obstacle_counts_from_the_start` | pass | 0.001 |  |
| `test_unknown_at_the_start_is_excused` | pass | 0.001 |  |
| `test_unknown_from_start_to_end_stops` | pass | 0.001 |  |
| `test_going_blind_in_flight_stops` | pass | 0.001 |  |
| `test_silence_stops_too` | pass | 0.001 |  |
| `test_nothing_happens_before_the_start` | pass | 0.001 |  |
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
| `test_takeoff_refused_until_range_is_steady` | pass | 0.002 |  |
| `test_range_gap_restarts_the_steady_time` | pass | 0.001 |  |
| `test_range_lost_on_the_ground_during_takeoff_stays_grounded` | pass | 0.002 |  |
| `test_range_lost_mid_takeoff_holds_the_height_reached` | pass | 0.001 |  |
| `test_override_aborts_the_goal_and_goes_quiet` | pass | 0.001 |  |
| `test_goals_refused_while_overridden` | pass | 0.001 |  |
| `test_control_back_in_the_air_holds_where_it_is` | pass | 0.002 |  |
| `test_control_back_on_the_ground_stays_grounded` | pass | 0.002 |  |
| `test_override_during_land_aborts_it` | pass | 0.001 |  |
| `test_repeated_control_messages_change_nothing` | pass | 0.001 |  |
| `test_takeoff_refused_until_armed` | pass | 0.001 |  |
| `test_takeoff_refused_before_any_status` | pass | 0.001 |  |
| `test_without_radio_arming_takeoff_needs_no_arm` | pass | 0.001 |  |
| `test_stale_disarmed_status_does_not_abort_takeoff` | pass | 0.001 |  |
| `test_disarm_in_the_air_aborts_and_goes_quiet` | pass | 0.001 |  |
| `test_disarm_while_overridden_is_not_forgotten` | pass | 0.002 |  |
| `test_disarm_on_the_ground_changes_nothing` | pass | 0.001 |  |
| `test_planned_target_of_each_goal` | pass | 0.002 |  |
| `test_plan_chains_the_commanded_moves` | pass | 0.004 |  |

### `drone_mission` · `test_mypy` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mypy` | pass | 6.511 |  |

### `drone_mission` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.116 |  |

### `drone_mission` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 0.355 |  |

### `drone_monitoring` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.241 |  |

### `drone_monitoring` · `test_metrics` (9)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_nothing_received_means_no_values` | pass | 0.001 |  |
| `test_status_values` | pass | 0.062 |  |
| `test_no_age_yet_is_no_sample` | pass | 0.001 |  |
| `test_quiet_topic_drops_its_values_but_keeps_its_counter` | pass | 0.001 |  |
| `test_range_out_of_limits_is_no_sample` | pass | 0.001 |  |
| `test_battery` | pass | 0.001 |  |
| `test_active_source_switches` | pass | 0.001 |  |
| `test_counts_messages_per_topic` | pass | 0.001 |  |
| `test_every_metric_the_dashboard_queries_exists` | skipped | 0.001 | /home/monitoring/grafana/dashboards/drone.json not here (the dev container mounts only project/) |

### `drone_monitoring` · `test_mypy` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mypy` | pass | 6.649 |  |

### `drone_monitoring` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.034 |  |

### `drone_monitoring` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 0.294 |  |

### `drone_perception` · `test_copyright` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_copyright` | skipped | 0.000 | No copyright header has been placed in the generated source file. |

### `drone_perception` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.234 |  |

### `drone_perception` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.028 |  |

### `drone_safety` · `test_arbiter` (9)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_nothing_active_at_start` | pass | 0.001 |  |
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
| `test_flake8` | pass | 0.179 |  |

### `drone_safety` · `test_mypy` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mypy` | pass | 6.959 |  |

### `drone_safety` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.032 |  |

### `drone_safety` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 1.064 |  |

### `drone_sim` · `test_checks` (6)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mean_std` | pass | 0.001 |  |
| `test_perfect_flow_has_no_error` | pass | 0.001 |  |
| `test_flow_reading_low_gives_negative_error` | pass | 0.001 |  |
| `test_unusable_flow_is_skipped` | pass | 0.000 |  |
| `test_drift_compares_movement_not_positions` | pass | 0.001 |  |
| `test_drift_keeps_the_largest_error` | pass | 0.000 |  |

### `drone_sim` · `test_depth` (12)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_floor_straight_down_the_bottom_row` | pass | 0.004 |  |
| `test_no_floor_above_the_horizon` | pass | 0.001 |  |
| `test_higher_drone_sees_the_floor_further_away` | pass | 0.001 |  |
| `test_fit_recovers_scale_and_offset` | pass | 0.011 |  |
| `test_fit_refuses_too_few_pixels` | pass | 0.005 |  |
| `test_metres_round_trip` | pass | 1.142 |  |
| `test_ahead_finds_a_wall_in_the_centre` | pass | 0.004 |  |
| `test_ahead_ignores_a_few_odd_pixels` | pass | 0.003 |  |
| `test_distance_ahead_scales_from_the_floor` | pass | 0.009 |  |
| `test_no_answer_on_the_ground_until_a_scale_was_found` | pass | 0.004 |  |
| `test_keeps_the_last_scale_when_landing` | pass | 0.014 |  |
| `test_real_model_runs_on_a_camera_sized_image` | skipped | 0.000 | model file not downloaded |

### `drone_sim` · `test_estimator` (11)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_forward_flow_gives_forward_velocity` | pass | 0.001 |  |
| `test_left_flow_gives_left_velocity` | pass | 0.000 |  |
| `test_rotation_in_place_gives_no_velocity` | pass | 0.000 |  |
| `test_yaw_turns_body_forward_into_world_left` | pass | 0.001 |  |
| `test_integrates_position` | pass | 0.002 |  |
| `test_height_corrects_for_tilt` | pass | 0.001 |  |
| `test_too_close_reads_as_ground` | pass | 0.000 |  |
| `test_out_of_range_keeps_last_height` | pass | 0.000 |  |
| `test_lost_flow_holds_briefly_then_stops` | pass | 0.000 |  |
| `test_vertical_speed_follows_a_climb` | pass | 0.002 |  |
| `test_vertical_speed_stays_calm_in_noisy_hover` | pass | 0.006 |  |

### `drone_sim` · `test_fc_telemetry` (12)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_motor_outputs_in_inavs_order` | pass | 0.001 |  |
| `test_rotor_speeds_by_joint_name_scaled_back` | pass | 0.000 |  |
| `test_motor_us[0.0-1000]` | pass | 0.001 |  |
| `test_motor_us[400.0-1500]` | pass | 0.000 |  |
| `test_motor_us[800.0-2000]` | pass | 0.001 |  |
| `test_motor_us[900.0-2000]` | pass | 0.001 |  |
| `test_motor_us[-400.0-1500]` | pass | 0.001 |  |
| `test_ocv_covers_full_to_empty` | pass | 0.000 |  |
| `test_battery_drains_faster_with_the_motors` | pass | 0.004 |  |
| `test_battery_ignores_clock_jumps` | pass | 0.000 |  |
| `test_rc_channels_in_inavs_units_and_order` | pass | 0.000 |  |
| `test_rc_missing_axes` | pass | 0.000 |  |

### `drone_sim` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.687 |  |

### `drone_sim` · `test_floor_map` (6)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_default_surface_outside_every_area` | pass | 0.001 |  |
| `test_inside_an_area` | pass | 0.001 |  |
| `test_later_area_wins_where_they_overlap` | pass | 0.001 |  |
| `test_edges_count_as_inside` | pass | 0.001 |  |
| `test_unknown_surface_is_an_error` | pass | 0.001 |  |
| `test_the_room_map_loads` | pass | 0.008 |  |

### `drone_sim` · `test_flow_model` (13)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_hover_gives_no_flow` | pass | 0.001 |  |
| `test_forward_gives_negative_flow_y` | pass | 0.001 |  |
| `test_left_gives_positive_flow_x` | pass | 0.001 |  |
| `test_rotation_in_place_equals_body_rate` | pass | 0.001 |  |
| `test_tilt_lengthens_the_distance` | pass | 0.001 |  |
| `test_unusable_geometry_gives_none` | pass | 0.000 |  |
| `test_whole_degrees_truncate_toward_zero` | pass | 0.001 |  |
| `test_measure_passes_ideal_flow_when_clean` | pass | 0.001 |  |
| `test_measure_too_low_has_no_quality` | pass | 0.000 |  |
| `test_measure_too_fast_has_no_quality` | pass | 0.001 |  |
| `test_noise_has_the_requested_spread` | pass | 0.006 |  |
| `test_surface_quality_is_reported` | pass | 0.001 |  |
| `test_plain_surface_gives_no_flow` | pass | 0.000 |  |

### `drone_sim` · `test_link` (6)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_one_message_per_cycle` | pass | 0.001 |  |
| `test_messages_arrive_late` | pass | 0.001 |  |
| `test_jitter_keeps_the_order_and_its_bounds` | pass | 0.001 |  |
| `test_time_going_back_starts_over` | pass | 0.001 |  |
| `test_new_settings_apply_to_the_next_message` | pass | 0.001 |  |
| `test_impossible_settings_are_refused` | pass | 0.001 |  |

### `drone_sim` · `test_mypy` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mypy` | pass | 6.600 |  |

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
| `test_pep257` | pass | 0.189 |  |

### `drone_sim` · `test_sweep` (25)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_close_wall_is_an_obstacle[0.7]` | pass | 1.416 |  |
| `test_close_wall_is_an_obstacle[1.0]` | pass | 0.966 |  |
| `test_close_wall_is_an_obstacle[1.4]` | pass | 0.964 |  |
| `test_plain_pillar_is_found_by_its_edges[0.7]` | pass | 0.990 |  |
| `test_plain_pillar_is_found_by_its_edges[1.0]` | pass | 1.008 |  |
| `test_plain_pillar_is_found_by_its_edges[1.3]` | pass | 1.004 |  |
| `test_wall_further_than_the_warning_is_clear_with_a_distance` | pass | 0.878 |  |
| `test_far_scene_is_clear` | pass | 0.774 |  |
| `test_blank_wall_is_unknown_never_clear` | pass | 0.827 |  |
| `test_nothing_visible_is_unknown_never_clear` | pass | 0.739 |  |
| `test_hovering_is_unknown` | pass | 0.327 |  |
| `test_unknown_distance_is_nan` | pass | 0.097 |  |
| `test_tilting_while_flying_forward` | pass | 1.049 |  |
| `test_turning_while_flying_forward` | pass | 1.024 |  |
| `test_low_over_the_floor_is_unknown` | pass | 0.373 |  |
| `test_odometry_jump_starts_over` | pass | 0.998 |  |
| `test_odometry_between_two_messages` | pass | 0.001 |  |
| `test_no_pose_outside_the_odometry_or_across_a_gap` | pass | 0.000 |  |
| `test_opposite_quaternions_are_the_same_attitude` | pass | 0.001 |  |
| `test_restarted_sim_forgets_old_odometry` | pass | 0.000 |  |
| `test_corridor_box_is_around_the_flight_direction` | pass | 0.002 |  |
| `test_climbing_is_not_flying_forward` | pass | 0.370 |  |
| `test_height_noise_is_smoothed` | pass | 0.001 |  |
| `test_blank_wall_with_a_visible_outline_is_an_obstacle` | pass | 1.014 |  |
| `test_blank_sky_above_far_things_is_no_obstacle` | pass | 0.886 |  |

### `drone_sim` · `test_ttc` (8)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_growth_of_a_known_flow_field` | pass | 0.001 |  |
| `test_approaching_a_wall` | pass | 0.143 |  |
| `test_closer_wall_gives_shorter_time` | pass | 0.264 |  |
| `test_hovering_is_never` | pass | 0.134 |  |
| `test_backing_away_is_never` | pass | 0.138 |  |
| `test_sideways_drift_is_not_an_obstacle` | pass | 0.135 |  |
| `test_plain_wall_gives_no_answer` | pass | 0.005 |  |
| `test_first_frame_gives_no_answer` | pass | 0.001 |  |

### `drone_sim` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 0.312 |  |

### `drone_teleop` · `test_flake8` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_flake8` | pass | 0.280 |  |

### `drone_teleop` · `test_mypy` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_mypy` | pass | 6.245 |  |

### `drone_teleop` · `test_pep257` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_pep257` | pass | 0.044 |  |

### `drone_teleop` · `test_radio_teleop` (24)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_switch_off_publishes_nothing` | pass | 0.122 |  |
| `test_engage_after_hold` | pass | 0.073 |  |
| `test_no_engage_before_hold` | pass | 0.016 |  |
| `test_bounce_while_arming_does_not_engage` | pass | 0.016 |  |
| `test_engages_once_bounce_settles` | pass | 0.017 |  |
| `test_off_is_immediate` | pass | 0.017 |  |
| `test_bounce_while_disarming_does_not_reengage` | pass | 0.017 |  |
| `test_engage_refused_with_throttle_off_centre` | pass | 0.016 |  |
| `test_throttle_moves_freely_once_engaged` | pass | 0.017 |  |
| `test_sticks_scaled_to_limits` | pass | 0.017 |  |
| `test_deadband_gives_zero` | pass | 0.016 |  |
| `test_reengage_needs_throttle_centred_again` | pass | 0.018 |  |
| `test_switch_at_threshold_is_off` | pass | 0.015 |  |
| `test_missing_arm_axis_is_off` | pass | 0.015 |  |
| `test_arm_switch_arms_the_fc_once` | pass | 0.016 |  |
| `test_arm_switch_off_disarms_even_in_flight` | pass | 0.017 |  |
| `test_arm_switch_on_at_start_must_be_cycled` | pass | 0.017 |  |
| `test_arming_refused_with_throttle_off_centre` | pass | 0.017 |  |
| `test_arm_alone_does_not_take_over` | pass | 0.016 |  |
| `test_takeover_alone_does_nothing` | pass | 0.016 |  |
| `test_takeover_with_arm_on_engages_after_hold` | pass | 0.017 |  |
| `test_takeover_off_releases_at_once` | pass | 0.017 |  |
| `test_arm_off_releases_even_with_takeover_on` | pass | 0.018 |  |
| `test_missing_takeover_axis_is_off` | pass | 0.017 |  |

### `drone_teleop` · `test_xmllint` (1)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_xmllint` | pass | 0.230 |  |

### `telemetry` · `test_capture_copies` (2)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_recordings_are_where_this_test_looks` | pass | 0.001 |  |
| `test_copies_in_ros2_match_the_recordings` | pass | 0.005 |  |

### `telemetry` · `test_captures` (47)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_recording_header[flat_still]` | pass | 0.002 |  |
| `test_recording_header[tilted]` | pass | 0.001 |  |
| `test_recording_header[radio_off]` | pass | 0.002 |  |
| `test_recording_header[flow_moving]` | pass | 0.002 |  |
| `test_timeouts_have_no_frame[flat_still]` | pass | 0.002 |  |
| `test_timeouts_have_no_frame[tilted]` | pass | 0.002 |  |
| `test_timeouts_have_no_frame[radio_off]` | pass | 0.003 |  |
| `test_timeouts_have_no_frame[flow_moving]` | pass | 0.002 |  |
| `test_every_good_reply_is_whole_with_a_valid_crc[flat_still]` | pass | 0.006 |  |
| `test_every_good_reply_is_whole_with_a_valid_crc[tilted]` | pass | 0.005 |  |
| `test_every_good_reply_is_whole_with_a_valid_crc[radio_off]` | pass | 0.005 |  |
| `test_every_good_reply_is_whole_with_a_valid_crc[flow_moving]` | pass | 0.005 |  |
| `test_parser_reads_every_good_reply[flat_still]` | pass | 0.006 |  |
| `test_parser_reads_every_good_reply[tilted]` | pass | 0.005 |  |
| `test_parser_reads_every_good_reply[radio_off]` | pass | 0.005 |  |
| `test_parser_reads_every_good_reply[flow_moving]` | pass | 0.006 |  |
| `test_parser_rejects_every_damaged_reply[flat_still]` | pass | 0.002 |  |
| `test_parser_rejects_every_damaged_reply[tilted]` | pass | 0.001 |  |
| `test_parser_rejects_every_damaged_reply[radio_off]` | pass | 0.002 |  |
| `test_parser_rejects_every_damaged_reply[flow_moving]` | pass | 0.001 |  |
| `test_every_good_reply_decodes_fully[flat_still]` | pass | 0.002 |  |
| `test_every_good_reply_decodes_fully[tilted]` | pass | 0.002 |  |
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
| `test_real_attitude[24583e006c000600d20188ff650184-46.6--12.0-357]` | pass | 0.001 |  |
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
| `test_short_or_odd_payload_only_raises_what_poll_catches[inav_status]` | pass | 0.002 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[inav_analog]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[opflow]` | pass | 0.000 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[rangefinder]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[local_pose]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[nav_status]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[link_stats]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[api_version]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[fc_variant]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[fc_version]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[board_info]` | pass | 0.001 |  |
| `test_short_or_odd_payload_only_raises_what_poll_catches[craft_name]` | pass | 0.001 |  |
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
| `test_status_and_arming_match_reference` | pass | 0.005 |  |
| `test_rangefinder_matches_reference` | pass | 0.004 |  |
| `test_local_pose_matches_reference` | pass | 0.005 |  |
| `test_rc_matches_reference` | pass | 0.004 |  |
| `test_frame_round_trip_and_crc` | pass | 0.001 |  |
| `test_error_reply_is_flagged` | pass | 0.000 |  |
| `test_bench_run_writes_csv` | pass | 2.788 |  |
| `test_logbook_run_keeps_the_wifi_rtt_columns` | pass | 0.280 |  |
| `test_capture_replays_like_the_real_recordings` | pass | 0.228 |  |
| `test_capture_refreshes_copies_with_the_same_name` | pass | 0.002 |  |
| `test_busy_serial_port_is_detected` | pass | 0.056 |  |

### `telemetry` · `test_msp_frame` (32)

| Test | Result | Time (s) | Note |
| --- | --- | --- | --- |
| `test_crc_standard_check_value` | pass | 0.000 |  |
| `test_crc_of_nothing_is_zero` | pass | 0.000 |  |
| `test_crc_matches_real_drone_frames[24583e0001000300000205a6]` | pass | 0.000 |  |
| `test_crc_matches_real_drone_frames[24583e0002000400494e415694]` | pass | 0.001 |  |
| `test_crc_matches_real_drone_frames[24583e006c000600f7ffc0ff300089]` | pass | 0.001 |  |
| `test_crc_matches_real_drone_frames[24583e0000201600ff013200a3000d00000002041000000200000000000007]` | pass | 0.001 |  |
| `test_crc_matches_real_drone_frames[24583e00022018004050063e00e90300000c000000cf0000000000000052000072]` | pass | 0.001 |  |
| `test_crc_matches_real_drone_frames[24583e00012009005c2e00090000000000c3]` | pass | 0.000 |  |
| `test_crc_detects_a_single_flipped_bit` | pass | 0.001 |  |
| `test_request_frame_layout` | pass | 0.000 |  |
| `test_request_frame_with_payload` | pass | 0.000 |  |
| `test_v2_command_ids_are_two_bytes_little_endian[1-1-0]` | pass | 0.001 |  |
| `test_v2_command_ids_are_two_bytes_little_endian[8192-0-32]` | pass | 0.001 |  |
| `test_v2_command_ids_are_two_bytes_little_endian[8193-1-32]` | pass | 0.001 |  |
| `test_v2_command_ids_are_two_bytes_little_endian[8736-32-34]` | pass | 0.000 |  |
| `test_request_matches_the_reply_header` | pass | 0.001 |  |
| `test_parses_a_real_reply` | pass | 0.001 |  |
| `test_back_to_back_replies_come_out_in_order` | pass | 0.000 |  |
| `test_garbage_before_a_frame_is_skipped` | pass | 0.000 |  |
| `test_bad_crc_is_dropped_and_the_next_frame_still_parses` | pass | 0.001 |  |
| `test_error_reply_is_reported_not_ok` | pass | 0.000 |  |
| `test_own_request_echoed_back_is_ignored` | pass | 0.000 |  |
| `test_impossible_size_is_skipped` | pass | 0.000 |  |
| `test_incomplete_frame_waits_for_the_rest` | pass | 0.000 |  |
| `test_marker_split_across_two_reads` | pass | 0.000 |  |
| `test_valid_reply_inside_a_corrupt_one_is_recovered` | pass | 0.001 |  |
| `test_request_sends_the_frame_and_returns_the_payload` | pass | 0.000 |  |
| `test_reply_split_over_several_reads` | pass | 0.000 |  |
| `test_stale_reply_to_another_command_is_skipped` | pass | 0.000 |  |
| `test_error_reply_returns_not_ok` | pass | 0.000 |  |
| `test_no_reply_times_out` | pass | 0.205 |  |
| `test_closed_connection_raises` | pass | 0.001 |  |

## Warnings in the output

Lines mentioning a warning (node log lines at WARN level left out: those are the behaviour under test):

```text
../project/telemetry/tests/test_decoders.py::test_every_battery_state[1-warning] PASSED [ 36%]
Warning: This process (pid=2486) is multi-threaded, use of fork() may lead to deadlocks in the child.
Warning: This process (pid=2603) is multi-threaded, use of fork() may lead to deadlocks in the child.
```

## Console summary lines

Packages are tested in parallel, so these lines interleave.

```text
Finished <<< drone_interfaces [0.90s]
========================= 2 passed, 1 skipped in 0.41s =========================
Finished <<< drone_perception [2.02s]
======================= 28 passed, 16 warnings in 8.03s ========================
============================== 13 passed in 8.39s ==============================
============================== 21 passed in 7.88s ==============================
============================== 68 passed in 7.81s ==============================
======================== 12 passed, 1 skipped in 7.69s =========================
Finished <<< drone_teleop [11.5s]
Finished <<< drone_safety [11.5s]
Finished <<< drone_dashboard [10.6s]
Finished <<< drone_mission [10.7s]
Finished <<< drone_monitoring [10.9s]
================= 109 passed, 1 skipped, 16 warnings in 26.62s =================
Finished <<< drone_sim [29.8s]
100% tests passed, 0 tests failed out of 11
100% tests passed, 0 tests failed out of 9
Summary: 10 packages finished [3min 12s]
Summary: 488 tests, 0 errors, 0 failures, 3 skipped
```

Full output: `console.log.gz` (`zcat console.log.gz | less`). Every test case, with any failure message: `results.json`.
