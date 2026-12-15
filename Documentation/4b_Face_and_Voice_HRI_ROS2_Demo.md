# Face and Voice HRI Demo with ROS 2

Let's now add a proper Human Robot Interface (HRI) to the previous Lab session!

## Objective

Execute a social motion using face verification and voice control:

1. verify that the person is authorised;
2. listen to a voice command;
3. accept only commands that start with `robot`;
4. execute the requested motion with ROS 2.

The face is checked once when the HRI system starts. After authorisation, voice requests are enabled.


## Architecture

In this demonstration, the student works on the Teacher PC beside the UR5e with a dedicated `user` account without `sudo` and sets up its
workspace and access to the camera and audio devices.


### Nodes and topics

```mermaid
flowchart TD
    Mic[Microphone] --> Voice[voice_node]
    Voice -->|/voice/text| Interpreter[voice_interpreter_node]
    Interpreter -->|/social_behavior/request| Face[face_verification_node]
    Camera[Camera] --> Face
    Face --> Speaker[Speaker]
    Face -->|/social_behavior after authorisation| Manager[gesture_manager_node]
    Manager -->|starts| Gesture[ur5e_gesture]
    Gesture --> MoveIt[MoveIt 2]
    MoveIt --> Driver[UR driver]
    Driver --> Robot[Fake hardware or real UR5e]
```

## 1. Prepare the workspace

First of all, open `VScode` on Desktop folder and clone your repository:
```bash
cd ~/Desktop
git clone https://github.com/username/UR5e_social_robotics.git
```
Launch the custom container designed for Ubuntu22 and ROS2 Humble:
```bash
cd ~/Desktop/UR5e_social_robotics\Documentation\Files\Docker
xhost +local:root
chmod +x entrypoint_pc.sh
docker compose up
```
> See [Docker guide](Files/Docker/UB_Custom_Docker_container_ur5e.md) for detailed instructions

First time, prepare the python virtual environment described on [native setup](Files/References/UR5e_ROS2_Setup.md).

With `.venv-humble` prepared, build from the workspace root:

```bash
.venv-humble/bin/python /usr/bin/colcon build
source install/setup.bash
```

Place the authorised participant's reference photo in
`Documentation/Files/Camera&Microphone` and pass its filename as
`authorised_user`. The examples use `Manel.png`.

### Check the camera and audio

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


## 2. Run the components separately with fake hardware

Run each block in its own prepared terminal. For Orbbec, keep the camera
driver running from the device check.

**Terminal 1 — UR driver with fake hardware**

```bash
ros2 launch ur_robot_driver ur_control.launch.py \
  ur_type:=ur5e robot_ip:=192.168.0.20 \
  use_fake_hardware:=true launch_rviz:=false
```

**Terminal 2 — MoveIt and RViz**

```bash
ros2 launch ur_moveit_config ur_moveit.launch.py ur_type:=ur5e launch_rviz:=true
```

**Terminal 3 — Gesture manager**

Begin with planning only. Once the fake driver and MoveIt are ready, check
the plan in RViz and the runner status in the terminal.

```bash
ros2 launch social_robot_behaviors gesture_behavior.launch.py execute:=false
```

**Terminal 4 - Publish motion**

To test a motion, you can first publish it to `/social_behavior` topic
```bash
ros2 topic pub --once /social_behavior std_msgs/msg/String "{data: 'handshake'}"
```

**Terminal 5 - Test HRI**

To test a HRI, you can launch for USBcam:
```bash
ros2 launch social_robot_hri face_voice_hri.launch.py \
  authorised_user:=Manel.png \
  camera_index:=0 microphone_index:=0 \
  speaker_device:=plughw:CARD=Device,DEV=0 speech_voice:=en-gb
```
If you are using a Gemini2 3D camera:
- Start the Gemini2 driver first
```bash
ros2 launch orbbec_camera gemini2.launch.py \
  color_width:=640 color_height:=480 color_fps:=15 \
  depth_width:=640 depth_height:=400 depth_fps:=15 \
  depth_registration:=true enable_point_cloud:=false enable_ir:=false
```
- Launch the HRI
```bash
ros2 launch social_robot_hri face_voice_hri.launch.py \
  authorised_user:=Manel.png \
  image_topic:=/camera/color/image_raw \
  microphone_index:=6 \
  speaker_device:=plughw:CARD=USB,DEV=0 speech_voice:=en-gb
```

## 3. Repeat with the real UR5e

Stop the fake-hardware nodes before switching. The instructor reviews the
selected motion and supervises the trial at the robot, following the
[classroom testing procedure](2_UR5e_Classroom_Architecture.md#shared-testing-procedure).
Load and start the **External Control** program on the teach pendant as part
of the instructor-supervised driver setup.

Repeat the separate-terminal setup with `use_fake_hardware:=false` in the
driver command and the real robot's IP address. Start the gesture manager in
planning-only mode. Once the instructor has reviewed the plan and cleared the
trial, restart the manager with `execute:=true` and repeat the same approved
gesture. Keep the teach pendant and emergency stop accessible. The spoken
command **robot stop** ends the face session. Use the robot's physical safety
controls for an immediate stop.

## 4. Run the integrated launch

### What the integrated launch starts

`face_voice_gesture_hri.launch.py` brings the separate-terminal workflow
together in one launch file. It always starts the following components, in
this order:

1. `ur_robot_driver/ur_control.launch.py` for the UR5e driver (real or fake
   hardware). RViz is disabled in this included launch so that it cannot
   override the RViz setting below.
2. `ur_moveit_config/ur_moveit.launch.py` for MoveIt 2 and, optionally, RViz.
3. `social_robot_behaviors/gesture_behavior.launch.py` for the selected
   gesture. The launch resolves `gesture_file` in
   `ur5e_gesture_control/motions`; a gesture name without `.yaml` is accepted.

When `enable_hri:=true`, it additionally starts `voice_node`,
`voice_interpreter_node`, and `face_verification_node`. If
`start_orbbec:=true`, it also includes `orbbec_camera/gemini2.launch.py`.
The face-verification node receives voice requests on
`/social_behavior/request` and, after authorisation, publishes approved gestures to
`/social_behavior`. When that face session exits, the integrated launch shuts
down all of the nodes it started.

### Available launch parameters

| Parameter | Default | Purpose |
| --- | --- | --- |
| `authorised_user` | empty | Filename of the reference image for face verification. |
| `gesture_file` | `my_gesture_moveit.yaml` | YAML used for `my_gesture`: a gesture name or filename in `ur5e_gesture_control/motions`. Paths are not accepted. |
| `enable_hri` | `false` | Start the voice and face HRI nodes. |
| `launch_rviz` | `true` | Start RViz through the MoveIt launch. |
| `use_fake_hardware` | `true` | Use simulated UR hardware; set to `false` only for a supervised real-robot trial. |
| `execute` | `false` | Execute the selected gesture; leave `false` for planning-only mode. |
| `activation_word` | `robot` | Required first word for a recognised voice command. |
| `robot_ip` | `192.168.0.20` | IP address passed to the UR driver. |
| `start_orbbec` | `false` | Start the Orbbec Gemini 2 driver inside this launch. |
| `image_topic` | empty | ROS image topic for face verification. Leave empty to use the local OpenCV camera. |
| `camera_index` | `0` | Local OpenCV camera index used when `image_topic` is empty. |
| `microphone_index` | `-1` | Audio-input index passed to `voice_node`. |
| `speaker_device` | `default` | ALSA device exported as `HRI_SPEAKER_DEVICE` for speech feedback. |
| `speech_voice` | `en-us+f3` | Voice exported as `HRI_SPEECH_VOICE` for speech feedback. |
| `publish_table_tf` | `true` | Forwarded to the gesture launch to publish the table transform. |

Stop the nodes started in the separate terminals before running the integrated
launch. The integrated launch starts the UR driver, MoveIt/RViz and the gesture
manager in both modes. The examples below use fake hardware so you can see the
simulated motion in RViz. Use `execute:=false` for planning only.

### Without HRI (`enable_hri:=false`)

This mode works with either camera setup and requires no camera or audio device.

```bash
ros2 launch social_robot_hri face_voice_gesture_hri.launch.py \
  use_fake_hardware:=true execute:=true \
  enable_hri:=false
```

Once MoveIt and the gesture manager are ready, publish the gesture directly
to `/social_behavior` from another prepared terminal.

```bash
ros2 topic pub --once /social_behavior std_msgs/msg/String "{data: 'handshake'}"
```

### With HRI (`enable_hri:=true`)

Stop the previous integrated launch with Ctrl+C, then run one of the commands
below. This mode also starts face verification, voice transcription and voice
interpretation. Use the microphone index and ALSA playback device you verified
earlier.

**USB webcam and USB audio output**

```bash
ros2 launch social_robot_hri face_voice_gesture_hri.launch.py \
  use_fake_hardware:=true execute:=true \
  enable_hri:=true authorised_user:=Manel.png \
  camera_index:=0 microphone_index:=0 \
  speaker_device:=plughw:CARD=Device,DEV=0 speech_voice:=en-gb
```

**Orbbec Gemini 2 and Jabra speakerphone**

```bash
ros2 launch social_robot_hri face_voice_gesture_hri.launch.py \
  use_fake_hardware:=true execute:=true \
  enable_hri:=true authorised_user:=Manel.png \
  start_orbbec:=true image_topic:=/camera/color/image_raw \
  microphone_index:=6 \
  speaker_device:=plughw:CARD=USB,DEV=0 speech_voice:=en-gb
```
> Set `start_orbbec:=false` if the Gemini 2 driver is already publishing.

To execute the motion in real ur5e robot, type:

```bash
ros2 launch social_robot_hri face_voice_gesture_hri.launch.py \
  use_fake_hardware:=false execute:=true \
  enable_hri:=true authorised_user:=Manel.png \
  start_orbbec:=true image_topic:=/camera/color/image_raw \
  microphone_index:=6 \
  speaker_device:=plughw:CARD=USB,DEV=0 speech_voice:=en-gb
```

With either camera, show the authorised face, wait for the greeting to finish,
then say **robot handshake**. The face node forwards the authorised command to
`/social_behavior`.

For a later supervised real-robot
trial with the integrated launch, use the same hardware checks as in
[the separate-terminal trial](#3-repeat-with-the-real-ur5e) and set
`use_fake_hardware:=false` and `robot_ip` to the real robot's address.
In the integrated launch, ending the face session also shuts down the nodes
started by that launch.

For a custom motion, edit the template
[`my_gesture_moveit.yaml`](../src/ur5e_gesture_control/motions/my_gesture_moveit.yaml),
which initially copies the handshake motion. Rebuild and source the workspace
after editing it. Alternatively, add another YAML under
`src/ur5e_gesture_control/motions` and pass its filename as `gesture_file`.
With HRI disabled, publish `my_gesture` as the message data. With HRI enabled,
say **robot my gesture**. The gesture is planned with `execute:=false` and
executed with `execute:=true`. See the [gesture control README](../src/ur5e_gesture_control/README.md)
for the YAML format and planning scene.

## 5. Add a new motion with its own voice command

Use the same command name in both nodes. In this example, **robot hello**
triggers the command `hello`, which selects `hello_moveit.yaml`.

### Add the motion YAML

Save [`hello_moveit.yaml`](../src/ur5e_gesture_control/motions/hello_moveit.yaml)
in `src/ur5e_gesture_control/motions/`. For a new motion, copy
`my_gesture_moveit.yaml` to a new filename and adapt the sequence using the
[gesture control README](../src/ur5e_gesture_control/README.md).

### Register the filename in the gesture manager

Add an entry to the existing `GESTURE_FILES` dictionary in
[`gesture_manager_node.py`](../src/social_robot_behaviors/social_robot_behaviors/gesture_manager_node.py).
Use the filename without the directory.

```python
'hello': 'hello_moveit.yaml',
```

### Register the spoken phrases in the voice interpreter

In [`voice_interpreter_node.py`](../src/social_robot_hri/social_robot_hri/voice_interpreter_node.py),
add this check inside `interpret_text()` before the final `return None`.
The interpreter has already removed the activation word (`robot` by default).
Return the exact key used in `GESTURE_FILES`.

```python
if text in ('hello', 'hi', 'say hello', 'wave'):
    return 'hello'
```

### Rebuild and test

From the workspace root, rebuild the three packages and source the workspace.

```bash
.venv-humble/bin/python /usr/bin/colcon build 
```

Restart the [integrated launch](#4-run-the-integrated-launch) with
`enable_hri:=true`, `use_fake_hardware:=true` and `execute:=false` to test
planning. Show the authorised face, wait for the greeting to finish, then
say **robot hello**. Check the gesture manager log for
`Started hello using hello_moveit.yaml` and verify that planning succeeds.

No launch file changes are needed. The `gesture_file` argument only selects
the motion for **robot my gesture**.
