#!/usr/bin/env python3
"""
GAME_NODE (game_node)

Responsibilities:
1. Phase 1 - Welcome: Receive player info from INFO_USER_NODE on '/user_information',
   store it inside the class, and display a welcome message containing the player's name.
2. Phase 2 - Game: Run the game and update the player object according to movement
   commands ('UP', 'DOWN', 'LEFT', 'RIGHT') received from CONTROL_NODE on '/keyboard_control'.
3. Phase 3 - Final: Detect the end of the game, calculate the player's final score,
   and publish it to RESULT_GAME_NODE on '/result_information' using 'std_msgs/Int64'.
"""

import random
import threading
import pygame
import rospy
from custom_msgs.msg import game_user_msg
from std_msgs.msg import Int64, String
from custom_msgs.srv import GetUserScore, GetUserScoreResponse
from custom_msgs.srv import SetGameDifficulty, SetGameDifficultyResponse


class GameNode:

    def __init__(self):
        rospy.init_node("game_node")

        # --- ROS Subscribers & Publisher ---
        self.user_info_sub = rospy.Subscriber(
            "/user_information",
            game_user_msg,
            self.user_info_callback,
        )
        self.control_sub = rospy.Subscriber(
            "/keyboard_control",
            String,
            self.control_callback,
        )
        self.result_pub = rospy.Publisher(
            "/result_information",
            Int64,
            queue_size=5,
        )

        # --- Services ---
        self.score_service = rospy.Service('/user_score', GetUserScore, self.handle_get_user_score)
        self.difficulty_service = rospy.Service('/difficulty', SetGameDifficulty, self.handle_set_difficulty)
        # --- Parameters ---
        self.user_name_param = rospy.get_param('~user_name', 'Player')
        self.color_param = rospy.get_param('~change_player_color', 2)
        self.screen_param = rospy.get_param('~screen_param', 'phase1')

        # --- Player Information State ---
        self.name = ""
        self.username = ""
        self.age = 0
        self.user_info_received = False

        # --- Control Command State ---
        self.command_lock = threading.Lock()
        self.pending_commands = set()
        self.last_logged_command = None

        # --- Pygame Initialization & Settings ---
        pygame.init()
        self.width = 800
        self.height = 600
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Dodge the Falling Blocks")
        self.clock = pygame.time.Clock()

        # --- Colors ---
        self.white = (255, 255, 255)
        self.black = (0, 0, 0)
        self.dark_blue = (20, 20, 50)
        self.light_blue = (40, 40, 90)
        self.purple = (160, 80, 220)
        self.purple_dark = (100, 40, 160)
        self.red = (220, 60, 60)
        self.yellow = (255, 220, 100)
        self.cyan = (100, 220, 220)
        if self.color_param == 1:
            self.player_color = self.red
        elif self.color_param == 3:
            self.player_color = (50, 100, 255)
        else:
            self.player_color = self.purple

        # --- Player Object State ---
        self.player_size = 50
        self.player_x = self.width // 2
        self.player_y = self.height - self.player_size - 10
        self.player_speed = 6
        self.difficulty = "medium"

        # --- Enemy Object State ---
        self.enemy_size = 50
        self.enemy_x = random.randint(0, self.width - self.enemy_size)
        self.enemy_y = -self.enemy_size
        self.enemy_speed = 5.0

        # --- Score & Fonts ---
        self.score = 0
        self.final_score = 0
        self.font = pygame.font.Font(None, 36)
        self.big_font = pygame.font.Font(None, 72)

        # --- Background Stars ---
        self.stars = [
            (
                random.randint(0, self.width),
                random.randint(0, self.height),
                random.randint(1, 3),
            )
            for _ in range(60)
        ]

        self.running = True
        self.game_over = False

        rospy.loginfo("game_node initialized.")

    # --- ROS Callbacks ---

    def user_info_callback(self, msg):
        self.name = msg.name
        self.username = msg.username
        self.age = msg.age
        self.user_info_received = True
        rospy.loginfo(
            "Received player info: name='%s', username='%s', age=%d",
            self.name,
            self.username,
            self.age,
        )

    def control_callback(self, msg):
        command = msg.data.strip().upper()
        with self.command_lock:
            self.pending_commands.add(command)
        if command != self.last_logged_command:
            rospy.loginfo("Received movement command: %s", command)
            self.last_logged_command = command

    # --- Rendering Helper Methods ---

    def draw_text(self, text, font, color, x, y, shadow=True):
        if shadow:
            shadow_img = font.render(text, True, self.black)
            self.screen.blit(shadow_img, (x + 2, y + 2))
        img = font.render(text, True, color)
        self.screen.blit(img, (x, y))

    def draw_background(self):
        for y in range(self.height):
            ratio = y / self.height
            r = int(self.dark_blue[0] * (1 - ratio) + self.light_blue[0] * ratio)
            g = int(self.dark_blue[1] * (1 - ratio) + self.light_blue[1] * ratio)
            b = int(self.dark_blue[2] * (1 - ratio) + self.light_blue[2] * ratio)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (self.width, y))

        for sx, sy, size in self.stars:
            pygame.draw.circle(self.screen, (200, 200, 230), (sx, sy), size)

    def draw_player(self, x, y, size):
        center = (x + size // 2, y + size // 2)
        radius = size // 2
        pygame.draw.circle(self.screen, (60, 20, 100), center, radius + 4)
        pygame.draw.circle(self.screen, self.player_color, center, radius)
        pygame.draw.circle(self.screen, self.purple_dark, center, radius, 3)
        pygame.draw.circle(self.screen, self.white, (center[0] - 8, center[1] - 5), 4)
        pygame.draw.circle(self.screen, self.white, (center[0] + 8, center[1] - 5), 4)
        pygame.draw.circle(self.screen, self.black, (center[0] - 8, center[1] - 5), 2)
        pygame.draw.circle(self.screen, self.black, (center[0] + 8, center[1] - 5), 2)

    def draw_enemy(self, x, y, size):
        cx = x + size // 2
        cy = y + int(size // 2)
        half = size // 2
        points = [
            (cx, cy - half),
            (cx + half, cy),
            (cx, cy + half),
            (cx - half, cy),
        ]
        pygame.draw.polygon(self.screen, (100, 20, 20), [(p[0], p[1] + 4) for p in points])
        pygame.draw.polygon(self.screen, self.red, points)
        pygame.draw.polygon(self.screen, (255, 120, 120), points, 3)
        pygame.draw.circle(self.screen, self.yellow, (cx, cy), 4)

    def apply_movement(self, command):
        if command == "LEFT":
            self.player_x = max(0, self.player_x - self.player_speed)
        elif command == "RIGHT":
            self.player_x = min(self.width - self.player_size, self.player_x + self.player_speed)
        elif command == "UP":
            self.player_y = max(0, self.player_y - self.player_speed)
        elif command == "DOWN":
            self.player_y = min(self.height - self.player_size, self.player_y + self.player_speed)

    # --- Phase Methods ---

    def welcome(self):
        
        rospy.loginfo("Phase 1 - Welcome.")
        self.screen_param = "phase1"
        rospy.set_param('~screen_param', self.screen_param)
        welcome_done = False
        with self.command_lock:
            self.pending_commands.clear()

        while self.running and not rospy.is_shutdown() and not welcome_done:
            self.draw_background()
            title = self.big_font.render("DODGE THE BLOCKS", True, self.purple)
            self.screen.blit(
                title,
                (self.width // 2 - title.get_width() // 2, self.height // 2 - 100),
            )

            if not self.user_info_received:
                self.draw_text(
                    "Waiting for player information...",
                    self.font,
                    self.white,
                    self.width // 2 - 190,
                    self.height // 2 + 10,
                )
            else:
                self.draw_text(
                    f"Welcome, {self.name}!",
                    self.font,
                    self.cyan,
                    self.width // 2 - 120,
                    self.height // 2 - 10,
                )
                self.draw_text(
                    "Press any key or move to start",
                    self.font,
                    self.white,
                    self.width // 2 - 180,
                    self.height // 2 + 40,
                )

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and self.user_info_received:
                    welcome_done = True

            with self.command_lock:
                has_command = bool(self.pending_commands)
                self.pending_commands.clear()

            if self.user_info_received and has_command:
                welcome_done = True

            self.clock.tick(60)

    def game(self):

        rospy.loginfo("Phase 2 - Game.")
        self.screen_param = "phase2"
        rospy.set_param('~screen_param', self.screen_param)
        self.game_over = False
        with self.command_lock:
            self.pending_commands.clear()

        while self.running and not rospy.is_shutdown() and not self.game_over:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

            # Process movement commands from CONTROL_NODE
            with self.command_lock:
                commands = list(self.pending_commands)
                self.pending_commands.clear()

            if commands:
                for cmd in commands:
                    self.apply_movement(cmd)
            else:
                self.last_logged_command = None

            # Enemy movement
            self.enemy_y += self.enemy_speed
            if self.enemy_y > self.height:
                self.enemy_y = -self.enemy_size
                self.enemy_x = random.randint(0, self.width - self.enemy_size)
                self.score += 1
                self.enemy_speed += 0.5

            # Collision detection
            player_rect = pygame.Rect(
                self.player_x,
                self.player_y,
                self.player_size,
                self.player_size,
            )
            enemy_rect = pygame.Rect(
                self.enemy_x,
                int(self.enemy_y),
                self.enemy_size,
                self.enemy_size,
            )
            if player_rect.colliderect(enemy_rect):
                self.game_over = True

            # Drawing
            self.draw_background()
            self.draw_enemy(self.enemy_x, int(self.enemy_y), self.enemy_size)
            self.draw_player(self.player_x, self.player_y, self.player_size)
            self.draw_text(f"Score: {self.score}", self.font, self.cyan, 15, 15)

            pygame.display.flip()
            self.clock.tick(60)

    def final(self):
        
        rospy.loginfo("Phase 3 - Final.")
        self.screen_param = "phase3"
        rospy.set_param('~screen_param', self.screen_param)
        self.final_score = int(self.score)

        score_msg = Int64()
        score_msg.data = self.final_score
        rospy.sleep(0.2)
        self.result_pub.publish(score_msg)
        rospy.loginfo(
            "Published final score %d to /result_information.",
            self.final_score,
        )

        while self.running and not rospy.is_shutdown():
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

            self.draw_background()
            self.draw_text(
                "GAME OVER",
                self.big_font,
                self.red,
                self.width // 2 - 150,
                self.height // 2 - 100,
            )
            self.draw_text(
                f"Your score: {self.final_score}",
                self.font,
                self.white,
                self.width // 2 - 80,
                self.height // 2 - 10,
            )
            self.draw_text(
                f"Username: {self.username} | Age: {self.age}",
                self.font,
                self.cyan,
                self.width // 2 - 140,
                self.height // 2 + 40,
            )

            pygame.display.flip()
            self.clock.tick(60)

        # --- Service Callbacks ---

    def handle_get_user_score(self, req):
        rospy.loginfo("Service /user_score called for user: %s", req.username)
        return GetUserScoreResponse(self.score)

    def handle_set_difficulty(self, req):
        rospy.loginfo("Service /difficulty called with: %s", req.change_difficulty)
        if self.screen_param != "phase1":
            rospy.logwarn(
                "Difficulty can only be changed during 'phase1' (current phase: '%s').",
                self.screen_param,
            )
            return SetGameDifficultyResponse(False)

        difficulty = req.change_difficulty.strip().lower()

        if difficulty == "easy":
            self.enemy_speed = 3.0
            self.difficulty = "easy"
            return SetGameDifficultyResponse(True)
        elif difficulty == "medium":
            self.enemy_speed = 5.0
            self.difficulty = "medium"
            return SetGameDifficultyResponse(True)
        elif difficulty == "hard":
            self.enemy_speed = 8.0
            self.difficulty = "hard"
            return SetGameDifficultyResponse(True)
        else:
            rospy.logwarn("Invalid difficulty '%s'. Expected 'easy', 'medium', or 'hard'.", req.change_difficulty)
            return SetGameDifficultyResponse(False)

    def run(self):
        self.welcome()
        if self.running and not rospy.is_shutdown():
            self.game()
        if self.running and not rospy.is_shutdown():
            self.final()
        pygame.quit()


def main():
    try:
        node = GameNode()
        node.run()
    except rospy.ROSInterruptException:
        pygame.quit()


if __name__ == "__main__":
    main()
