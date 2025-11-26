# Livox Avia LiDAR + DeepStream Setup Guide

## Overview
This application integrates Livox Avia LiDAR with NVIDIA DeepStream for real-time 3D object detection and visualization.

## System Requirements

### Hardware
- NVIDIA Jetson AGX Xavier/Orin or compatible GPU device
- Livox Avia LiDAR sensor
- Network connection (Ethernet recommended)

### Software
- Ubuntu 18.04/20.04/22.04
- NVIDIA JetPack 5.0+ (for Jetson) or CUDA 11.4+
- DeepStream SDK 6.0+
- Python 3.8+

## Installation Steps

### 1. Install DeepStream SDK

For Jetson devices:
```bash
sudo apt update
sudo apt install deepstream-6.2
```

For x86_64 with dGPU:
```bash
# Download DeepStream SDK from NVIDIA Developer website
# Install according to official documentation
```

### 2. Install System Dependencies

```bash
# Install GStreamer and dependencies
sudo apt-get install -y \
    libgstreamer1.0-0 \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly \
    gstreamer1.0-libav \
    gstreamer1.0-tools \
    libgstreamer-plugins-base1.0-dev \
    libgstrtspserver-1.0-0 \
    libjansson4 \
    libyaml-cpp-dev

# Install Python GObject bindings
sudo apt-get install -y python3-gi python3-dev python3-gst-1.0

# Install build tools
sudo apt-get install -y build-essential cmake git
```

### 3. Install Livox SDK (Optional but Recommended)

```bash
cd /tmp
git clone https://github.com/Livox-SDK/Livox-SDK.git
cd Livox-SDK
mkdir build && cd build
cmake ..
make -j$(nproc)
sudo make install
```

### 4. Install Python Dependencies

```bash
cd /home/nvidia/Desktop/amzlidar
pip3 install -r requirements.txt
```

### 5. Configure Network for Livox Avia

#### Set Static IP for LiDAR Connection

1. Connect Livox Avia to Ethernet port
2. Configure network interface:

```bash
# Edit network configuration
sudo nano /etc/netplan/01-network-manager-all.yaml
```

Add the following (adjust interface name as needed):
```yaml
network:
  version: 2
  renderer: NetworkManager
  ethernets:
    eth0:  # Change to your interface name (eth0, enp0s31f6, etc.)
      dhcp4: no
      addresses:
        - 192.168.1.50/24  # Host IP
      nameservers:
        addresses: [8.8.8.8, 8.8.4.4]
```

Apply configuration:
```bash
sudo netplan apply
```

3. Verify connection:
```bash
ping 192.168.1.1  # Default Livox Avia IP
```

#### Alternative: Use Livox Viewer to Configure LiDAR IP

Download and use Livox Viewer to set custom IP if needed:
https://www.livoxtech.com/downloads

### 6. Configure Application

Edit `.env` file to match your setup:
```bash
nano /home/nvidia/Desktop/amzlidar/.env
```

Key settings:
- `LIVOX_LIDAR_IP`: IP address of your Livox Avia (default: 192.168.1.1)
- `LIVOX_HOST_IP`: IP address of your computer (default: 192.168.1.50)
- `USE_REAL_LIDAR`: Set to true to use real LiDAR, false for mock data

## Running the Application

### Start the Application

```bash
cd /home/nvidia/Desktop/amzlidar
python3 app.py
```

### Access Web Interface

Open browser and navigate to:
```
http://localhost:5000
```

Or from another device on the network:
```
http://<jetson-ip>:5000
```

## Troubleshooting

### Issue: No LiDAR Data Received

**Symptoms:**
- Web interface shows "OFFLINE" or "TIMEOUT"
- No point cloud visible

**Solutions:**

1. **Check Network Connection:**
   ```bash
   ping 192.168.1.1
   ifconfig  # Verify IP configuration
   ```

2. **Check LiDAR Power:**
   - Ensure LiDAR is powered on (LED indicator)
   - Check power supply voltage (12-24V DC)

3. **Verify Firewall Settings:**
   ```bash
   sudo ufw status
   sudo ufw allow 56000/udp  # LiDAR data port
   sudo ufw allow 56100/udp  # LiDAR command port
   ```

4. **Check Application Logs:**
   - Look for connection errors in terminal output
   - Check if fallback to mock data occurred

5. **Test with Livox Viewer:**
   - Use official Livox Viewer to verify LiDAR is working
   - Confirm IP settings match

### Issue: DeepStream Pipeline Fails

**Symptoms:**
- Error messages about GStreamer or nvinfer
- Object detection not working

**Solutions:**

1. **Verify DeepStream Installation:**
   ```bash
   deepstream-app --version
   gst-inspect-1.0 nvinfer
   ```

2. **Check Model Files:**
   ```bash
   ls -l /opt/nvidia/deepstream/deepstream/samples/models/Primary_Detector/
   ```

3. **Test DeepStream Sample:**
   ```bash
   cd /opt/nvidia/deepstream/deepstream/samples/configs/deepstream-app/
   deepstream-app -c source1_usb_dec_infer_resnet_int8.txt
   ```

4. **Check GPU Availability:**
   ```bash
   nvidia-smi  # For dGPU
   tegrastats  # For Jetson
   ```

5. **Disable DeepStream Temporarily:**
   - Set `DEEPSTREAM_ENABLED=false` in `.env`
   - Restart application

### Issue: Web Interface Not Loading

**Symptoms:**
- Cannot access web interface
- Connection refused errors

**Solutions:**

1. **Check Flask Server:**
   ```bash
   # Verify server is running
   ps aux | grep python3
   netstat -tulpn | grep 5000
   ```

2. **Check Firewall:**
   ```bash
   sudo ufw allow 5000/tcp
   ```

3. **Try Different Port:**
   - Edit `FLASK_PORT` in `.env`
   - Restart application

### Issue: Low Frame Rate / Performance

**Symptoms:**
- Choppy visualization
- Low FPS counter

**Solutions:**

1. **Reduce Point Cloud Density:**
   - Configure LiDAR to lower scan rate
   - Implement downsampling in code

2. **Optimize DeepStream:**
   - Use INT8 models instead of FP32
   - Reduce batch size
   - Disable tracking if not needed

3. **Check System Resources:**
   ```bash
   htop  # CPU usage
   nvidia-smi  # GPU usage
   iotop  # Disk I/O
   ```

4. **Disable Debug Mode:**
   - Set `FLASK_DEBUG=false` in `.env`

## Network Configuration Examples

### Direct Connection (Recommended for Testing)

```
Computer (192.168.1.50) <--Ethernet--> Livox Avia (192.168.1.1)
```

### Network Switch Configuration

```
Computer (192.168.1.50) <---> Switch <---> Livox Avia (192.168.1.1)
                                 ^
                                 |
                          Other devices
```

### Multiple LiDARs

Configure each LiDAR with unique IP:
- LiDAR 1: 192.168.1.1
- LiDAR 2: 192.168.1.2
- LiDAR 3: 192.168.1.3
- Host: 192.168.1.50

## API Endpoints

### Get System Statistics
```bash
curl http://localhost:5000/api/stats
```

Response:
```json
{
  "lidar_connected": true,
  "deepstream_running": true,
  "fps": 10,
  "points_per_frame": 24000,
  "objects_detected": 3,
  "lidar_fps": 10,
  "lidar_connection_status": "connected"
}
```

### Set Calibration
```bash
curl -X POST http://localhost:5000/api/calibration \
  -H "Content-Type: application/json" \
  -d '{"offset": {"x": 0.1, "y": 0.0, "z": 0.0}}'
```

### Get Robot Transform
```bash
curl -X POST http://localhost:5000/api/robot_transform \
  -H "Content-Type: application/json" \
  -d '{"point": {"x": 1.5, "y": 0.5, "z": 0.0}}'
```

## Performance Optimization

### For Jetson Devices

1. **Set Maximum Performance Mode:**
   ```bash
   sudo nvpmodel -m 0  # Max performance mode
   sudo jetson_clocks  # Max clock speeds
   ```

2. **Increase Swap Space:**
   ```bash
   sudo systemctl disable nvzramconfig
   sudo fallocate -l 8G /swapfile
   sudo chmod 600 /swapfile
   sudo mkswap /swapfile
   sudo swapon /swapfile
   echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
   ```

### For dGPU Systems

1. **Set GPU to Performance Mode:**
   ```bash
   nvidia-smi -pm 1
   nvidia-smi -pl 300  # Set power limit (adjust as needed)
   ```

## Development and Testing

### Run with Mock Data (No LiDAR Required)

```bash
# Edit .env
USE_REAL_LIDAR=false

# Run application
python3 app.py
```

### Enable Debug Logging

```bash
# Edit .env
FLASK_DEBUG=true

# Run application
python3 app.py
```

### Test Individual Components

```python
# Test Livox LiDAR connection
python3 -c "from backend.livox_lidar import get_livox_lidar; lidar = get_livox_lidar(); lidar.connect()"

# Test DeepStream pipeline
python3 -c "from backend.deepstream_pipeline import get_deepstream_pipeline; ds = get_deepstream_pipeline(); ds.start()"
```

## Support and Resources

- **Livox Documentation:** https://www.livoxtech.com/
- **DeepStream Documentation:** https://docs.nvidia.com/metropolis/deepstream/
- **NVIDIA Jetson Forums:** https://forums.developer.nvidia.com/c/agx-autonomous-machines/jetson-embedded-systems/

## License

This project integrates multiple open-source components. Please refer to individual licenses for:
- Livox SDK
- NVIDIA DeepStream SDK
- Flask and dependencies
