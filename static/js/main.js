const socket = io();
let visualizer;
let currentMode = 'raw';

document.addEventListener('DOMContentLoaded', () => {
    // Initialize Visualizer
    visualizer = new Visualizer('canvas-container');

    // Socket Events
    socket.on('connect', () => {
        console.log('Connected to server');
        document.querySelector('.status-item .value.text-green').textContent = 'CONNECTED';
    });

    socket.on('disconnect', () => {
        console.log('Disconnected');
        document.querySelector('.status-item .value.text-green').textContent = 'OFFLINE';
    });

    socket.on('lidar_data', (data) => {
        if (currentMode === 'raw') {
            visualizer.updatePointCloud(data.points);
        }
    });

    socket.on('object_data', (data) => {
        if (currentMode === 'processed') {
            visualizer.updateObjects(data.objects);
        }
    });

    // Measurement Event
    window.addEventListener('measurement-complete', (e) => {
        const dist = e.detail.distance;
        document.getElementById('measurement-result').classList.remove('hidden');
        document.getElementById('dist-value').textContent = dist.toFixed(3) + ' m';

        // Send to robot integration check
        checkRobotTransform(dist); // Just sending distance as dummy, ideally send point
    });
});

// UI Functions
function setMode(mode) {
    currentMode = mode;

    // Update UI
    document.querySelectorAll('.mode-selector .hud-btn').forEach(btn => btn.classList.remove('active'));
    document.getElementById(`btn-${mode}`).classList.add('active');

    // Notify Server
    socket.emit('set_mode', { mode: mode });

    // Clear scene specific elements
    if (mode === 'raw') {
        // Hide objects?
        visualizer.objectsGroup.visible = false;
        if (visualizer.pointCloud) visualizer.pointCloud.visible = true;
    } else {
        visualizer.objectsGroup.visible = true;
        if (visualizer.pointCloud) visualizer.pointCloud.visible = false;
    }
}

function toggleTool(tool) {
    document.querySelectorAll('.tools-selector .hud-btn').forEach(btn => btn.classList.remove('active'));

    if (visualizer.measurementMode === tool) {
        // Toggle off
        visualizer.setMeasurementMode(null);
    } else {
        // Toggle on
        document.getElementById(tool === 'distance' ? 'btn-dist' : 'btn-vertex').classList.add('active');
        visualizer.setMeasurementMode(tool);
    }
}

function clearMeasurements() {
    visualizer.clearMeasurements();
    document.getElementById('measurement-result').classList.add('hidden');
    document.querySelectorAll('.tools-selector .hud-btn').forEach(btn => btn.classList.remove('active'));
    visualizer.setMeasurementMode(null);
}

function updateCalibration() {
    const x = parseFloat(document.getElementById('cal-x').value);
    const y = parseFloat(document.getElementById('cal-y').value);
    const z = parseFloat(document.getElementById('cal-z').value);

    fetch('/api/calibration', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            offset: { x, y, z }
        })
    })
        .then(res => res.json())
        .then(data => {
            console.log(data.message);
            alert('Calibration Updated');
        });
}

function checkRobotTransform(val) {
    // This is just a test to show the integration works
    // In reality, we would send the clicked point
    // For now, let's just send a dummy point
    const dummyPoint = { x: 1.0, y: 0.0, z: 0.0 };

    fetch('/api/robot_transform', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ point: dummyPoint })
    })
        .then(res => res.json())
        .then(data => {
            document.getElementById('robot-target').textContent = `X:${data.robot_coordinates.x.toFixed(2)}`;
            document.getElementById('plc-string').textContent = data.plc_string;
        });
}
