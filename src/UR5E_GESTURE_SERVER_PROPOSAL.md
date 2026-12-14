# UR5e gesture server proposal

A ROS 2 node named `ur5e_gesture_server` could expose the gesture runner in [`ur5e_gesture_control`](ur5e_gesture_control/README.md) to clients. Retiring `ur5e_motion_server` and `ur5e_robot_controller` would be feasible once every workflow you intend to keep has migrated. Dropping the pose-sequence workflow removes one dependency, while individual Cartesian pose requests and forward kinematics still have their own callers.

## Current dependencies

| Workflow | Current execution path |
| --- | --- |
| [4b — Face and voice HRI](../Documentation/4b_Face_and_Voice_HRI_ROS2_Demo.md) | `gesture_manager_node` receives a name on `/social_behavior` and starts the `ur5e_gesture` executable. Both the manual topic test and the face and voice flow use this path. A gesture YAML can contain multiple steps and runs without either of the two packages under review. |
| [4a — ROS 2 session](../Documentation/4a_ROS2_Session.md) | `social_behavior.launch.py` starts a manager that calls `/ur5e/run_sequence`. The sequence server in `ur5e_motion_server` invokes the sequence launch in `ur5e_robot_controller`. |
| [5 — Camera-driven dynamic handshake](../Documentation/5_Gesture_HRI_with_YOLO_Pose_and_3D_Camera.md) | `interaction_manager_node` computes targets from the observed wrist and calls `/ur5e/run_pose`. The pose server invokes the individual pose launch in `ur5e_robot_controller`, including for planning-only requests. |
| [Standalone control and kinematics](../Documentation/Files/References/UR5e_Control_and_Kinematics.md) | The individual pose and forward-kinematics launches are provided by `ur5e_robot_controller`. The pose and FK services in `ur5e_motion_server` wrap those launches. There is also a [standalone MoveIt sequence workflow](../Documentation/Files/References/UR5e_MoveIt_Sequence.md). |

`ur5e_motion_server` declares an execution dependency on `ur5e_robot_controller` in its [package manifest](ur5e_motion_server/package.xml).

## Proposed client–server design

Add `ur5e_gesture_server` as a node in `ur5e_gesture_control`. Use a ROS 2 action for a named gesture so clients can receive a final result and, if implemented, step-level progress and cancellation. The action goal can carry a gesture name and a plan-only or execute flag, with planning as the default. Resolve gesture names against the configured YAML files on the server. Allow one active gesture per robot, and report a failed step as a failed action.

Reuse the [existing runner](ur5e_gesture_control/ur5e_gesture_control/ur5e_gesture.py) and its MoveIt integration. An initial server could supervise the existing runner subprocess and report its exit status. For step feedback and orderly cancellation, extract the execution loop into reusable code shared by the CLI and the action server. The CLI currently owns the ROS lifecycle and exits on error. Keep that lifecycle in the CLI entry point and give the server explicit control over its goals and the underlying execution. Only advertise cancellation once it reaches the active MoveIt or controller goal and its behavior has been verified.

Keep `gesture_manager_node` as an action client that accepts requests on `/social_behavior`. Preserve the existing `/social_behavior/result` notification for the face node so the manual topic test and face/voice demo can continue to use their current interfaces. The action result can carry success or failure independently of that notification.

A named YAML action covers fixed gestures. To keep the dynamic handshake, either retain `/ur5e/run_pose` or migrate its client to an interface that accepts a runtime target. Preserve its planning-only behavior and verify that the pose, reference frame and motion semantics match the current workflow. Forward kinematics is a separate capability and needs its own entry point if it is still used.

## Conditions for retiring the packages

1. Verify the new server and its client with fake hardware using manual topic requests and face/voice requests. Check planning-only behavior, successful execution, failure reporting and overlapping requests.
2. Decide whether to retain, migrate or retire the 4a sequence workflow, the camera-driven handshake, and the standalone pose, sequence and FK utilities. Update the corresponding documentation, scripts and launch files.
3. Retire `ur5e_motion_server` once the sequence, pose and FK services have no remaining callers or have replacements. Retire `ur5e_robot_controller` once its standalone entry points and any remaining server dependencies have been retired or migrated. Check package manifests and build a clean workspace to verify the remaining workflows.

This document records a proposed migration. Both packages remain in the workspace.
