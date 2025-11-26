class Visualizer {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.width = this.container.clientWidth;
        this.height = this.container.clientHeight;
        
        // Scene Setup
        this.scene = new THREE.Scene();
        this.scene.background = new THREE.Color(0x050505);
        this.scene.fog = new THREE.FogExp2(0x050505, 0.05);

        // Camera
        this.camera = new THREE.PerspectiveCamera(75, this.width / this.height, 0.1, 1000);
        this.camera.position.set(0, 2, 5);
        this.camera.lookAt(0, 0, 0);

        // Renderer
        this.renderer = new THREE.WebGLRenderer({ antialias: true });
        this.renderer.setSize(this.width, this.height);
        this.renderer.setPixelRatio(window.devicePixelRatio);
        this.container.appendChild(this.renderer.domElement);

        // Controls
        this.controls = new THREE.OrbitControls(this.camera, this.renderer.domElement);
        this.controls.enableDamping = true;
        this.controls.dampingFactor = 0.05;

        // Grid / Helpers
        const gridHelper = new THREE.GridHelper(20, 20, 0x00f3ff, 0x222222);
        this.scene.add(gridHelper);
        
        const axesHelper = new THREE.AxesHelper(1);
        this.scene.add(axesHelper);

        // Point Cloud Object
        this.pointCloud = null;
        
        // Objects Group (for bounding boxes)
        this.objectsGroup = new THREE.Group();
        this.scene.add(this.objectsGroup);

        // Raycaster for measurements
        this.raycaster = new THREE.Raycaster();
        this.mouse = new THREE.Vector2();
        this.measurementMode = null; // 'distance', 'vertex'
        this.measurementPoints = [];
        this.markers = [];

        // Event Listeners
        window.addEventListener('resize', this.onWindowResize.bind(this), false);
        this.renderer.domElement.addEventListener('click', this.onClick.bind(this), false);

        // Animation Loop
        this.animate();
    }

    updatePointCloud(points) {
        // points is a flat array [x, y, z, x, y, z...]
        if (this.pointCloud) {
            this.scene.remove(this.pointCloud);
            this.pointCloud.geometry.dispose();
            this.pointCloud.material.dispose();
        }

        const geometry = new THREE.BufferGeometry();
        const vertices = new Float32Array(points);
        geometry.setAttribute('position', new THREE.BufferAttribute(vertices, 3));

        // Color based on height (y) or distance
        const colors = [];
        const color = new THREE.Color();
        for (let i = 0; i < vertices.length; i += 3) {
            const y = vertices[i + 1];
            // Map y from -2 to 2 to a color gradient
            const t = (y + 2) / 4; 
            color.setHSL(0.6 - t * 0.5, 1.0, 0.5); // Blue to Green/Red
            colors.push(color.r, color.g, color.b);
        }
        geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));

        const material = new THREE.PointsMaterial({ 
            size: 0.05, 
            vertexColors: true,
            transparent: true,
            opacity: 0.8
        });

        this.pointCloud = new THREE.Points(geometry, material);
        this.scene.add(this.pointCloud);
    }

    updateObjects(objectsData) {
        // Clear existing objects
        while(this.objectsGroup.children.length > 0){ 
            this.objectsGroup.remove(this.objectsGroup.children[0]); 
        }

        objectsData.forEach(obj => {
            // Create Bounding Box
            const width = obj.bbox.max.x - obj.bbox.min.x;
            const height = obj.bbox.max.y - obj.bbox.min.y;
            const depth = obj.bbox.max.z - obj.bbox.min.z;

            const geometry = new THREE.BoxGeometry(width, height, depth);
            const edges = new THREE.EdgesGeometry(geometry);
            const material = new THREE.LineBasicMaterial({ color: 0xff0055, linewidth: 2 });
            const box = new THREE.LineSegments(edges, material);

            box.position.set(obj.center.x, obj.center.y, obj.center.z);
            this.objectsGroup.add(box);

            // Add Label (Simplified as a small sphere for now)
            const sphereGeo = new THREE.SphereGeometry(0.05);
            const sphereMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
            const sphere = new THREE.Mesh(sphereGeo, sphereMat);
            sphere.position.copy(box.position);
            this.objectsGroup.add(sphere);
        });
    }

    setMeasurementMode(mode) {
        this.measurementMode = mode;
        this.clearMeasurements();
    }

    clearMeasurements() {
        this.measurementPoints = [];
        this.markers.forEach(m => this.scene.remove(m));
        this.markers = [];
        // Remove lines
        const lines = this.scene.children.filter(c => c.type === 'Line' && c.userData.isMeasurement);
        lines.forEach(l => this.scene.remove(l));
    }

    onClick(event) {
        if (!this.measurementMode) return;

        // Calculate mouse position
        const rect = this.renderer.domElement.getBoundingClientRect();
        this.mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
        this.mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

        this.raycaster.setFromCamera(this.mouse, this.camera);

        // Intersect with point cloud or objects
        const intersects = this.raycaster.intersectObjects(this.scene.children, true);

        if (intersects.length > 0) {
            // Find first relevant intersection
            const point = intersects[0].point;
            this.addMeasurementPoint(point);
        }
    }

    addMeasurementPoint(point) {
        this.measurementPoints.push(point);

        // Add marker
        const geometry = new THREE.SphereGeometry(0.05);
        const material = new THREE.MeshBasicMaterial({ color: 0xffff00 });
        const marker = new THREE.Mesh(geometry, material);
        marker.position.copy(point);
        this.scene.add(marker);
        this.markers.push(marker);

        if (this.measurementPoints.length === 2) {
            // Draw line
            const lineGeo = new THREE.BufferGeometry().setFromPoints(this.measurementPoints);
            const lineMat = new THREE.LineBasicMaterial({ color: 0xffff00 });
            const line = new THREE.Line(lineGeo, lineMat);
            line.userData.isMeasurement = true;
            this.scene.add(line);

            // Calculate distance
            const dist = this.measurementPoints[0].distanceTo(this.measurementPoints[1]);
            
            // Dispatch event for UI
            const event = new CustomEvent('measurement-complete', { detail: { distance: dist } });
            window.dispatchEvent(event);

            // Reset if we want continuous pairs, or keep adding? 
            // For now, clear after 2 for simple point-to-point
            // this.measurementPoints = []; 
        } else if (this.measurementPoints.length > 2) {
             this.clearMeasurements();
             this.addMeasurementPoint(point);
        }
    }

    onWindowResize() {
        this.width = this.container.clientWidth;
        this.height = this.container.clientHeight;
        this.camera.aspect = this.width / this.height;
        this.camera.updateProjectionMatrix();
        this.renderer.setSize(this.width, this.height);
    }

    animate() {
        requestAnimationFrame(this.animate.bind(this));
        this.controls.update();
        this.renderer.render(this.scene, this.camera);
    }
}
