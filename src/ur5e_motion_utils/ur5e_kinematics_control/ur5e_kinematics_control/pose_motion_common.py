"""Common MoveIt helpers for UR5e pose-based kinematics and motions."""
import copy
import math
import time

import rclpy
from geometry_msgs.msg import PoseStamped
from moveit_msgs.msg import RobotState
from rclpy.duration import Duration
from rclpy.time import Time
from sensor_msgs.msg import JointState
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from tf2_ros import Buffer, TransformException, TransformListener
import tf2_geometry_msgs


JOINTS = [
    "shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint",
    "wrist_1_joint", "wrist_2_joint", "wrist_3_joint",
]


def pose_from_parameters(node):
    """Build a pose in target_frame and express it in planning_frame."""
    xyz = [float(value) for value in node.get_parameter("target_xyz").value]
    rpy = [float(value) for value in node.get_parameter("target_rpy").value]
    if len(xyz) != 3 or len(rpy) != 3:
        raise ValueError("target_xyz and target_rpy must each contain 3 values")

    roll, pitch, yaw = [math.radians(value) / 2.0 for value in rpy]
    cr, sr = math.cos(roll), math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw), math.sin(yaw)

    pose = PoseStamped()
    pose.header.frame_id = str(node.get_parameter("target_frame").value)
    pose.pose.position.x, pose.pose.position.y, pose.pose.position.z = [
        value / 1000.0 for value in xyz
    ]
    pose.pose.orientation.x = sr * cp * cy - cr * sp * sy
    pose.pose.orientation.y = cr * sp * cy + sr * cp * sy
    pose.pose.orientation.z = cr * cp * sy - sr * sp * cy
    pose.pose.orientation.w = cr * cp * cy + sr * sp * sy
    return node.pose_in_planning_frame(pose)


class PoseMotionNode(Node):
    """Base node with a current RobotState and synchronous ROS requests."""

    def __init__(self, name):
        super().__init__(name)
        self.declare_parameter("target_xyz", [400.0, 0.0, 400.0])
        self.declare_parameter("target_rpy", [180.0, 0.0, 0.0])
        self.declare_parameter("target_frame", "table")
        self.declare_parameter("planning_frame", "base_link")
        self.declare_parameter("group_name", "ur_manipulator")
        self.declare_parameter("ik_link", "tool0")
        self.declare_parameter("joint_states_topic", "/joint_states")
        self._joint_state = None
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.create_subscription(
            JointState,
            str(self.get_parameter("joint_states_topic").value),
            self._on_joint_state,
            qos_profile_sensor_data,
        )

    def pose_in_planning_frame(self, pose):
        planning_frame = str(self.get_parameter("planning_frame").value)
        if pose.header.frame_id == planning_frame:
            return pose
        try:
            transform = self.tf_buffer.lookup_transform(
                planning_frame,
                pose.header.frame_id,
                Time(),
                timeout=Duration(seconds=2.0),
            )
        except TransformException as error:
            raise RuntimeError(
                f"Transform unavailable: {planning_frame} <- "
                f"{pose.header.frame_id}: {error}"
            ) from error
        transformed = PoseStamped()
        transformed.header = transform.header
        transformed.pose = tf2_geometry_msgs.do_transform_pose(
            pose.pose, transform
        )
        return transformed

    def _on_joint_state(self, message):
        if len(message.name) == len(message.position) and all(
            joint in message.name for joint in JOINTS
        ):
            self._joint_state = copy.deepcopy(message)

    def current_state(self):
        deadline = time.monotonic() + 10.0
        while rclpy.ok() and time.monotonic() < deadline:
            if self._joint_state is not None:
                state = RobotState()
                state.joint_state = copy.deepcopy(self._joint_state)
                return state
            rclpy.spin_once(self, timeout_sec=0.1)
        raise RuntimeError("No complete joint state received within 10 seconds")

    def call_service(self, client, request, timeout=30.0):
        if not client.wait_for_service(timeout_sec=10.0):
            raise RuntimeError(f"Service unavailable: {client.srv_name}")
        future = client.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=timeout)
        if not future.done():
            raise RuntimeError("Service request timed out")
        if future.exception() is not None:
            raise RuntimeError(f"Service request failed: {future.exception()}")
        return future.result()

    def run_action(self, client, goal):
        if not client.wait_for_server(timeout_sec=10.0):
            raise RuntimeError("Action server unavailable")
        future = client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, future, timeout_sec=30.0)
        if not future.done() or future.exception() is not None:
            raise RuntimeError("Action goal could not be sent")
        handle = future.result()
        if not handle.accepted:
            raise RuntimeError("Action goal was rejected")
        result_future = handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        if not result_future.done() or result_future.exception() is not None:
            raise RuntimeError("Action result unavailable")
        result = result_future.result()
        if result.status != 4:  # GoalStatus.STATUS_SUCCEEDED
            raise RuntimeError(f"Action failed with status {result.status}")
        return result.result
