"""Run one locally configured gesture at a time for the face/voice demo."""
import os
import signal
import subprocess
from pathlib import Path

import rclpy
from ament_index_python.packages import get_package_share_directory
from rclpy.node import Node
from std_msgs.msg import String


GESTURE_FILES = {
    'handshake': 'handshake_moveit.yaml',
    'give5': 'give5_moveit.yaml',
    'hello': 'hello_moveit.yaml',
}


class GestureManager(Node):
    def __init__(self):
        super().__init__('gesture_manager_node')
        self.declare_parameter('gesture_file', '')
        self.declare_parameter('execute', False)
        self.process = None
        self.active_command = None
        self.result = self.create_publisher(String, '/social_behavior/result', 10)
        self.create_subscription(String, '/social_behavior', self.request, 10)
        self.create_timer(0.2, self.check_process)

    def finish(self, command):
        self.result.publish(String(data=command))

    def request(self, msg):
        command = msg.data.strip()
        if command != 'my_gesture' and command not in GESTURE_FILES:
            self.get_logger().warning(f'Unsupported command: {command}')
            self.finish(command)
            return
        if self.process is not None:
            self.get_logger().warning('Gesture already running')
            self.finish(command)
            return
        if command == 'my_gesture':
            path = Path(self.get_parameter('gesture_file').value).expanduser()
        else:
            motions = Path(get_package_share_directory('ur5e_gesture_control')) / 'motions'
            path = motions / GESTURE_FILES[command]
        if not path.is_absolute() or not path.is_file():
            self.get_logger().error(f'Gesture file must be an existing absolute path: {path}')
            self.finish(command)
            return
        execute = str(bool(self.get_parameter('execute').value)).lower()
        try:
            self.process = subprocess.Popen([
                'ros2', 'run', 'ur5e_gesture_control', 'ur5e_gesture',
                '--ros-args', '-p', f'sequence_file:={path}', '-p', f'execute:={execute}',
            ], start_new_session=True)
            self.active_command = command
            self.get_logger().info(f'Started {command} using {path.name}')
        except OSError as exc:
            self.get_logger().error(f'Could not start gesture: {exc}')
            self.finish(command)

    def check_process(self):
        if self.process is not None:
            code = self.process.poll()
            if code is not None:
                self.get_logger().info(f'Gesture process exited with status {code}')
                self.process = None
                self.finish(self.active_command)
                self.active_command = None

    def stop_process(self):
        if self.process is not None and self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGINT)
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(self.process.pid, signal.SIGTERM)
                self.process.wait(timeout=5)


def main(args=None):
    rclpy.init(args=args)
    node = GestureManager()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop_process()
        node.destroy_node()
        rclpy.try_shutdown()
