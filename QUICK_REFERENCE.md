# Quick Reference Card - Livox Avia LiDAR System

## Quick Commands

### Start Application
```bash
cd /home/nvidia/Desktop/amzlidar
./start.sh
```

### Run Diagnostics
```bash
cd /home/nvidia/Desktop/amzlidar
python3 diagnose.py
```

### Access Web Interface
- Local: http://localhost:5000
- Network: http://192.168.1.100:5000

## Network Configuration

### Current Settings
- **LiDAR IP:** 192.168.1.1
- **Host IP:** 192.168.1.100
- **Data Port:** 56000 (UDP)
- **Command Port:** 56100 (UDP)

### Test LiDAR Connection
```bash
ping 192.168.1.1
```

### Check Network Interface
```bash
ip addr show eno1
```

## System Status Commands

### Check GPU
```bash
nvidia-smi
```

### Check DeepStream
```bash
deepstream-app --version
gst-inspect-1.0 nvinfer
```

### Check Running Processes
```bash
ps aux | grep python3
netstat -tulpn | grep 5000
```

## Troubleshooting

### LiDAR Not Connecting
1. Check power and cables
2. Verify IP: `ping 192.168.1.1`
3. Check firewall: `sudo ufw status`
4. Review logs in terminal

### No Live View
1. Check browser console (F12)
2. Verify WebSocket connection
3. Check Flask server logs
4. Run diagnostics: `python3 diagnose.py`

### DeepStream Errors
1. Check GPU: `nvidia-smi`
2. Verify DeepStream: `deepstream-app --version`
3. Check model files in `/opt/nvidia/deepstream/`
4. Disable temporarily: Set `DEEPSTREAM_ENABLED=false` in `.env`

### Performance Issues
1. Set max performance: `sudo nvpmodel -m 0 && sudo jetson_clocks`
2. Check CPU/GPU usage: `htop` and `nvidia-smi`
3. Reduce point cloud density
4. Disable debug mode in `.env`

## API Endpoints

### Get Statistics
```bash
curl http://localhost:5000/api/stats | jq
```

### Set Calibration
```bash
curl -X POST http://localhost:5000/api/calibration \
  -H "Content-Type: application/json" \
  -d '{"offset": {"x": 0.0, "y": 0.0, "z": 0.0}}'
```

### Transform to Robot Frame
```bash
curl -X POST http://localhost:5000/api/robot_transform \
  -H "Content-Type: application/json" \
  -d '{"point": {"x": 1.0, "y": 0.5, "z": 0.0}}'
```

## File Locations

- **Application:** `/home/nvidia/Desktop/amzlidar/`
- **Configuration:** `/home/nvidia/Desktop/amzlidar/.env`
- **Logs:** Terminal output (or systemd journal if running as service)
- **DeepStream Models:** `/opt/nvidia/deepstream/deepstream/samples/models/`

## Service Management (if installed)

### Install Service
```bash
sudo cp amzlidar.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable amzlidar
```

### Control Service
```bash
sudo systemctl start amzlidar    # Start
sudo systemctl stop amzlidar     # Stop
sudo systemctl restart amzlidar  # Restart
sudo systemctl status amzlidar   # Check status
```

### View Service Logs
```bash
sudo journalctl -u amzlidar -f
```

## Environment Variables (.env)

| Variable | Current Value | Description |
|----------|---------------|-------------|
| LIVOX_LIDAR_IP | 192.168.1.1 | LiDAR IP address |
| LIVOX_HOST_IP | 192.168.1.100 | Host computer IP |
| DEEPSTREAM_ENABLED | true | Enable object detection |
| USE_REAL_LIDAR | true | Use real LiDAR (false=mock) |
| FLASK_PORT | 5000 | Web server port |
| CONFIDENCE_THRESHOLD | 0.5 | Detection confidence |
| TRACKING_ENABLED | true | Enable object tracking |

## Performance Modes (Jetson)

### Maximum Performance
```bash
sudo nvpmodel -m 0
sudo jetson_clocks
```

### Power Saving (5W mode)
```bash
sudo nvpmodel -m 1
```

### Check Current Mode
```bash
sudo nvpmodel -q
```

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| Port 5000 in use | Change `FLASK_PORT` in `.env` |
| LiDAR timeout | Check power, cables, IP config |
| DeepStream error | Run `gst-inspect-1.0 nvinfer` |
| Low FPS | Enable max performance mode |
| No web access | Check firewall: `sudo ufw allow 5000/tcp` |

## Support Resources

- Setup Guide: `SETUP_GUIDE.md`
- README: `README.md`
- Diagnostics: `python3 diagnose.py`
- Livox Docs: https://www.livoxtech.com/
- DeepStream Docs: https://docs.nvidia.com/metropolis/deepstream/
