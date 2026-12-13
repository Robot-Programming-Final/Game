# RP_Nekrasov_HervellaVaquero_Press_25
Practice assignment for Robot Programming (Part I & Part II).

## Project Overview
This project is a ROS1 + ROS2 modular game. The player controls a character to dodge falling blocks. The system is split into multiple nodes that communicate via topics, services, and parameters.

## System Architecture
ROS1 Nodes:

info_user_node: Collects player info (name, username, age) and publishes to /user_information (custom msg game_user_msg).

game_node: Main game logic. Subscribes to /keyboard_control and /user_information. Publishes final score to /result_information. Offers services /user_score and /difficulty.

control_node: Listens to keyboard and publishes movement commands (UP, DOWN, LEFT, RIGHT) to /keyboard_control.

result_game_node: Subscribes to /user_information and /result_information. Calls the /user_score service to display the final result.

ROS2 Node:

robot_info2_node: Listens to /keyboard_control via the ros1_bridge.

## Setup and Installation (macOS with Conda)
Activate your ROS Noetic environment:
conda activate ~/ros_noetic

Install Pygame:
python3 -m pip install pygame

## Building the ROS1 Workspace
Navigate to catkin_ws and build:
cd ~/Game/catkin_ws
catkin_make
source devel/setup.bash

(Note for macOS users: If you encounter SDK errors during catkin_make, use this command instead:)
catkin_make -DCMAKE_OSX_SYSROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk

## Running the Game (ROS1)
There are two ways to run the game.

## Option 1: Using the Launcher (Recommended)
This starts all ROS1 nodes at once.
roslaunch game_pr robot_info.launch
(Note: When prompted for name/age in the terminal, the text might not be visible due to control_node capturing the input stream. Just type the data and press Enter.)

## Option 2: Manual Launch (Debugging)
Open multiple terminals and run each node separately (remember to run source devel/setup.bash in each terminal):

roscore

rosrun game_pr game_node.py

rosrun game_pr result_game_node.py

rosrun game_pr info_user_node.py (Enter data)

rosrun game_pr control_node.py (Use arrow keys to move)

## Part II: Services and Parameters
Services (Game Node):

/user_score: Returns the player's score.

/difficulty: Changes the game difficulty (easy, medium, hard).

Parameters (Game Node):

user_name: Stores the player's name.

change_player_color: Changes player color (1=Red, 2=Purple, 3=Blue).

screen_param: Shows the current game phase.

## Part II: ROS2 Bridge
To bridge ROS1 and ROS2 (requires a Linux machine with ROS1 Noetic and ROS2 Humble installed):

Source ROS1 and ROS2 environments.

Run the bridge:
ros2 run ros1_bridge dynamic_bridge --bridge-all-topics

Run the ROS2 node:
ros2 run robot_info2 robot_info2_node

Record the rosbag:
ros2 bag record /keyboard_control -o robot_info2

## Authors
Danila Nekrasov

Candela Hervella Vaquero

Gustav Press