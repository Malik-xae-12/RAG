import { useState, useRef } from "react";
import { uploadPDF } from "../api";

export default function UploadPanel({ onUploadSuccess }) {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const inputRef = useRef();

  const handleFile = async (file) => {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Only PDF files are accepted");
      return;
    }

    setUploading(true);
    setError(null);
    setResult(null);

    try {
      const data = await uploadPDF(file);
      setResult(data);
      onUploadSuccess?.(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files[0];
    handleFile(file);
  };

  const onDragOver = (e) => {
    e.preventDefault();
    setDragging(true);
  };

  return (
    <div className="upload-panel">
      <h2>Upload Documents</h2>
      <div
        className={`drop-zone ${dragging ? "dragging" : ""} ${uploading ? "uploading" : ""}`}
        onDrop={onDrop}
        onDragOver={onDragOver}
        onDragLeave={() => setDragging(false)}
        onClick={() => inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf"
          hidden
          onChange={(e) => handleFile(e.target.files[0])}
        />
        {uploading ? (
          <div className="upload-status">
            <div className="spinner" />
            <span>Processing PDF...</span>
          </div>
        ) : (
          <>
            <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M17 8l-5-5-5 5M12 3v12" />
            </svg>
            <span>Drop a PDF here or click to browse</span>
          </>
        )}
      </div>

      {error && <div className="msg error">{error}</div>}

      {result && (
        <div className="msg success">
          <strong>{result.message}</strong>
          <span>{result.pages_extracted} pages · {result.chunks_created} chunks indexed</span>
        </div>
      )}
    </div>
  );
}
