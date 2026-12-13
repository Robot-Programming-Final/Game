#!/usr/bin/env python3
"""
RESULT_GAME_NODE (result_game_node)

Responsibilities:
1. Subscribe to '/user_information' and receive the player information published by INFO_USER_NODE.
2. Subscribe to '/result_information' and receive the final score published by GAME_NODE.
3. Display a clear final message containing the player's username and final score.
"""

import rospy
from custom_msgs.msg import game_user_msg
from std_msgs.msg import Int64
from custom_msgs.srv import GetUserScore, GetUserScoreRequest

class ResultGameNode:

    def __init__(self):
        rospy.init_node("result_game_node")

        self.user_info_sub = rospy.Subscriber(
            "/user_information",
            game_user_msg,
            self.user_info_callback,
        )
        self.result_sub = rospy.Subscriber(
            "/result_information",
            Int64,
            self.result_callback,
        )
        # --- Service Client ---
        rospy.wait_for_service('/user_score')
        self.score_client = rospy.ServiceProxy('/user_score', GetUserScore)

        self.name = ""
        self.username = ""
        self.age = 0
        self.final_score = 0
        self.user_info_received = False
        self.score_received = False

        rospy.loginfo("result_game_node initialized. Waiting for player info and final score.")

    def user_info_callback(self, msg):
        self.name = msg.name
        self.username = msg.username
        self.age = msg.age
        self.user_info_received = True

        rospy.loginfo(
            "Received player info on /user_information: name='%s', username='%s', age=%d",
            self.name,
            self.username,
            self.age,
        )

        if self.score_received:
            self.display_final_result()

    def result_callback(self, msg):
        self.final_score = msg.data
        self.score_received = True
        rospy.loginfo("Received final score: %d", self.final_score)

        if self.user_info_received:
            try:
                req = GetUserScoreRequest()
                req.username = self.username
                
                response = self.score_client(req)
                
                rospy.loginfo("Service returned score for user '%s': %d", self.username, response.score)
            except rospy.ServiceException as e:
                rospy.logerr("Service call failed: %s", e)

        self.display_final_result()

    def display_final_result(self):
        if self.user_info_received:
            rospy.loginfo(
                "FINAL RESULT -> Username: '%s' | Final Score: %d (Name: '%s', Age: %d)",
                self.username,
                self.final_score,
                self.name,
                self.age,
            )
        else:
            rospy.loginfo(
                "FINAL RESULT -> Final Score: %d (Player information not yet received)",
                self.final_score,
            )

    def run(self):
        rospy.spin()


def main():
    try:
        node = ResultGameNode()
        node.run()
    except rospy.ROSInterruptException:
        pass


if __name__ == "__main__":
    main()
