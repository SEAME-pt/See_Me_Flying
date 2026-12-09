// fc_bridge v0. Parameter backend:
//   sim:  fc/setpoint_velocity (TwistStamped) -> clamp + timeout -> Gazebo Twist
//         Gazebo odometry -> fc/odom, fc/attitude, fc/range
//   inav: reads INAV over MSP through esp-link (inav_link.*) -> fc/odom,
//         fc/attitude, fc/range, fc/optical_flow, fc/battery, fc/rc,
//         fc/motors, and
//         armed and link state in fc/status. fc/arm is refused: on the real
//         drone only the radio arms. Nothing of the sim (Gazebo topics,
//         enable) exists here.
//         Setpoints: with rc_override false (the default) they go nowhere.
//         With it true, fc/setpoint_velocity -> clamp + timeout -> sticks
//         (inav_sticks.*) -> MSP_SET_RAW_RC; holding sends centred
//         sticks. INAV uses them only while the radio's MSP RC OVERRIDE
//         switch is on, and goes back to the radio about 1 s after they stop.
//         No reply from INAV within telemetry_timeout_s also sends centred
//         sticks: the setpoints were computed from state that is now too old.
//         No setpoint within setpoint_timeout_s sends centred sticks with the
//         throttle at 1000: in NAV ALTHOLD a descent, on the ground idle.
//         Throttle gate: the throttle stays at idle (1000) unless a status at
//         most althold_timeout_s old says INAV is in NAV ALTHOLD, where
//         centred throttle means hold height. Without it, centred is about
//         half power. Props-off bench scripts that want raw throttle set
//         throttle_without_althold; holding then sends 1000 as well.
//   Both: fc/arm, fc/hold (std_srvs/SetBool) and fc/status (drone_interfaces/FcStatus)
//
// Publishes every tick, not only on new setpoints: Gazebo's velocity
// controller keeps following the last command it got, so on timeout we
// must actively send zero. That explicit zero is the failsafe.
//
// State is shaped like what INAV reports with optical flow + rangefinder,
// not like the perfect pose Gazebo knows: horizontal position is integrated
// from noisy velocity and drifts, and height comes from a rangefinder with
// limits. Code above fc_bridge then can't come to rely on what the real
// drone won't have.

#include <algorithm>
#include <chrono>
#include <cmath>
#include <limits>
#include <memory>
#include <optional>
#include <random>
#include <stdexcept>
#include <string>

#include "drone_interfaces/msg/fc_status.hpp"
#include "drone_interfaces/msg/optical_flow.hpp"
#include "geometry_msgs/msg/quaternion_stamped.hpp"
#include "geometry_msgs/msg/twist.hpp"
#include "geometry_msgs/msg/twist_stamped.hpp"
#include "nav_msgs/msg/odometry.hpp"
#include "drone_interfaces/msg/motor_outputs.hpp"
#include "drone_interfaces/msg/rc_channels.hpp"
#include "inav_link.hpp"
#include "inav_sticks.hpp"
#include "rclcpp/rclcpp.hpp"
#include "sensor_msgs/msg/battery_state.hpp"
#include "sensor_msgs/msg/range.hpp"
#include "std_msgs/msg/bool.hpp"
#include "std_msgs/msg/float64.hpp"
#include "std_srvs/srv/set_bool.hpp"

using namespace std::chrono_literals;
using drone_interfaces::msg::FcStatus;
using drone_interfaces::msg::MotorOutputs;
using drone_interfaces::msg::OpticalFlow;
using drone_interfaces::msg::RcChannels;
using geometry_msgs::msg::Quaternion;
using geometry_msgs::msg::QuaternionStamped;
using geometry_msgs::msg::Twist;
using geometry_msgs::msg::TwistStamped;
using nav_msgs::msg::Odometry;
using sensor_msgs::msg::BatteryState;
using sensor_msgs::msg::Range;
using std_msgs::msg::Bool;
using std_srvs::srv::SetBool;

namespace
{
bool all_finite(const Twist & t)
{
  return std::isfinite(t.linear.x) && std::isfinite(t.linear.y) &&
         std::isfinite(t.linear.z) && std::isfinite(t.angular.x) &&
         std::isfinite(t.angular.y) && std::isfinite(t.angular.z);
}

// Rotate a body-frame vector into the world frame: v' = q v q*.
void body_to_world(const Quaternion & q, double & x, double & y, double & z)
{
  const double tx = 2.0 * (q.y * z - q.z * y);
  const double ty = 2.0 * (q.z * x - q.x * z);
  const double tz = 2.0 * (q.x * y - q.y * x);
  const double rx = x + q.w * tx + (q.y * tz - q.z * ty);
  const double ry = y + q.w * ty + (q.z * tx - q.x * tz);
  const double rz = z + q.w * tz + (q.x * ty - q.y * tx);
  x = rx; y = ry; z = rz;
}

Quaternion from_rpy(double roll, double pitch, double yaw)
{
  const double cr = std::cos(roll / 2), sr = std::sin(roll / 2);
  const double cp = std::cos(pitch / 2), sp = std::sin(pitch / 2);
  const double cy = std::cos(yaw / 2), sy = std::sin(yaw / 2);
  Quaternion q;
  q.w = cr * cp * cy + sr * sp * sy;
  q.x = sr * cp * cy - cr * sp * sy;
  q.y = cr * sp * cy + sr * cp * sy;
  q.z = cr * cp * sy - sr * sp * cy;
  return q;
}
}  // namespace

class FcBridge : public rclcpp::Node
{
public:
  FcBridge()
  : Node("fc_bridge")
  {
    backend_ = declare_parameter<std::string>("backend", "sim");
    if (backend_ != "sim" && backend_ != "inav") {
      throw std::invalid_argument("backend must be sim or inav, not '" + backend_ + "'");
    }
    const bool sim = backend_ == "sim";
    const auto gz_twist_topic =
      declare_parameter<std::string>("gz_twist_topic", "/X3/gazebo/command/twist");
    const auto gz_enable_topic =
      declare_parameter<std::string>("gz_enable_topic", "/X3/enable");
    const double rate_hz = declare_parameter<double>("rate_hz", 20.0);
    declare_parameter<double>("setpoint_timeout_s", 0.3);
    declare_parameter<double>("max_speed_xy", 0.5);   // m/s
    declare_parameter<double>("max_speed_z", 0.3);    // m/s
    declare_parameter<double>("max_yaw_rate", 1.0);   // rad/s
    const auto sim_odom_topic =
      declare_parameter<std::string>("sim_odom_topic", "/X3/odom");
    declare_parameter<double>("flow_vel_noise", 0.02);  // m/s, white noise on velocity
    declare_parameter<double>("flow_drift", 0.002);     // m/s per sqrt(s), random-walk bias
    publish_odom_ = declare_parameter<bool>("publish_odom", true);  // false: the estimator publishes fc/odom
    // Sim only: on the real drone INAV is the estimator, and fc/odom is its pose.
    if (!sim && !publish_odom_) {
      RCLCPP_WARN(get_logger(), "publish_odom false ignored with backend inav: fc/odom is INAV's pose");
      publish_odom_ = true;
    }

    // Rangefinder defaults: the MicoAir MTF-02P on the real drone (2 cm to 6 m,
    // 4 deg full cone), the same as drone_bringup/config/sim.yaml. range_noise
    // is only used by the sim.
    declare_parameter<double>("range_noise", 0.005);    // m
    declare_parameter<double>("range_min", 0.02);       // m
    declare_parameter<double>("range_max", 6.0);        // m
    declare_parameter<double>("range_fov", 0.070);      // rad, full cone
    // Sim: true when nothing arms it (no radio); the launch sets it. inav: unknown
    // until MSP reports it, so false.
    const bool armed_at_start = declare_parameter<bool>("armed_at_start", true);
    armed_ = sim && armed_at_start;

    if (sim) {
      cmd_pub_ = create_publisher<Twist>(gz_twist_topic, 10);
      enable_pub_ = create_publisher<Bool>(gz_enable_topic, 10);
    }
    // unused by default now that estimator is set up
    if (publish_odom_) {
      odom_pub_ = create_publisher<Odometry>("fc/odom", 10);
    }
    attitude_pub_ = create_publisher<QuaternionStamped>("fc/attitude", 10);
    range_pub_ = create_publisher<Range>("fc/range", 10);
    status_pub_ = create_publisher<FcStatus>("fc/status", 10);
    arm_srv_ = create_service<SetBool>(
      "fc/arm", [this](SetBool::Request::SharedPtr req, SetBool::Response::SharedPtr res) {
        if (backend_ != "sim") {
          // The real drone arms from the radio only; ROS can't arm or disarm it.
          res->success = false;
          res->message = "arming is on the radio (backend " + backend_ + ")";
          RCLCPP_WARN(get_logger(), "fc/arm refused: %s", res->message.c_str());
          return;
        }
        if (armed_ != req->data) {
          armed_ = req->data;
          RCLCPP_INFO(get_logger(), armed_ ? "Armed (fc/arm)" : "Disarmed (fc/arm)");
          keep_enabled();
          publish_status();
        }
        res->success = true;
        res->message = armed_ ? "armed" : "disarmed";
      });
    hold_srv_ = create_service<SetBool>(
      "fc/hold", [this](SetBool::Request::SharedPtr req, SetBool::Response::SharedPtr res) {
        if (holding_ != req->data) {
          holding_ = req->data;
          RCLCPP_WARN(get_logger(), holding_ ?
            "Hold on (fc/hold): ignoring setpoints, sending zero" :
            "Hold off (fc/hold): following setpoints again");
          publish_status();
        }
        res->success = true;
        res->message = holding_ ? "holding" : "not holding";
      });
    if (sim) {
      sim_odom_sub_ = create_subscription<Odometry>(
        sim_odom_topic, rclcpp::SensorDataQoS(),
        [this](const Odometry & msg) {on_sim_odom(msg);});
        // The top of whatever is under the drone (flow_model, from the world's
        // surfaces file): the rangefinder measures down to it, not to the floor.
        // Nothing published (a world without a surfaces file): the floor, 0.
        surface_sub_ = create_subscription<std_msgs::msg::Float64>(
          "sim/surface_height", 10,
          [this](const std_msgs::msg::Float64 & msg) {surface_height_ = msg.data;});
    } else {
      inav::LinkConfig link;
      link.host = declare_parameter<std::string>("msp_host", link.host);
      link.port = static_cast<uint16_t>(declare_parameter<int>("msp_port", link.port));
      link.reply_timeout_s = declare_parameter<double>("msp_timeout_s", link.reply_timeout_s);
      // Older replies than this: hold (centred sticks) until INAV answers again.
      declare_parameter<double>("telemetry_timeout_s", 0.3);
      // The throttle gate closes when no status said NAV ALTHOLD for this long
      // (about when INAV itself drops MSP RC OVERRIDE without frames).
      declare_parameter<double>("althold_timeout_s", 1.0);
      telemetry_stale_ = true;   // nothing received yet
      rc_override_ = declare_parameter<bool>("rc_override", false);
      // Props off only: send the throttle stick without NAV ALTHOLD (raw throttle).
      throttle_without_althold_ = declare_parameter<bool>("throttle_without_althold", false);
      if (rc_override_ && throttle_without_althold_) {
        RCLCPP_WARN(get_logger(), "throttle_without_althold: the throttle stick is sent "
          "without NAV ALTHOLD, as raw throttle. Props off only");
      }
      flow_pub_ = create_publisher<OpticalFlow>("fc/optical_flow", 10);
      battery_pub_ = create_publisher<BatteryState>("fc/battery", 10);
      rc_pub_ = create_publisher<RcChannels>("fc/rc", 10);
      motors_pub_ = create_publisher<MotorOutputs>("fc/motors", 10);
      if (rc_override_) {
        RCLCPP_WARN(get_logger(), "Backend inav: reading INAV over MSP at %s:%u, and sending "
          "setpoints as sticks (rc_override). INAV uses them while the radio's MSP RC "
          "OVERRIDE switch is on", link.host.c_str(), static_cast<unsigned>(link.port));
      } else {
        RCLCPP_INFO(get_logger(), "Backend inav: reading INAV over MSP at %s:%u. Listen-only: "
          "setpoints go nowhere (rc_override false)", link.host.c_str(),
          static_cast<unsigned>(link.port));
      }
      link_ = std::make_unique<inav::InavLink>(
        link, [this](inav::InavLink::Level level, const std::string & text) {
          if (level == inav::InavLink::Level::INFO) {
            RCLCPP_INFO(get_logger(), "%s", text.c_str());
          } else if (level == inav::InavLink::Level::WARN) {
            RCLCPP_WARN(get_logger(), "%s", text.c_str());
          } else {
            RCLCPP_ERROR(get_logger(), "%s", text.c_str());
          }
        });
      link_->start();
      inav_timer_ = create_timer(
        std::chrono::duration<double>(1.0 / rate_hz), [this]() {publish_inav();});
    }

    sub_ = create_subscription<TwistStamped>(
      "fc/setpoint_velocity", rclcpp::SensorDataQoS(),
      [this](const TwistStamped & msg) {
        if (!all_finite(msg.twist)) {
          RCLCPP_WARN_THROTTLE(get_logger(), *get_clock(), 1000,
            "Rejected non-finite setpoint (NaN/inf): treating as stale");
          return;   // last_sp_ and last_rx_ unchanged, so the timeout still fires
        }
        last_sp_ = msg.twist;
        last_rx_ = now();
      });

    // create_timer runs on the node clock, so it follows Gazebo's /clock
    // when use_sim_time is true (and stops while the sim is paused).
    tick_timer_ = create_timer(
      std::chrono::duration<double>(1.0 / rate_hz), [this]() {tick();});
    enable_timer_ = create_timer(1s, [this]() {keep_enabled(); publish_status();});
  }

private:
  double param(const std::string & name) {return get_parameter(name).as_double();}

  void keep_enabled()
  {
    // Sim only. On the real drone, arming stays on the radio.
    if (!enable_pub_) {
      return;
    }
    Bool msg;
    msg.data = armed_;
    enable_pub_->publish(msg);
  }

  void publish_status()
  {
    FcStatus st;
    st.header.stamp = now();
    st.backend = backend_;
    st.armed = armed_;
    st.holding = holding_;
    st.following_setpoints = !stale_ && !holding_ && !telemetry_stale_;
    st.setpoint_age_s = last_rx_ ? static_cast<float>((now() - *last_rx_).seconds()) : -1.0f;
    st.range_valid = range_valid_;
    st.link_ok = true;
    st.state_age_s = 0.0f;
    if (link_) {
      const auto s = link_->state();
      st.link_ok = s.link_ok;
      st.state_age_s = s.last_reply == inav::Clock::time_point{} ? -1.0f :
        static_cast<float>(seconds_since(s.last_reply));
      st.rc_override_active = s.rc_override_active().value_or(false);
      st.rc_sent = s.sending_sticks;
      st.althold_active = althold_fresh(s);
      st.throttle_gated = rc_override_ && !throttle_without_althold_ && !st.althold_active;
      st.arming_blockers = inav::arming_blocker_names(arming_flags_);
    }
    status_pub_->publish(st);
  }

  void tick()
  {
    bool fresh = false;
    if (last_rx_) {
      const double age = (now() - *last_rx_).seconds();
      fresh = age >= 0.0 && age <= param("setpoint_timeout_s");  // age < 0: sim time was reset
    }

    if (fresh && stale_) {
      RCLCPP_INFO(get_logger(), "Setpoints received, following them");
    } else if (!fresh && !stale_) {
      RCLCPP_WARN(get_logger(), rc_override_ ?
        "Setpoint timeout: zero velocity, throttle 1000 (descend)" :
        "Setpoint timeout: holding (zero velocity)");
    }
    if (stale_ != !fresh) {
      stale_ = !fresh;
      publish_status();
    }

    const bool telemetry_fresh = telemetry_ok();
    if (telemetry_stale_ == telemetry_fresh) {
      telemetry_stale_ = !telemetry_fresh;
      if (telemetry_stale_) {
        RCLCPP_WARN(get_logger(), "No reply from INAV for over %.2f s: not following setpoints "
          "(centred sticks; throttle 1500 only while NAV ALTHOLD holds, else 1000)",
          param("telemetry_timeout_s"));
      } else {
        RCLCPP_INFO(get_logger(), "INAV is answering: setpoints can be followed");
      }
      publish_status();
    }

    const bool follow = fresh && telemetry_fresh && !holding_;
    if (cmd_pub_) {
      cmd_pub_->publish(follow ? clamp(last_sp_) : Twist());
    }
    if (link_ && rc_override_) {
      auto out = sticks(follow ? clamp(last_sp_) : Twist());
      if (!fresh || (!follow && throttle_without_althold_)) {
        // No setpoint from ROS: come down (in NAV ALTHOLD, a descent; on the
        // ground, idle). Holding with raw throttle too: centred is half power.
        out.throttle = msp::RC_MIN_US;
      }
      const bool throttle_ok = throttle_without_althold_ || althold_fresh(link_->state());
      link_->set_sticks(inav::gate_throttle(out, throttle_ok));
    }
  }

  // INAV reports NAV ALTHOLD on in its last status, at most althold_timeout_s
  // old. Longer than telemetry_timeout_s on purpose: a few late replies keep
  // the gate as it was instead of flipping the throttle between hold and idle.
  bool althold_fresh(const inav::LinkState & s)
  {
    return s.status.value && seconds_since(s.status.stamp) <= param("althold_timeout_s") &&
           s.althold_active().value_or(false);
  }

  // inav: INAV replied within telemetry_timeout_s. sim: always true.
  bool telemetry_ok()
  {
    if (!link_) {
      return true;
    }
    const auto s = link_->state();
    return s.last_reply != inav::Clock::time_point{} &&
           seconds_since(s.last_reply) <= param("telemetry_timeout_s");
  }

  // The clamped setpoint as sticks: the max_speed_* limits are full stick.
  msp::Sticks sticks(const Twist & t)
  {
    inav::VelocitySetpoint sp;
    sp.x = t.linear.x;
    sp.y = t.linear.y;
    sp.z = t.linear.z;
    sp.yaw_rate = t.angular.z;
    inav::StickConfig cfg;
    cfg.full_xy = param("max_speed_xy");
    cfg.full_z = param("max_speed_z");
    cfg.full_yaw = param("max_yaw_rate");
    try {
      return inav::sticks_from_setpoint(sp, cfg);
    } catch (const std::invalid_argument &) {
      RCLCPP_ERROR_THROTTLE(get_logger(), *get_clock(), 1000,
        "max_speed_xy, max_speed_z and max_yaw_rate must be positive: sending centred sticks");
      return msp::Sticks{};
    }
  }

  double noise(double stddev)
  {
    return stddev > 0.0 ? stddev * normal_(rng_) : 0.0;
  }

  void on_sim_odom(const Odometry & sim)
  {
    const rclcpp::Time stamp(sim.header.stamp);
    double dt = 0.0;
    if (last_odom_stamp_) {
      dt = (stamp - *last_odom_stamp_).seconds();
      if (dt <= 0.0 || dt > 0.5) {
        dt = 0.0;   // sim reset or a gap: don't integrate across it
      }
    }
    last_odom_stamp_ = stamp;
    const auto & q = sim.pose.pose.orientation;

    // Velocity as optical flow would measure it: body frame, noisy, with a
    // slowly wandering bias (the bias is what makes position drift).
    const double drift = param("flow_drift") * std::sqrt(dt);
    bias_x_ += noise(drift);
    bias_y_ += noise(drift);
    const double vn = param("flow_vel_noise");
    double vx = sim.twist.twist.linear.x + bias_x_ + noise(vn);
    double vy = sim.twist.twist.linear.y + bias_y_ + noise(vn);
    double vz = sim.twist.twist.linear.z + noise(vn);

    // Horizontal position: integrated from that velocity, never Gazebo's x, y.
    double wx = vx, wy = vy, wz = vz;
    body_to_world(q, wx, wy, wz);
    pos_x_ += wx * dt;
    pos_y_ += wy * dt;

    Odometry odom;
    odom.header.stamp = sim.header.stamp;
    odom.header.frame_id = "odom";
    odom.child_frame_id = "base_link";
    odom.pose.pose.position.x = pos_x_;
    odom.pose.pose.position.y = pos_y_;
    odom.pose.pose.position.z = sim.pose.pose.position.z;
    odom.pose.pose.orientation = q;
    odom.twist.twist.linear.x = vx;
    odom.twist.twist.linear.y = vy;
    odom.twist.twist.linear.z = vz;
    odom.twist.twist.angular = sim.twist.twist.angular;
    if (publish_odom_) {
      odom_pub_->publish(odom);
    }

    QuaternionStamped attitude;
    attitude.header = odom.header;
    attitude.quaternion = q;
    attitude_pub_->publish(attitude);

    // Rangefinder pointing down the body z axis: reads longer when tilted.
    // up_z is the world z component of the body z axis (1 when level). It sees
    // the surface under the drone: the floor, or a table top surface_height_ up.
    Range range;
    range.header.stamp = sim.header.stamp;
    range.header.frame_id = "rangefinder";
    range.radiation_type = Range::INFRARED;
    //added during MTF-02P rangefinder sim changes
    range.field_of_view = param("range_fov");
    range.variance = std::pow(param("range_noise"), 2);
    range.min_range = param("range_min");
    range.max_range = param("range_max");
    const double up_z = 1.0 - 2.0 * (q.x * q.x + q.y * q.y);
    const double r = up_z > 0.0 ?
      (sim.pose.pose.position.z - surface_height_) / up_z + noise(param("range_noise")) :
      std::numeric_limits<double>::infinity();   // upside down: no ground
    if (r > range.max_range) {
      range.range = std::numeric_limits<float>::infinity();    // REP 117: nothing in range
    } else if (r < range.min_range) {
      range.range = -std::numeric_limits<float>::infinity();   // REP 117: too close
    } else {
      range.range = r;
    }
    if (range_valid_ != std::isfinite(range.range)) {
      range_valid_ = std::isfinite(range.range);
      publish_status();
    }
    range_pub_->publish(range);
  }

  static double seconds_since(inav::Clock::time_point t)
  {
    return std::chrono::duration<double>(inav::Clock::now() - t).count();
  }

  // ROS time at which a reply arrived (the link stamps it on a steady clock).
  rclcpp::Time arrival(inav::Clock::time_point t)
  {
    return now() - rclcpp::Duration::from_seconds(seconds_since(t));
  }

  // Publishes what the link received since the last call. INAV's frames are
  // converted here, from the INAV 9.1.0 source (imu.c, the position estimator):
  //   roll and pitch: same sense as ROS (right side down, nose down positive)
  //   yaw: INAV gives a heading growing clockwise; ROS yaw is counter-clockwise
  //   position and velocity: INAV's local frame is North-East-Up; ROS odom here
  //     is x North, y West (= -East), z Up, so yaw 0 points along x
  //   optical flow: INAV's body axes and sign are already the ones
  //     drone_interfaces/OpticalFlow documents, so it passes through
  // To check on the bench: nose up reads negative pitch, turning clockwise
  // seen from above makes ROS yaw decrease.
  void publish_inav()
  {
    const auto s = link_->state();
    bool status_changed = false;

    if (s.status.count != seen_status_ && s.status.value) {
      seen_status_ = s.status.count;
      if (armed_ != s.status.value->armed()) {
        armed_ = s.status.value->armed();
        RCLCPP_INFO(get_logger(), armed_ ? "INAV reports armed" : "INAV reports disarmed");
        status_changed = true;
      }
      const uint32_t blockers = s.status.value->arming_blockers();
      if ((arming_flags_ & inav::ARMING_BLOCKERS) != blockers) {
        status_changed = true;
      }
      arming_flags_ = s.status.value->arming_flags;
    }
    if (link_ok_ != s.link_ok) {
      link_ok_ = s.link_ok;
      status_changed = true;
    }
    const bool override_active = s.rc_override_active().value_or(false);
    if (rc_override_active_ != override_active) {
      rc_override_active_ = override_active;
      RCLCPP_WARN(get_logger(), override_active ?
        "INAV reports MSP RC OVERRIDE on: it flies on fc_bridge's sticks" :
        "INAV reports MSP RC OVERRIDE off: the radio flies");
      status_changed = true;
    }
    if (rc_sent_ != s.sending_sticks) {
      rc_sent_ = s.sending_sticks;
      status_changed = true;
    }
    const bool althold = althold_fresh(s);
    if (althold_active_ != althold) {
      althold_active_ = althold;
      if (rc_override_) {
        RCLCPP_WARN(get_logger(), althold ?
          "INAV reports NAV ALTHOLD on: throttle follows the setpoints (climb rate)" :
          (throttle_without_althold_ ?
          "INAV reports NAV ALTHOLD off: throttle sent raw (throttle_without_althold)" :
          "INAV reports NAV ALTHOLD off: throttle held at idle"));
      }
      status_changed = true;
    }

    if (s.rc.count != seen_rc_ && s.rc.value) {
      seen_rc_ = s.rc.count;
      const auto & r = *s.rc.value;
      RcChannels rc;
      rc.header.stamp = arrival(s.rc.stamp);
      rc.roll = r.roll();
      rc.pitch = r.pitch();
      rc.yaw = r.yaw();
      rc.throttle = r.throttle();
      rc.channels = r.us;
      rc_pub_->publish(rc);
    }

    if (s.motors.count != seen_motors_ && s.motors.value) {
      seen_motors_ = s.motors.count;
      MotorOutputs motors;
      motors.header.stamp = arrival(s.motors.stamp);
      motors.motors = s.motors.value->us;
      motors_pub_->publish(motors);
    }

    if (s.pose.count != seen_pose_ && s.pose.value) {
      seen_pose_ = s.pose.count;
      const auto & p = *s.pose.value;
      Odometry odom;
      odom.header.stamp = arrival(s.pose.stamp);
      odom.header.frame_id = "odom";
      odom.child_frame_id = "base_link";
      odom.pose.pose.position.x = p.x;
      odom.pose.pose.position.y = -p.y;
      odom.pose.pose.position.z = p.z;
      const Quaternion q = from_rpy(p.roll, p.pitch, -p.yaw);
      odom.pose.pose.orientation = q;
      // INAV's velocity is in the earth frame; Odometry's twist is in the body
      // frame (as the sim backend publishes it): rotate by the inverse attitude.
      Quaternion inverse = q;
      inverse.x = -q.x; inverse.y = -q.y; inverse.z = -q.z;
      double vx = p.vx, vy = -p.vy, vz = p.vz;
      body_to_world(inverse, vx, vy, vz);
      odom.twist.twist.linear.x = vx;
      odom.twist.twist.linear.y = vy;
      odom.twist.twist.linear.z = vz;
      odom_pub_->publish(odom);

      QuaternionStamped attitude;
      attitude.header = odom.header;
      attitude.quaternion = q;
      attitude_pub_->publish(attitude);
    }

    if (s.flow.count != seen_flow_ && s.flow.value) {
      seen_flow_ = s.flow.count;
      const auto & f = *s.flow.value;
      OpticalFlow flow;
      flow.header.stamp = arrival(s.flow.stamp);
      flow.header.frame_id = "base_link";
      flow.quality = f.quality;
      flow.flow_rate_x = static_cast<float>(f.flow_rate_x);
      flow.flow_rate_y = static_cast<float>(f.flow_rate_y);
      flow.body_rate_x = static_cast<float>(f.body_rate_x);
      flow.body_rate_y = static_cast<float>(f.body_rate_y);
      flow_pub_->publish(flow);
    }

    if (s.range.count != seen_range_ && s.range.value) {
      seen_range_ = s.range.count;
      // INAV reports 0 cm, which looks like a distance, when no rangefinder
      // runs: only trust the reading while the status says one is fitted.
      const bool fitted = s.status.value && s.status.value->rangefinder_present();
      const auto state = s.range.value->state;
      if (fitted && state != inav::Rangefinder::State::NO_READING) {
        Range range;
        range.header.stamp = arrival(s.range.stamp);
        range.header.frame_id = "rangefinder";
        range.radiation_type = Range::INFRARED;
        range.field_of_view = param("range_fov");
        range.min_range = param("range_min");
        range.max_range = param("range_max");
        range.range = std::numeric_limits<float>::infinity();   // REP 117: nothing in range
        if (state == inav::Rangefinder::State::VALID) {
          // INAV passes on what the sensor sends, below its minimum too (1 cm
          // with the drone on the floor): the same limits as the sim.
          const double d = s.range.value->distance_m;
          if (d < range.min_range) {
            range.range = -std::numeric_limits<float>::infinity();   // REP 117: too close
          } else if (d <= range.max_range) {
            range.range = static_cast<float>(d);
          }
        }
        range_pub_->publish(range);
        if (range_valid_ != std::isfinite(range.range)) {
          range_valid_ = std::isfinite(range.range);
          status_changed = true;
        }
      } else if (range_valid_) {
        range_valid_ = false;
        status_changed = true;
      }
    }

    if (s.analog.count != seen_analog_ && s.analog.value) {
      seen_analog_ = s.analog.count;
      const auto & a = *s.analog.value;
      BatteryState battery;
      battery.header.stamp = arrival(s.analog.stamp);
      battery.voltage = static_cast<float>(a.voltage_v);
      battery.current = static_cast<float>(-a.current_a);   // ROS: negative while discharging
      battery.percentage = a.battery_pct / 100.0f;
      battery.present = a.battery_state != 3;               // 3: not present
      battery.power_supply_status = BatteryState::POWER_SUPPLY_STATUS_DISCHARGING;
      battery.power_supply_technology = BatteryState::POWER_SUPPLY_TECHNOLOGY_LIPO;
      battery.power_supply_health = a.battery_state == 2 ?   // 2: critical
        BatteryState::POWER_SUPPLY_HEALTH_DEAD : BatteryState::POWER_SUPPLY_HEALTH_GOOD;
      battery.charge = std::numeric_limits<float>::quiet_NaN();
      battery.capacity = std::numeric_limits<float>::quiet_NaN();
      battery.design_capacity = std::numeric_limits<float>::quiet_NaN();
      battery.temperature = std::numeric_limits<float>::quiet_NaN();
      battery.cell_voltage.assign(a.cell_count, std::numeric_limits<float>::quiet_NaN());
      battery_pub_->publish(battery);
    }

    if (status_changed) {
      publish_status();
    }
  }

  Twist clamp(const Twist & in)
  {
    Twist out;

    // Horizontal: cap the speed, keep the direction.
    const double vmax = param("max_speed_xy");
    const double norm = std::hypot(in.linear.x, in.linear.y);
    const double scale = (norm > vmax && norm > 0.0) ? vmax / norm : 1.0;
    out.linear.x = in.linear.x * scale;
    out.linear.y = in.linear.y * scale;

    const double zmax = param("max_speed_z");
    out.linear.z = std::clamp(in.linear.z, -zmax, zmax);

    const double wmax = param("max_yaw_rate");
    out.angular.z = std::clamp(in.angular.z, -wmax, wmax);

    return out;
  }

  rclcpp::Publisher<Twist>::SharedPtr cmd_pub_;
  rclcpp::Publisher<Bool>::SharedPtr enable_pub_;
  rclcpp::Publisher<Odometry>::SharedPtr odom_pub_;
  rclcpp::Publisher<QuaternionStamped>::SharedPtr attitude_pub_;
  rclcpp::Publisher<Range>::SharedPtr range_pub_;
  rclcpp::Subscription<Odometry>::SharedPtr sim_odom_sub_;
  rclcpp::Subscription<std_msgs::msg::Float64>::SharedPtr surface_sub_;   // sim only
  rclcpp::Publisher<FcStatus>::SharedPtr status_pub_;
  rclcpp::Publisher<OpticalFlow>::SharedPtr flow_pub_;
  rclcpp::Publisher<BatteryState>::SharedPtr battery_pub_;
  rclcpp::Publisher<RcChannels>::SharedPtr rc_pub_;
  rclcpp::Publisher<MotorOutputs>::SharedPtr motors_pub_;
  rclcpp::Service<SetBool>::SharedPtr arm_srv_;
  rclcpp::Service<SetBool>::SharedPtr hold_srv_;
  rclcpp::Subscription<TwistStamped>::SharedPtr sub_;
  rclcpp::TimerBase::SharedPtr tick_timer_;
  rclcpp::TimerBase::SharedPtr enable_timer_;
  rclcpp::TimerBase::SharedPtr inav_timer_;
  std::unique_ptr<inav::InavLink> link_;   // inav only
  bool link_ok_{false};
  bool rc_override_{false};          // parameter: send setpoints as sticks
  bool rc_override_active_{false};   // INAV's mode, as last reported
  uint32_t arming_flags_{0};          // INAV's, as last reported (inav backend)
  bool rc_sent_{false};
  bool throttle_without_althold_{false};   // parameter: props off only
  bool althold_active_{false};             // INAV's NAV ALTHOLD, from a fresh status
  uint64_t seen_status_{0}, seen_pose_{0}, seen_flow_{0}, seen_range_{0}, seen_analog_{0};
  uint64_t seen_rc_{0}, seen_motors_{0};

  std::string backend_;
  Twist last_sp_;
  std::optional<rclcpp::Time> last_rx_;
  bool stale_{true};
  bool telemetry_stale_{false};   // inav: no reply from INAV within telemetry_timeout_s
  bool armed_{true};
  bool holding_{false};
  bool range_valid_{false};
  double surface_height_{0.0};   // sim: m, top of what is under the drone

  std::mt19937 rng_{42};   // fixed seed: the same run drifts the same way
  std::normal_distribution<double> normal_{0.0, 1.0};
  std::optional<rclcpp::Time> last_odom_stamp_;
  double pos_x_{0.0}, pos_y_{0.0};
  double bias_x_{0.0}, bias_y_{0.0};
  bool publish_odom_{true};
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<FcBridge>());
  rclcpp::shutdown();
  return 0;
}