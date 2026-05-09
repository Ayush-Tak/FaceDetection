import { useRef, useState, useCallback, useEffect } from 'react';
import { connectLive } from '../services/api';

/**
 * LiveWebcam — captures webcam frames and sends them to the backend
 * for real-time face detection via WebSocket.
 */
export default function LiveWebcam({ onFrame, onSessionId }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const wsRef = useRef(null);
  const streamRef = useRef(null);
  const intervalRef = useRef(null);

  const [active, setActive] = useState(false);
  const [error, setError] = useState(null);

  const startWebcam = useCallback(async () => {
    setError(null);

    try {
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480, facingMode: 'user' },
        audio: false,
      });

      streamRef.current = mediaStream;

      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
        await videoRef.current.play();
      }

      // Connect WebSocket
      const ws = connectLive(
        (data) => {
          // Pass processed frame to parent
          onFrame(data);
          if (data.session_id && onSessionId) {
            onSessionId(data.session_id);
          }
        },
        () => {
          setActive(false);
          clearInterval(intervalRef.current);
        }
      );

      wsRef.current = ws;

      // Wait for WebSocket to open, then start sending frames
      ws.onopen = () => {
        setActive(true);

        // Capture and send frames at ~15fps
        const canvas = canvasRef.current;
        const ctx = canvas.getContext('2d');

        intervalRef.current = setInterval(() => {
          if (!videoRef.current || ws.readyState !== WebSocket.OPEN) return;

          canvas.width = 640;
          canvas.height = 480;
          ctx.drawImage(videoRef.current, 0, 0, 640, 480);

          // Convert to base64 JPEG
          const dataUrl = canvas.toDataURL('image/jpeg', 0.7);
          const base64 = dataUrl.split(',')[1];

          ws.send(JSON.stringify({ frame: base64 }));
        }, 66); // ~15fps
      };

    } catch (err) {
      setError(
        err.name === 'NotAllowedError'
          ? 'Camera access denied. Please allow camera permissions.'
          : `Camera error: ${err.message}`
      );
    }
  }, [onFrame, onSessionId]);

  const stopWebcam = useCallback(() => {
    clearInterval(intervalRef.current);

    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }

    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }

    setActive(false);
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => stopWebcam();
  }, [stopWebcam]);

  return (
    <div>
      {/* Hidden elements for capture */}
      <video ref={videoRef} style={{ display: 'none' }} playsInline muted />
      <canvas ref={canvasRef} style={{ display: 'none' }} />

      <div style={{ display: 'flex', gap: '12px', marginBottom: '16px' }}>
        {!active ? (
          <button className="btn btn-primary" onClick={startWebcam}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="10" />
              <circle cx="12" cy="12" r="3" />
            </svg>
            Start Webcam
          </button>
        ) : (
          <button className="btn btn-danger" onClick={stopWebcam}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
              <rect x="6" y="6" width="12" height="12" rx="2" />
            </svg>
            Stop
          </button>
        )}
      </div>

      {error && (
        <p style={{ color: 'var(--danger)', fontSize: '0.85rem' }}>{error}</p>
      )}
    </div>
  );
}
