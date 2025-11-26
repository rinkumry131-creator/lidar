#!/bin/bash
# Script to launch Livox ROS 2 driver with correct network settings

GREEN='\033[0;32m'
NC='\033[0m'

echo -e "${GREEN}Starting Livox ROS 2 Driver...${NC}"

# Source ROS 2
source /opt/ros/humble/setup.bash

# Source Workspace
if [ -f "/home/nvidia/ws_livox/install/setup.bash" ]; then
    source "/home/nvidia/ws_livox/install/setup.bash"
elif [ -f "/home/nvidia/livox_ws/install/setup.bash" ]; then
    source "/home/nvidia/livox_ws/install/setup.bash"
fi

# Configure Network (Fix WiFi conflict)
# Using FastDDS (Default in Humble) bound to eno1
export FASTRTPS_DEFAULT_PROFILES_FILE="$(pwd)/fastdds_config.xml"
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp

# Launch Driver
echo -e "${GREEN}Launching driver... (Press Ctrl+C to stop)${NC}"
ros2 launch livox_ros2_driver livox_lidar_launch.py
