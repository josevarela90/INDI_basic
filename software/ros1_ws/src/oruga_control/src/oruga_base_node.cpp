#include <ros/ros.h>
#include <geometry_msgs/Twist.h>
#include <std_msgs/Float64MultiArray.h>

#include <boost/asio.hpp>
#include <boost/system/system_error.hpp>

#include <string>
#include <sstream>
#include <vector>
#include <mutex>
#include <iomanip>

#include <fcntl.h>   // fcntl
#include <unistd.h>  // close

using boost::asio::serial_port_base;

class OrugaBaseNode {
public:
  OrugaBaseNode(ros::NodeHandle& nh, ros::NodeHandle& pnh)
  : io_(),
    serial_(io_),
    last_cmd_time_(ros::Time(0))
  {
    // Parámetros
    pnh.param<std::string>("port", port_, "/dev/ttyACM0");
    pnh.param<int>("baud", baud_, 115200);
    pnh.param<double>("r", r_, 0.0270);
    pnh.param<double>("b", b_, 0.0950);
    pnh.param<std::string>("frame_id", frame_id_, "base_link");
    pnh.param<std::string>("cmd_term", cmd_term_, std::string("\n")); // "", "\n" o "\r\n"
    pnh.param<bool>("debug_raw", debug_raw_, false);

    openSerial_();

    twist_pub_  = nh.advertise<geometry_msgs::Twist>("oruga/vel", 10);
    wheels_pub_ = nh.advertise<std_msgs::Float64MultiArray>("oruga/wheels_meas", 10);
    cmd_sub_    = nh.subscribe("cmd_vel", 10, &OrugaBaseNode::cmdVelCb_, this);

    // Timer 100 ms
    timer_ = nh.createTimer(ros::Duration(0.1), &OrugaBaseNode::timerCb_, this);
  }

private:
  void openSerial_() {
    try {
      serial_.open(port_);
      serial_.set_option(serial_port_base::baud_rate(baud_));
      serial_.set_option(serial_port_base::character_size(8));
      serial_.set_option(serial_port_base::parity(serial_port_base::parity::none));
      serial_.set_option(serial_port_base::stop_bits(serial_port_base::stop_bits::one));
      serial_.set_option(serial_port_base::flow_control(serial_port_base::flow_control::none));

      // NO bloqueante
      int fd = serial_.lowest_layer().native_handle();
      if (fd >= 0) {
        int flags = fcntl(fd, F_GETFL, 0);
        if (flags != -1) {
          if (fcntl(fd, F_SETFL, flags | O_NONBLOCK) == -1) {
            ROS_WARN("No se pudo activar O_NONBLOCK en el serial");
          }
        }
      }

      ROS_INFO("Serial abierto en %s @ %d, reseteando Arduino y esperando...", port_.c_str(), baud_);
      ros::Duration(3.0).sleep(); // darle tiempo al reset del Arduino

      // Handshake: pedir hasta ver el primer frame A...R (máx 3 s)
      ros::Time t0 = ros::Time::now();
      while (ros::ok() && (ros::Time::now() - t0).toSec() < 3.0) {
        writeRaw_(std::string("D") + cmd_term_);
        std::string frame;
        if (readFrame_(frame)) {
          double wr, wl;
          if (parseABR_(frame, wr, wl)) {
            ROS_INFO("Handshake OK: frame inicial: %s", frame.c_str());
            break;
          }
        }
        ros::Duration(0.1).sleep();
      }

    } catch (const boost::system::system_error& e) {
      ROS_FATAL("No se pudo abrir el puerto %s: %s", port_.c_str(), e.what());
      throw;
    }
  }

  void cmdVelCb_(const geometry_msgs::Twist::ConstPtr& msg) {
    std::lock_guard<std::mutex> lk(mtx_);
    v_cmd_ = msg->linear.x;
    w_cmd_ = msg->angular.z;
    last_cmd_time_ = ros::Time::now();

    double w_r = (v_cmd_ + b_ * w_cmd_) / r_;
    double w_l = (v_cmd_ - b_ * w_cmd_) / r_;
    sendWheelCommand_(w_r, w_l);
  }

  void timerCb_(const ros::TimerEvent&) {
    {
      std::lock_guard<std::mutex> lk(mtx_);
      if ((ros::Time::now() - last_cmd_time_).toSec() > 0.5) {
        v_cmd_ = 0.0; w_cmd_ = 0.0;
      }
      double w_r = (v_cmd_ + b_ * w_cmd_) / r_;
      double w_l = (v_cmd_ - b_ * w_cmd_) / r_;
      sendWheelCommand_(w_r, w_l);
    }

    // Pedir datos periódicamente
    writeRaw_(std::string("D") + cmd_term_);

    std::string frame;
    if (readFrame_(frame)) {
      double wr_meas = 0.0, wl_meas = 0.0;
      if (parseABR_(frame, wr_meas, wl_meas)) {
        double v = r_ * (wr_meas + wl_meas) * 0.5;
        double w = (r_ * (wr_meas - wl_meas)) / (2.0 * b_);

        geometry_msgs::Twist twist;
        twist.linear.x  = v;
        twist.angular.z = w;
        twist_pub_.publish(twist);

        std_msgs::Float64MultiArray mm;
        mm.data = {wr_meas, wl_meas};
        wheels_pub_.publish(mm);
      }
    }
  }

  void writeRaw_(const std::string& s) {
    try {
      boost::asio::write(serial_, boost::asio::buffer(s.c_str(), s.size()));
    } catch (const boost::system::system_error& e) {
      ROS_ERROR_THROTTLE(2.0, "Error escribiendo en serial: %s", e.what());
    }
  }

  void sendWheelCommand_(double w_right, double w_left) {
    std::ostringstream oss;
    oss.setf(std::ios::fixed);
    oss.precision(6);
    oss << "I" << w_right << "B" << w_left << "F" << cmd_term_;
    writeRaw_(oss.str());
  }

  // Dump de bytes crudos (hex y ASCII) para debug
  void dumpRaw_(const uint8_t* data, std::size_t n) {
    if (!debug_raw_ || n == 0) return;
    std::ostringstream hex, asc;
    hex << std::hex << std::setfill('0');
    for (std::size_t i = 0; i < n; ++i) {
      hex << std::setw(2) << static_cast<int>(data[i]) << ' ';
      char c = static_cast<char>(data[i]);
      asc << (std::isprint(static_cast<unsigned char>(c)) ? c : '.');
    }
    ROS_INFO_STREAM_THROTTLE(0.5, "[RAW HEX] " << hex.str() << "   [ASCII] " << asc.str());
  }

  bool readFrame_(std::string& out) {
    try {
      uint8_t tmp[256];
      boost::system::error_code ec;
      std::size_t n = serial_.read_some(boost::asio::buffer(tmp, sizeof(tmp)), ec);

      if (!ec && n > 0) {
        dumpRaw_(tmp, n); // debug crudo
        buffer_.append(reinterpret_cast<char*>(tmp), n);
      } else if (ec == boost::asio::error::would_block || ec == boost::asio::error::try_again) {
        // no data now
      } else if (ec) {
        ROS_ERROR_THROTTLE(2.0, "Error leyendo serial: %s", ec.message().c_str());
      }
    } catch (const boost::system::system_error& e) {
      ROS_ERROR_THROTTLE(2.0, "Excepción leyendo serial: %s", e.what());
    }

    // Buscar A...R (ignoramos \r,\n u otros)
    std::size_t a_pos = buffer_.find('A');
    if (a_pos == std::string::npos) {
      if (buffer_.size() > 1024) buffer_.erase(0, buffer_.size() - 512);
      return false;
    }
    std::size_t r_pos = buffer_.find('R', a_pos + 1);
    if (r_pos == std::string::npos) {
      if (a_pos > 0) buffer_.erase(0, a_pos);
      return false;
    }

    out = buffer_.substr(a_pos, r_pos - a_pos + 1);
    buffer_.erase(0, r_pos + 1);
    return true;
  }

  bool parseABR_(const std::string& frame, double& w1, double& w2) {
    std::size_t a = frame.find('A');
    std::size_t b = frame.find('B', a + 1);
    std::size_t r = frame.find('R', b + 1);
    if (a == std::string::npos || b == std::string::npos || r == std::string::npos) {
      ROS_WARN_THROTTLE(2.0, "Frame inválido: '%s'", frame.c_str());
      return false;
    }
    std::string s_wr = frame.substr(a + 1, b - (a + 1));
    std::string s_wl = frame.substr(b + 1, r - (b + 1));

    try {
      w1 = std::stod(s_wr); // acepta decimal con '.'
      w2 = std::stod(s_wl);
      return true;
    } catch (...) {
      ROS_WARN_THROTTLE(2.0, "No se pudo parsear wr/wl: '%s'", frame.c_str());
      return false;
    }
  }

private:
  // ROS
  ros::Publisher   twist_pub_;
  ros::Publisher   wheels_pub_;
  ros::Subscriber  cmd_sub_;
  ros::Timer       timer_;

  // Serial
  boost::asio::io_service io_;
  boost::asio::serial_port serial_;
  std::string port_;
  int baud_;
  std::string buffer_;

  // Kinemática
  double r_;
  double b_;
  std::string frame_id_;

  // Config
  std::string cmd_term_;
  bool debug_raw_{false};

  // Estado
  std::mutex mtx_;
  double v_cmd_{0.0};
  double w_cmd_{0.0};
  ros::Time last_cmd_time_;
};

int main(int argc, char** argv) {
  ros::init(argc, argv, "oruga_base_node");
  ros::NodeHandle nh;
  ros::NodeHandle pnh("~");
  try {
    OrugaBaseNode node(nh, pnh);
    ros::spin();
  } catch (...) {
    return 1;
  }
  return 0;
}
