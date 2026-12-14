#!/usr/bin/env python3
"""Solve the UR5e inverse kinematics for one TCP pose."""
import math

import rclpy
from moveit_msgs.srv import GetPositionIK

from ur5e_kinematics_control.pose_motion_common import JOINTS, PoseMotionNode, pose_from_parameters


class UR5eIkinePose(PoseMotionNode):
    def __init__(self):
        super().__init__("ur5e_ikine_pose")
        self.declare_parameter("ik_service", "/compute_ik")
        self.ik_client = self.create_client(
            GetPositionIK, str(self.get_parameter("ik_service").value)
        )

    def solve(self):
        request = GetPositionIK.Request()
        request.ik_request.group_name = str(self.get_parameter("group_name").value)
        request.ik_request.ik_link_name = str(self.get_parameter("ik_link").value)
        request.ik_request.pose_stamped = pose_from_parameters(self)
        request.ik_request.robot_state = self.current_state()
        result = self.call_service(self.ik_client, request)
        if result.error_code.val != 1:
            raise RuntimeError(f"IK failed with MoveIt error code {result.error_code.val}")
        positions = dict(zip(result.solution.joint_state.name, result.solution.joint_state.position))
        joints = [positions[name] for name in JOINTS]
        self.get_logger().info("IK solution [deg]: " + str([
            round(math.degrees(value), 3) for value in joints
        ]))


def main(args=None):
    rclpy.init(args=args)
    node = UR5eIkinePose()
    try:
        node.solve()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
