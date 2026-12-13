# Final Assignment: ROS1 + ROS2 Game

## Project Overview
This project is a ROS1 + ROS2 modular game where the player controls a character to dodge falling blocks. The system is split into independent nodes communicating via ROS topics, custom messages, services, parameters, and the `ros1_bridge`.

## System Architecture

### ROS1 Nodes (`game_pr` + `custom_msgs`)
- **`info_user_node`**: Interactively collects player information (`name`, `username`, `age`) in a dedicated terminal window and publishes it to `/user_information` (`custom_msgs/game_user_msg`).
- **`game_node`**: Main Pygame game loop divided into three phases (`welcome`, `game`, `final`). Subscribes to `/user_information` and `/keyboard_control`, publishes the final score to `/result_information` (`std_msgs/Int64`), exposes the `/user_score` and `/difficulty` services, and manages the game parameters.
- **`control_node`**: Opens a lightweight **ROS Control Node** Pygame window that reads real hardware arrow-key states (continuous hold and diagonal movement with zero OS key-repeat delay) and publishes `UP`, `DOWN`, `LEFT`, and `RIGHT` (`std_msgs/String`) to `/keyboard_control`.
- **`result_game_node`**: Subscribes to `/user_information` and `/result_information`, calls the `/user_score` service client, and logs the final result.
- **`launch_in_terminal.py`**: Cross-platform `roslaunch` helper script that opens interactive nodes (`info_user_node`) in their own terminal window on both Linux (`xterm`, `gnome-terminal`, `konsole`, `xfce4-terminal`, `x-terminal-emulator`) and macOS (`Terminal.app`).

### ROS2 Node (`robot_info2`)
- **`robot_info2_node`**: Listens to `/keyboard_control` (`std_msgs/String`) bridged from ROS1 through `ros1_bridge`.

### Communication Summary
| Topic / Service | Kind | Type | Producer / Server | Consumer / Client |
| :--- | :--- | :--- | :--- | :--- |
| `/user_information` | Topic | `custom_msgs/game_user_msg` | `info_user_node` | `game_node`, `result_game_node` |
| `/keyboard_control` | Topic | `std_msgs/String` | `control_node` | `game_node`, `robot_info2_node` (via `ros1_bridge`) |
| `/result_information` | Topic | `std_msgs/Int64` | `game_node` | `result_game_node` |
| `/user_score` | Service | `custom_msgs/GetUserScore` | `game_node` | `result_game_node` |
| `/difficulty` | Service | `custom_msgs/SetGameDifficulty` | `game_node` | CLI / service client |

---

## Setup and Installation

### Dependencies
Install Pygame (required by `game_node` and `control_node`):
```bash
python3 -m pip install pygame
```

On macOS (with Conda / RoboStack):
```bash
conda activate ~/ros_noetic
python3 -m pip install pygame
```

On Linux, ensure a terminal emulator such as `xterm` (or `gnome-terminal`) is available so `info_user_node` opens cleanly in its own window when launched with `roslaunch`.

---

## Building the Workspaces

### ROS1 Workspace (`catkin_ws`)
```bash
cd catkin_ws
catkin_make
source devel/setup.bash
```
*(macOS note: if you encounter SDK errors during `catkin_make`, run:)*
```bash
catkin_make -DCMAKE_OSX_SYSROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk
```

### ROS2 Workspace (`ros2_ws`)
```bash
cd ros2_ws
colcon build
source install/setup.bash
```

---

## Running the Game (ROS1)

### Option 1: Using the Launcher (Recommended)
Starts `roscore` and all four ROS1 nodes at once:
```bash
source catkin_ws/devel/setup.bash
roslaunch game_pr robot_info.launch
```
- **`info_user_node`** opens automatically in its own interactive terminal window (Linux or macOS) for entering your full name, username, and age without interfering with other node logs or keyboard capture.
- **`control_node`** opens a **ROS Control Node** window — click/focus it and hold or tap the arrow keys (`UP`, `DOWN`, `LEFT`, `RIGHT`) to move smoothly in the game. Press `Q` or `Esc` to close the controller.

### Option 2: Manual Launch (Debugging)
Open separate terminals (run `source catkin_ws/devel/setup.bash` in each):
```bash
roscore
rosrun game_pr game_node.py
rosrun game_pr result_game_node.py
rosrun game_pr info_user_node.py
rosrun game_pr control_node.py
```

---

## Part II: Services and Parameters

### Services (`game_node`)
Before calling services from a new terminal, make sure ROS1 and the workspace are sourced:
```bash
source catkin_ws/devel/setup.bash
```

- **`/user_score`** (`custom_msgs/GetUserScore`): Returns the player's score for a given `username`.
  ```bash
  rosservice call /user_score "username: 'player1'"
  ```
- **`/difficulty`** (`custom_msgs/SetGameDifficulty`): Changes game difficulty (`easy`, `medium`, or `hard`). Only succeeds (`success: True`) during `phase1` (Welcome screen); returns `success: False` during `phase2` or `phase3`.
  ```bash
  rosservice call /difficulty "change_difficulty: 'hard'"
  ```

### Parameters (`game_node`)
- `~user_name` (`string`): Stores the player's name (default: `'Player'`).
- `~change_player_color` (`int64`): Player color (`1` = Red, `2` = Purple, `3` = Blue).
- `~screen_param` (`string`): Tracks the current game phase (`phase1`, `phase2`, `phase3`).

---

## Part II: ROS2 Bridge, Listener & Rosbag

Requires a Linux environment with both ROS1 and ROS2 installed.

1. **Run `ros1_bridge`** (with both ROS1 and ROS2 sourced):
   ```bash
   ros2 run ros1_bridge dynamic_bridge --bridge-all-topics
   ```
2. **Run the ROS2 listener node** (with ROS2 + `ros2_ws/install/setup.bash` sourced):
   ```bash
   ros2 run robot_info2 robot_info2_node
   ```
3. **Record the ROS2 rosbag** of `/keyboard_control` (with ROS2 sourced):
   ```bash
   ros2 bag record /keyboard_control -o robot_info2.bag
   ```

---

## Authors
- Danila Nekrasov
- Candela Hervella Vaquero
- Gustav Press
