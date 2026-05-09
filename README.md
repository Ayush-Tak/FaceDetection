# Real-Time Face Detection Video Streaming System

A containerized backend API and React frontend that accepts a video feed, processes it to detect faces using an ONNX runtime model, draws bounding boxes (Regions of Interest - ROI), stores data in PostgreSQL, and streams annotated frames back to the client.

**Constraint Adherence**: Built entirely without the `opencv-python` (cv2) library. Uses `ONNX Runtime` for face detection inference, `Pillow (PIL)` for image drawing and manipulation, and `PyAV` for video decoding.

## Features
- **Video Upload**: Accepts video files, validates them, and queues them for processing.
- **WebSocket Streaming**: Real-time streaming of processed video frames annotated with bounding boxes.
- **Live Webcam Support**: Bidirectional WebSocket endpoint for real-time webcam face detection.
- **ROI Data API**: REST API with pagination to fetch all Region of Interest (ROI) bounding boxes and confidence scores for a session.
- **Dark-Themed Dashboard**: Clean React frontend displaying the video feed alongside real-time statistics and ROI data.

## Setup & Run (5-Minute Quickstart)

Prerequisites: [Docker](https://docs.docker.com/get-docker/) and Docker Compose.

1. **Clone the repository** (or extract the zip):
   ```bash
   git clone <repo-url> face-detection-app
   cd face-detection-app
   ```

2. **Configure Environment Variables**:
   Copy the example config:
   ```bash
   cp .env.example .env
   ```

3. **Build and Run via Docker Compose**:
   ```bash
   docker-compose up --build
   ```

4. **Access the Application**:
   Open your browser and navigate to: [http://localhost:3000](http://localhost:3000)

## Architecture Overview

The system is composed of three Docker containers:
1. **Frontend (`nginx:alpine`)**: Serves the React (Vite) Single Page Application and proxies API/WebSocket requests to the backend.
2. **Backend (`python:3.11-slim`)**: FastAPI application handling REST endpoints, WebSocket streams, video decoding (PyAV), and face detection (ONNX).
3. **Database (`postgres:16-alpine`)**: PostgreSQL database storing `DetectionSession` and `ROIDetection` records.

### Face Detection Pipeline (Zero OpenCV)
1. **Decode**: `PyAV` reads the video file and yields frames as NumPy arrays.
2. **Preprocess**: `Pillow` resizes the image to 320x240, and NumPy normalizes the data for the ONNX model.
3. **Inference**: `ONNX Runtime` runs the lightweight `UltraFace` model to get raw confidences and bounding boxes.
4. **Post-process**: Custom NumPy Non-Maximum Suppression (NMS) filters the boxes.
5. **Draw**: `Pillow` (`ImageDraw`) renders the green bounding box and confidence label on the frame.
6. **Store & Stream**: The ROI data is stored via SQLAlchemy in PostgreSQL, and the annotated frame is encoded as a base64 JPEG and sent over WebSockets.

## Endpoints

- `POST /api/video/upload` - Upload video file.
- `GET /api/roi/{session_id}` - Fetch stored ROI data.
- `WS /ws/video/stream/{session_id}` - Stream processed frames.
- `WS /ws/video/live` - Real-time webcam processing.

## Testing

To run the unit tests within the Docker container:

```bash
docker-compose exec backend bash -c "pip install pytest pytest-asyncio httpx && python -m pytest"

```
