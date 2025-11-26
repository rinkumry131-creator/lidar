#!/bin/bash

# Livox Avia LiDAR Visualization - Startup Script
# This script starts the Flask application with proper environment setup

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting Livox LiDAR Visualization System...${NC}"

# 1. Load environment variables
if [ -f .env ]; then
    echo -e "${GREEN}Loading configuration from .env...${NC}"
    export $(cat .env | grep -v '^#' | xargs)
else
    echo -e "${YELLOW}Warning: .env file not found, using defaults${NC}"
fi

# 2. Source ROS 2
echo -e "${GREEN}Setting up ROS 2 environment...${NC}"
if [ -f /opt/ros/humble/setup.bash ]; then
    source /opt/ros/humble/setup.bash
elif [ -f /opt/ros/foxy/setup.bash ]; then
    source /opt/ros/foxy/setup.bash
elif [ -f /opt/ros/galactic/setup.bash ]; then
    source /opt/ros/galactic/setup.bash
else
    echo -e "${RED}Error: ROS 2 not found in /opt/ros/${NC}"
    exit 1
fi

# 3. Source Local Workspace (Try common locations)
WORKSPACE_SOURCED=false
POSSIBLE_WORKSPACES=(
    "/home/nvidia/ws_livox/install/setup.bash"
    "/home/nvidia/livox_ws/install/setup.bash"
    "/home/nvidia/Desktop/livox_ws/install/setup.bash"
)

for ws in "${POSSIBLE_WORKSPACES[@]}"; do
    if [ -f "$ws" ]; then
        echo -e "${GREEN}Sourcing workspace: $ws${NC}"
        source "$ws"
        WORKSPACE_SOURCED=true
        break
    fi
done

if [ "$WORKSPACE_SOURCED" = false ]; then
    echo -e "${YELLOW}Warning: No local Livox workspace found. Driver might not be available.${NC}"
fi

# 4. Configure Network for ROS 2 (Fix WiFi/Ethernet Conflict)
echo -e "${GREEN}Configuring network for ROS 2 (FastDDS)...${NC}"
export FASTRTPS_DEFAULT_PROFILES_FILE="$(pwd)/fastdds_config.xml"
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp

# 5. Check/Start Livox Driver
if pgrep -f "livox_ros2_driver" > /dev/null; then
    echo -e "${GREEN}Livox driver is already running.${NC}"
else
    echo -e "${YELLOW}Livox driver is NOT running.${NC}"
    # We don't auto-start it yet to avoid conflicts, but we warn the user
    echo -e "${YELLOW}Please start the driver in another terminal if needed:${NC}"
    echo -e "  ros2 launch livox_ros2_driver livox_lidar_launch.py"
fi

# 6. System Checks
echo -e "${GREEN}Checking Python version...${NC}"
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')

# Check network configuration for LiDAR
echo -e "${GREEN}Checking network configuration...${NC}"
LIDAR_IP=${LIVOX_LIDAR_IP:-192.168.1.1}
HOST_IP=${LIVOX_HOST_IP:-192.168.1.50}

echo "LiDAR IP: $LIDAR_IP"
echo "Host IP: $HOST_IP"

# Check network
echo -e "${GREEN}Checking network...${NC}"
if ping -c 1 -W 1 $LIVOX_LIDAR_IP &> /dev/null; then
    echo -e "${GREEN}LiDAR reachable at $LIVOX_LIDAR_IP${NC}"
    LIDAR_REACHABLE=true
else
    echo -e "${YELLOW}Warning: Cannot reach LiDAR at $LIVOX_LIDAR_IP${NC}"
    # If using ROS, we trust the driver and don't force mock mode
    if [ "$USE_ROS" = "true" ]; then
        echo -e "${GREEN}ROS enabled: Proceeding with real LiDAR configuration...${NC}"
        LIDAR_REACHABLE=true # Assume reachable if ROS is used, driver will handle
    else
        echo -e "${YELLOW}Switching to MOCK DATA mode for testing...${NC}"
        export USE_REAL_LIDAR=false
        LIDAR_REACHABLE=false
    fi
fi

# Check if required ports are available
echo -e "${GREEN}Checking port availability...${NC}"
FLASK_PORT=${FLASK_PORT:-5000}

if lsof -Pi :$FLASK_PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo -e "${RED}Error: Port $FLASK_PORT is already in use${NC}"
    echo "Please stop the other application or change FLASK_PORT in .env"
    exit 1
else
    echo -e "${GREEN}✓ Port $FLASK_PORT is available${NC}"
fi

# Install/update dependencies if needed
if [ "$1" == "--install-deps" ]; then
    echo -e "${GREEN}Installing Python dependencies...${NC}"
    pip3 install -r requirements.txt
fi

# System summary
echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}System Status Summary${NC}"
echo -e "${GREEN}========================================${NC}"
echo "GPU Available: $GPU_AVAILABLE"
echo "DeepStream Available: $DEEPSTREAM_AVAILABLE"
echo "LiDAR Reachable: $LIDAR_REACHABLE"
echo "Flask Port: $FLASK_PORT"
echo ""

# Start application
echo -e "${GREEN}Starting Flask application...${NC}"
echo "Access the web interface at:"
echo "  Local: http://localhost:$FLASK_PORT"
echo "  Network: http://$(hostname -I | awk '{print $1}'):$FLASK_PORT"
echo ""
echo "Press Ctrl+C to stop the application"
echo ""

# Run the application
python3 app.py
