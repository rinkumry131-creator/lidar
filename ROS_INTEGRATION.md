# ROS Integration Quick Start Guide

## Overview

Your Livox Avia LiDAR is now integrated with the web application through ROS! The system will automatically subscribe to your ROS point cloud topic and display it in the web interface.

## Quick Start

### 1. Find Your ROS Topic

First, let's find the correct ROS topic name for your Livox LiDAR:

```bash
cd /home/nvidia/Desktop/amzlidar
python3 find_ros_topic.py
```

This will show all available PointCloud2 topics. Common Livox topic names:
- `/livox/lidar`
- `/livox/avia`
- `/livox_points`
- `/cloud_registered`

### 2. Update Configuration

Edit `.env` file and set the correct topic:

```bash
nano .env
```

Update this line:
```bash
ROS_LIDAR_TOPIC=/livox/lidar  # Change to your topic name
```

### 3. Start the Application

```bash
./start.sh
```

### 4. Access Web Interface

Open browser: **http://localhost:5000**

You should now see live point cloud data from your Livox LiDAR!

## Verifying ROS Connection

### Check if ROS is Running

```bash
# Check ROS master
rostopic list

# Check your LiDAR topic
rostopic echo /livox/lidar -n 1

# Check topic frequency
rostopic hz /livox/lidar
```

### Check Application Logs

When you start the application, you should see:

```
Starting ROS bridge for topic: /livox/lidar...
ROS node initialized: livox_web_bridge
Successfully subscribed to /livox/lidar
ROS bridge started successfully
Using ROS bridge for LiDAR data
LiDAR Manager started successfully (source: ros)
```

### Check System Statistics

```bash
curl http://localhost:5000/api/stats | jq
```

Look for:
```json
{
  "data_source": "ros",
  "ros_connected": true,
  "ros_fps": 10,
  "ros_connection_status": "connected",
  "points_per_frame": 24000
}
```

## Troubleshooting

### Issue: "ROS not available"

**Solution:**
1. Source your ROS workspace:
   ```bash
   source /opt/ros/noetic/setup.bash
   # or for your workspace
   source ~/catkin_ws/devel/setup.bash
   ```

2. Install ROS Python dependencies:
   ```bash
   pip3 install rospkg rospy sensor-msgs
   ```

### Issue: "No PointCloud2 topics found"

**Solution:**
1. Check if ROS master is running:
   ```bash
   rostopic list
   ```

2. Check if Livox driver is running:
   ```bash
   rosnode list
   ```

3. Start Livox driver if needed:
   ```bash
   roslaunch livox_ros_driver livox_lidar_msg.launch
   # or
   roslaunch livox_ros_driver livox_lidar.launch
   ```

### Issue: "Cannot subscribe to topic"

**Solution:**
1. Verify topic exists:
   ```bash
   rostopic list | grep livox
   ```

2. Check topic type:
   ```bash
   rostopic info /livox/lidar
   ```

3. Make sure it's PointCloud2:
   ```bash
   rostopic type /livox/lidar
   # Should output: sensor_msgs/PointCloud2
   ```

### Issue: "No data in web interface"

**Solution:**
1. Check if topic is publishing:
   ```bash
   rostopic hz /livox/lidar
   ```

2. Check application logs for errors

3. Verify ROS_MASTER_URI:
   ```bash
   echo $ROS_MASTER_URI
   # Should be: http://localhost:11311
   ```

4. Restart the application

## ROS Environment Setup

### For Each Terminal Session

Add to your `~/.bashrc`:

```bash
# ROS Setup
source /opt/ros/noetic/setup.bash
# If you have a catkin workspace:
# source ~/catkin_ws/devel/setup.bash

# ROS Master
export ROS_MASTER_URI=http://localhost:11311
export ROS_IP=$(hostname -I | awk '{print $1}')
```

Then reload:
```bash
source ~/.bashrc
```

## Common Livox ROS Commands

### Start Livox Driver

```bash
# For Livox Avia
roslaunch livox_ros_driver livox_lidar_msg.launch

# With custom config
roslaunch livox_ros_driver livox_lidar_msg.launch bd_list:="your_broadcast_code"
```

### View Point Cloud in RViz

```bash
# Start RViz
rviz

# In RViz:
# 1. Set Fixed Frame to "livox_frame"
# 2. Add -> PointCloud2
# 3. Set Topic to "/livox/lidar"
```

### Record Data

```bash
# Record LiDAR data
rosbag record /livox/lidar -O livox_data.bag

# Play back recorded data
rosbag play livox_data.bag
```

### Monitor Topics

```bash
# List all topics
rostopic list

# Show topic info
rostopic info /livox/lidar

# Show message rate
rostopic hz /livox/lidar

# Show bandwidth
rostopic bw /livox/lidar

# Echo messages
rostopic echo /livox/lidar -n 1
```

## Integration Architecture

```
Livox Avia LiDAR
       ↓
Livox ROS Driver (roslaunch)
       ↓
ROS Topic (/livox/lidar)
       ↓
ROS Bridge (ros_lidar_bridge.py)
       ↓
LiDAR Manager
       ↓
Flask + SocketIO
       ↓
Web Browser (Three.js)
```

## Performance Tips

### 1. Reduce Point Cloud Density

If performance is slow, you can downsample in ROS:

```bash
# Install PCL ROS
sudo apt-get install ros-noetic-pcl-ros

# Use voxel grid filter
rosrun pcl_ros voxel_grid \
  input:=/livox/lidar \
  output:=/livox/lidar/downsampled \
  _leaf_size:=0.05
```

Then update `.env`:
```bash
ROS_LIDAR_TOPIC=/livox/lidar/downsampled
```

### 2. Adjust ROS Queue Size

Edit `backend/ros_lidar_bridge.py` line with `queue_size=10` and increase if needed.

### 3. Use Compressed Topics

For network efficiency:

```bash
# Publish compressed
rosrun topic_tools relay /livox/lidar /livox/lidar/compressed compressed

# Subscribe to compressed in application
ROS_LIDAR_TOPIC=/livox/lidar/compressed
```

## Multiple LiDARs

To use multiple Livox LiDARs:

1. Each LiDAR publishes to different topic:
   - LiDAR 1: `/livox/lidar1`
   - LiDAR 2: `/livox/lidar2`

2. Merge topics:
   ```bash
   rosrun topic_tools relay /livox/lidar1 /livox/merged
   rosrun topic_tools relay /livox/lidar2 /livox/merged
   ```

3. Update `.env`:
   ```bash
   ROS_LIDAR_TOPIC=/livox/merged
   ```

## Switching Between ROS and Direct UDP

### Use ROS (Recommended if already using ROS)

```bash
# .env
USE_ROS=true
ROS_LIDAR_TOPIC=/livox/lidar
```

### Use Direct UDP

```bash
# .env
USE_ROS=false
USE_REAL_LIDAR=true
```

### Use Mock Data (Testing)

```bash
# .env
USE_ROS=false
USE_REAL_LIDAR=false
```

## Support

- **ROS Wiki:** http://wiki.ros.org/
- **Livox ROS Driver:** https://github.com/Livox-SDK/livox_ros_driver
- **Application Docs:** See `README.md` and `SETUP_GUIDE.md`

## Next Steps

1. ✅ Verify ROS topic with `find_ros_topic.py`
2. ✅ Update `.env` with correct topic name
3. ✅ Start application with `./start.sh`
4. ✅ Access web interface at `http://localhost:5000`
5. ✅ Enable DeepStream for object detection (optional)

Your Livox Avia LiDAR is now fully integrated! 🎉
