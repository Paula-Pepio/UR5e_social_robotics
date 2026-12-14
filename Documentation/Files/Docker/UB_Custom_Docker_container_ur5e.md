## UB custom Docker-based ROS 2 Humble UR5e environment

We have designed a University of Barcelona custom Docker-based ROS 2 Humble environment to simplify student access to ROS 2 and ensure platform-independent workflows in robotics courses.

## What the Dockerfile provides

The Dockerfile builds on ROS 2 Humble Desktop Full (Ubuntu 22.04). It installs
MoveIt 2, the UR robot driver, UR description and MoveIt configuration,
`ros2_control` and controllers, RViz, CycloneDDS, Gazebo and other ROS tools.
It also installs the Orbbec Gemini 2 ROS driver and description, the RealSense
ROS driver and librealsense, plus USB, graphics and build tools.

For the Jabra USB speakerphone, it includes PortAudio development libraries,
ALSA development libraries, `espeak-ng` and `alsa-utils`, which provides `aplay`
for playback and device inspection. These additions require a newly built image;
an older published image may not contain them.

The Dockerfile explicitly installs `ros-humble-cv-bridge`, `python3-yaml` and
`python3-numpy`. Verify the image in a container with the venv activated:

```bash
dpkg-query -W ros-humble-cv-bridge python3-yaml python3-numpy alsa-utils
python -c "import cv_bridge, yaml, numpy; print('ROS vision dependencies OK')"
```

If an APT package is missing, check that the container uses the newly built
image. The Python import check also verifies that the active venv can see the
modules; its NumPy may come from pip. Python face and voice
libraries are installed separately in `.venv-humble`, as described below.

## Teacher networking and ROS domain

The shared configuration is defined in
[Classroom architecture](../../2_UR5e_Classroom_Architecture.md). Before starting
Compose, verify the bind-mount path and both host interfaces: classroom
`192.168.1.5/24`, robot Ethernet `192.168.0.10/24` (UR5e `192.168.0.20`).
The teacher CycloneDDS XML must select the classroom address `192.168.1.5`.
This classroom workflow uses the Linux host-network configuration.

Compose supplies domain `0`, CycloneDDS and the XML URI. Do not add conflicting ROS variable exports to the container's
`.bashrc`. After changing Compose environment values, apply them with
`docker compose up -d` and open new container terminals.

To connect to Student 2, run inside each participating Teacher container terminal:

```bash
ros2 daemon stop
export ROS_DOMAIN_ID=2  # choose 1, 2, 3 or 4 to match the selected Student PC
```

Restart participating nodes after selecting the domain and match it on the
selected Student PC. The override affects only that terminal and future child
processes; new container terminals still use Compose default `0`.

## Python environment inside the container

On either a Windows or Ubuntu host, create and use `.venv-humble` inside the
Ubuntu 22.04 / ROS 2 Humble container, using its Python 3.10. Do not create or
activate this environment using Windows Python or the host's Linux Python.
The host stores the files through the repository bind mount; it does not run
the Linux Python environment.

The repository is bind-mounted by `docker-compose.yaml`:

```text
Windows example: C:\Users\Usuario\Desktop\github_manelpuig\UR5e_social_robotics
Ubuntu example:  /home/biorob/Desktop/UR5e_social_robotics
Container: /root/UR5e_social_robotics
```

Therefore `.venv-humble` is stored on the host disk together with the
repository, but it must be created from inside the container. Do not create it
with host Python. Environments containing binary packages such as PyTorch,
`dlib` or OpenCV are not portable across operating systems or Python versions.
If `.venv-humble` already exists, first check where it was created and whether
it uses container Python 3.10; do not overwrite an existing environment without
checking its contents. Create a fresh container environment if it is incompatible.

Start the container after cloning the repository. Compose uses the relative
bind mount `../../..`, resolved from the Compose file's directory. On Windows,
the existing Compose file targets Linux host devices and networking and may
need changes for Docker Desktop; see the Windows section below. From PowerShell,
after Docker Desktop is running and Compose is configured for your setup:

```powershell
cd C:\Users\Usuario\Desktop\github_manelpuig\UR5e_social_robotics\Documentation\Files\Docker
docker compose up -d
docker exec -it pc_humble_ur5e bash
```

On an Ubuntu host, use a host terminal:

```bash
cd ~/Desktop/UR5e_social_robotics/Documentation/Files/Docker
xhost +local:root # Host Ubuntu to allow X11 for Docker
chmod +x entrypoint_pc.sh
docker compose up -d
docker exec -it pc_humble_ur5e bash
```

Then, in the container's Bash shell, create the environment **once**:

```bash
source /opt/ros/humble/setup.bash
cd /root/UR5e_social_robotics
python3 --version                 # expected: Python 3.10.x
python3 -m venv --system-site-packages .venv-humble
touch .venv-humble/COLCON_IGNORE
source .venv-humble/bin/activate
python -m pip install --upgrade pip wheel
python -m pip install 'setuptools==79.0.1'
python -m pip install -r src/social_robot_hri/requirements_face.txt
```

The face requirements already include the voice requirements. For vision
exercises that need Ultralytics, additionally run
`python -m pip install ultralytics`. Verify the installation:

```bash
python -c "import rclpy; print('rclpy OK')"
python -c "import cv2, face_recognition, speech_recognition; print('HRI OK')"
python -c "import pyaudio; print('PyAudio OK')"
```

If installed, also verify Ultralytics with `python -c "import ultralytics;
print('Ultralytics OK')"`. Then build the ROS workspace with this interpreter:

```bash
.venv-humble/bin/python /usr/bin/colcon build --base-paths src
source install/setup.bash
```

Open subsequent terminals with `docker exec -it pc_humble_ur5e bash`.
The entrypoint registers [the shared ROS environment script](ros_env.sh) in
the container's `~/.bashrc` at startup. Each new interactive Bash terminal
loads ROS 2 Humble, sources the workspace if built, activates
`.venv-humble` if present, and opens in the project directory.

The environment is visible in the host's repository directory, but is for the
container only. It persists across
`docker compose down` because it is in the bind-mounted repository. Do not move
or copy the environment to another system or container path: virtual-environment
scripts contain absolute paths. On a Windows-backed bind mount, Linux symlinks
and permissions depend on Docker Desktop's file sharing configuration; if venv
creation fails, inspect the reported filesystem error before changing the setup.

`.venv-humble/` is excluded by the repository `.gitignore`. Consequently,
Ultralytics and PyTorch are neither committed nor included in the Docker image.

## Create the Docker container from UB Docker Image

**PC-ubuntu/linux**

- Open a terminal in your clone's `Documentation/Files/Docker` directory.
- Check that the relative repository mount `../../..` resolves to your clone.
- run:
    ````bash
    xhost +local:root # Host Ubuntu to allow X11 for Docker
    chmod +x entrypoint_pc.sh
    docker compose up
    ````
**PC-windows** Configure properly the `docker-compose.yaml`

- Open PowerShell in your clone's `Documentation\Files\Docker` directory.
- Check the repository mount and Docker Desktop device access. The classroom
  host-network and hardware workflow is intended for Linux; Windows requires
  additional networking, USB, audio and X server configuration and is not
  validated by these instructions.
- Change environment to `DISPLAY=host.docker.internal:0.0`
- run:
    ````bash
    docker compose up
    ````

In Host VScode you can `attach VScode`.

- You can also connect with container typing:
    ```bash
    docker exec -it pc_humble_ur5e bash
    code .  # to open VSCode inside the container
    ```
- The repository is mounted at `/root/UR5e_social_robotics`, and
  `.venv-humble` is stored inside that mounted repository.
- Create and populate `.venv-humble` as described above before the first build.

In a container terminal, run `printenv CYCLONEDDS_URI` to check the DDS profile.
When the container sees `192.168.1.5`, it uses the profile set in Compose,
or the teacher multicast profile if no URI was supplied. When the address
is absent, the variable is unset and CycloneDDS selects an interface automatically.

If you previously copied the ROS and DDS setup block into the container's
`~/.bashrc`, remove that old block after the first restart with the updated
entrypoint. Keep your own unrelated shell settings.

For Windows, a working Python environment alone does not establish access to
the camera, audio devices, graphical display or robot network; validate those
separately for your Docker Desktop configuration.

- To stop the container, open a new terminal on Host in `~/UR5e_social_robotics/Documentation/Files/Docker` and run:
    ```bash
    docker compose down
    ```
- To see the Images and Containers:
    ```bash
    docker ps -a               # containers
    docker images              # images
    ```
- To modify the `Dockerfile`, build and push to Docker Hub, you can follow the instructions:
    ```bash
    docker build -t manelpuig/ros2-humble-ub-ur5e:latest .
    docker login
    docker push manelpuig/ros2-humble-ub-ur5e:latest
    ```
  Compose uses `image:`, not `build:`: rebuilding the image and recreating the
  container is necessary to apply Dockerfile changes. Publishing is optional.
  For a local rebuild without publishing, run from the Docker directory:
    ```bash
    docker build -t manelpuig/ros2-humble-ub-ur5e:latest .
    docker compose up -d --force-recreate
    ```
  The repository and `.venv-humble` remain in the bind mount. The running
  container is recreated to use the new image.
- Note that:
    - Dockerfile0: Base installation without 3D cameras
    - Dockerfile: Full installation with ORBBEC and Intel Realsense 3D Cameras

# 3D cameras

On a Linux host, install udev rules once and then check that the cameras are
detected in the container. These host commands do not apply directly to Windows;
Windows device passthrough requires a separately configured and verified setup.
## Realsense D435

- install Udev rules on Host
    ````bash
    cd /tmp
    wget https://raw.githubusercontent.com/IntelRealSense/librealsense/master/config/99-realsense-libusb.rules
    sudo cp 99-realsense-libusb.rules /etc/udev/rules.d/
    sudo udevadm control --reload-rules
    sudo udevadm trigger
    ````
- Important to add on `.bashrc` an environment variable on `Container`:
    ````bash
    export LD_PRELOAD=/usr/local/lib/librealsense2.so
    ````

- Verify that the camera is detected in the container
    ````bash
    lsusb
    rs-enumerate-devices # only if the utility is present in the image
    ````
- Launch
    ````bash
    ros2 launch realsense2_camera rs_launch.py \
    rgb_camera.color_profile:=640x480x15 \
    depth_module.depth_profile:=640x360x15 \
    pointcloud.enable:=false
  ````

## Orbbec Gemini2

- install Udev rules on Host
````bash
git clone https://github.com/orbbec/OrbbecSDK_ROS2.git
cd OrbbecSDK_ROS2/orbbec_camera
sudo bash scripts/install_udev_rules.sh
````
- Verify that the camera is detected in the container
    ````bash
    lsusb
    ros2 run orbbec_camera list_devices_node
    ````
- Launch
    ````bash
    ros2 launch orbbec_camera gemini2.launch.py \
        color_width:=640 \
        color_height:=480 \
        color_fps:=15 \
        color_format:=MJPG \
        depth_width:=640 \
        depth_height:=400 \
        depth_fps:=15 \
        depth_registration:=false \
        enable_ir:=false \
        enable_point_cloud:=false \
        enable_accel:=false \
        enable_gyro:=false \
        connection_delay:=3000
    ````
