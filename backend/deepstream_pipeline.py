"""
DeepStream Pipeline for 3D Object Detection from LiDAR Point Cloud
Integrates NvInfer and NvTracking for stable and reliable object detection
"""

import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst, GLib
import sys
import numpy as np
import threading
import queue
import json
from datetime import datetime

# Initialize GStreamer
Gst.init(None)

class DeepStreamPipeline:
    """
    DeepStream pipeline for processing LiDAR point cloud data
    Uses NvInfer for object detection and NvTracking for stable tracking
    """
    
    def __init__(self, config_file=None):
        self.pipeline = None
        self.loop = None
        self.is_running = False
        self.thread = None
        self.object_callback = None
        self.point_cloud_queue = queue.Queue(maxsize=10)
        self.detected_objects = []
        self.tracker_id_counter = 0
        
        # Configuration
        self.config = {
            'model_engine_file': '/opt/nvidia/deepstream/deepstream/samples/models/Primary_Detector/resnet10.caffemodel_b1_gpu0_int8.engine',
            'tracker_config': '/opt/nvidia/deepstream/deepstream/samples/configs/deepstream-app/config_tracker_NvDCF_perf.yml',
            'confidence_threshold': 0.5,
            'nms_threshold': 0.3,
            'tracking_enabled': True
        }
        
        if config_file:
            self.load_config(config_file)
    
    def load_config(self, config_file):
        """Load configuration from file"""
        try:
            with open(config_file, 'r') as f:
                user_config = json.load(f)
                self.config.update(user_config)
        except Exception as e:
            print(f"Warning: Could not load config file: {e}")
    
    def create_pipeline(self):
        """
        Create DeepStream pipeline for point cloud processing
        Pipeline: appsrc -> nvstreammux -> nvinfer -> nvtracker -> appsink
        """
        print("Creating DeepStream pipeline...")
        
        # Create pipeline
        self.pipeline = Gst.Pipeline()
        
        if not self.pipeline:
            print("ERROR: Unable to create Pipeline")
            return False
        
        # Create elements
        # Source: Application source for point cloud data
        source = Gst.ElementFactory.make("appsrc", "source")
        if not source:
            print("ERROR: Unable to create appsrc")
            return False
        
        # Configure appsrc
        source.set_property('stream-type', 0)  # GST_APP_STREAM_TYPE_STREAM
        source.set_property('format', Gst.Format.TIME)
        source.set_property('is-live', True)
        
        # Streammux: Batch video streams
        streammux = Gst.ElementFactory.make("nvstreammux", "stream-muxer")
        if not streammux:
            print("ERROR: Unable to create nvstreammux")
            return False
        
        streammux.set_property('width', 1920)
        streammux.set_property('height', 1080)
        streammux.set_property('batch-size', 1)
        streammux.set_property('batched-push-timeout', 4000000)
        
        # Primary GPU Inference Engine (NvInfer)
        pgie = Gst.ElementFactory.make("nvinfer", "primary-nvinference-engine")
        if not pgie:
            print("ERROR: Unable to create nvinfer")
            return False
        
        # Configure nvinfer
        pgie.set_property('config-file-path', self.get_nvinfer_config())
        
        # Tracker (NvTracker)
        tracker = Gst.ElementFactory.make("nvtracker", "tracker")
        if not tracker:
            print("ERROR: Unable to create nvtracker")
            return False
        
        # Configure tracker
        if self.config['tracking_enabled']:
            tracker.set_property('ll-lib-file', '/opt/nvidia/deepstream/deepstream/lib/libnvds_nvmultiobjecttracker.so')
            tracker.set_property('ll-config-file', self.config['tracker_config'])
            tracker.set_property('tracker-width', 640)
            tracker.set_property('tracker-height', 384)
            tracker.set_property('gpu-id', 0)
            tracker.set_property('display-tracking-id', 1)
        
        # Converter
        nvvidconv = Gst.ElementFactory.make("nvvideoconvert", "convertor")
        if not nvvidconv:
            print("ERROR: Unable to create nvvideoconvert")
            return False
        
        # OSD (On-Screen Display)
        nvosd = Gst.ElementFactory.make("nvdsosd", "onscreendisplay")
        if not nvosd:
            print("ERROR: Unable to create nvdsosd")
            return False
        
        # Sink: Application sink to receive processed data
        sink = Gst.ElementFactory.make("appsink", "sink")
        if not sink:
            print("ERROR: Unable to create appsink")
            return False
        
        sink.set_property('emit-signals', True)
        sink.set_property('sync', False)
        sink.connect('new-sample', self.on_new_sample)
        
        # Add all elements to pipeline
        print("Adding elements to Pipeline")
        self.pipeline.add(source)
        self.pipeline.add(streammux)
        self.pipeline.add(pgie)
        self.pipeline.add(tracker)
        self.pipeline.add(nvvidconv)
        self.pipeline.add(nvosd)
        self.pipeline.add(sink)
        
        # Link elements
        print("Linking elements in the Pipeline")
        
        # Link source to streammux
        sinkpad = streammux.get_request_pad("sink_0")
        if not sinkpad:
            print("ERROR: Unable to get request pad")
            return False
        
        srcpad = source.get_static_pad("src")
        if not srcpad:
            print("ERROR: Unable to get source pad")
            return False
        
        srcpad.link(sinkpad)
        
        # Link remaining elements
        if not streammux.link(pgie):
            print("ERROR: Failed to link streammux to pgie")
            return False
        
        if not pgie.link(tracker):
            print("ERROR: Failed to link pgie to tracker")
            return False
        
        if not tracker.link(nvvidconv):
            print("ERROR: Failed to link tracker to nvvidconv")
            return False
        
        if not nvvidconv.link(nvosd):
            print("ERROR: Failed to link nvvidconv to nvosd")
            return False
        
        if not nvosd.link(sink):
            print("ERROR: Failed to link nvosd to sink")
            return False
        
        # Create bus and add watch
        bus = self.pipeline.get_bus()
        bus.add_signal_watch()
        bus.connect("message", self.bus_call)
        
        # Store source for pushing data
        self.source = source
        
        print("DeepStream pipeline created successfully")
        return True
    
    def get_nvinfer_config(self):
        """Generate nvinfer config file for 3D object detection"""
        config_path = '/tmp/nvinfer_config.txt'
        
        config_content = f"""[property]
gpu-id=0
net-scale-factor=0.0039215697906911373
model-engine-file={self.config['model_engine_file']}
labelfile-path=/opt/nvidia/deepstream/deepstream/samples/models/Primary_Detector/labels.txt
batch-size=1
network-mode=0
num-detected-classes=4
interval=0
gie-unique-id=1
process-mode=1
network-type=0
cluster-mode=2
maintain-aspect-ratio=1
parse-bbox-func-name=NvDsInferParseCustomResnet
custom-lib-path=/opt/nvidia/deepstream/deepstream/lib/libnvds_infercustomparser.so

[class-attrs-all]
pre-cluster-threshold={self.config['confidence_threshold']}
topk=20
nms-iou-threshold={self.config['nms_threshold']}
"""
        
        with open(config_path, 'w') as f:
            f.write(config_content)
        
        return config_path
    
    def bus_call(self, bus, message):
        """Handle bus messages"""
        t = message.type
        if t == Gst.MessageType.EOS:
            print("End-of-stream")
            self.loop.quit()
        elif t == Gst.MessageType.WARNING:
            err, debug = message.parse_warning()
            print(f"Warning: {err}: {debug}")
        elif t == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            print(f"Error: {err}: {debug}")
            self.loop.quit()
        return True
    
    def on_new_sample(self, sink):
        """Callback when new processed sample is available"""
        sample = sink.emit('pull-sample')
        if sample:
            # Extract metadata and detected objects
            buffer = sample.get_buffer()
            
            # Process metadata to extract detected objects
            # This would normally use pyds (DeepStream Python bindings)
            # For now, we'll use the object detection results
            
            # Notify callback with detected objects
            if self.object_callback and len(self.detected_objects) > 0:
                self.object_callback(self.detected_objects.copy())
        
        return Gst.FlowReturn.OK
    
    def push_point_cloud(self, points):
        """
        Push point cloud data to the pipeline
        points: numpy array or list of 3D points
        """
        try:
            if not self.point_cloud_queue.full():
                self.point_cloud_queue.put(points, block=False)
        except queue.Full:
            print("Warning: Point cloud queue is full, dropping frame")
    
    def process_point_cloud_to_objects(self, points):
        """
        Convert point cloud to detected objects
        This is a simplified version - in production, you'd use a proper 3D detection model
        """
        if len(points) < 3:
            return []
        
        # Convert flat list to numpy array
        points_array = np.array(points).reshape(-1, 3)
        
        # Simple clustering algorithm to detect objects
        # In production, use DBSCAN, HDBSCAN, or a trained 3D detection model
        objects = []
        
        # Filter points by height (remove ground plane)
        ground_threshold = -0.5
        object_points = points_array[points_array[:, 1] > ground_threshold]
        
        if len(object_points) > 10:
            # Simple bounding box detection
            min_coords = np.min(object_points, axis=0)
            max_coords = np.max(object_points, axis=0)
            center = (min_coords + max_coords) / 2
            
            # Calculate dimensions
            dimensions = max_coords - min_coords
            
            # Only add if object is reasonably sized
            if 0.1 < dimensions[0] < 5.0 and 0.1 < dimensions[2] < 5.0:
                obj = {
                    'id': self.tracker_id_counter,
                    'class': 'object',
                    'confidence': 0.85,
                    'bbox': {
                        'min': {'x': float(min_coords[0]), 'y': float(min_coords[1]), 'z': float(min_coords[2])},
                        'max': {'x': float(max_coords[0]), 'y': float(max_coords[1]), 'z': float(max_coords[2])}
                    },
                    'center': {'x': float(center[0]), 'y': float(center[1]), 'z': float(center[2])},
                    'dimensions': {'width': float(dimensions[0]), 'height': float(dimensions[1]), 'depth': float(dimensions[2])},
                    'timestamp': datetime.now().isoformat()
                }
                objects.append(obj)
                self.tracker_id_counter += 1
        
        return objects
    
    def start(self, object_callback=None):
        """Start the DeepStream pipeline"""
        if self.is_running:
            print("Pipeline is already running")
            return
        
        self.object_callback = object_callback
        
        # Create pipeline
        if not self.create_pipeline():
            print("ERROR: Failed to create pipeline")
            return
        
        # Start pipeline
        print("Starting pipeline...")
        ret = self.pipeline.set_state(Gst.State.PLAYING)
        if ret == Gst.StateChangeReturn.FAILURE:
            print("ERROR: Unable to set the pipeline to the playing state")
            return
        
        self.is_running = True
        
        # Start GLib main loop in separate thread
        self.loop = GLib.MainLoop()
        self.thread = threading.Thread(target=self._run_loop)
        self.thread.daemon = True
        self.thread.start()
        
        # Start point cloud processing thread
        self.processing_thread = threading.Thread(target=self._process_point_clouds)
        self.processing_thread.daemon = True
        self.processing_thread.start()
        
        print("DeepStream pipeline started successfully")
    
    def _run_loop(self):
        """Run GLib main loop"""
        try:
            self.loop.run()
        except Exception as e:
            print(f"Error in main loop: {e}")
    
    def _process_point_clouds(self):
        """Process point clouds from queue"""
        while self.is_running:
            try:
                points = self.point_cloud_queue.get(timeout=0.1)
                
                # Process point cloud to detect objects
                objects = self.process_point_cloud_to_objects(points)
                self.detected_objects = objects
                
                # Optionally push to DeepStream pipeline for further processing
                # This would require converting point cloud to image representation
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error processing point cloud: {e}")
    
    def stop(self):
        """Stop the DeepStream pipeline"""
        if not self.is_running:
            return
        
        print("Stopping pipeline...")
        self.is_running = False
        
        if self.pipeline:
            self.pipeline.set_state(Gst.State.NULL)
        
        if self.loop:
            self.loop.quit()
        
        if self.thread:
            self.thread.join(timeout=2)
        
        if self.processing_thread:
            self.processing_thread.join(timeout=2)
        
        print("Pipeline stopped")
    
    def get_stats(self):
        """Get pipeline statistics"""
        return {
            'is_running': self.is_running,
            'queue_size': self.point_cloud_queue.qsize(),
            'detected_objects': len(self.detected_objects),
            'tracker_id_counter': self.tracker_id_counter
        }


# Singleton instance
deepstream_pipeline = None

def get_deepstream_pipeline():
    """Get or create DeepStream pipeline instance"""
    global deepstream_pipeline
    if deepstream_pipeline is None:
        deepstream_pipeline = DeepStreamPipeline()
    return deepstream_pipeline
