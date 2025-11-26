from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import eventlet
import json
from backend.lidar_manager import lidar_manager
from backend.robot_integration import robot_integration

# Initialize Flask App
app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, async_mode='eventlet', cors_allowed_origins="*")

# Global state
current_mode = 'raw' # 'raw' or 'processed'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/calibration', methods=['POST'])
def set_calibration():
    data = request.json
    offset = data.get('offset', {'x': 0, 'y': 0, 'z': 0})
    rotation = data.get('rotation', {'roll': 0, 'pitch': 0, 'yaw': 0})
    lidar_manager.set_calibration(offset, rotation)
    return jsonify({"status": "success", "message": "Calibration updated"})

@app.route('/api/robot_transform', methods=['POST'])
def get_robot_transform():
    # Test endpoint to verify coordinate math
    data = request.json
    target_point = data.get('point', {'x': 0, 'y': 0, 'z': 0})
    robot_coords = robot_integration.transform_to_robot_frame(target_point)
    plc_string = robot_integration.format_for_plc(robot_coords)
    return jsonify({
        "robot_coordinates": robot_coords,
        "plc_string": plc_string
    })

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get system statistics including LiDAR and DeepStream status"""
    stats = lidar_manager.get_stats()
    return jsonify(stats)

def lidar_data_callback(points):
    """Callback function triggered when new LiDAR data is available."""
    # points is a flat list [x1, y1, z1, x2, y2, z2, ...]
    socketio.emit('lidar_data', {'points': points})

def object_detection_callback(objects):
    """Callback function triggered when objects are detected by DeepStream."""
    # objects is a list of detected objects with bounding boxes
    socketio.emit('object_data', {'objects': objects})

@socketio.on('connect')
def handle_connect():
    print('Client connected')
    # Start LiDAR stream if not already running
    lidar_manager.start(lidar_data_callback, object_detection_callback)

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

@socketio.on('set_mode')
def handle_mode_change(data):
    global current_mode
    current_mode = data['mode']
    lidar_manager.set_mode(current_mode)
    print(f"Mode changed to: {current_mode}")

if __name__ == '__main__':
    print("Starting Flask Server...")
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
