import { useEffect, useRef } from 'react';

/**
 * VideoFeed — renders base64 JPEG frames onto a canvas element.
 * 
 * Receives frames from the parent (via WebSocket) and draws them
 * efficiently on a canvas for smooth playback.
 */
export default function VideoFeed({ frameData, isActive }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    if (!frameData?.frame || !canvasRef.current) return;

    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');

    const img = new Image();
    img.onload = () => {
      // Match canvas to image dimensions
      if (canvas.width !== img.width || canvas.height !== img.height) {
        canvas.width = img.width;
        canvas.height = img.height;
      }
      ctx.drawImage(img, 0, 0);
    };
    img.src = `data:image/jpeg;base64,${frameData.frame}`;
  }, [frameData]);

  return (
    <div className="video-panel">
      {isActive ? (
        <canvas ref={canvasRef} />
      ) : (
        <div className="video-placeholder">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M15.75 10.5l4.72-4.72a.75.75 0 011.28.53v11.38a.75.75 0 01-1.28.53l-4.72-4.72M4.5 18.75h9a2.25 2.25 0 002.25-2.25v-9a2.25 2.25 0 00-2.25-2.25h-9A2.25 2.25 0 002.25 7.5v9a2.25 2.25 0 002.25 2.25z" />
          </svg>
          <p>Upload a video or start webcam to begin detection</p>
        </div>
      )}
    </div>
  );
}
