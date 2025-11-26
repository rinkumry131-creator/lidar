#!/usr/bin/env python3
"""
Diagnostic script for Livox Avia LiDAR + DeepStream system
Tests all components and reports status
"""

import sys
import os
import socket
import subprocess
import importlib.util

# Colors for terminal output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text.center(60)}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}\n")

def print_success(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠ {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}✗ {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.BLUE}ℹ {text}{Colors.END}")

def check_python_version():
    """Check Python version"""
    print_header("Python Environment")
    version = sys.version_info
    print_info(f"Python version: {version.major}.{version.minor}.{version.micro}")
    
    if version.major >= 3 and version.minor >= 8:
        print_success("Python version is compatible")
        return True
    else:
        print_error("Python 3.8+ is required")
        return False

def check_python_packages():
    """Check required Python packages"""
    print_header("Python Packages")
    
    required_packages = {
        'flask': 'Flask',
        'flask_socketio': 'Flask-SocketIO',
        'numpy': 'NumPy',
        'eventlet': 'Eventlet',
        'gi': 'PyGObject (GStreamer bindings)'
    }
    
    all_ok = True
    for module_name, display_name in required_packages.items():
        spec = importlib.util.find_spec(module_name)
        if spec is not None:
            print_success(f"{display_name} is installed")
        else:
            print_error(f"{display_name} is NOT installed")
            all_ok = False
    
    return all_ok

def check_nvidia_gpu():
    """Check NVIDIA GPU availability"""
    print_header("NVIDIA GPU")
    
    try:
        result = subprocess.run(['nvidia-smi'], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print_success("NVIDIA GPU detected")
            # Parse GPU info
            lines = result.stdout.split('\n')
            for line in lines:
                if 'NVIDIA' in line or 'Tesla' in line or 'Jetson' in line:
                    print_info(line.strip())
            return True
        else:
            print_error("nvidia-smi failed")
            return False
    except FileNotFoundError:
        print_error("nvidia-smi not found - NVIDIA drivers may not be installed")
        return False
    except Exception as e:
        print_error(f"Error checking GPU: {e}")
        return False

def check_deepstream():
    """Check DeepStream installation"""
    print_header("DeepStream SDK")
    
    try:
        result = subprocess.run(['deepstream-app', '--version'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            version_line = result.stdout.strip()
            print_success(f"DeepStream is installed: {version_line}")
            
            # Check for required plugins
            plugins = ['nvinfer', 'nvtracker', 'nvstreammux']
            all_plugins_ok = True
            
            for plugin in plugins:
                result = subprocess.run(['gst-inspect-1.0', plugin],
                                      capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    print_success(f"GStreamer plugin '{plugin}' is available")
                else:
                    print_error(f"GStreamer plugin '{plugin}' is NOT available")
                    all_plugins_ok = False
            
            return all_plugins_ok
        else:
            print_error("deepstream-app not found")
            return False
    except FileNotFoundError:
        print_error("DeepStream is NOT installed")
        print_info("Install from: https://developer.nvidia.com/deepstream-sdk")
        return False
    except Exception as e:
        print_error(f"Error checking DeepStream: {e}")
        return False

def check_network_config():
    """Check network configuration for LiDAR"""
    print_header("Network Configuration")
    
    # Load environment variables
    lidar_ip = os.getenv('LIVOX_LIDAR_IP', '192.168.1.1')
    host_ip = os.getenv('LIVOX_HOST_IP', '192.168.1.50')
    
    print_info(f"Expected LiDAR IP: {lidar_ip}")
    print_info(f"Expected Host IP: {host_ip}")
    
    # Check if host IP is configured
    try:
        result = subprocess.run(['ip', 'addr'], capture_output=True, text=True, timeout=5)
        if host_ip in result.stdout:
            print_success(f"Host IP {host_ip} is configured")
        else:
            print_warning(f"Host IP {host_ip} not found in network interfaces")
            print_info("Available IPs:")
            for line in result.stdout.split('\n'):
                if 'inet ' in line and '127.0.0.1' not in line:
                    print_info(f"  {line.strip()}")
    except Exception as e:
        print_error(f"Error checking network config: {e}")
    
    # Try to ping LiDAR
    print_info(f"Testing connection to LiDAR at {lidar_ip}...")
    try:
        result = subprocess.run(['ping', '-c', '1', '-W', '2', lidar_ip],
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print_success(f"LiDAR is reachable at {lidar_ip}")
            return True
        else:
            print_error(f"Cannot reach LiDAR at {lidar_ip}")
            print_info("Possible issues:")
            print_info("  - LiDAR is not powered on")
            print_info("  - Network cable is not connected")
            print_info("  - IP address is incorrect")
            print_info("  - Firewall is blocking connection")
            return False
    except Exception as e:
        print_error(f"Error pinging LiDAR: {e}")
        return False

def check_ports():
    """Check if required ports are available"""
    print_header("Port Availability")
    
    ports_to_check = {
        5000: 'Flask web server',
        56000: 'LiDAR data (UDP)',
        56100: 'LiDAR commands (UDP)'
    }
    
    all_ok = True
    for port, description in ports_to_check.items():
        try:
            # Try to bind to the port
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex(('localhost', port))
            sock.close()
            
            if result != 0:
                print_success(f"Port {port} ({description}) is available")
            else:
                print_warning(f"Port {port} ({description}) is in use")
                all_ok = False
        except Exception as e:
            print_error(f"Error checking port {port}: {e}")
            all_ok = False
    
    return all_ok

def check_file_structure():
    """Check if all required files exist"""
    print_header("File Structure")
    
    required_files = [
        'app.py',
        'requirements.txt',
        '.env',
        'backend/lidar_manager.py',
        'backend/livox_lidar.py',
        'backend/deepstream_pipeline.py',
        'backend/robot_integration.py',
        'templates/index.html',
        'static/js/main.js'
    ]
    
    all_ok = True
    for file_path in required_files:
        if os.path.exists(file_path):
            print_success(f"{file_path} exists")
        else:
            print_error(f"{file_path} is MISSING")
            all_ok = False
    
    return all_ok

def test_lidar_connection():
    """Test direct UDP connection to LiDAR"""
    print_header("LiDAR UDP Connection Test")
    
    lidar_ip = os.getenv('LIVOX_LIDAR_IP', '192.168.1.1')
    host_ip = os.getenv('LIVOX_HOST_IP', '192.168.1.50')
    data_port = 56000
    
    print_info(f"Attempting to receive data from {lidar_ip}:{data_port}")
    print_info("Waiting 5 seconds for data...")
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((host_ip, data_port))
        sock.settimeout(5.0)
        
        try:
            data, addr = sock.recvfrom(65536)
            print_success(f"Received {len(data)} bytes from {addr}")
            print_info(f"First 32 bytes: {data[:32].hex()}")
            sock.close()
            return True
        except socket.timeout:
            print_warning("No data received within 5 seconds")
            print_info("This is normal if LiDAR is not actively scanning")
            sock.close()
            return False
    except Exception as e:
        print_error(f"Error testing UDP connection: {e}")
        return False

def check_permissions():
    """Check file permissions"""
    print_header("File Permissions")
    
    files_to_check = ['start.sh', 'app.py']
    
    for file_path in files_to_check:
        if os.path.exists(file_path):
            if os.access(file_path, os.X_OK):
                print_success(f"{file_path} is executable")
            else:
                print_warning(f"{file_path} is not executable")
                print_info(f"Run: chmod +x {file_path}")
        else:
            print_warning(f"{file_path} not found")

def main():
    """Run all diagnostic checks"""
    print(f"\n{Colors.BOLD}Livox Avia LiDAR + DeepStream Diagnostic Tool{Colors.END}")
    print(f"{Colors.BOLD}{'='*60}{Colors.END}\n")
    
    # Load .env if exists
    if os.path.exists('.env'):
        print_info("Loading .env configuration...")
        with open('.env', 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key] = value
    
    results = {
        'Python Version': check_python_version(),
        'Python Packages': check_python_packages(),
        'NVIDIA GPU': check_nvidia_gpu(),
        'DeepStream SDK': check_deepstream(),
        'Network Config': check_network_config(),
        'Port Availability': check_ports(),
        'File Structure': check_file_structure(),
        'File Permissions': check_permissions(),
    }
    
    # Optional: Test LiDAR connection
    print_info("\nOptional: Test LiDAR UDP connection? (y/n)")
    try:
        response = input().strip().lower()
        if response == 'y':
            results['LiDAR Connection'] = test_lidar_connection()
    except:
        pass
    
    # Summary
    print_header("Diagnostic Summary")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for check, result in results.items():
        if result:
            print_success(f"{check}: PASS")
        else:
            print_error(f"{check}: FAIL")
    
    print(f"\n{Colors.BOLD}Results: {passed}/{total} checks passed{Colors.END}\n")
    
    if passed == total:
        print_success("All checks passed! System is ready.")
        print_info("Run './start.sh' to start the application")
    else:
        print_warning("Some checks failed. Please review the issues above.")
        print_info("See SETUP_GUIDE.md for troubleshooting help")
    
    return 0 if passed == total else 1

if __name__ == '__main__':
    sys.exit(main())
