# Session 2 · ROS 2

## From RoboDK to ROS 2 / MoveIt 2

### From the previous session to today

- **Previous session: Python sockets + RoboDK**
  - Create a social gesture using TCP poses and robot configurations.
  - Observe joint limits and possible singularities during motion.
- **Today: ROS 2 + MoveIt 2**
  - Describe a gesture as a sequence of poses.
  - Communicate the gesture through ROS 2 and visualize the robot in RViz.
  - Introduce a modular ecosystem with greater potential for motion planning.

![](./Images/ROS2Activity/moveit2.png)

### What does each part do?

- **ROS 2:** connects robot software components.
  - In this lab, a student publishes a gesture name; a robot-side service runs the gesture on the Teacher PC.
- **MoveIt 2:** provides tools for robot motion.
  - Forward and inverse kinematics, motion planning and collision checking.
  - Robot motion visualization in **RViz**.

![](./Images/ROS2Activity/init_pose.png)

### From a target to a motion

- **Inverse kinematics (IK):** which joint configuration reaches the target TCP pose?
- **Motion planning:** how can the robot get from its current configuration to the goal?

**Planning inputs:**

- Current joint configuration and target pose or joint angles.
- Robot model and joint limits.
- Optional obstacles and motion constraints.

**A planner can:**

1. Find a suitable goal configuration and search for a path.
2. Check the path against the configured model and obstacles.
3. Generate a timed joint trajectory for execution.

> A planned path is not necessarily a straight Cartesian line. Results depend
> on the accuracy of the robot model and the configured environment.

### From equations to robot motion

**Forward kinematics → Inverse kinematics → Jacobian → Trajectories → MoveIt 2 → Robot**

- First, inspect the motion using **fake hardware and RViz**.
- Then, with the instructor, test the gesture on the **real UR5e**.
- This lab uses IK and timed joint trajectories; do not assume every trajectory
  has been planned or collision-checked by MoveIt 2.

Use the [ROS 2 setup guide](Files/References/UR5e_ROS2_Setup.md) to prepare the
environment. Complete the [local fake-hardware simulation](1_Project_Presentation.md#session-2---ubuntu-2204-vs-code-and-ros-2-humble)
before working with both PCs in the [classroom](2_UR5e_Classroom_Architecture.md).

## Define your social movement

Copy `handshake_moveit.yaml` from [the example gestures](../src/ur5e_gesture_control/motions/)
and paste it with a new name to `src/ur5e_gesture_control/motions/<motion_name>.yaml`. Use a lowercase name
without spaces. ROS 2 looks up the filename using the requested motion name,
without the `.yaml` extension.

A gesture file has a `common` settings block and an ordered `steps` list. This
example uses the opening pose from `handshake_moveit.yaml`.

```yaml
common:
  group_name: ur_manipulator
  ik_link: tool0
  target_frame: table
  planning_frame: base_link
  max_velocity: 0.1
  max_acceleration: 0.1
  ik_timeout_sec: 1.0
  print_joints: true

steps:
  - name: home_start
    motion_type: moveJ
    target_xyz: [0, -400, 500]
    target_rpy: [90.0, 0.0, 0.0]
    seed_from_joint_states: false
    seed_joints: [-60, -60, -100, 170, -60, 0]
    duration: 4.0
    sleep_after: 1.0
```

- `motion_type` is `moveJ`, `moveL`, or `planned`.
- `target_xyz` is the position in millimetres in `target_frame`, normally `table`.
- `target_rpy` is roll, pitch and yaw in degrees.
- `duration` is the movement time in seconds. Optional `sleep_after` is the pause in seconds.
- `seed_from_joint_states: true` uses the current joint state as the starting point for inverse kinematics. When supplying `seed_joints`, give six joint angles in degrees.

Add the intermediate and final poses under `steps`. Keep the start and end
configurations safe.

## 1. Configure ROS 2 multicast

Set `ROS_DOMAIN_ID` to the selected Student group number (1–4) on both
PCs. See the [classroom IP table](2_UR5e_Classroom_Architecture.md#classroom-network)
for Student and Teacher addresses.

### Student PC `~/.bashrc`

Add this block. Change `1` to `2`, `3` or `4` for the other groups:

```bash
source /opt/ros/humble/setup.bash
if [ -f "$HOME/UR5e_social_robotics/install/setup.bash" ]; then
    source "$HOME/UR5e_social_robotics/install/setup.bash"
fi
export ROS_DOMAIN_ID=1
export ROS_LOCALHOST_ONLY=0
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
unset CYCLONEDDS_URI
```

### Teacher container

Start the Humble container following the [Docker guide](Files/Docker/UB_Custom_Docker_container_ur5e.md).

Check the host repository path in `docker-compose.yaml` and enable X11 on the Teacher host using that guide. 

Compose sets Cyclone DDS and classroom discovery.
Its Cyclone DDS XML selects the classroom interface `192.168.1.5`.

All these requirements are done with:

```bash
cd ~/Desktop/UR5e_social_robotics/Documentation/Files/Docker
xhost +local:root # Host Ubuntu to allow X11 for Docker
chmod +x entrypoint_pc.sh
docker compose up -d
```

Open a Teacher container terminal and select the student group's ROS domain:

```bash
docker exec -it pc_humble_ur5e bash
export ROS_DOMAIN_ID=1 # Use the student group number
```

The terminal loads the shared ROS and DDS environment automatically.

### Build the gesture package

Build the new client and server on both PCs after updating the repository, then
source the workspace again:

```bash
cd ~/UR5e_social_robotics
colcon build --packages-up-to ur5e_gesture_control
source install/setup.bash
```

## 2. Send `<motion_name>_moveit.yaml` to the Teacher PC

The Teacher server reads gestures from the Teacher workspace source directory.
On the Student PC, copy the gesture file to that directory (change the group
name and the Teacher username/path if required):

```bash
scp ~/Desktop/UR5e_social_robotics/src/ur5e_gesture_control/motions/<motion_name>_moveit.yaml \
  biorob@192.168.1.5:/home/biorob/UR5e_social_robotics/src/ur5e_gesture_control/motions/
```

The file is read at request time, so copying it does not require a build. Use a
name containing only letters, digits, `_`, and `-`; the Student requests the
name without `.yaml`.

## 3. Simulation with fake hardware

### Teacher PC - start first

Open three terminals inside the Teacher container. Check that all use the selected group domain.

Teacher terminal 1:

```bash
ros2 launch ur_robot_driver ur_control.launch.py \
  ur_type:=ur5e robot_ip:=192.168.0.20 \
  use_fake_hardware:=true launch_rviz:=false
```

Teacher terminal 2:

```bash
ros2 launch ur_moveit_config ur_moveit.launch.py \
  ur_type:=ur5e launch_rviz:=true
```

Teacher terminal 3: start the Teacher-side gesture launch. It publishes the
required `base_link` to `table` transform and starts the gesture service.
`execute:=false` plans and visualizes only. The launch already knows the
Teacher gestures directory; the Student sends only a gesture name.

```bash
ros2 launch ur5e_gesture_control ur5e_gesture_server.launch.py execute:=false
```

The launch derives the default `gestures_dir` from the Teacher workspace, so it
works whether `UR5e_social_robotics` is directly in `$HOME` or under `Desktop`:

```text
<UR5e_social_robotics>/src/ur5e_gesture_control/motions
```

Only if the Teacher workspace is elsewhere, override it with
`gestures_dir:=/other/path/to/motions`. Check that the server reports
`/ur5e/run_gesture` and the gestures directory.

### Student PC - start second

Student terminal 1:

```bash
ros2 run ur5e_gesture_control ur5e_gesture_client
```

Student terminal 2: send one gesture at a time. The client forwards the name to
the Teacher service; it does not execute robot motion locally.

```bash
ros2 topic pub --once /social_behavior std_msgs/msg/String \
  "{data: 'handshake_moveit'}"
ros2 topic pub --once /social_behavior std_msgs/msg/String \
  "{data: 'give5_moveit'}"
ros2 topic pub --once /social_behavior std_msgs/msg/String \
  "{data: '<motion_name>_moveit'}"
```

Wait for the client to report a completed gesture before sending the next one.
Check that every planned motion succeeds in RViz. Stop all fake-hardware nodes before the real test.

## 4. Real UR5e

After reviewing the simulation with the instructor, stop the fake-hardware
nodes. On the Teacher PC, check the robot connection with `ping -c 4 192.168.0.20`.
Restart the driver in the first Teacher terminal using the simulation command
with `use_fake_hardware:=false`, then start the teach pendant program containing
**External Control**. Start MoveIt 2 and the gesture launch as in simulation,
but with `execute:=true`:

```bash
ros2 launch ur5e_gesture_control ur5e_gesture_server.launch.py execute:=true
```

With instructor approval, repeat the Student PC steps and send the three motion
gesture names in the same order. Record the results using the
[classroom testing procedure](2_UR5e_Classroom_Architecture.md#shared-testing-procedure).

## Check ROS 2 communication

Use a separate sourced terminal when troubleshooting:

```bash
ros2 node list
ros2 topic info /social_behavior --verbose
ros2 service type /ur5e/run_gesture
ros2 interface show ur5e_interfaces/srv/RunGesture
```

Continue with [face and voice HRI in ROS 2](4b_Face_and_Voice_HRI_ROS2_Demo.md).
