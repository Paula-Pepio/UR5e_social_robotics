# UR5e kinematics and motion nodes

This package provides ROS 2 teaching examples for UR5e forward kinematics, inverse kinematics, joint motion, and Cartesian motion. Joint targets use degrees. Cartesian targets use millimetres and RPY degrees.

Build and source the workspace after changing the package:

```bash
cd ~/UR5e_social_robotics
colcon build --packages-select ur5e_kinematics_control
source install/setup.bash
```

Start the UR driver, MoveIt, and a TF publisher for `table` before using pose-based nodes. Pose targets are expressed in `table` by default; they are transformed into `planning_frame` (default: `base_link`) before the MoveIt request. Set `target_frame:=base_link` when the supplied pose is already relative to the robot base. The default TCP is `tool0`.

## Forward kinematics

`ur5e_fkine_joints` publishes a fixed joint configuration to `/joint_states` and reads TF from `base_frame` to `tcp_frame`. The URDF and `robot_state_publisher` perform FK and the node reports the TCP pose.

```bash
ros2 launch ur5e_kinematics_control ur5e_fkine_joints.launch.py target_deg:="[0.0, -60.0, -90.0, -30.0, 90.0, 0.0]" base_frame:=base
```

`ur5e_movej_joints` sends six joint angles directly to the trajectory controller. It is the closest equivalent of RoboDK `MoveJ([q1, ..., q6])`.

```bash
ros2 launch ur5e_kinematics_control ur5e_movej_joints.launch.py target_deg:="[0.0, -90.0, -90.0, 0.0, 90.0, 0.0]" time_sec:=5.0
```

## Inverse kinematics

`ur5e_ikine_pose` asks MoveIt for one IK solution for a target TCP pose. Current `/joint_states` is the seed, so another start posture may produce another valid solution. It does not move the robot.

```bash
ros2 run ur5e_kinematics_control ur5e_ikine_pose --ros-args -p target_xyz:="[400.0, 0.0, 400.0]" -p target_rpy:="[180.0, 0.0, 0.0]" -p target_frame:=table
```

## Pose motions

`ur5e_movej` solves IK for a target pose and sends the resulting joints to the controller. Its path interpolates in joint space and is **not collision checked**. It is analogous to a pose-based RoboDK `MoveJ`.

```bash
ros2 run ur5e_kinematics_control ur5e_movej --ros-args -p target_xyz:="[400.0, 0.0, 400.0]" -p target_rpy:="[180.0, 0.0, 0.0]" -p target_frame:=table -p duration_sec:=4.0
```

`ur5e_movel` asks MoveIt for a complete collision-aware Cartesian path and executes it. It fails rather than executing a partial path, so the TCP path is linear only when `fraction = 1.0`. It is analogous to RoboDK `MoveL`.

```bash
ros2 run ur5e_kinematics_control ur5e_movel --ros-args -p target_xyz:="[400.0, 0.0, 400.0]" -p target_rpy:="[180.0, 0.0, 0.0]" -p target_frame:=table -p cartesian_step_m:=0.01
```

All pose parameters refer to `target_frame`, not `planning_frame`. Set `group_name`, `ik_link`, or ROS service/action names only when the installed MoveIt or UR driver configuration uses different names.
