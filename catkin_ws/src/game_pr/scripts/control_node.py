#!/usr/bin/env python3
"""
CONTROL_NODE (control_node)

Responsibilities:
1. Detect the user's arrow-key actions from the keyboard (true key-down / key-held state).
2. Publish the corresponding movement command ('UP', 'DOWN', 'LEFT', 'RIGHT')
   to GAME_NODE through '/keyboard_control' using 'std_msgs/String'.
"""

import pygame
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

        self.key_bindings = (
            (pygame.K_UP, "UP"),
            (pygame.K_DOWN, "DOWN"),
            (pygame.K_LEFT, "LEFT"),
            (pygame.K_RIGHT, "RIGHT"),
        )

        # Pygame controller window for real hardware key-state detection
        # (avoids OS terminal key-repeat initial delay on both Linux and macOS)
        pygame.init()
        self.width = 360
        self.height = 240
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("ROS Control Node")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 22)

        self.bg_color = (24, 24, 48)
        self.key_idle_color = (55, 55, 95)
        self.key_active_color = (100, 220, 220)
        self.border_color = (140, 140, 200)
        self.text_color = (255, 255, 255)
        self.active_text_color = (20, 20, 40)

        self.button_rects = {
            "UP": pygame.Rect(145, 45, 70, 50),
            "LEFT": pygame.Rect(65, 105, 70, 50),
            "DOWN": pygame.Rect(145, 105, 70, 50),
            "RIGHT": pygame.Rect(225, 105, 70, 50),
        }

        self.running = True
        self.previous_commands = set()

        rospy.loginfo("control_node initialized.")

    def publish_command(self, command):
        msg = String()
        msg.data = command
        self.control_pub.publish(msg)

    def draw_ui(self, active_commands):
        self.screen.fill(self.bg_color)

        header = self.small_font.render(
            "Focus this window & use Arrow Keys", True, self.text_color
        )
        self.screen.blit(header, (self.width // 2 - header.get_width() // 2, 14))

        for label, rect in self.button_rects.items():
            is_active = label in active_commands
            fill = self.key_active_color if is_active else self.key_idle_color
            fg = self.active_text_color if is_active else self.text_color
            pygame.draw.rect(self.screen, fill, rect, border_radius=8)
            pygame.draw.rect(self.screen, self.border_color, rect, 2, border_radius=8)
            text_surf = self.font.render(label, True, fg)
            self.screen.blit(
                text_surf,
                (
                    rect.centerx - text_surf.get_width() // 2,
                    rect.centery - text_surf.get_height() // 2,
                ),
            )

        footer = self.small_font.render(
            "Press Q or Esc to quit", True, (180, 180, 210)
        )
        self.screen.blit(
            footer, (self.width // 2 - footer.get_width() // 2, self.height - 32)
        )
        pygame.display.flip()

    def run(self):
        rospy.loginfo(
            "Focus the 'ROS Control Node' window and use arrow keys (UP, DOWN, LEFT, RIGHT). Press 'q' or Esc to quit."
        )
        self.draw_ui(set())

        try:
            while self.running and not rospy.is_shutdown():
                active_commands = set()

                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                    elif event.type == pygame.KEYDOWN:
                        if event.key in (pygame.K_q, pygame.K_ESCAPE):
                            rospy.loginfo("Exiting control_node.")
                            self.running = False
                        else:
                            for key_code, command in self.key_bindings:
                                if event.key == key_code:
                                    active_commands.add(command)

                if not self.running:
                    break

                keys = pygame.key.get_pressed()
                for key_code, command in self.key_bindings:
                    if keys[key_code]:
                        active_commands.add(command)

                for command in active_commands:
                    self.publish_command(command)
                    if command not in self.previous_commands:
                        rospy.loginfo("Published movement command: %s", command)

                if active_commands != self.previous_commands:
                    self.draw_ui(active_commands)
                    self.previous_commands = active_commands

                # 100 Hz guarantees smooth 60 FPS movement in game_node with zero repeat delay
                self.clock.tick(100)
        finally:
            pygame.quit()


def main():
    try:
        node = ControlNode()
        node.run()
    except rospy.ROSInterruptException:
        pygame.quit()


if __name__ == "__main__":
    main()
