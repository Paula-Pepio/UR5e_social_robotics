#!/bin/bash

# Load ROS 2 Humble and the project environment when available.
source /opt/ros/humble/setup.bash

if [ -f /root/UR5e_social_robotics/install/setup.bash ]; then
  source /root/UR5e_social_robotics/install/setup.bash
fi

if [ -f /root/UR5e_social_robotics/.venv-humble/bin/activate ]; then
  source /root/UR5e_social_robotics/.venv-humble/bin/activate
fi

export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Use the configured teacher profile when the classroom IP is present.
if hostname -I 2>/dev/null | tr ' ' '\n' | grep -Fxq '192.168.1.5'; then
  export CYCLONEDDS_URI="${CYCLONEDDS_URI:-file:///root/UR5e_social_robotics/Documentation/Files/Docker/cyclonedds_teacher_multicast.xml}"
else
  # Let CycloneDDS select the network interface automatically.
  unset CYCLONEDDS_URI
fi
