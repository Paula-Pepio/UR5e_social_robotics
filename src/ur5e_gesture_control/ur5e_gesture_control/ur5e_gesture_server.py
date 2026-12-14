"""Expose the gesture runner as a robot-side ROS 2 service.

The runner is deliberately started as a subprocess so its established CLI
lifecycle remains unchanged.  This node is intended to run on the Teacher PC.
"""
import re
import subprocess
from pathlib import Path

import rclpy
from ament_index_python.packages import get_package_share_directory
from rclpy.node import Node
from ur5e_interfaces.srv import RunGesture


class GestureServer(Node):
    """Accept named gestures and execute YAML files stored on this computer."""

    def __init__(self):
        super().__init__('ur5e_gesture_server')
        default_dir = Path(get_package_share_directory('ur5e_gesture_control')) / 'motions'
        self.declare_parameter('gestures_dir', str(default_dir))
        self.declare_parameter('service_name', '/ur5e/run_gesture')
        self.declare_parameter('execute', False)
        self.gestures_dir = Path(self.get_parameter('gestures_dir').value).expanduser().resolve()
        self.service_name = self.get_parameter('service_name').value
        self.busy = False
        self.create_service(RunGesture, self.service_name, self.run_gesture)
        self.get_logger().info(f'Gesture server ready. Service: {self.service_name}')
        self.get_logger().info(f'Gestures directory: {self.gestures_dir}')

    def resolve_gesture(self, requested_name):
        """Return a safe YAML path for a gesture name, or None."""
        name = requested_name.strip()
        if name.endswith('.yaml'):
            name = name[:-5]
        if not re.fullmatch(r'[A-Za-z0-9_-]+', name):
            return None
        candidate = (self.gestures_dir / f'{name}.yaml').resolve()
        try:
            candidate.relative_to(self.gestures_dir)
        except ValueError:
            return None
        return candidate

    def run_gesture(self, request, response):
        if self.busy:
            response.success = False
            response.message = 'Robot busy.'
            return response

        gesture_file = self.resolve_gesture(request.gesture_name)
        if gesture_file is None:
            response.success = False
            response.message = f"Invalid gesture name: '{request.gesture_name}'"
            return response
        if not gesture_file.is_file():
            response.success = False
            response.message = f'Gesture not found: {gesture_file.name}'
            self.get_logger().error(f'Gesture file not found: {gesture_file}')
            return response

        execute = str(bool(self.get_parameter('execute').value)).lower()
        command = [
            'ros2', 'run', 'ur5e_gesture_control', 'ur5e_gesture',
            '--ros-args', '-p', f'sequence_file:={gesture_file}',
            '-p', f'execute:={execute}',
        ]
        self.busy = True
        self.get_logger().info(f"Running '{gesture_file.name}' (execute={execute})")
        try:
            result = subprocess.run(command, text=True, capture_output=True, check=False)
            if result.stdout:
                self.get_logger().info(result.stdout.rstrip())
            if result.returncode == 0:
                response.success = True
                response.message = f"Gesture '{request.gesture_name}' completed."
            else:
                if result.stderr:
                    self.get_logger().error(result.stderr.rstrip())
                response.success = False
                response.message = f"Gesture '{request.gesture_name}' failed (exit {result.returncode})."
        except OSError as exc:
            self.get_logger().error(f'Could not start gesture runner: {exc}')
            response.success = False
            response.message = f'Could not start gesture runner: {exc}'
        finally:
            self.busy = False
        return response


def main(args=None):
    rclpy.init(args=args)
    node = GestureServer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
