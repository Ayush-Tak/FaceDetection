import { useRef, useState } from 'react';
import { uploadVideo } from '../services/api';

/**
 * UploadPanel — drag-and-drop video file upload.
 */
export default function UploadPanel({ onUploadComplete, disabled }) {
  const fileInputRef = useRef(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);

  const handleFile = async (file) => {
    if (!file) return;

    // Basic client-side validation
    if (!file.type.startsWith('video/')) {
      setError('Please select a video file.');
      return;
    }

    setError(null);
    setUploading(true);

    try {
      const result = await uploadVideo(file);
      onUploadComplete(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files[0];
    handleFile(file);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setDragging(true);
  };

  const handleDragLeave = () => setDragging(false);

  return (
    <div>
      <div
        className={`upload-area ${dragging ? 'dragging' : ''}`}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept="video/*"
          onChange={(e) => handleFile(e.target.files[0])}
        />
        {uploading ? (
          <div>
            <p className="upload-label">Uploading...</p>
            <div className="progress-bar">
              <div className="progress-fill" style={{ width: '60%' }} />
            </div>
          </div>
        ) : (
          <div>
            <p className="upload-label">Drop a video file here or click to browse</p>
            <p>Supports MP4, AVI, WebM, MOV • Max 100MB</p>
          </div>
        )}
      </div>
      {error && <p style={{ color: 'var(--danger)', marginTop: '8px', fontSize: '0.85rem' }}>{error}</p>}
    </div>
  );
}
