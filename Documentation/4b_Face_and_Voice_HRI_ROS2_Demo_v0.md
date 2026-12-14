# Face and Voice HRI Demo with ROS 2

## Architecture: local gesture-control variant

The separate gesture-control variant is described at the end of this guide.
All components run on the teacher PC. The existing Sequence Server demo and
its instructions remain below; the new variant still needs ROS 2 validation.

```text
Teacher PC: camera, microphone, HRI and robot control

Orbbec camera -> face_verification_node (authorisation once per session)
                                      |
Microphone -> voice_node              | authorisation gate
              | /voice/text           |
              v                       v
        voice_interpreter_node -> /social_behavior/request
        "robot my gesture"             |
        -> "my_gesture"                v
                          face_verification_node
                                      | /social_behavior
                                      v
                       gesture_manager_node (social_robot_behaviors)
                                      | starts a local process
                                      v
                         ur5e_gesture_control: ur5e_gesture
                         reads my_gesture.yaml steps
                                      |
                         moveJ / moveL / planned
                                      |
                                      v
                        MoveIt 2 -> robot controllers
                                      |
                             UR5e or fake hardware

Gesture process exits -> gesture manager -> /social_behavior/result -> face node
```

The HRI nodes belong to `social_robot_hri`. Its new
`face_voice_gesture_hri.launch.py` starts the demo. The local gesture manager
uses the configured YAML path and starts the gesture runner for each request;
no student PC or new ROS service is required. The YAML format must match
`ur5e_gesture_control`. With `execute:=false`, the runner plans but does not
execute; fake hardware with execution enabled is a separate test.

Compared with the current architecture below, the voice and face gate and the
Behavior Manager is replaced **only in the new variant** by the local gesture
manager and runner; MoveIt and the robot driver remain downstream. The result
topic contains the behavior name, not success/failure; check the process status
in the logs. Voice `stop` does not cancel motion or shut down this variant.
Use the robot's physical safety controls for immediate stopping.

## Objective

Execute a social motion using face verification and voice control:

1. verify that the person is authorised;
2. listen to a voice command;
3. accept only commands that start with `robot`;
4. execute the requested motion with ROS 2.

The face is checked once when the HRI system starts. After authorisation, voice requests are enabled.

## Architecture

```text
Teacher PC - HRI client and robot server

Orbbec RGB topic -> face verification -----------------+
                                                       |
microphone -> speech recognition -> keyword "robot"   |
                              -> /social_behavior/request
                                                       |
                                                       v
                                              authorised request
                                              -> /social_behavior
                                                       |
                                                       v
                                              Behavior Manager
                                                       |
                                      ROS 2 /ur5e/run_sequence
                                                       |
                                                       v
                              sequence server -> MoveIt 2 -> UR5e
```

All nodes run on the Teacher PC because its camera, microphone and speakers are next to the robot. The person stands in front of the robot and interacts directly with this equipment. No Student PC is used in this demo.

Face and voice recognition are interaction tools. They are not robot safety systems.

## Before starting

The ROS 2 workspace and Orbbec driver are assumed to be installed. Rebuild the HRI and behavior packages as shown below so their Python executables use the virtual environment. Restart the Behavior Manager after building.

For Docker, prepare the container and `.venv-humble` using the [Docker guide](Files/Docker/UB_Custom_Docker_container_ur5e.md). For native Ubuntu 22.04, see [UR5e ROS 2 setup](Files/References/UR5e_ROS2_Setup.md). All Teacher terminals must use the same `ROS_DOMAIN_ID`.

Check these items:

- the Teacher PC has a camera, microphone, speakers and Internet connection;
- the authorised reference image is correct;
- `handshake.yaml` and `give5.yaml` are installed on the Teacher PC;
- the motions were already approved with fake hardware;
- no Python socket server is running.

Place the authorised user’s photo in `Documentation/Files/Camera&Microphone` and pass its filename as `authorised_user`. The example image is:

```text
~/UR5e_social_robotics/Documentation/Files/Camera&Microphone/Manel.png
```

## 1. Prepare Teacher PC container

Start the Teacher container and create `.venv-humble` if needed by following the
[Docker setup guide](Files/Docker/UB_Custom_Docker_container_ur5e.md).
Open an interactive terminal in the container:

```bash
docker exec -it pc_humble_ur5e bash
```

The terminal loads the shared ROS and DDS environment automatically. Build the
workspace with the virtual environment's Python and load it in this terminal:

```bash
.venv-humble/bin/python /usr/bin/colcon build --base-paths src
source install/setup.bash
```

### Find the microphone, speaker and camera settings

Run these checks inside the same prepared ROS 2 container where you will run
the HRI launch.

#### **Microphone.**

List the audio inputs and test the index beside your
microphone. This example uses the webcam microphone at index `0`.

```bash
python "Documentation/Files/Camera&Microphone/voice_transcription_node.py" --list-mics
python "Documentation/Files/Camera&Microphone/voice_transcription_node.py" --mic 0
```

Say **robot give me five** and check for a `Transcription:` line. Use the
tested number as `microphone_index` and press Ctrl+C to release the microphone
before starting HRI.

#### **Speaker.**

List playback devices with `aplay -l`. Install `alsa-utils` in
the container if `aplay` is missing. Match the output to the physical
connection. For example, if it lists card `1`, device `0`,
test it with:

```bash
espeak-ng --stdout 'Hello Manel' | aplay -D 'plughw:1,0'
```

If you hear the prompt, use `speaker_device:=plughw:1,0`. You can also use
the card ID shown by `aplay -l`, for example `plughw:CARD=Device,DEV=0` for
a card with ID `Device` and device `0`.


#### **Camera.**

For a **USB webcam**, list the devices with:

```bash
v4l2-ctl --list-devices
```

If `v4l2-ctl` is missing, install the `v4l-utils` package in the container.
Find the webcam's video capture device. If it lists several `/dev/videoN`
entries, use `v4l2-ctl -d /dev/videoN --list-formats-ext` (replace `N` with
the device number) to find one that lists video formats. Use that number as
`camera_index`, for example `camera_index:=0` for `/dev/video0`, and omit
`image_topic`.

For the **Orbbec Gemini2**, skip this step if you are using a directly connected USB webcam with `camera_index`.

For driver installation, see the [Orbbec Gemini 2 installation guide](Files/Camera%26Microphone/Gemini2_installation.md).

In a dedicated Teacher container terminal, start the camera driver:

```bash
ros2 launch orbbec_camera gemini2.launch.py \
  color_width:=640 color_height:=480 color_fps:=15 \
  depth_width:=640 depth_height:=400 depth_fps:=15 \
  depth_registration:=true enable_point_cloud:=false enable_ir:=false
```

Run `ros2 topic list -t`
to find the colour topic of type `sensor_msgs/msg/Image` and use its name
as `image_topic`. The usual topic is `/camera/color/image_raw`.

A nonempty `image_topic` selects ROS images. An empty or omitted `image_topic` selects
the local OpenCV camera using `camera_index`.

From another prepared terminal, check that the RGB topic is publishing frames:

```bash
ros2 topic hz /camera/color/image_raw
```

Once a rate is shown, press Ctrl+C to stop the topic check. The HRI face verification node subscribes to this RGB topic through the `image_topic` launch argument.

## 2. Test with fake hardware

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

Teacher terminal 3:

```bash
ros2 run ur5e_motion_server ur5e_sequence_server
```

Teacher terminal 4:

```bash
ros2 launch social_robot_behaviors social_behavior.launch.py
```

### Start face and voice control

Use the camera and audio settings you verified above.

**Orbbec Gemini 2 with Jabra** (example values):

```bash
ros2 launch social_robot_hri face_voice_hri.launch.py \
  authorised_user:=Manel.png \
  image_topic:=/camera/color/image_raw \
  microphone_index:=6 \
  speaker_device:=plughw:CARD=USB,DEV=0 \
  speech_voice:=en-gb
```

**Generic USB webcam with PC speakers** (example values):

```bash
ros2 launch social_robot_hri face_voice_hri.launch.py \
  authorised_user:=Manel.png \
  camera_index:=0 \
  microphone_index:=0 \
  speaker_device:=plughw:1,0 \
  speech_voice:=en-gb
```

## 3. Verify the face gate

1. First show a non-authorised person to the camera.
2. Check that the window shows `UNKNOWN` and no motion request reaches `/social_behavior`.
3. Show the authorised person to the camera.
4. Check that the window shows `AUTHORISED`.
5. Check that the terminal reports `User authorised. HRI requests are enabled.`

Press `Q` in the verification window to cancel.

## 4. Verify voice control

After face authorisation, say **robot handshake** or **robot give me five**
and check the corresponding motion in RViz.

Say **robot stop** to close the HRI launch. The Sequence Server and driver started in other terminals stay running.

To test the voice interpreter independently of the microphone, publish a
transcript from a separate terminal:

```bash
ros2 topic pub --once /voice/text std_msgs/msg/String "{data: 'robot handshake'}"
```

## 5. Execute on the real UR5e

Stop the fake robot and HRI nodes. Keep the Orbbec camera driver running. Continue only with instructor approval.

Teacher terminal 1:

```bash
ros2 launch ur_robot_driver ur_control.launch.py \
  ur_type:=ur5e robot_ip:=192.168.0.20 \
  use_fake_hardware:=false launch_rviz:=false
```

On the teach pendant, load the program containing **External Control** and press **Play**.

Teacher terminal 2:

```bash
ros2 launch ur_moveit_config ur_moveit.launch.py \
  ur_type:=ur5e launch_rviz:=true
```

Teacher terminal 3:

```bash
ros2 run ur5e_motion_server ur5e_sequence_server
```

Teacher terminal 4 - restart the Behavior Manager:

```bash
ros2 launch social_robot_behaviors social_behavior.launch.py
```

Teacher terminal 5 - restart face and voice control:

```bash
ros2 launch social_robot_hri face_voice_hri.launch.py \
  authorised_user:=Manel.png \
  image_topic:=/camera/color/image_raw \
  microphone_index:=6
```

After the authorised face is accepted, say one command at a time:

```text
robot handshake
robot give me five
```

Wait until one motion finishes before saying the next command. Stop the experiment immediately if the real movement differs from the fake-hardware test.

## Future extension

This demo can be extended with AI-based gesture identification using YOLO Pose and a 3D camera. A person could offer a hand instead of speaking.

The next guide, [Gesture HRI with YOLO Pose and a 3D Camera](5_Gesture_HRI_with_YOLO_Pose_and_3D_Camera.md), describes the current experimental design and launch commands. The complete gesture nodes are not finished or validated yet.

## Separate demo: face and voice with `ur5e_gesture_control`

This demo launches the UR driver, MoveIt/RViz and HRI together. Stop the
Sequence Server demo before starting it. Reuse the prepared ROS 2 workspace,
reference photo and [device settings](#find-the-microphone-speaker-and-camera-settings)
from above.

### Run with fake hardware

Use the verified camera and audio settings for your setup.

**USB webcam and USB audio output**

```bash
ros2 launch social_robot_hri face_voice_gesture_hri.launch.py \
  enable_hri:=true authorised_user:=Manel.png \
  use_fake_hardware:=true execute:=false \
  camera_index:=0 microphone_index:=0 \
  speaker_device:=plughw:CARD=Device,DEV=0 speech_voice:=en-gb
```

**Orbbec Gemini 2 and Jabra speakerphone**

```bash
ros2 launch social_robot_hri face_voice_gesture_hri.launch.py \
  enable_hri:=true authorised_user:=Manel.png \
  use_fake_hardware:=true execute:=false \
  start_orbbec:=true image_topic:=/camera/color/image_raw \
  microphone_index:=6 \
  speaker_device:=plughw:CARD=USB,DEV=0 speech_voice:=en-gb
```

Set `start_orbbec:=false` if the camera driver is already publishing the image topic.

After face authorisation and once MoveIt is ready, say **robot handshake** or
**robot give me five**. The spoken command selects the installed MoveIt YAML.
With `execute:=false`, the demo previews the plan. To see the motion in RViz,
restart with `execute:=true` and keep `use_fake_hardware:=true`.

To use a custom YAML in the installed `ur5e_gesture_control/motions` directory,
pass its filename as `gesture_file` and say **robot my gesture**. Rebuild and
source the workspace after editing the source YAML. The bundled gestures use
the `table` frame. See the gesture-control README for collision checking and
scene setup. **Robot stop** closes this launch, including the nodes it started.
After face authorisation, you can also close it from a second sourced terminal:

```bash
ros2 topic pub --once /social_behavior/request std_msgs/msg/String "{data: 'stop'}"
```

This sends the parsed command to the HRI node. The `/social_behavior` topic
goes directly to the gesture manager and accepts gesture names such as
`handshake` and `give5`. Use the robot’s physical safety controls for an
emergency stop.

### Test gesture control without camera or microphone

With only the fake UR driver and MoveIt running, start the gesture manager in
a separate terminal:

```bash
ros2 launch social_robot_behaviors gesture_behavior.launch.py execute:=false
```

Send a request directly from another sourced terminal:

```bash
ros2 topic pub --once /social_behavior std_msgs/msg/String "{data: 'handshake'}"
```

Use `publish_table_tf:=false` if another node already publishes the `table`
transform. The gesture launch also accepts an absolute YAML path for
`gesture_file`.

## Execute on the real UR5e

For the `ur5e_gesture_control` demo, stop the fake-hardware launch and continue
only with instructor approval. Use the real robot's IP address and load and
start the **External Control** program on the teach pendant.

### With HRI enabled

Replace the example IP and device values with the ones for your setup.

**USB webcam and USB audio output**

```bash
ros2 launch social_robot_hri face_voice_gesture_hri.launch.py \
  use_fake_hardware:=false execute:=true robot_ip:=192.168.0.20 \
  enable_hri:=true authorised_user:=Manel.png \
  camera_index:=0 microphone_index:=0 \
  speaker_device:=plughw:CARD=Device,DEV=0 speech_voice:=en-gb
```

**Orbbec Gemini 2 and Jabra speakerphone**

```bash
ros2 launch social_robot_hri face_voice_gesture_hri.launch.py \
  use_fake_hardware:=false execute:=true robot_ip:=192.168.0.20 \
  enable_hri:=true authorised_user:=Manel.png \
  start_orbbec:=true image_topic:=/camera/color/image_raw \
  microphone_index:=6 \
  speaker_device:=plughw:CARD=USB,DEV=0 speech_voice:=en-gb
```

Set `start_orbbec:=false` if the camera driver is already running. Once MoveIt
is ready and the face is authorised, say **robot handshake** or **robot give me
five**.

### With HRI disabled

In the first prepared terminal, start the driver, MoveIt/RViz and the gesture
manager. The gesture manager waits for a ROS 2 command.

```bash
ros2 launch social_robot_hri face_voice_gesture_hri.launch.py \
  use_fake_hardware:=false execute:=true robot_ip:=192.168.0.20 \
  enable_hri:=false
```

Once the driver and MoveIt are ready, open a second prepared terminal and
publish the gesture:

```bash
ros2 topic pub --once /social_behavior std_msgs/msg/String "{data: 'handshake'}"
```

The gesture manager logs `Started handshake using handshake_moveit.yaml` in
the first terminal. With `execute:=true`, the robot executes the gesture if
planning succeeds. Use `execute:=false` for planning only.
