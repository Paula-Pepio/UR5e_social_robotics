#!/usr/bin/env python3

import re

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

from .speech_feedback import UNRECOGNISED_TOPIC


class VoiceInterpreterNode(Node):

    def __init__(self):
        super().__init__('voice_interpreter_node')

        self.declare_parameter('activation_word', 'robot')
        self.declare_parameter('speech_feedback', False)
        self.feedback_publisher = None
        if self.get_parameter('speech_feedback').value:
            self.feedback_publisher = self.create_publisher(String, UNRECOGNISED_TOPIC, 10)
        self.declare_parameter('output_topic', '/social_behavior')

        self.subscription = self.create_subscription(
            String,
            '/voice/text',
            self.voice_callback,
            10
        )

        self.publisher_ = self.create_publisher(
            String,
            str(self.get_parameter('output_topic').value),
            10
        )

        self.get_logger().info('Voice interpreter node started.')

    def voice_callback(self, msg: String):
        text = msg.data.lower().strip()

        activation_word = self.get_parameter('activation_word').value.lower().strip()
        if self.get_parameter('speech_feedback').value and activation_word:
            if not self.has_activation_word(text, activation_word):
                return

        command = self.interpret_text(text)

        if command is None:
            self.get_logger().warn(f'Unknown voice command: {text}')
            if self.feedback_publisher is not None:
                self.feedback_publisher.publish(String())
            return

        out_msg = String()
        out_msg.data = command
        self.publisher_.publish(out_msg)

        self.get_logger().info(
            f'Voice text "{text}" interpreted as command "{command}"'
        )

    @staticmethod
    def has_activation_word(text, activation_word):
        return re.match(rf'{re.escape(activation_word)}\b', text) is not None

    def interpret_text(self, text: str):

        activation_word = str(
            self.get_parameter('activation_word').value
        ).lower().strip()

        if activation_word:
            if not self.has_activation_word(text, activation_word):
                return None
            text = text[len(activation_word):].strip()

        text = text.strip(' \t,.:;!?')
        if text == 'stop':
            return 'stop'

        if text == 'my gesture':
            return 'my_gesture'

        if 'init' in text or 'home' in text:
            return 'init'

        if 'shake' in text or 'hand' in text:
            return 'handshake'

        if text in ('g5', 'gift 5') or re.search(r'\bfive\b|\b(?:give(?:\s+me)?|high)\s*5\b', text):
            return 'give5'

        if text in ('hello', 'hi', 'say hello', 'wave'):
            return 'hello'

        return None


def main(args=None):
    rclpy.init(args=args)
    node = VoiceInterpreterNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
