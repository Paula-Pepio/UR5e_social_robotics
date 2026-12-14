#!/bin/bash
set -e

# Set up ROS for the container command and for interactive Bash terminals.
ros_env_line='source /root/UR5e_social_robotics/Documentation/Files/Docker/ros_env.sh'
source /root/UR5e_social_robotics/Documentation/Files/Docker/ros_env.sh

if ! grep -Fxq "$ros_env_line" "$HOME/.bashrc" 2>/dev/null; then
  cat >> "$HOME/.bashrc" <<'BASHRC'

# Set up the UR5e workspace for interactive terminals.
source /root/UR5e_social_robotics/Documentation/Files/Docker/ros_env.sh
if [ -f /usr/share/colcon_argcomplete/hook/colcon-argcomplete.bash ]; then
  source /usr/share/colcon_argcomplete/hook/colcon-argcomplete.bash
fi
cd /root/UR5e_social_robotics
BASHRC
fi

# Teaching banner
echo "=============================================="
echo " ROS 2 Humble - Docker PC"
echo "----------------------------------------------"
echo " ROS_DOMAIN_ID                  = $ROS_DOMAIN_ID"
echo " ROS_AUTOMATIC_DISCOVERY_RANGE  = $ROS_AUTOMATIC_DISCOVERY_RANGE"
echo " ROS_STATIC_PEERS               = $ROS_STATIC_PEERS"
echo " CYCLONEDDS_URI                 = $CYCLONEDDS_URI"
echo "=============================================="

cd /root/UR5e_social_robotics

exec "$@"
