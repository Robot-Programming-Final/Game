#!/usr/bin/env python3
"""
INFO_USER_NODE (info_user_node)

Responsibilities:
1. Interactively request the player's full name, username, and age via the terminal.
2. Validate and store the entered information inside the node's class (no global variables).
3. Publish the validated information on '/user_information' using 'custom_msgs/game_user_msg'
   for both GAME_NODE and RESULT_GAME_NODE.
"""

import rospy
from custom_msgs.msg import game_user_msg


class InfoUserNode:

    def __init__(self):
        rospy.init_node("info_user_node")

        self.user_info_pub = rospy.Publisher(
            "/user_information",
            game_user_msg,
            queue_size=5
        )

        self.name = ""
        self.username = ""
        self.age = 0

        rospy.loginfo("info_user_node started. Ready for player info.")

    def _prompt_non_empty_string(self, prompt_text, field_label):

        while not rospy.is_shutdown():
            value = input(prompt_text).strip()
            if value:
                return value
            rospy.logwarn("%s cannot be empty. Please try again.", field_label)
        return ""

    def _prompt_valid_age(self, prompt_text):

        while not rospy.is_shutdown():
            raw_value = input(prompt_text).strip()
            try:
                age = int(raw_value)
                if age > 0:
                    return age
                rospy.logwarn("Age must be a positive integer.")
            except ValueError:
                rospy.logwarn("Invalid age '%s'. Please enter a valid integer.", raw_value)
        return 0

    def request_and_validate_info(self):

        rospy.loginfo("Requesting player information from terminal.")

        self.name = self._prompt_non_empty_string(
            "Enter your full name: ",
            "Full name",
        )
        if rospy.is_shutdown():
            return False

        self.username = self._prompt_non_empty_string(
            "Enter your username: ",
            "Username",
        )
        if rospy.is_shutdown():
            return False

        self.age = self._prompt_valid_age("Enter your age: ")
        if rospy.is_shutdown():
            return False

        rospy.loginfo(
            "Player information: name='%s', username='%s', age=%d",
            self.name,
            self.username,
            self.age,
        )
        return True

    def publish_user_info(self):

        msg = game_user_msg()
        msg.name = self.name
        msg.username = self.username
        msg.age = self.age

        # Brief pause to allow publisher registration with the ROS Master
        rospy.sleep(0.5)
        self.user_info_pub.publish(msg)

        rospy.loginfo(
            "Published player information to /user_information (name='%s', username='%s', age=%d).",
            msg.name,
            msg.username,
            msg.age,
        )

    def run(self):

        try:
            if self.request_and_validate_info() and not rospy.is_shutdown():
                self.publish_user_info()
                rospy.loginfo("info_user_node data available. Press Ctrl+C to exit.")
                rospy.spin()
        except (EOFError, KeyboardInterrupt):
            rospy.loginfo("info_user_node interrupted by user during terminal input.")


def main():
    try:
        node = InfoUserNode()
        node.run()
    except rospy.ROSInterruptException:
        pass


if __name__ == "__main__":
    main()
