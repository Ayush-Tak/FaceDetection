/**
 * ROIPanel — displays detection statistics and bounding box data.
 * 
 * Shows:
 *   - Current frame's bounding box (x, y, width, height)
 *   - Confidence score
 *   - Frame counter
 *   - Session stats (detection rate, avg confidence)
 *   - Scrollable detection history table
 */
export default function ROIPanel({ currentDetection, frameNumber, detections, sessionId }) {
  // Calculate stats
  const totalFrames = frameNumber || 0;
  const detectionsWithFace = detections.filter(d => d.roi !== null);
  const detectionRate = totalFrames > 0
    ? ((detectionsWithFace.length / totalFrames) * 100).toFixed(1)
    : '0.0';
  const avgConfidence = detectionsWithFace.length > 0
    ? (detectionsWithFace.reduce((sum, d) => sum + (d.confidence || 0), 0) / detectionsWithFace.length * 100).toFixed(1)
    : '0.0';

  return (
    <div className="roi-panel">
      {/* Current Detection */}
      <div className="card">
        <div className="card-header">Current Detection</div>
        {currentDetection?.roi ? (
          <>
            <div className="stat-grid" style={{ marginBottom: '12px' }}>
              <div className="stat-item">
                <div className="stat-label">X, Y</div>
                <div className="stat-value accent">
                  {Math.round(currentDetection.roi.x)}, {Math.round(currentDetection.roi.y)}
                </div>
              </div>
              <div className="stat-item">
                <div className="stat-label">Size (W×H)</div>
                <div className="stat-value">
                  {Math.round(currentDetection.roi.width)}×{Math.round(currentDetection.roi.height)}
                </div>
              </div>
            </div>
            
            <div className="stat-grid">
              <div className="stat-item">
                <div className="stat-label">Center (X,Y)</div>
                <div className="stat-value" style={{ fontSize: '1.1rem' }}>
                  {Math.round(currentDetection.roi.x + currentDetection.roi.width / 2)}, 
                  {Math.round(currentDetection.roi.y + currentDetection.roi.height / 2)}
                </div>
              </div>
              <div className="stat-item">
                <div className="stat-label">Box Area (px²)</div>
                <div className="stat-value" style={{ fontSize: '1.1rem' }}>
                  {Math.round(currentDetection.roi.width * currentDetection.roi.height).toLocaleString()}
                </div>
              </div>
            </div>
          </>
        ) : (
          <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
            {totalFrames > 0 ? 'No face detected in current frame' : 'Waiting for video...'}
          </p>
        )}
      </div>

      {/* Session Stats */}
      <div className="card">
        <div className="card-header">Session Stats</div>
        <div className="stat-grid">
          <div className="stat-item">
            <div className="stat-label">Frame</div>
            <div className="stat-value">{totalFrames}</div>
          </div>
          <div className="stat-item">
            <div className="stat-label">Confidence</div>
            <div className="stat-value success">
              {currentDetection?.confidence
                ? `${(currentDetection.confidence * 100).toFixed(0)}%`
                : '—'}
            </div>
          </div>
          <div className="stat-item">
            <div className="stat-label">Detection Rate</div>
            <div className="stat-value warning">{detectionRate}%</div>
          </div>
          <div className="stat-item">
            <div className="stat-label">Avg Confidence</div>
            <div className="stat-value success">{avgConfidence}%</div>
          </div>
        </div>
        {sessionId && (
          <p style={{ marginTop: '12px', fontSize: '0.7rem', color: 'var(--text-muted)', fontFamily: 'var(--mono)' }}>
            Session: {sessionId.slice(0, 8)}...
          </p>
        )}
      </div>

      {/* Detection History */}
      <div className="card">
        <div className="card-header">Detection History</div>
        <div className="detection-list">
          {detectionsWithFace.length > 0 ? (
            <table className="detection-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>X</th>
                  <th>Y</th>
                  <th>W</th>
                  <th>H</th>
                  <th>Conf</th>
                </tr>
              </thead>
              <tbody>
                {detectionsWithFace.slice(-20).reverse().map((d, i) => (
                  <tr key={i}>
                    <td>{d.frame_number}</td>
                    <td>{d.roi.x}</td>
                    <td>{d.roi.y}</td>
                    <td>{d.roi.width}</td>
                    <td>{d.roi.height}</td>
                    <td>{(d.confidence * 100).toFixed(0)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
              No detections recorded yet.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
