/**
 * API service — HTTP and WebSocket helpers for the backend.
 */

const API_BASE = window.location.hostname === 'localhost'
  ? 'http://localhost:8000'
  : '';

const WS_BASE = window.location.hostname === 'localhost'
  ? 'ws://localhost:8000'
  : `ws://${window.location.host}`;


/**
 * Upload a video file to the backend.
 * @param {File} file
 * @returns {Promise<{session_id: string, status: string, message: string}>}
 */
export async function uploadVideo(file) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/api/video/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const err = await response.json();
    throw new Error(err.detail || 'Upload failed');
  }

  return response.json();
}


/**
 * Fetch ROI data for a session.
 * @param {string} sessionId
 * @returns {Promise<object>}
 */
export async function fetchROIData(sessionId) {
  const response = await fetch(`${API_BASE}/api/roi/${sessionId}`);

  if (!response.ok) {
    const err = await response.json();
    throw new Error(err.detail || 'Failed to fetch ROI data');
  }

  return response.json();
}


/**
 * Connect to the video stream WebSocket for a session.
 * @param {string} sessionId
 * @param {function} onMessage - callback for each frame message
 * @param {function} onClose - callback on connection close
 * @returns {WebSocket}
 */
export function connectStream(sessionId, onMessage, onClose) {
  const ws = new WebSocket(`${WS_BASE}/ws/video/stream/${sessionId}`);

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    onMessage(data);
  };

  ws.onclose = () => {
    if (onClose) onClose();
  };

  ws.onerror = (err) => {
    console.error('WebSocket stream error:', err);
  };

  return ws;
}


/**
 * Connect to the live webcam WebSocket.
 * @param {function} onMessage - callback for each processed frame
 * @param {function} onClose - callback on connection close
 * @returns {WebSocket}
 */
export function connectLive(onMessage, onClose) {
  const ws = new WebSocket(`${WS_BASE}/ws/video/live`);

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    onMessage(data);
  };

  ws.onclose = () => {
    if (onClose) onClose();
  };

  ws.onerror = (err) => {
    console.error('WebSocket live error:', err);
  };

  return ws;
}
