#!/usr/bin/env python3
"""Move the UR5e TCP along a collision-aware Cartesian path."""
import rclpy
from moveit_msgs.action import ExecuteTrajectory
from moveit_msgs.srv import GetCartesianPath
from rclpy.action import ActionClient

from ur5e_kinematics_control.pose_motion_common import PoseMotionNode, pose_from_parameters


class UR5eMoveL(PoseMotionNode):
    def __init__(self):
        super().__init__("ur5e_movel")
        self.declare_parameter("cartesian_service", "/compute_cartesian_path")
        self.declare_parameter("execute_action", "/execute_trajectory")
        self.declare_parameter("cartesian_step_m", 0.01)
        self.cartesian_client = self.create_client(
            GetCartesianPath, str(self.get_parameter("cartesian_service").value)
        )
        self.executor = ActionClient(
            self,
            ExecuteTrajectory,
            str(self.get_parameter("execute_action").value),
        )

    def move(self):
        max_step = float(self.get_parameter("cartesian_step_m").value)
        if max_step <= 0.0:
            raise ValueError("cartesian_step_m must be positive")
        request = GetCartesianPath.Request()
        request.header.frame_id = str(self.get_parameter("planning_frame").value)
        request.start_state = self.current_state()
        request.group_name = str(self.get_parameter("group_name").value)
        request.link_name = str(self.get_parameter("ik_link").value)
        request.waypoints = [pose_from_parameters(self).pose]
        request.max_step = max_step
        request.jump_threshold = 0.0
        request.avoid_collisions = True
        result = self.call_service(self.cartesian_client, request)
        if result.error_code.val != 1 or result.fraction < 0.999999:
            raise RuntimeError(
                f"Incomplete Cartesian path: fraction={result.fraction:.3f}, "
                f"MoveIt error code={result.error_code.val}"
            )
        if not result.solution.joint_trajectory.points:
            raise RuntimeError("MoveIt returned an empty Cartesian trajectory")
        goal = ExecuteTrajectory.Goal()
        goal.trajectory = result.solution
        self.run_action(self.executor, goal)
        self.get_logger().info("MoveL completed")


def main(args=None):
    rclpy.init(args=args)
    node = UR5eMoveL()
    try:
        node.move()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
