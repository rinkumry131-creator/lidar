"""
ROS 2 Bridge for Livox Avia LiDAR
Subscribes to ROS 2 point cloud topics and forwards data to the application
"""

import threading
import time
import numpy as np
import struct
from collections import deque

# ROS 2 imports
try:
    import rclpy
    from rclpy.node import Node
    from sensor_msgs.msg import PointCloud2
    ROS_AVAILABLE = True
except ImportError:
    print("Warning: ROS 2 not available. Source your ROS 2 installation.")
    ROS_AVAILABLE = False


class ROSLidarBridge(Node):
    """
    Bridge between ROS 2 Livox LiDAR topics and the application
    Subscribes to PointCloud2 messages and converts them to our format
    """
    
    def __init__(self, topic_name='/livox/lidar'):
        """
        Initialize ROS bridge
        
        Args:
            topic_name: ROS topic name for point cloud data (default: /livox/lidar)
        """
        if ROS_AVAILABLE:
            super().__init__('livox_web_bridge')
        
        self.topic_name = topic_name
        self.is_running = False
        self.data_callback = None
        self.thread = None
        
        # Calibration parameters
        self.calibration_offset = {'x': 0.0, 'y': 0.0, 'z': 0.0}
        self.calibration_rotation = {'roll': 0.0, 'pitch': 0.0, 'yaw': 0.0}
        
        # Statistics
        self.stats = {
            'fps': 0,
            'points_per_frame': 0,
            'total_messages': 0,
            'connection_status': 'disconnected'
        }
        
        # Frame tracking
        self.last_message_time = 0
        self.message_count = 0
        self.fps_counter = 0
        self.fps_start_time = time.time()
        
        print(f"ROSLidarBridge initialized for topic: {topic_name}")
    
    def start(self, callback):
        """
        Start subscribing to ROS topic
        
        Args:
            callback: Function to call with point cloud data (list of x,y,z coordinates)
        """
        if not ROS_AVAILABLE:
            print("ERROR: ROS 2 is not available. Cannot start ROS bridge.")
            return False
        
        if self.is_running:
            print("ROS bridge is already running")
            return True
        
        self.data_callback = callback
        
        try:
            # Initialize ROS context if not already initialized
            if not rclpy.ok():
                rclpy.init()
            
            # Create subscription
            print(f"Subscribing to ROS 2 topic: {self.topic_name}")
            self.subscription = self.create_subscription(
                PointCloud2,
                self.topic_name,
                self._pointcloud_callback,
                10
            )
            
            self.is_running = True
            self.stats['connection_status'] = 'connected'
            
            # Start spinning in a separate thread
            self.thread = threading.Thread(target=self._spin_loop)
            self.thread.daemon = True
            self.thread.start()
            
            print(f"Successfully subscribed to {self.topic_name}")
            return True
            
        except Exception as e:
            print(f"ERROR: Failed to start ROS bridge: {e}")
            self.stats['connection_status'] = 'error'
            return False
    
    def _spin_loop(self):
        """Spin the ROS node"""
        try:
            rclpy.spin(self)
        except Exception as e:
            if self.is_running:
                print(f"Error in ROS spin loop: {e}")
    
    def stop(self):
        """Stop subscribing to ROS topic"""
        if not self.is_running:
            return
        
        print("Stopping ROS bridge...")
        self.is_running = False
        
        # Destroy node and shutdown
        try:
            self.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()
        except Exception as e:
            print(f"Error shutting down ROS: {e}")
        
        if self.thread:
            self.thread.join(timeout=1.0)
        
        self.stats['connection_status'] = 'disconnected'
        print("ROS bridge stopped")
    
    def _pointcloud_callback(self, msg):
        """
        Callback for ROS PointCloud2 messages
        
        Args:
            msg: sensor_msgs/PointCloud2 message
        """
        if not self.is_running or not self.data_callback:
            return
        
        try:
            # Update statistics
            self.message_count += 1
            self.stats['total_messages'] = self.message_count
            self.last_message_time = time.time()
            
            # Extract point cloud data from ROS message
            points = self._extract_points_from_msg(msg)
            
            if points and len(points) > 0:
                # Apply calibration
                calibrated_points = self._apply_calibration(points)
                
                # Update statistics
                self.stats['points_per_frame'] = len(calibrated_points) // 3
                
                # Calculate FPS
                self.fps_counter += 1
                current_time = time.time()
                if current_time - self.fps_start_time >= 1.0:
                    self.stats['fps'] = self.fps_counter
                    self.fps_counter = 0
                    self.fps_start_time = current_time
                
                # Send to callback
                self.data_callback(calibrated_points)
            
        except Exception as e:
            print(f"Error processing point cloud message: {e}")
    
    def _extract_points_from_msg(self, msg):
        """
        Extract XYZ points from PointCloud2 message manually
        (rclpy doesn't have point_cloud2.read_points like rospy)
        
        Args:
            msg: sensor_msgs/PointCloud2 message
        
        Returns:
            Flat list of points [x1, y1, z1, x2, y2, z2, ...]
        """
        try:
            points = []
            
            # Get field offsets
            offset_x = -1
            offset_y = -1
            offset_z = -1
            
            for field in msg.fields:
                if field.name == 'x':
                    offset_x = field.offset
                elif field.name == 'y':
                    offset_y = field.offset
                elif field.name == 'z':
                    offset_z = field.offset
            
            if offset_x == -1 or offset_y == -1 or offset_z == -1:
                return []
            
            # Data is a byte array
            data = msg.data
            point_step = msg.point_step
            num_points = msg.width * msg.height
            
            # Unpack points
            # Assuming float32 (4 bytes)
            for i in range(num_points):
                base = i * point_step
                
                # Unpack x, y, z
                x = struct.unpack_from('f', data, base + offset_x)[0]
                y = struct.unpack_from('f', data, base + offset_y)[0]
                z = struct.unpack_from('f', data, base + offset_z)[0]
                
                # Filter out invalid points (NaN, Inf, or unreasonable values)
                if (abs(x) < 100 and abs(y) < 100 and abs(z) < 100):
                    points.extend([float(x), float(y), float(z)])
            
            return points
            
        except Exception as e:
            print(f"Error extracting points from message: {e}")
            return []
    
    def _apply_calibration(self, points):
        """
        Apply calibration transformation to points
        
        Args:
            points: Flat list [x1, y1, z1, x2, y2, z2, ...]
        
        Returns:
            Calibrated points in same format
        """
        if len(points) < 3:
            return points
        
        # Convert to numpy array for efficient processing
        points_array = np.array(points).reshape(-1, 3)
        
        # Apply translation offset
        points_array[:, 0] += self.calibration_offset['x']
        points_array[:, 1] += self.calibration_offset['y']
        points_array[:, 2] += self.calibration_offset['z']
        
        # Apply rotation (if needed)
        # Simple rotation around Z-axis (yaw)
        if abs(self.calibration_rotation['yaw']) > 0.001:
            yaw = np.radians(self.calibration_rotation['yaw'])
            cos_yaw = np.cos(yaw)
            sin_yaw = np.sin(yaw)
            
            x_rot = points_array[:, 0] * cos_yaw - points_array[:, 2] * sin_yaw
            z_rot = points_array[:, 0] * sin_yaw + points_array[:, 2] * cos_yaw
            
            points_array[:, 0] = x_rot
            points_array[:, 2] = z_rot
        
        # Convert back to flat list
        return points_array.flatten().tolist()
    
    def set_calibration(self, offset, rotation):
        """Set calibration parameters"""
        self.calibration_offset = offset
        self.calibration_rotation = rotation
        print(f"Calibration updated: offset={offset}, rotation={rotation}")
    
    def get_stats(self):
        """Get current statistics"""
        stats = self.stats.copy()
        
        # Check if still receiving data
        if self.is_running and time.time() - self.last_message_time > 5.0:
            stats['connection_status'] = 'timeout'
        
        return stats
    
    def is_connected(self):
        """Check if receiving data from ROS"""
        return (self.is_running and 
                self.stats['connection_status'] == 'connected' and
                time.time() - self.last_message_time < 5.0)


# Singleton instance
ros_lidar_bridge = None

def get_ros_lidar_bridge(topic_name='/livox/lidar'):
    """Get or create ROS LiDAR bridge instance"""
    global ros_lidar_bridge
    if ros_lidar_bridge is None:
        ros_lidar_bridge = ROSLidarBridge(topic_name)
    return ros_lidar_bridge
