"""
Livox Avia LiDAR Integration
Connects to Livox Avia LiDAR and streams real-time point cloud data
"""

import socket
import struct
import threading
import time
import numpy as np
from collections import deque
import json

class LivoxAviaLidar:
    """
    Livox Avia LiDAR driver for real-time point cloud streaming
    Uses UDP protocol to receive point cloud data from Livox Avia
    """
    
    # Livox point cloud data format
    POINT_CLOUD_PORT = 56000  # Default Livox UDP port
    CMD_PORT = 56100  # Command port
    
    # Point data structure (Livox format)
    POINT_SIZE = 14  # bytes per point (x, y, z, reflectivity, tag)
    
    def __init__(self, lidar_ip='192.168.1.1', host_ip='192.168.1.50'):
        """
        Initialize Livox Avia LiDAR connection
        
        Args:
            lidar_ip: IP address of the Livox Avia LiDAR
            host_ip: IP address of this computer
        """
        self.lidar_ip = lidar_ip
        self.host_ip = host_ip
        self.is_running = False
        self.thread = None
        self.data_callback = None
        
        # Calibration parameters
        self.calibration_offset = {'x': 0.0, 'y': 0.0, 'z': 0.0}
        self.calibration_rotation = {'roll': 0.0, 'pitch': 0.0, 'yaw': 0.0}
        
        # Connection status
        self.connected = False
        self.last_packet_time = 0
        self.packet_count = 0
        self.error_count = 0
        
        # Point cloud buffer
        self.point_buffer = deque(maxlen=100)  # Keep last 100 frames
        
        # Statistics
        self.stats = {
            'fps': 0,
            'points_per_frame': 0,
            'total_packets': 0,
            'dropped_packets': 0,
            'connection_status': 'disconnected'
        }
        
        # Sockets
        self.data_socket = None
        self.cmd_socket = None
    
    def connect(self):
        """Establish connection to Livox Avia LiDAR"""
        try:
            print(f"Connecting to Livox Avia at {self.lidar_ip}...")
            
            # Create UDP socket for point cloud data
            self.data_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.data_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.data_socket.bind((self.host_ip, self.POINT_CLOUD_PORT))
            self.data_socket.settimeout(1.0)  # 1 second timeout
            
            # Create UDP socket for commands
            self.cmd_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.cmd_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            
            # Send handshake/start command to LiDAR
            self._send_start_command()
            
            self.connected = True
            self.stats['connection_status'] = 'connected'
            print(f"Successfully connected to Livox Avia at {self.lidar_ip}")
            return True
            
        except Exception as e:
            print(f"ERROR: Failed to connect to Livox Avia: {e}")
            self.connected = False
            self.stats['connection_status'] = 'error'
            return False
    
    def _send_start_command(self):
        """Send start sampling command to LiDAR"""
        try:
            # Livox SDK command format (simplified)
            # In production, use the official Livox SDK
            cmd = b'\xAA\x01\x00\x00'  # Start sampling command
            self.cmd_socket.sendto(cmd, (self.lidar_ip, self.CMD_PORT))
            print("Sent start command to LiDAR")
        except Exception as e:
            print(f"Warning: Could not send start command: {e}")
    
    def _send_stop_command(self):
        """Send stop sampling command to LiDAR"""
        try:
            cmd = b'\xAA\x00\x00\x00'  # Stop sampling command
            self.cmd_socket.sendto(cmd, (self.lidar_ip, self.CMD_PORT))
            print("Sent stop command to LiDAR")
        except Exception as e:
            print(f"Warning: Could not send stop command: {e}")
    
    def disconnect(self):
        """Disconnect from LiDAR"""
        if self.connected:
            self._send_stop_command()
            
        if self.data_socket:
            self.data_socket.close()
            self.data_socket = None
        
        if self.cmd_socket:
            self.cmd_socket.close()
            self.cmd_socket = None
        
        self.connected = False
        self.stats['connection_status'] = 'disconnected'
        print("Disconnected from Livox Avia")
    
    def start(self, callback):
        """
        Start receiving point cloud data
        
        Args:
            callback: Function to call with point cloud data (list of x,y,z coordinates)
        """
        if self.is_running:
            print("LiDAR stream is already running")
            return
        
        self.data_callback = callback
        
        # Connect to LiDAR
        if not self.connected:
            if not self.connect():
                print("ERROR: Cannot start - connection failed")
                return
        
        # Start receiving thread
        self.is_running = True
        self.thread = threading.Thread(target=self._receive_loop)
        self.thread.daemon = True
        self.thread.start()
        
        print("Livox Avia LiDAR stream started")
    
    def stop(self):
        """Stop receiving point cloud data"""
        if not self.is_running:
            return
        
        print("Stopping Livox Avia LiDAR stream...")
        self.is_running = False
        
        if self.thread:
            self.thread.join(timeout=2)
        
        self.disconnect()
        print("Livox Avia LiDAR stream stopped")
    
    def _receive_loop(self):
        """Main loop to receive and process point cloud data"""
        print("Starting point cloud receive loop...")
        
        frame_start_time = time.time()
        frame_points = []
        fps_counter = 0
        fps_start_time = time.time()
        
        while self.is_running:
            try:
                # Receive UDP packet
                data, addr = self.data_socket.recvfrom(65536)  # Max UDP packet size
                
                if not data:
                    continue
                
                # Update statistics
                self.last_packet_time = time.time()
                self.packet_count += 1
                self.stats['total_packets'] = self.packet_count
                
                # Parse point cloud data
                points = self._parse_point_cloud_packet(data)
                
                if points:
                    frame_points.extend(points)
                
                # Check if frame is complete (based on timing or packet structure)
                # Livox typically sends ~10 frames per second
                current_time = time.time()
                if current_time - frame_start_time > 0.1:  # 100ms = 10 Hz
                    if len(frame_points) > 0:
                        # Apply calibration
                        calibrated_points = self._apply_calibration(frame_points)
                        
                        # Send to callback
                        if self.data_callback:
                            self.data_callback(calibrated_points)
                        
                        # Update statistics
                        self.stats['points_per_frame'] = len(frame_points) // 3
                        
                        # Calculate FPS
                        fps_counter += 1
                        if current_time - fps_start_time >= 1.0:
                            self.stats['fps'] = fps_counter
                            fps_counter = 0
                            fps_start_time = current_time
                    
                    # Reset for next frame
                    frame_points = []
                    frame_start_time = current_time
                
            except socket.timeout:
                # No data received in timeout period
                if time.time() - self.last_packet_time > 5.0:
                    print("WARNING: No data received for 5 seconds")
                    self.stats['connection_status'] = 'timeout'
                continue
                
            except Exception as e:
                self.error_count += 1
                print(f"Error receiving point cloud data: {e}")
                if self.error_count > 100:
                    print("ERROR: Too many errors, stopping stream")
                    self.is_running = False
                    break
    
    def _parse_point_cloud_packet(self, data):
        """
        Parse Livox point cloud packet
        
        Livox packet format (simplified):
        - Header (24 bytes)
        - Point data (variable length, 14 bytes per point)
        
        Returns:
            List of points as [x1, y1, z1, x2, y2, z2, ...]
        """
        try:
            # Skip header (first 24 bytes contain packet info)
            header_size = 24
            if len(data) < header_size:
                return []
            
            point_data = data[header_size:]
            num_points = len(point_data) // self.POINT_SIZE
            
            points = []
            
            for i in range(num_points):
                offset = i * self.POINT_SIZE
                
                # Parse point (x, y, z are 32-bit integers in mm, reflectivity is 8-bit, tag is 8-bit)
                # Format: x(4 bytes), y(4 bytes), z(4 bytes), reflectivity(1 byte), tag(1 byte)
                if offset + self.POINT_SIZE <= len(point_data):
                    x_mm, y_mm, z_mm = struct.unpack_from('<iii', point_data, offset)
                    
                    # Convert from mm to meters
                    x = x_mm / 1000.0
                    y = y_mm / 1000.0
                    z = z_mm / 1000.0
                    
                    # Filter out invalid points
                    if abs(x) < 100 and abs(y) < 100 and abs(z) < 100:  # Reasonable range
                        points.extend([x, y, z])
            
            return points
            
        except Exception as e:
            print(f"Error parsing point cloud packet: {e}")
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
        # For now, simple rotation around Z-axis (yaw)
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
        return self.stats.copy()
    
    def is_connected(self):
        """Check if connected to LiDAR"""
        return self.connected and (time.time() - self.last_packet_time < 5.0)


# Singleton instance
livox_lidar = None

def get_livox_lidar(lidar_ip='192.168.1.1', host_ip='192.168.1.50'):
    """Get or create Livox LiDAR instance"""
    global livox_lidar
    if livox_lidar is None:
        livox_lidar = LivoxAviaLidar(lidar_ip, host_ip)
    return livox_lidar
