#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

class RobotInfo2Node(Node):
    def __init__(self):
        super().__init__('robot_info2_node')
        self.subscription = self.create_subscription(
            String,
            '/keyboard_control',
            self.listener_callback,
            10)
        self.subscription  # prevent unused variable warning
        self.get_logger().info('robot_info2_node initialized. Listening to /keyboard_control')

    def listener_callback(self, msg):
        self.get_logger().info(f'Received from ROS1: "{msg.data}"')

def main(args=None):
    rclpy.init(args=args)
    node = RobotInfo2Node()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()