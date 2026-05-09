import { useState, useCallback } from 'react';
import VideoFeed from './components/VideoFeed';
import UploadPanel from './components/UploadPanel';
import LiveWebcam from './components/LiveWebcam';
import ROIPanel from './components/ROIPanel';
import { connectStream } from './services/api';
import './index.css';

/**
 * App — main application shell with Upload / Live Webcam tabs.
 */
export default function App() {
  const [activeTab, setActiveTab] = useState('upload');
  const [frameData, setFrameData] = useState(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [frameNumber, setFrameNumber] = useState(0);
  const [detections, setDetections] = useState([]);
  const [status, setStatus] = useState('idle');

  // Handle video upload completion — start streaming
  const handleUploadComplete = useCallback((result) => {
    setSessionId(result.session_id);
    setStatus('processing');
    setDetections([]);
    setFrameNumber(0);

    // Connect to WebSocket stream
    const ws = connectStream(
      result.session_id,
      (data) => {
        if (data.type === 'frame') {
          setFrameData(data);
          setFrameNumber(data.frame_number);
          setIsStreaming(true);
          setDetections(prev => [...prev, {
            frame_number: data.frame_number,
            roi: data.roi,
            confidence: data.confidence,
          }]);
        } else if (data.type === 'complete') {
          setStatus('completed');
          setIsStreaming(false);
        } else if (data.type === 'error') {
          setStatus('failed');
          setIsStreaming(false);
        }
      },
      () => {
        setIsStreaming(false);
      }
    );
  }, []);

  // Handle live webcam frames
  const handleLiveFrame = useCallback((data) => {
    setFrameData(data);
    setFrameNumber(data.frame_number);
    setIsStreaming(true);
    setDetections(prev => [...prev.slice(-200), {
      frame_number: data.frame_number,
      roi: data.roi,
      confidence: data.confidence,
    }]);
  }, []);

  const handleTabChange = (tab) => {
    setActiveTab(tab);
    setFrameData(null);
    setIsStreaming(false);
    setDetections([]);
    setFrameNumber(0);
    setStatus('idle');
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <h1>Real-Time <span>Face Detection</span></h1>
        <div className="header-status">
          <span className={`status-dot ${isStreaming ? '' : 'inactive'}`} />
          <span>
            {isStreaming ? 'Detecting' : status === 'completed' ? 'Complete' : 'Ready'}
          </span>
          {status !== 'idle' && (
            <span className={`badge badge-${status === 'completed' ? 'success' : status === 'processing' ? 'processing' : 'pending'}`}>
              {status}
            </span>
          )}
        </div>
      </header>

      {/* Tabs */}
      <div className="tabs">
        <button
          className={`tab ${activeTab === 'upload' ? 'active' : ''}`}
          onClick={() => handleTabChange('upload')}
        >
          Upload Video
        </button>
        <button
          className={`tab ${activeTab === 'live' ? 'active' : ''}`}
          onClick={() => handleTabChange('live')}
        >
          Live Webcam
        </button>
      </div>

      {/* Main Content */}
      <div className="content">
        {/* Left — Video + Controls */}
        <div>
          {activeTab === 'upload' && !isStreaming && status !== 'completed' && (
            <UploadPanel
              onUploadComplete={handleUploadComplete}
              disabled={isStreaming}
            />
          )}

          {activeTab === 'live' && (
            <LiveWebcam
              onFrame={handleLiveFrame}
              onSessionId={setSessionId}
            />
          )}

          {activeTab === 'upload' && (
            <div style={{ marginTop: !isStreaming && status !== 'completed' ? '16px' : '0' }}>
              <VideoFeed
                frameData={frameData}
                isActive={isStreaming || status === 'completed'}
              />
            </div>
          )}

          {status === 'completed' && (
            <div style={{ marginTop: '12px', display: 'flex', gap: '12px' }}>
              <button
                className="btn btn-primary"
                onClick={() => handleTabChange('upload')}
              >
                Upload Another
              </button>
            </div>
          )}
        </div>

        {/* Right — ROI Data */}
        <ROIPanel
          currentDetection={frameData}
          frameNumber={frameNumber}
          detections={detections}
          sessionId={sessionId}
        />
      </div>
    </div>
  );
}
