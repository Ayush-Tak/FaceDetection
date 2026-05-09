import { useRef, useState, useCallback, useEffect } from 'react';
import { connectLive } from '../services/api';

/**
 * LiveWebcam — captures webcam frames and sends them to the backend
 * for real-time face detection via WebSocket.
 *
 * Shows the raw webcam feed directly so the user always sees video,
 * and sends frames to the backend for face detection processing.
 */
export default function LiveWebcam({ onFrame, onSessionId }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const wsRef = useRef(null);
  const streamRef = useRef(null);
  const intervalRef = useRef(null);

  const [active, setActive] = useState(false);
  const [error, setError] = useState(null);
  const [wsConnected, setWsConnected] = useState(false);
  const [annotatedSrc, setAnnotatedSrc] = useState(null);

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

      setActive(true);

      // Connect WebSocket to backend
      const ws = connectLive(
        (data) => {
          onFrame(data);
          // Show the annotated frame from backend (with boxes drawn)
          if (data.frame) {
            setAnnotatedSrc(`data:image/jpeg;base64,${data.frame}`);
          }
          if (data.session_id && onSessionId) {
            onSessionId(data.session_id);
          }
        },
        () => {
          setWsConnected(false);
          clearInterval(intervalRef.current);
        }
      );

      wsRef.current = ws;

      ws.onopen = () => {
        setWsConnected(true);

        // Hidden canvas for capturing frames to send to backend
        const canvas = canvasRef.current;
        const ctx = canvas.getContext('2d');
        canvas.width = 640;
        canvas.height = 480;

        intervalRef.current = setInterval(() => {
          if (!videoRef.current || ws.readyState !== WebSocket.OPEN) return;
          if (videoRef.current.readyState < 2 || videoRef.current.videoWidth === 0) return;

          try {
            ctx.drawImage(videoRef.current, 0, 0, 640, 480);

            canvas.toBlob(
              (blob) => {
                if (blob && ws.readyState === WebSocket.OPEN) {
                  // Convert blob to base64 and send as JSON
                  const reader = new FileReader();
                  reader.onloadend = () => {
                    const base64 = reader.result.split(',')[1];
                    ws.send(JSON.stringify({ frame: base64 }));
                  };
                  reader.readAsDataURL(blob);
                }
              },
              'image/jpeg',
              0.7
            );
          } catch (e) {
            console.error("Frame capture error:", e);
          }
        }, 150); // ~7fps to reduce backend load
      };

    } catch (err) {
      const detail = err instanceof Error ? err.message : 'Unknown error';
      setError(
        err.name === 'NotAllowedError'
          ? 'Camera access denied. Please allow camera permissions.'
          : `Camera error: ${detail}. Try opening http://localhost:3000 in Chrome and allowing camera access.`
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
    setWsConnected(false);
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => stopWebcam();
  }, [stopWebcam]);

  return (
    <div>
      {/* Video display — show annotated frame from backend if available, raw webcam as fallback */}
      <div className="video-panel" style={{ marginBottom: '12px' }}>
        {/* Raw webcam (hidden when annotated frames are coming in) */}
        <video
          ref={videoRef}
          style={{
            display: active && !annotatedSrc ? 'block' : 'none',
            width: '100%',
            maxHeight: '480px',
            borderRadius: '8px',
            objectFit: 'cover',
            transform: 'scaleX(-1)',
          }}
          playsInline
          muted
        />
        {/* Annotated frame from backend (with face boxes) */}
        {active && annotatedSrc && (
          <img
            src={annotatedSrc}
            alt="Annotated webcam feed"
            style={{
              width: '100%',
              maxHeight: '480px',
              borderRadius: '8px',
              objectFit: 'cover',
              transform: 'scaleX(-1)',
            }}
          />
        )}
        {!active && (
          <div className="video-placeholder">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <circle cx="12" cy="12" r="10" />
              <circle cx="12" cy="12" r="3" />
            </svg>
            <p>Click Start Webcam to begin live detection</p>
          </div>
        )}
      </div>

      {/* Hidden canvas for frame capture */}
      <canvas ref={canvasRef} style={{ display: 'none' }} />

      <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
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

        {active && (
          <span style={{ fontSize: '0.8rem', color: wsConnected ? 'var(--accent)' : 'var(--text-muted)' }}>
            {wsConnected ? '● Backend connected' : '○ Connecting to backend...'}
          </span>
        )}
      </div>

      {error && (
        <p style={{ color: 'var(--danger)', fontSize: '0.85rem', marginTop: '8px' }}>{error}</p>
      )}
    </div>
  );
}
