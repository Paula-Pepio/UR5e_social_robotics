"""Forward classroom gesture requests to the robot-side gesture service.

Run this node on a Student PC.  It preserves the /social_behavior topic used
in the classroom activity while the robot command stays on the Teacher PC.
"""
import re

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from ur5e_interfaces.srv import RunGesture


class GestureClient(Node):
    def __init__(self):
        super().__init__('ur5e_gesture_client')
        self.declare_parameter('service_name', '/ur5e/run_gesture')
        self.declare_parameter('request_topic', '/social_behavior')
        self.declare_parameter('result_topic', '/social_behavior/result')
        service_name = self.get_parameter('service_name').value
        self.client = self.create_client(RunGesture, service_name)
        self.result = self.create_publisher(String, self.get_parameter('result_topic').value, 10)
        self.create_subscription(String, self.get_parameter('request_topic').value, self.request, 10)
        self.get_logger().info(f'Gesture client ready. Service: {service_name}')

    def request(self, msg):
        gesture_name = msg.data.strip()
        if not re.fullmatch(r'[A-Za-z0-9_-]+(?:\.yaml)?', gesture_name):
            self.get_logger().error(f"Invalid gesture name: '{gesture_name}'")
            self.result.publish(String(data=gesture_name))
            return
        if not self.client.service_is_ready():
            self.get_logger().error(f'Service unavailable: {self.client.srv_name}')
            self.result.publish(String(data=gesture_name))
            return
        request = RunGesture.Request()
        request.gesture_name = gesture_name
        future = self.client.call_async(request)
        future.add_done_callback(lambda completed: self.response(completed, gesture_name))
        self.get_logger().info(f"Requested gesture: '{gesture_name}'")

    def response(self, future, gesture_name):
        try:
            response = future.result()
            if response.success:
                self.get_logger().info(response.message)
            else:
                self.get_logger().error(response.message)
        except Exception as exc:
            self.get_logger().error(f'Service call failed: {exc}')
        finally:
            self.result.publish(String(data=gesture_name))


def main(args=None):
    rclpy.init(args=args)
    node = GestureClient()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
