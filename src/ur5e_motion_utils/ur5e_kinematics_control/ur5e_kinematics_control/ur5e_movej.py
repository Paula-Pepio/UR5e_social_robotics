#!/usr/bin/env python3
"""Move to a TCP pose through IK and direct joint interpolation."""
import rclpy
from builtin_interfaces.msg import Duration
from control_msgs.action import FollowJointTrajectory
from moveit_msgs.srv import GetPositionIK
from rclpy.action import ActionClient
from trajectory_msgs.msg import JointTrajectoryPoint

from ur5e_kinematics_control.pose_motion_common import JOINTS, PoseMotionNode, pose_from_parameters


class UR5eMoveJ(PoseMotionNode):
    def __init__(self):
        super().__init__("ur5e_movej")
        self.declare_parameter("duration_sec", 3.0)
        self.declare_parameter("ik_service", "/compute_ik")
        self.declare_parameter(
            "controller_action",
            "/scaled_joint_trajectory_controller/follow_joint_trajectory",
        )
        self.ik_client = self.create_client(
            GetPositionIK, str(self.get_parameter("ik_service").value)
        )
        self.controller = ActionClient(
            self,
            FollowJointTrajectory,
            str(self.get_parameter("controller_action").value),
        )

    def move(self):
        duration = float(self.get_parameter("duration_sec").value)
        if duration <= 0.0:
            raise ValueError("duration_sec must be positive")
        request = GetPositionIK.Request()
        request.ik_request.group_name = str(self.get_parameter("group_name").value)
        request.ik_request.ik_link_name = str(self.get_parameter("ik_link").value)
        request.ik_request.pose_stamped = pose_from_parameters(self)
        request.ik_request.robot_state = self.current_state()
        ik_result = self.call_service(self.ik_client, request)
        if ik_result.error_code.val != 1:
            raise RuntimeError(f"IK failed with MoveIt error code {ik_result.error_code.val}")
        positions = dict(zip(ik_result.solution.joint_state.name, ik_result.solution.joint_state.position))
        goal = FollowJointTrajectory.Goal()
        goal.trajectory.joint_names = JOINTS
        point = JointTrajectoryPoint()
        point.positions = [positions[name] for name in JOINTS]
        point.time_from_start = Duration(
            sec=int(duration), nanosec=int((duration % 1.0) * 1e9)
        )
        goal.trajectory.points.append(point)
        self.get_logger().warn("MoveJ uses direct joint interpolation; its path is not collision checked.")
        self.run_action(self.controller, goal)
        self.get_logger().info("MoveJ completed")


def main(args=None):
    rclpy.init(args=args)
    node = UR5eMoveJ()
    try:
        node.move()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
