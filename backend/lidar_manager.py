"""
LiDAR Manager - Integrates Livox Avia LiDAR with DeepStream Pipeline
Provides unified interface for LiDAR data acquisition and object detection
"""

import numpy as np
import time
import threading
import os

# Import Livox LiDAR driver
try:
    from .livox_lidar import get_livox_lidar
    LIVOX_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Livox LiDAR driver not available: {e}")
    LIVOX_AVAILABLE = False

# Import ROS bridge for Livox LiDAR
try:
    from .ros_lidar_bridge import get_ros_lidar_bridge
    ROS_AVAILABLE = True
except ImportError as e:
    print(f"Warning: ROS bridge not available: {e}")
    ROS_AVAILABLE = False

# Import DeepStream pipeline
try:
    from .deepstream_pipeline import get_deepstream_pipeline
    DEEPSTREAM_AVAILABLE = True
except ImportError as e:
    print(f"Warning: DeepStream pipeline not available: {e}")
    DEEPSTREAM_AVAILABLE = False


class LidarManager:
    """
    Unified LiDAR Manager
    Handles both raw point cloud streaming and processed object detection
    """
    
    def __init__(self, use_real_lidar=True, use_deepstream=True, use_ros=True, ros_topic='/livox/lidar'):
        self.is_running = False
        self.thread = None
        self.data_callback = None
        self.object_callback = None
        
        # Calibration parameters
        self.calibration_offset = {'x': 0.0, 'y': 0.0, 'z': 0.0}
        self.calibration_rotation = {'roll': 0.0, 'pitch': 0.0, 'yaw': 0.0}
        
        # Configuration
        self.use_ros = use_ros and ROS_AVAILABLE
        self.use_real_lidar = use_real_lidar and LIVOX_AVAILABLE
        self.use_deepstream = use_deepstream and DEEPSTREAM_AVAILABLE
        self.ros_topic = ros_topic
        
        # LiDAR instances
        self.ros_bridge = None
        self.livox_lidar = None
        self.deepstream_pipeline = None
        
        # Mode: 'raw' or 'processed'
        self.current_mode = 'raw'
        
        # Statistics
        self.stats = {
            'lidar_connected': False,
            'deepstream_running': False,
            'ros_connected': False,
            'fps': 0,
            'points_per_frame': 0,
            'objects_detected': 0,
            'data_source': 'none'
        }
        
        print(f"LidarManager initialized: ros={self.use_ros}, real_lidar={self.use_real_lidar}, deepstream={self.use_deepstream}")
    
    def start(self, callback, object_callback=None):
        """
        Start the LiDAR data stream
        
        Args:
            callback: Function to call with raw point cloud data
            object_callback: Function to call with detected objects (optional)
        """
        if self.is_running:
            print("LiDAR Manager is already running")
            return
        
        self.data_callback = callback
        self.object_callback = object_callback
        self.is_running = True
        
        # Priority: ROS > Direct LiDAR > Mock
        # Try ROS bridge first (if LiDAR is already publishing to ROS)
        if self.use_ros:
            if self._start_ros_bridge():
                self.stats['data_source'] = 'ros'
                print("Using ROS bridge for LiDAR data")
            elif self.use_real_lidar:
                self._start_real_lidar()
                self.stats['data_source'] = 'udp'
            else:
                self._start_mock_lidar()
                self.stats['data_source'] = 'mock'
        elif self.use_real_lidar:
            self._start_real_lidar()
            self.stats['data_source'] = 'udp'
        else:
            self._start_mock_lidar()
            self.stats['data_source'] = 'mock'
        
        # Start DeepStream pipeline if enabled
        if self.use_deepstream and object_callback:
            self._start_deepstream()
        
        print(f"LiDAR Manager started successfully (source: {self.stats['data_source']})")
    
    def _start_ros_bridge(self):
        """Start ROS bridge for LiDAR data"""
        try:
            print(f"Starting ROS bridge for topic: {self.ros_topic}...")
            
            # Ensure ROS is initialized
            if ROS_AVAILABLE:
                import rclpy
                if not rclpy.ok():
                    try:
                        rclpy.init()
                    except Exception as e:
                        print(f"Warning: Could not initialize rclpy: {e}")
            
            self.ros_bridge = get_ros_lidar_bridge(self.ros_topic)
            self.ros_bridge.set_calibration(self.calibration_offset, self.calibration_rotation)
            
            # Start ROS bridge with callback
            success = self.ros_bridge.start(self._on_lidar_data)
            
            if success:
                self.stats['ros_connected'] = True
                self.stats['lidar_connected'] = True
                print("ROS bridge started successfully")
                return True
            else:
                print("Failed to start ROS bridge")
                return False
            
        except Exception as e:
            print(f"ERROR: Failed to start ROS bridge: {e}")
            print("Falling back to alternative data source...")
            return False
    
    def _start_real_lidar(self):
        """Start real Livox Avia LiDAR"""
        try:
            # Get LiDAR configuration from environment or use defaults
            lidar_ip = os.getenv('LIVOX_LIDAR_IP', '192.168.1.1')
            host_ip = os.getenv('LIVOX_HOST_IP', '192.168.1.50')
            
            print(f"Starting Livox Avia LiDAR (LiDAR IP: {lidar_ip}, Host IP: {host_ip})...")
            
            self.livox_lidar = get_livox_lidar(lidar_ip, host_ip)
            self.livox_lidar.set_calibration(self.calibration_offset, self.calibration_rotation)
            
            # Start LiDAR with callback
            self.livox_lidar.start(self._on_lidar_data)
            
            self.stats['lidar_connected'] = True
            print("Livox Avia LiDAR started successfully")
            
        except Exception as e:
            print(f"ERROR: Failed to start Livox Avia LiDAR: {e}")
            print("Falling back to mock LiDAR...")
            self.use_real_lidar = False
            self._start_mock_lidar()
    
    def _start_mock_lidar(self):
        """Start mock LiDAR for testing"""
        print("Starting Mock LiDAR Stream...")
        self.thread = threading.Thread(target=self._run_mock_stream)
        self.thread.daemon = True
        self.thread.start()
    
    def _start_deepstream(self):
        """Start DeepStream pipeline for object detection"""
        try:
            print("Starting DeepStream pipeline...")
            
            self.deepstream_pipeline = get_deepstream_pipeline()
            self.deepstream_pipeline.start(self._on_objects_detected)
            
            self.stats['deepstream_running'] = True
            print("DeepStream pipeline started successfully")
            
        except Exception as e:
            print(f"ERROR: Failed to start DeepStream pipeline: {e}")
            self.use_deepstream = False
    
    def _on_lidar_data(self, points):
        """Callback when new LiDAR data is received"""
        # Update statistics
        self.stats['points_per_frame'] = len(points) // 3
        
        # Send raw points to frontend
        if self.data_callback:
            self.data_callback(points)
        
        # Send to DeepStream for object detection
        if self.use_deepstream and self.deepstream_pipeline and self.current_mode == 'processed':
            self.deepstream_pipeline.push_point_cloud(points)
    
    def _on_objects_detected(self, objects):
        """Callback when objects are detected by DeepStream"""
        self.stats['objects_detected'] = len(objects)
        
        # Send objects to frontend
        if self.object_callback:
            self.object_callback(objects)
    
    def _run_mock_stream(self):
        """Generate mock point cloud data for testing"""
        print("Mock LiDAR stream running...")
        
        fps_counter = 0
        fps_start_time = time.time()
        
        while self.is_running:
            # Generate mock point cloud
            num_points = 2000
            
            # Create a floor plane
            floor_x = np.random.uniform(-5, 5, num_points // 2)
            floor_z = np.random.uniform(-5, 5, num_points // 2)
            floor_y = np.random.normal(-1.0, 0.05, num_points // 2)
            
            # Create a box object in the center
            box_points = num_points // 2
            box_x = np.random.uniform(-0.5, 0.5, box_points)
            box_z = np.random.uniform(-0.5, 0.5, box_points)
            box_y = np.random.uniform(-1.0, 0.0, box_points)
            
            # Combine
            x = np.concatenate([floor_x, box_x])
            y = np.concatenate([floor_y, box_y])
            z = np.concatenate([floor_z, box_z])
            
            # Pack into flat array
            points = []
            for i in range(num_points):
                px = x[i] + self.calibration_offset['x']
                py = y[i] + self.calibration_offset['y']
                pz = z[i] + self.calibration_offset['z']
                
                points.append(px)
                points.append(py)
                points.append(pz)
            
            # Update statistics
            self.stats['points_per_frame'] = num_points
            
            # Calculate FPS
            fps_counter += 1
            current_time = time.time()
            if current_time - fps_start_time >= 1.0:
                self.stats['fps'] = fps_counter
                fps_counter = 0
                fps_start_time = current_time
            
            # Send to callbacks
            if self.data_callback:
                self.data_callback(points)
            
            # Send to DeepStream for object detection
            if self.use_deepstream and self.deepstream_pipeline and self.current_mode == 'processed':
                self.deepstream_pipeline.push_point_cloud(points)
            
            time.sleep(0.1)  # 10 Hz
    
    def stop(self):
        """Stop the LiDAR data stream"""
        if not self.is_running:
            return
        
        print("Stopping LiDAR Manager...")
        self.is_running = False
        
        # Stop ROS bridge
        if self.ros_bridge:
            self.ros_bridge.stop()
            self.ros_bridge = None
        
        # Stop Livox LiDAR
        if self.livox_lidar:
            self.livox_lidar.stop()
            self.livox_lidar = None
        
        # Stop DeepStream pipeline
        if self.deepstream_pipeline:
            self.deepstream_pipeline.stop()
            self.deepstream_pipeline = None
        
        # Stop mock thread
        if self.thread:
            self.thread.join(timeout=2)
        
        self.stats['lidar_connected'] = False
        self.stats['deepstream_running'] = False
        self.stats['ros_connected'] = False
        self.stats['data_source'] = 'none'
        
        print("LiDAR Manager stopped")
    
    def set_calibration(self, offset, rotation=None):
        """Set calibration parameters"""
        self.calibration_offset = offset
        
        if rotation:
            self.calibration_rotation = rotation
        
        # Update Livox LiDAR calibration
        if self.livox_lidar:
            self.livox_lidar.set_calibration(offset, self.calibration_rotation)
        
        print(f"Calibration updated: offset={offset}, rotation={self.calibration_rotation}")
    
    def set_mode(self, mode):
        """Set processing mode: 'raw' or 'processed'"""
        self.current_mode = mode
        print(f"Mode changed to: {mode}")
    
    def get_stats(self):
        """Get current statistics"""
        stats = self.stats.copy()
        
        # Add ROS bridge stats if available
        if self.ros_bridge:
            ros_stats = self.ros_bridge.get_stats()
            stats.update({
                'ros_fps': ros_stats.get('fps', 0),
                'ros_connection_status': ros_stats.get('connection_status', 'unknown'),
                'ros_total_messages': ros_stats.get('total_messages', 0)
            })
        
        # Add LiDAR stats if available
        if self.livox_lidar:
            lidar_stats = self.livox_lidar.get_stats()
            stats.update({
                'lidar_fps': lidar_stats.get('fps', 0),
                'lidar_connection_status': lidar_stats.get('connection_status', 'unknown')
            })
        
        # Add DeepStream stats if available
        if self.deepstream_pipeline:
            ds_stats = self.deepstream_pipeline.get_stats()
            stats.update({
                'deepstream_queue_size': ds_stats.get('queue_size', 0),
                'deepstream_objects': ds_stats.get('detected_objects', 0)
            })
        
        return stats


# Singleton instance
lidar_manager = LidarManager(use_real_lidar=True, use_deepstream=True)
