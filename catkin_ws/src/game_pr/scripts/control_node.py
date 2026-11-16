#!/usr/bin/env python3
"""
CONTROL_NODE (control_node)

Responsibilities:
1. Detect the user's arrow-key actions from the keyboard.
2. Publish the corresponding movement command ('UP', 'DOWN', 'LEFT', 'RIGHT')
   to GAME_NODE through '/keyboard_control' using 'std_msgs/String'.
"""

import os
import select
import sys
import termios
import tty
import rospy
from std_msgs.msg import String


class ControlNode:

    def __init__(self):
        rospy.init_node("control_node")

        self.control_pub = rospy.Publisher(
            "/keyboard_control",
            String,
            queue_size=10,
            tcp_nodelay=True,
        )

        self.key_bindings = {
            "\x1b[A": "UP",
            "\x1b[B": "DOWN",
            "\x1b[C": "RIGHT",
            "\x1b[D": "LEFT",
            "\x1bOA": "UP",
            "\x1bOB": "DOWN",
            "\x1bOC": "RIGHT",
            "\x1bOD": "LEFT",
        }

        self.stdin_fd = sys.stdin.fileno() if sys.stdin.isatty() else None
        self.terminal_settings = None
        if self.stdin_fd is not None:
            self.terminal_settings = termios.tcgetattr(self.stdin_fd)

        rospy.loginfo("control_node initialized.")

    def _get_key(self):
        if self.stdin_fd is None:
            rospy.sleep(0.1)
            return ""

        rlist, _, _ = select.select([self.stdin_fd], [], [], 0.02)
        if rlist:
            # Use unbuffered os.read on the file descriptor so all 3 bytes
            # of an arrow-key escape sequence ('\x1b[A') are read immediately
            return os.read(self.stdin_fd, 3).decode("latin1", errors="ignore")
        return ""

    def publish_command(self, command):
        msg = String()
        msg.data = command
        self.control_pub.publish(msg)
        rospy.loginfo("Published movement command: %s", command)

    def run(self):
        if self.stdin_fd is None:
            rospy.logwarn(
                "Standard input is not a TTY. Run control_node in an interactive terminal."
            )
            return

        rospy.loginfo(
            "Use arrow keys (UP, DOWN, LEFT, RIGHT) to control the player. Press 'q' or Ctrl+C to quit."
        )

        # Enter cbreak mode once for the entire loop (instant keypress delivery,
        # no per-frame tcsetattr delay, and normal newline formatting for logs)
        tty.setcbreak(self.stdin_fd)
        try:
            while not rospy.is_shutdown():
                key = self._get_key()
                if not key:
                    continue
                if key in self.key_bindings:
                    command = self.key_bindings[key]
                    self.publish_command(command)
                elif key in ("\x03", "q", "Q"):
                    rospy.loginfo("Exiting control_node.")
                    break
        except KeyboardInterrupt:
            rospy.loginfo("Exiting control_node.")
        finally:
            if self.terminal_settings is not None:
                termios.tcsetattr(
                    self.stdin_fd, termios.TCSADRAIN, self.terminal_settings
                )


def main():
    try:
        node = ControlNode()
        node.run()
    except rospy.ROSInterruptException:
        pass


if __name__ == "__main__":
    main()
