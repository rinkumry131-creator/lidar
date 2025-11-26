#!/usr/bin/env python3
"""
ROS 2 Topic Discovery Tool
Helps find the correct Livox LiDAR topic name
"""

import sys
import time
import threading

try:
    import rclpy
    from rclpy.node import Node
    from sensor_msgs.msg import PointCloud2
except ImportError:
    print("ERROR: ROS 2 Python bindings not found")
    print("Please source your ROS 2 installation:")
    print("  source /opt/ros/humble/setup.bash")
    sys.exit(1)

class TopicDiscoverer(Node):
    def __init__(self):
        super().__init__('topic_discoverer')
        self.found_topics = []

    def get_pointcloud_topics(self):
        topic_names_and_types = self.get_topic_names_and_types()
        pc2_topics = []
        for name, types in topic_names_and_types:
            if 'sensor_msgs/msg/PointCloud2' in types:
                pc2_topics.append(name)
        return pc2_topics

class TopicTester(Node):
    def __init__(self, topic_name):
        super().__init__('topic_tester')
        self.subscription = self.create_subscription(
            PointCloud2,
            topic_name,
            self.listener_callback,
            10
        )
        self.msg_count = 0
        self.received_first = False

    def listener_callback(self, msg):
        self.msg_count += 1
        print(f"\rMessages received: {self.msg_count}", end='', flush=True)
        
        if not self.received_first:
            self.received_first = True
            print(f"\n\nFirst message details:")
            print(f"  Frame ID: {msg.header.frame_id}")
            print(f"  Timestamp: {msg.header.stamp.sec}.{msg.header.stamp.nanosec}")
            print(f"  Width: {msg.width}")
            print(f"  Height: {msg.height}")
            print(f"  Point step: {msg.point_step}")
            print(f"  Row step: {msg.row_step}")
            print(f"  Total points: {msg.width * msg.height}")
            print(f"  Fields: {[field.name for field in msg.fields]}")
            print()

def list_pointcloud_topics():
    rclpy.init()
    node = TopicDiscoverer()
    topic_names_and_types = node.get_topic_names_and_types()
    
    pc2_topics = []
    all_topics = []
    
    for name, types in topic_names_and_types:
        all_topics.append(f"{name} ({', '.join(types)})")
        if 'sensor_msgs/msg/PointCloud2' in types:
            pc2_topics.append(name)
            
    node.destroy_node()
    rclpy.shutdown()
    
    print("Searching for PointCloud2 topics...")
    print("=" * 60)
    
    if not pc2_topics:
        print("No PointCloud2 topics found!")
        print("\nAll available topics:")
        for topic in sorted(all_topics):
            print(f"  - {topic}")
            
        print("\nMake sure:")
        print("  1. ROS 2 daemon is running")
        print("  2. Livox driver is running")
        print("  3. LiDAR is publishing data")
        return None
    
    print(f"Found {len(pc2_topics)} PointCloud2 topic(s):\n")
    for i, topic_name in enumerate(pc2_topics, 1):
        print(f"{i}. {topic_name}")
    print()
    
    return pc2_topics

def test_topic(topic_name):
    print(f"\nTesting topic: {topic_name}")
    print("=" * 60)
    print("Waiting for messages (Ctrl+C to stop)...\n")
    
    rclpy.init()
    tester = TopicTester(topic_name)
    
    try:
        rclpy.spin(tester)
    except KeyboardInterrupt:
        print(f"\n\nTotal messages received: {tester.msg_count}")
        if tester.msg_count > 0:
            print(f"✓ Topic '{topic_name}' is working correctly!")
        else:
            print(f"✗ No messages received from '{topic_name}'")
    finally:
        tester.destroy_node()
        rclpy.shutdown()

def main():
    print("\n" + "=" * 60)
    print("ROS 2 Topic Discovery Tool for Livox LiDAR")
    print("=" * 60 + "\n")
    
    topics = list_pointcloud_topics()
    
    if not topics:
        return
    
    print("=" * 60)
    print("\nOptions:")
    print("  1. Test a specific topic")
    print("  2. Exit")
    
    try:
        choice = input("\nEnter your choice (1-2): ").strip()
        
        if choice == '1':
            if len(topics) == 1:
                topic_name = topics[0]
                print(f"\nOnly one topic found, testing: {topic_name}")
            else:
                topic_num = input(f"\nEnter topic number to test (1-{len(topics)}): ").strip()
                try:
                    topic_idx = int(topic_num) - 1
                    if 0 <= topic_idx < len(topics):
                        topic_name = topics[topic_idx]
                    else:
                        print("Invalid topic number")
                        return
                except ValueError:
                    print("Invalid input")
                    return
            
            test_topic(topic_name)
            
    except KeyboardInterrupt:
        print("\n\nExiting...")
    except Exception as e:
        print(f"\nError: {e}")

if __name__ == '__main__':
    main()
