# Deployment Checklist - Livox Avia LiDAR System

Use this checklist to ensure proper deployment and operation of the LiDAR visualization system.

## Pre-Deployment Checklist

### Hardware Setup
- [ ] NVIDIA Jetson AGX Xavier/Orin is powered on
- [ ] Livox Avia LiDAR is connected via Ethernet
- [ ] LiDAR power supply is connected (12-24V DC)
- [ ] LiDAR LED indicator is on
- [ ] Network cable is securely connected
- [ ] All cables are properly routed and secured

### Network Configuration
- [ ] Host computer IP is set to 192.168.1.100 (or configured value)
- [ ] LiDAR IP is confirmed as 192.168.1.1 (or configured value)
- [ ] Network interface is active: `ip addr show eno1`
- [ ] LiDAR is reachable: `ping 192.168.1.1`
- [ ] Firewall allows UDP ports 56000 and 56100
- [ ] Firewall allows TCP port 5000 (web interface)

### Software Installation
- [ ] Ubuntu 18.04/20.04/22.04 is installed
- [ ] NVIDIA JetPack 5.0+ is installed (for Jetson)
- [ ] CUDA 11.4+ is installed
- [ ] DeepStream SDK 6.0+ is installed
- [ ] Python 3.8+ is installed
- [ ] All Python dependencies are installed: `pip3 install -r requirements.txt`
- [ ] GStreamer plugins are available: `gst-inspect-1.0 nvinfer`

### System Verification
- [ ] Run diagnostic script: `python3 diagnose.py`
- [ ] All diagnostic checks pass (or known issues documented)
- [ ] GPU is detected: `nvidia-smi`
- [ ] DeepStream is working: `deepstream-app --version`

## Configuration Checklist

### Environment Variables (.env)
- [ ] `LIVOX_LIDAR_IP` is set correctly
- [ ] `LIVOX_HOST_IP` is set correctly
- [ ] `DEEPSTREAM_ENABLED` is set as desired
- [ ] `USE_REAL_LIDAR` is set to true (for production)
- [ ] `FLASK_PORT` is available and not in use
- [ ] `CONFIDENCE_THRESHOLD` is appropriate for use case
- [ ] `TRACKING_ENABLED` is set as desired

### File Permissions
- [ ] `start.sh` is executable: `chmod +x start.sh`
- [ ] `diagnose.py` is executable: `chmod +x diagnose.py`
- [ ] Application directory is readable by user
- [ ] Log directory is writable (if using file logging)

### Performance Settings (Jetson Only)
- [ ] Maximum performance mode is set: `sudo nvpmodel -m 0`
- [ ] Clock speeds are maximized: `sudo jetson_clocks`
- [ ] Swap space is configured (if needed)
- [ ] Power mode is verified: `sudo nvpmodel -q`

## Deployment Steps

### 1. Initial Testing
- [ ] Start application: `./start.sh`
- [ ] Check terminal output for errors
- [ ] Verify "LiDAR Manager started successfully" message
- [ ] Verify "DeepStream pipeline started successfully" message (if enabled)
- [ ] Check for any error messages or warnings

### 2. Web Interface Testing
- [ ] Access web interface: `http://localhost:5000`
- [ ] Verify page loads correctly
- [ ] Check browser console for errors (F12)
- [ ] Verify WebSocket connection is established
- [ ] Check "SYSTEM: ONLINE" status in header
- [ ] Check "LIDAR: CONNECTED" status in header

### 3. Live Data Verification
- [ ] Switch to "RAW POINT CLOUD" view
- [ ] Verify point cloud is visible in 3D viewport
- [ ] Check FPS counter is updating
- [ ] Verify points are moving/updating in real-time
- [ ] Test camera controls (rotate, zoom, pan)

### 4. Object Detection Testing (if enabled)
- [ ] Switch to "PROCESSED OBJECTS" view
- [ ] Verify objects are detected and displayed
- [ ] Check bounding boxes are visible
- [ ] Verify object tracking is working
- [ ] Test with different objects in LiDAR field of view

### 5. Calibration Testing
- [ ] Set calibration offset values
- [ ] Click "APPLY ZERO POS"
- [ ] Verify calibration is applied
- [ ] Check point cloud position updates
- [ ] Test with known reference points

### 6. Measurement Tools Testing
- [ ] Click "POINT TO POINT" measurement
- [ ] Select two points in viewport
- [ ] Verify distance is calculated and displayed
- [ ] Test "VERTEX TO VERTEX" measurement
- [ ] Click "CLEAR" to reset measurements

### 7. Robot Integration Testing
- [ ] Test robot transform API: `curl -X POST http://localhost:5000/api/robot_transform -H "Content-Type: application/json" -d '{"point": {"x": 1.0, "y": 0.5, "z": 0.0}}'`
- [ ] Verify robot coordinates are calculated
- [ ] Check PLC string format is correct
- [ ] Verify coordinate transformation is accurate

### 8. Performance Testing
- [ ] Monitor CPU usage: `htop`
- [ ] Monitor GPU usage: `nvidia-smi`
- [ ] Check FPS is stable (target: 10 Hz)
- [ ] Verify no frame drops
- [ ] Check memory usage is stable
- [ ] Monitor network bandwidth

### 9. Stress Testing
- [ ] Run for extended period (1+ hours)
- [ ] Verify no memory leaks
- [ ] Check for connection stability
- [ ] Test rapid mode switching
- [ ] Test multiple client connections
- [ ] Verify system remains responsive

## Production Deployment

### Service Installation (Optional)
- [ ] Copy service file: `sudo cp amzlidar.service /etc/systemd/system/`
- [ ] Reload systemd: `sudo systemctl daemon-reload`
- [ ] Enable service: `sudo systemctl enable amzlidar`
- [ ] Start service: `sudo systemctl start amzlidar`
- [ ] Check service status: `sudo systemctl status amzlidar`
- [ ] Verify service starts on boot

### Security Hardening
- [ ] Change Flask secret key in `app.py`
- [ ] Configure firewall rules properly
- [ ] Disable debug mode in production: `FLASK_DEBUG=false`
- [ ] Set up HTTPS (if needed)
- [ ] Configure authentication (if needed)
- [ ] Review and restrict network access

### Monitoring Setup
- [ ] Set up log rotation
- [ ] Configure system monitoring
- [ ] Set up alerts for errors
- [ ] Monitor disk space
- [ ] Monitor network connectivity
- [ ] Set up performance metrics collection

### Backup and Recovery
- [ ] Backup configuration files (.env)
- [ ] Backup calibration data
- [ ] Document custom settings
- [ ] Create system recovery plan
- [ ] Test restore procedure

## Post-Deployment Verification

### Daily Checks
- [ ] Verify LiDAR is connected: `ping 192.168.1.1`
- [ ] Check application is running: `ps aux | grep python3`
- [ ] Verify web interface is accessible
- [ ] Check system logs for errors
- [ ] Monitor performance metrics

### Weekly Checks
- [ ] Review system logs
- [ ] Check disk space
- [ ] Verify calibration accuracy
- [ ] Test all features
- [ ] Update documentation if needed

### Monthly Checks
- [ ] Review and update software dependencies
- [ ] Check for DeepStream updates
- [ ] Verify backup procedures
- [ ] Test disaster recovery plan
- [ ] Review performance trends

## Troubleshooting Reference

### Issue: No LiDAR Data
**Quick Checks:**
1. `ping 192.168.1.1` - Is LiDAR reachable?
2. Check LiDAR power and LED
3. Verify network cable connection
4. Check firewall: `sudo ufw status`
5. Review application logs

### Issue: DeepStream Errors
**Quick Checks:**
1. `nvidia-smi` - Is GPU available?
2. `deepstream-app --version` - Is DeepStream installed?
3. Check model files exist
4. Review GStreamer logs
5. Disable temporarily: `DEEPSTREAM_ENABLED=false`

### Issue: Web Interface Not Loading
**Quick Checks:**
1. `netstat -tulpn | grep 5000` - Is server running?
2. Check firewall: `sudo ufw allow 5000/tcp`
3. Try different browser
4. Check browser console (F12)
5. Review Flask logs

### Issue: Poor Performance
**Quick Checks:**
1. Set max performance: `sudo nvpmodel -m 0 && sudo jetson_clocks`
2. Check CPU/GPU usage
3. Reduce point cloud density
4. Disable debug mode
5. Check network bandwidth

## Emergency Procedures

### System Crash
1. Check system logs: `sudo journalctl -xe`
2. Restart application: `./start.sh`
3. If service: `sudo systemctl restart amzlidar`
4. Check for hardware issues
5. Review recent changes

### LiDAR Connection Lost
1. Check physical connections
2. Restart LiDAR power
3. Verify network configuration
4. Check for IP conflicts
5. Review network logs

### GPU Failure
1. Check GPU status: `nvidia-smi`
2. Restart system if needed
3. Disable DeepStream temporarily
4. Check for driver issues
5. Contact support if hardware failure

## Sign-Off

### Deployment Completed By:
- Name: ___________________________
- Date: ___________________________
- Signature: _______________________

### Verified By:
- Name: ___________________________
- Date: ___________________________
- Signature: _______________________

### Notes:
_____________________________________________
_____________________________________________
_____________________________________________
_____________________________________________

## Support Contacts

- **Technical Support:** [Your contact info]
- **Hardware Issues:** [Vendor contact]
- **Software Issues:** [Developer contact]
- **Emergency Contact:** [24/7 support]

## Documentation References

- Setup Guide: `SETUP_GUIDE.md`
- Quick Reference: `QUICK_REFERENCE.md`
- Integration Summary: `INTEGRATION_SUMMARY.md`
- README: `README.md`

---

**Last Updated:** 2025-11-26
**Version:** 1.0
**Status:** Production Ready ✅
