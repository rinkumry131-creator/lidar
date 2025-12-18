# Livox Avia LiDAR Visualization System

Real-time 3D point cloud visualization and object detection system for Livox Avia LiDAR using NVIDIA DeepStream.

## Features

- ✅ **Real-time Point Cloud Visualization** - Live 3D rendering using Three.js
- ✅ **Livox Avia LiDAR Integration** - Direct UDP communication with Livox Avia
- ✅ **DeepStream Object Detection** - GPU-accelerated 3D object detection using NvInfer
- ✅ **NvTracking Integration** - Stable object tracking across frames
- ✅ **Dual View Modes** - Raw point cloud and processed object views
- ✅ **Calibration Tools** - Zero position calibration for precise measurements
- ✅ **Robot Integration** - Coordinate transformation for Fanuc M410iC robotic arm
- ✅ **Distance Measurement** - Point-to-point and vertex-to-vertex measurements
- ✅ **Web-based Interface** - Futuristic UI accessible from any browser

## Quick Start

### 1. Configure Network

Set your computer's IP to `192.168.1.50` and connect to Livox Avia (default IP: `192.168.1.1`).

See [SETUP_GUIDE.md](SETUP_GUIDE.md) for detailed network configuration.

### 2. Install Dependencies

```bash
cd /home/nvidia/Desktop/amzlidar
pip3 install -r requirements.txt
```

### 3. Configure Settings

Edit `.env` file to match your setup:
```bash
nano .env
```

Key settings:
- `LIVOX_LIDAR_IP` - Your LiDAR's IP address
- `LIVOX_HOST_IP` - Your computer's IP address
- `USE_REAL_LIDAR` - Set to `true` for real LiDAR, `false` for mock data

## 🚀 Quick Start

### 1. Start the LiDAR Driver
Since you are using ROS 2 with both WiFi and Ethernet connected, you must use our special launch script to prevent network conflicts:

```bash
./launch_driver.sh
```
*Keep this terminal open.*

### 2. Start the Visualization App
Open a new terminal and run:

```bash
./start.sh
```

### 3. Open Web Interface
Go to **http://localhost:5000** in your browser.

## ⚠️ Network Note (WiFi + Ethernet)
If you have both WiFi and Ethernet connected, ROS 2 might try to send data over WiFi, causing the LiDAR to appear "disconnected" in RViz or the app.
**Solution:** Our `start.sh` and `launch_driver.sh` scripts automatically configure FastDDS to force traffic over the Ethernet interface (`eno1`). Always use these scripts!

### 5. Access Web Interface

Open browser and navigate to:
```
http://localhost:5000
```

Or from another device:
```
http://<your-ip>:5000
```

## System Architecture

```
┌─────────────────┐
│  Livox Avia     │
│  LiDAR Sensor   │
└────────┬────────┘
         │ UDP (56000)
         ▼
┌─────────────────────────────────────────┐
│         Jetson AGX Xavier/Orin          │
│                                         │
│  ┌──────────────────────────────────┐  │
│  │   Livox LiDAR Driver             │  │
│  │   (backend/livox_lidar.py)       │  │
│  └──────────┬───────────────────────┘  │
│             │                           │
│             ▼                           │
│  ┌──────────────────────────────────┐  │
│  │   LiDAR Manager                  │  │
│  │   (backend/lidar_manager.py)     │  │
│  └──────┬───────────────┬───────────┘  │
│         │               │               │
│         │               ▼               │
│         │    ┌─────────────────────┐   │
│         │    │ DeepStream Pipeline │   │
│         │    │ - NvInfer           │   │
│         │    │ - NvTracking        │   │
│         │    └──────────┬──────────┘   │
│         │               │               │
│         ▼               ▼               │
│  ┌──────────────────────────────────┐  │
│  │   Flask + SocketIO Server        │  │
│  │   (app.py)                       │  │
│  └──────────┬───────────────────────┘  │
│             │ WebSocket                │
└─────────────┼───────────────────────────┘
              │
              ▼
     ┌────────────────┐
     │  Web Browser   │
     │  Three.js UI   │
     └────────────────┘
```

## Components

### Backend

- **`backend/livox_lidar.py`** - Livox Avia LiDAR driver with UDP communication
- **`backend/deepstream_pipeline.py`** - DeepStream integration with NvInfer and NvTracking
- **`backend/lidar_manager.py`** - Unified manager for LiDAR and object detection
- **`backend/robot_integration.py`** - Coordinate transformation for robot integration
- **`app.py`** - Flask application with SocketIO for real-time communication

### Frontend

- **`templates/index.html`** - Main web interface
- **`static/js/visualizer.js`** - Three.js 3D visualization
- **`static/js/main.js`** - WebSocket communication and UI controls
- **`static/css/style.css`** - Futuristic UI styling

## API Endpoints

### GET /api/stats
Get system statistics including LiDAR and DeepStream status.

```bash
curl http://localhost:5000/api/stats
```

### POST /api/calibration
Set calibration offset for zero position.

```bash
curl -X POST http://localhost:5000/api/calibration \
  -H "Content-Type: application/json" \
  -d '{"offset": {"x": 0.0, "y": 0.0, "z": 0.0}}'
```

### POST /api/robot_transform
Transform point cloud coordinates to robot frame.

```bash
curl -X POST http://localhost:5000/api/robot_transform \
  -H "Content-Type: application/json" \
  -d '{"point": {"x": 1.0, "y": 0.5, "z": 0.0}}'
```

## Configuration

### Environment Variables (.env)

| Variable | Default | Description |
|----------|---------|-------------|
| `LIVOX_LIDAR_IP` | 192.168.1.1 | IP address of Livox Avia LiDAR |
| `LIVOX_HOST_IP` | 192.168.1.50 | IP address of host computer |
| `DEEPSTREAM_ENABLED` | true | Enable DeepStream object detection |
| `USE_REAL_LIDAR` | true | Use real LiDAR (false for mock data) |
| `FLASK_HOST` | 0.0.0.0 | Flask server host |
| `FLASK_PORT` | 5000 | Flask server port |
| `CONFIDENCE_THRESHOLD` | 0.5 | Object detection confidence threshold |
| `TRACKING_ENABLED` | true | Enable NvTracking |

## Troubleshooting

### No LiDAR Data

1. Check network connection: `ping 192.168.1.1`
2. Verify IP configuration: `ifconfig`
3. Check firewall: `sudo ufw allow 56000/udp`
4. Test with Livox Viewer software

### DeepStream Errors

1. Verify installation: `deepstream-app --version`
2. Check GPU: `nvidia-smi`
3. Test sample: `deepstream-app -c /opt/nvidia/deepstream/deepstream/samples/configs/deepstream-app/source1_usb_dec_infer_resnet_int8.txt`

### Web Interface Not Loading

1. Check server: `netstat -tulpn | grep 5000`
2. Check firewall: `sudo ufw allow 5000/tcp`
3. Try different port in `.env`

See [SETUP_GUIDE.md](SETUP_GUIDE.md) for comprehensive troubleshooting.

## Performance Optimization

### For Jetson Devices

```bash
# Maximum performance mode
sudo nvpmodel -m 0
sudo jetson_clocks
```

### For dGPU Systems

```bash
# Set GPU to performance mode
nvidia-smi -pm 1
```

## Development

### Run with Mock Data (No LiDAR Required)

```bash
# Edit .env
USE_REAL_LIDAR=false

# Run application
python3 app.py
```

### Enable Debug Mode

```bash
# Edit .env
FLASK_DEBUG=true

# Run application
python3 app.py
```

## Requirements

- **Hardware:**
  - NVIDIA Jetson AGX Xavier/Orin or GPU with CUDA support
  - Livox Avia LiDAR sensor
  - Ethernet connection

- **Software:**
  - Ubuntu 18.04/20.04/22.04
  - NVIDIA JetPack 5.0+ or CUDA 11.4+
  - DeepStream SDK 6.0+
  - Python 3.8+

## License

This project integrates multiple components with their respective licenses:
- Livox SDK
- NVIDIA DeepStream SDK
- Flask and dependencies

## Support

For issues and questions:
1. Check [SETUP_GUIDE.md](SETUP_GUIDE.md)
2. Review application logs
3. Test individual components
4. Consult official documentation:
   - [Livox Documentation](https://www.livoxtech.com/)
   - [DeepStream Documentation](https://docs.nvidia.com/metropolis/deepstream/)

## Credits

Developed for AMZ Lidar - Production-ready LiDAR visualization and object detection system.
# lidar
# lidar
