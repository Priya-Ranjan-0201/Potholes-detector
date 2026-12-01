import React, { useState, useRef, useEffect } from "react";
import { Link } from "react-router-dom";
import {
  Maximize2,
  Minimize2,
  Camera,
  UploadCloud,
  Eye,
  EyeOff,
} from "../components/Icons";
import { useInspection, ROAD_SAMPLES } from "../context/InspectionContext";
import { ScanLine, BoxOverlay } from "../motion";

type InputMode = "image" | "video" | "camera";

interface TrajectoryPoint {
  time_s: number;
  frame_idx?: number;
  box: [number, number, number, number];
  conf: number;
}

interface VideoDefectEvent {
  event_id: string;
  label: string;
  severity: string;
  start_time_s?: number;
  end_time_s?: number;
  first_seen_timestamp_s?: number;
  peak_confidence?: number;
  mean_confidence?: number;
  last_seen_timestamp_s?: number;
  duration_s?: number;
  total_detections: number;
  best_frame_box?: [number, number, number, number];
  best_bbox_pct?: [number, number, number, number];
  thumbnail_base64?: string;
  action?: string;
  trajectory?: TrajectoryPoint[];
}

interface VideoResult {
  total_defects: number;
  pothole_count: number;
  crack_count: number;
  max_severity: string;
  duration_seconds: number;
  total_frames_processed: number;
  latency_ms: number;
  video_width?: number;
  video_height?: number;
  events: VideoDefectEvent[];
}

const formatDefectTitle = (label: string) => {
  const upper = (label || "").toUpperCase();
  if (upper.includes("WATER")) return "Water-filled Pothole";
  if (upper.includes("ALLIGATOR")) return "Alligator Crack";
  if (upper.includes("LONGITUDINAL")) return "Longitudinal Crack";
  if (upper.includes("TRANSVERSE")) return "Transverse Crack";
  if (upper.includes("CRACK")) return "Road Crack";
  return "Pothole";
};

const getSeverityBadge = (severity?: string) => {
  switch (severity) {
    case "Critical":
      return {
        label: "Critical",
        cls: "bg-[#D55E00]/15 text-[#D55E00] border-[#D55E00]/40 font-bold",
      };
    case "Severe":
    case "High":
      return {
        label: "High",
        cls: "bg-[#E8B100]/20 text-accent border-[#E8B100]/40 font-semibold",
      };
    case "Moderate":
      return {
        label: "Moderate",
        cls: "bg-rule/40 text-muted border-rule font-medium",
      };
    default:
      return {
        label: "Low",
        cls: "bg-surface text-muted border-rule font-normal",
      };
  }
};

export const RoadScannerPage: React.FC = () => {
  const {
    activeImageSrc,
    activeRoadName,
    activeChainage,
    selectedSampleId,
    preset,
    confThresh,
    inspection,
    isScanning,
    scanStage,
    selectedBoxId,
    hoveredBoxId,
    showBoxes,
    setPreset,
    setConfThresh,
    setShowBoxes,
    setSelectedBoxId,
    setHoveredBoxId,
    selectSample,
    handleFileUpload,
    runDetection,
  } = useInspection();

  const [inputMode, setInputMode] = useState<InputMode>("image");
  const [isFullscreen, setIsFullscreen] = useState<boolean>(false);
  const [isVideoUploading, setIsVideoUploading] = useState<boolean>(false);
  const [videoResult, setVideoResult] = useState<VideoResult | null>(null);
  const [videoError, setVideoError] = useState<string | null>(null);
  const [uploadedVideoUrl, setUploadedVideoUrl] = useState<string | null>(null);
  const [isDraggingVideo, setIsDraggingVideo] = useState<boolean>(false);
  const [videoCurrentTime, setVideoCurrentTime] = useState<number>(0);

  const videoRef = useRef<HTMLVideoElement>(null);
  const playbackVideoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const videoInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let animId: number;
    const updatePlaybackClock = () => {
      const vid = playbackVideoRef.current;
      if (vid && !vid.paused && !vid.ended) {
        setVideoCurrentTime(vid.currentTime);
      }
      animId = requestAnimationFrame(updatePlaybackClock);
    };
    animId = requestAnimationFrame(updatePlaybackClock);
    return () => cancelAnimationFrame(animId);
  }, []);

  useEffect(() => {
    if (inputMode === "camera") {
      navigator.mediaDevices
        ?.getUserMedia({ video: { facingMode: "environment" } })
        .then((stream) => {
          streamRef.current = stream;
          if (videoRef.current) videoRef.current.srcObject = stream;
        })
        .catch((err) => console.warn("Camera unavailable:", err));
    } else if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }

    return () => {
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, [inputMode]);

  const captureFrameAndScan = () => {
    if (!videoRef.current || !canvasRef.current) return;
    const canvas = canvasRef.current;
    const video = videoRef.current;
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    if (ctx) {
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      canvas.toBlob((blob) => {
        if (blob) runDetection(blob);
      });
    }
  };

  const handleVideoUpload = async (file: File) => {
    setIsVideoUploading(true);
    setVideoError(null);
    setVideoResult(null);

    try {
      const objUrl = URL.createObjectURL(file);
      setUploadedVideoUrl(objUrl);
    } catch {
      // Ignored if URL.createObjectURL is unsupported
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("/api/v1/infer/video?sample_fps=2.5&conf_thresh=0.15", {
        method: "POST",
        body: formData,
      });
      if (!res.ok) {
        let errDetail = "";
        try {
          const errJson = await res.json();
          errDetail = errJson.detail || errJson.message || JSON.stringify(errJson);
        } catch {
          errDetail = await res.text();
        }
        throw new Error(errDetail || `Video processing failed with status ${res.status}`);
      }
      const data = await res.json();
      setVideoResult(data);
    } catch (err: any) {
      setVideoError(err.message || "Failed to process video file.");
    } finally {
      setIsVideoUploading(false);
    }
  };

  const loadSampleVideo = async () => {
    setIsVideoUploading(true);
    setVideoError(null);
    setVideoResult(null);
    try {
      const res = await fetch("/samples/rural_potholes_dashcam.mp4");
      if (!res.ok) throw new Error("Could not fetch sample video file.");
      const blob = await res.blob();
      const file = new File([blob], "rural_potholes_dashcam.mp4", { type: "video/mp4" });
      await handleVideoUpload(file);
    } catch (err: any) {
      setVideoError(err.message || "Failed to load sample video.");
      setIsVideoUploading(false);
    }
  };

  // Generate a concise, non-clipping one-sentence result summary
  const getResultSummary = (): string => {
    if (isScanning || isVideoUploading) {
      return "Analyzing frame through input gate classifier, drivable surface mask, and YOLO11 detector...";
    }
    if (videoResult) {
      return `Video analysis complete: ${videoResult.total_defects} unique tracked defect events consolidated across ${videoResult.total_frames_processed} frames (${videoResult.duration_seconds}s).`;
    }
    if (inspection.error) {
      return `Inspection Notice: ${inspection.error}`;
    }
    if (inspection.boxes.length === 0) {
      return "No pavement distress detected; bituminous drivable surface verified with 0 candidate anomalies.";
    }
    const potholeText =
      inspection.potholeCount > 0
        ? `${inspection.potholeCount} ${inspection.potholeCount === 1 ? "pothole" : "potholes"}`
        : "";
    const crackText =
      inspection.crackCount > 0
        ? `${inspection.crackCount} ${inspection.crackCount === 1 ? "crack" : "cracks"}`
        : "";
    const joined = [potholeText, crackText].filter(Boolean).join(" and ");
    return `Detected ${joined} on ${activeRoadName} (${activeChainage}) with maximum severity evaluated as ${inspection.maxSeverity}.`;
  };

  // Unsure items partition (0.25 <= conf < 0.65)
  const unsureBoxes = inspection.boxes.filter((b) => b.confidence >= 0.25 && b.confidence < 0.65);

  // Real-time bounding box calculation for video playback with dynamic motion interpolation
  const activeVideoBoxes = React.useMemo(() => {
    if (!videoResult || !videoResult.events) return [];
    const t = videoCurrentTime;
    const boxes: Array<{
      id: string;
      label: string;
      conf: number;
      severity: string;
      box: [number, number, number, number];
      color: string;
    }> = [];

    for (const ev of videoResult.events) {
      const traj = ev.trajectory;
      if (!traj || traj.length === 0) {
        // Fallback for events with no detailed trajectory
        const tStart = ev.start_time_s ?? 0;
        const tEnd = ev.end_time_s ?? 0;
        if (t >= tStart - 0.30 && t <= tEnd + 0.35) {
          const isPothole = (ev.label || "").toUpperCase().includes("POTHOLE");
          boxes.push({
            id: ev.event_id,
            label: formatDefectTitle(ev.label),
            conf: ev.peak_confidence ?? 0.7,
            severity: ev.severity,
            box: (ev.best_bbox_pct || [20, 20, 20, 20]) as [number, number, number, number],
            color: isPothole ? "#D55E00" : "#0072B2",
          });
        }
        continue;
      }

      const tFirst = traj[0].time_s;
      const tLast = traj[traj.length - 1].time_s;

      // The defect box is ONLY active while the vehicle is approaching, over, or passing this pothole.
      // Once the car drives past (t > tLast + 0.35s), the box cleanly exits to reveal the next pothole.
      if (t < tFirst - 0.35 || t > tLast + 0.35) {
        continue;
      }

      let interpolatedBox: [number, number, number, number] | null = null;
      let conf = traj[0].conf;

      if (t <= tFirst) {
        interpolatedBox = traj[0].box;
        conf = traj[0].conf;
      } else if (t >= tLast) {
        interpolatedBox = traj[traj.length - 1].box;
        conf = traj[traj.length - 1].conf;
      } else {
        // Interpolate position across trajectory frames for fluid motion
        for (let i = 0; i < traj.length - 1; i++) {
          const p1 = traj[i];
          const p2 = traj[i + 1];
          if (t >= p1.time_s && t <= p2.time_s) {
            const dt = p2.time_s - p1.time_s;
            if (dt > 0 && dt <= 1.0) {
              const alpha = (t - p1.time_s) / dt;
              interpolatedBox = [
                Math.round((p1.box[0] + alpha * (p2.box[0] - p1.box[0])) * 10) / 10,
                Math.round((p1.box[1] + alpha * (p2.box[1] - p1.box[1])) * 10) / 10,
                Math.round((p1.box[2] + alpha * (p2.box[2] - p1.box[2])) * 10) / 10,
                Math.round((p1.box[3] + alpha * (p2.box[3] - p1.box[3])) * 10) / 10,
              ];
              conf = Math.round((p1.conf + alpha * (p2.conf - p1.conf)) * 100) / 100;
            } else {
              // Gap between distant points; do not draw a frozen box in the gap
              interpolatedBox = Math.abs(t - p1.time_s) <= 0.35 ? p1.box : Math.abs(t - p2.time_s) <= 0.35 ? p2.box : null;
            }
            break;
          }
        }
      }

      if (!interpolatedBox) continue;

      const isPothole = (ev.label || "").toUpperCase().includes("POTHOLE");
      const color = isPothole ? "#D55E00" : "#0072B2";

      boxes.push({
        id: ev.event_id,
        label: formatDefectTitle(ev.label),
        conf,
        severity: ev.severity,
        box: interpolatedBox,
        color,
      });
    }
    return boxes;
  }, [videoResult, videoCurrentTime]);

  return (
    <div className="space-y-6">
      {/* 1. Header Toolbar with Image / Video / Camera Tabs */}
      <div className="border border-rule rounded-[4px] bg-surface p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-serif font-bold text-text">Pavement Distress Detector</h1>
            <span className="text-[11px] font-mono px-1.5 py-0.5 rounded-[3px] border border-rule text-muted">
              YOLO11 + Drivable Mask
            </span>
          </div>
          <p className="text-xs text-muted mt-0.5">
            Dashcam and smartphone road distress analysis with on-road surface mask and non-road gate filters.
          </p>
        </div>

        {/* Tabs: Image / Video / Live Camera */}
        <div className="flex items-center gap-2 shrink-0">
          <div className="flex items-center p-0.5 rounded-[4px] border border-rule bg-surface-raised text-xs font-mono">
            <button
              type="button"
              onClick={() => setInputMode("image")}
              className={`px-3 py-1 rounded-[3px] transition-colors cursor-pointer ${
                inputMode === "image" ? "bg-surface text-text font-bold shadow-xs" : "text-muted hover:text-text"
              }`}
            >
              Image
            </button>
            <button
              type="button"
              onClick={() => setInputMode("video")}
              className={`px-3 py-1 rounded-[3px] transition-colors cursor-pointer ${
                inputMode === "video" ? "bg-surface text-text font-bold shadow-xs" : "text-muted hover:text-text"
              }`}
            >
              Video
            </button>
            <button
              type="button"
              onClick={() => setInputMode("camera")}
              className={`px-3 py-1 rounded-[3px] transition-colors cursor-pointer ${
                inputMode === "camera" ? "bg-surface text-text font-bold shadow-xs" : "text-muted hover:text-text"
              }`}
            >
              Live Camera
            </button>
          </div>

          {inputMode === "image" && (
            <label className="px-3 py-1.5 rounded-[4px] text-xs font-sans font-semibold bg-text text-bg hover:opacity-90 transition-opacity cursor-pointer flex items-center gap-1.5">
              <UploadCloud className="w-3.5 h-3.5" />
              <span>Upload Photo</span>
              <input
                type="file"
                accept="image/*,.avif,.webp"
                className="hidden"
                onClick={(e) => {
                  (e.target as HTMLInputElement).value = "";
                }}
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleFileUpload(f);
                }}
              />
            </label>
          )}

          {inputMode === "video" && (
            <label className="px-3 py-1.5 rounded-[4px] text-xs font-sans font-semibold bg-text text-bg hover:opacity-90 transition-opacity cursor-pointer flex items-center gap-1.5">
              <UploadCloud className="w-3.5 h-3.5" />
              <span>Upload Video</span>
              <input
                type="file"
                accept="video/mp4,video/quicktime,video/webm"
                className="hidden"
                onClick={(e) => {
                  (e.target as HTMLInputElement).value = "";
                }}
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleVideoUpload(f);
                }}
              />
            </label>
          )}
        </div>
      </div>

      {/* Quick Test Samples Selector */}
      {inputMode === "image" && (
        <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
          <span className="text-[11px] font-mono text-muted shrink-0 uppercase tracking-wider font-semibold">
            Quick Samples:
          </span>
          <div className="flex items-center gap-1.5 flex-nowrap">
            {ROAD_SAMPLES.map((sample) => {
              const isSelected = selectedSampleId === sample.id || activeImageSrc === sample.src;
              return (
                <button
                  key={sample.id}
                  type="button"
                  onClick={() => selectSample(sample)}
                  className={`px-2.5 py-1 rounded-[3px] text-xs font-mono transition-all whitespace-nowrap cursor-pointer border ${
                    isSelected
                      ? "bg-accent/20 border-accent text-accent font-bold shadow-xs"
                      : "bg-surface border-rule text-muted hover:text-text hover:border-rule/80"
                  }`}
                >
                  {sample.label}
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* Quick Video Samples Selector */}
      {inputMode === "video" && (
        <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
          <span className="text-[11px] font-mono text-muted shrink-0 uppercase tracking-wider font-semibold">
            Test Video:
          </span>
          <button
            type="button"
            onClick={loadSampleVideo}
            disabled={isVideoUploading}
            className="px-2.5 py-1 rounded-[3px] text-xs font-mono transition-all whitespace-nowrap cursor-pointer border bg-accent/20 border-accent text-accent font-bold shadow-xs hover:bg-accent/30 disabled:opacity-50 flex items-center gap-1.5"
          >
            <span>▶</span>
            <span>Load Dashcam Sample: Rural Road Potholes (HD)</span>
          </button>
        </div>
      )}

      {/* 2. One-Sentence Result Summary (Never Clips) */}
      <div
        className="p-3 border border-rule rounded-[4px] bg-surface text-xs font-sans text-text break-words leading-relaxed flex items-start gap-2.5"
        role="status"
        aria-live="polite"
      >
        <span
          className={`w-2 h-2 rounded-full mt-1 shrink-0 ${
            inspection.error || videoError
              ? "bg-[#D55E00]"
              : inspection.boxes.length > 0 || (videoResult && videoResult.total_defects > 0)
              ? "bg-accent"
              : "bg-[#10B981]"
          }`}
        />
        <div className="flex-1 font-medium">{getResultSummary()}</div>
        <div className="text-[11px] font-mono text-muted shrink-0">
          {(inspection.latencyMs / 1000).toFixed(2)}s
        </div>
      </div>

      {/* 3. Main Workspace */}
      {inputMode === "video" ? (
        /* Video Mode Workspace with Event Timeline */
        <div className="border border-rule rounded-[4px] bg-surface p-4 space-y-4">
          <div className="flex items-center justify-between border-b border-rule pb-3">
            <div>
              <h2 className="text-base font-serif font-bold text-text">Continuous Video Survey Inspection</h2>
              <p className="text-xs text-muted">
                Temporal defect deduplication and ByteTrack trajectory tracking across frames.
              </p>
            </div>
            {isVideoUploading && (
              <span className="text-xs font-mono text-accent animate-pulse font-bold flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-accent animate-ping" />
                <span>Tracking defect events across video frames...</span>
              </span>
            )}
          </div>

          {/* Embedded Video Player with Synchronized Real-Time Bounding Box Overlays */}
          {uploadedVideoUrl && (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs pb-1">
                <span className="font-mono text-muted text-[11px]">
                  Playback: <strong className="text-text font-bold">{videoCurrentTime.toFixed(1)}s</strong> / {videoResult ? `${videoResult.duration_seconds.toFixed(1)}s` : "--"}
                </span>
                <div className="flex items-center gap-3">
                  <span className={`text-[11px] font-mono transition-colors ${
                    activeVideoBoxes.length > 0 ? "text-accent font-bold" : "text-muted"
                  }`}>
                    {activeVideoBoxes.length} {activeVideoBoxes.length === 1 ? "defect" : "defects"} detected in current frame
                  </span>
                  <button
                    type="button"
                    onClick={() => setShowBoxes(!showBoxes)}
                    className="px-2 py-0.5 rounded-[3px] border border-rule bg-surface text-muted text-[11px] font-mono hover:text-text cursor-pointer flex items-center gap-1"
                  >
                    {showBoxes ? <Eye className="w-3 h-3 text-accent" /> : <EyeOff className="w-3 h-3" />}
                    <span>{showBoxes ? "Hide Boxes" : "Show Boxes"}</span>
                  </button>
                </div>
              </div>

              <div className="relative rounded-[4px] overflow-hidden bg-black border border-rule flex items-center justify-center">
                <div className="relative inline-block max-w-full overflow-hidden">
                  <video
                    ref={playbackVideoRef}
                    src={uploadedVideoUrl}
                    controls
                    onTimeUpdate={(e) => setVideoCurrentTime(e.currentTarget.currentTime)}
                    onSeeked={(e) => setVideoCurrentTime(e.currentTarget.currentTime)}
                    onPlay={(e) => setVideoCurrentTime(e.currentTarget.currentTime)}
                    onPause={(e) => setVideoCurrentTime(e.currentTarget.currentTime)}
                    className="block max-h-[460px] max-w-full w-auto h-auto"
                  />

                  {/* Synchronized Real-Time Bounding Box Overlays */}
                  {showBoxes &&
                    activeVideoBoxes.map((box) => (
                      <div
                        key={box.id}
                        className="absolute border-2 pointer-events-none transition-all duration-30 ease-out"
                        style={{
                          left: `${box.box[0]}%`,
                          top: `${box.box[1]}%`,
                          width: `${box.box[2]}%`,
                          height: `${box.box[3]}%`,
                          borderColor: box.color,
                          backgroundColor: `${box.color}20`,
                          boxShadow: `0 0 10px ${box.color}80`,
                        }}
                      >
                        <span
                          className="absolute -top-5 left-0 px-1.5 py-0.2 text-[10px] font-mono text-white font-bold rounded-[2px] whitespace-nowrap shadow-md flex items-center gap-1"
                          style={{ backgroundColor: box.color }}
                        >
                          <span>{box.label}</span>
                          <span className="opacity-90">{Math.round(box.conf * 100)}%</span>
                        </span>
                      </div>
                    ))}
                </div>
              </div>
            </div>
          )}

          {videoError && (
            <div className="p-4 border border-[#D55E00]/40 rounded-[4px] bg-[#D55E00]/10 text-xs text-[#D55E00]">
              <span className="font-bold">Video Error:</span> {videoError}
            </div>
          )}

          {/* Processing Card */}
          {isVideoUploading && (
            <div className="p-8 border border-accent/40 rounded-[4px] bg-accent/5 text-center space-y-3">
              <div className="flex items-center justify-center gap-2 text-accent font-mono text-sm font-bold">
                <span className="w-2.5 h-2.5 rounded-full bg-accent animate-ping" />
                <span>Analyzing Dashcam Video Survey Stream...</span>
              </div>
              <p className="text-xs text-muted max-w-md mx-auto">
                Sampling frames at 2.5 FPS, evaluating on-road surface mask, detecting road hazards with YOLO11, and tracking defect trajectories using ByteTrack.
              </p>
              <div className="w-full max-w-sm mx-auto bg-surface border border-rule h-2 rounded-full overflow-hidden mt-2">
                <div className="bg-accent h-full w-2/3 animate-pulse" />
              </div>
            </div>
          )}

          {/* Dropzone when no video is loaded and not uploading */}
          {!videoResult && !isVideoUploading && !uploadedVideoUrl && (
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setIsDraggingVideo(true);
              }}
              onDragLeave={() => setIsDraggingVideo(false)}
              onDrop={(e) => {
                e.preventDefault();
                setIsDraggingVideo(false);
                const f = e.dataTransfer.files?.[0];
                if (f) handleVideoUpload(f);
              }}
              onClick={() => videoInputRef.current?.click()}
              className={`p-12 text-center border-2 border-dashed rounded-[4px] space-y-2 cursor-pointer transition-colors ${
                isDraggingVideo ? "border-accent bg-accent/10" : "border-rule hover:border-text/40 bg-surface"
              }`}
            >
              <UploadCloud className="w-8 h-8 text-muted mx-auto" />
              <div className="font-serif font-bold text-text text-sm">
                Click to browse or drop dashcam survey video clip here
              </div>
              <p className="text-xs text-muted max-w-md mx-auto">
                Supports MP4, WebM, and MOV up to 60 seconds. Defect tracker suppresses duplicate per-frame detections into single verified events.
              </p>
              <input
                ref={videoInputRef}
                type="file"
                accept="video/mp4,video/quicktime,video/webm"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleVideoUpload(f);
                }}
              />
            </div>
          )}

          {/* Analysis Results & Timeline */}
          {videoResult && (
            <div className="space-y-4">
              <div className="grid grid-cols-4 gap-3 text-center border border-rule rounded-[4px] p-3 bg-surface-raised font-mono text-xs">
                <div>
                  <span className="text-muted block text-[10px] uppercase">Unique Defects</span>
                  <span className="text-lg font-bold text-text">{videoResult.total_defects}</span>
                </div>
                <div>
                  <span className="text-muted block text-[10px] uppercase">Potholes</span>
                  <span className="text-lg font-bold text-[#D55E00]">{videoResult.pothole_count}</span>
                </div>
                <div>
                  <span className="text-muted block text-[10px] uppercase">Cracks</span>
                  <span className="text-lg font-bold text-[#0072B2]">{videoResult.crack_count}</span>
                </div>
                <div>
                  <span className="text-muted block text-[10px] uppercase">Max Severity</span>
                  <span className="text-sm font-bold text-text mt-1 block">{videoResult.max_severity}</span>
                </div>
              </div>

              {/* Event Timeline */}
              <div className="border border-rule rounded-[4px] overflow-hidden">
                <div className="px-3 py-2 bg-surface-raised border-b border-rule font-serif font-bold text-xs flex items-center justify-between">
                  <span>Event Timeline ({videoResult.events.length} unique encounters)</span>
                  <span className="text-muted font-mono font-normal text-[11px]">
                    Processed {videoResult.total_frames_processed} frames ({videoResult.duration_seconds}s)
                  </span>
                </div>
                <div className="divide-y divide-rule max-h-[400px] overflow-y-auto">
                  {videoResult.events.map((ev, i) => {
                    const tStart = (ev.start_time_s ?? ev.first_seen_timestamp_s ?? 0).toFixed(1);
                    const tEnd = (ev.end_time_s ?? ev.last_seen_timestamp_s ?? 0).toFixed(1);
                    return (
                      <div
                        key={ev.event_id || i}
                        onClick={() => {
                          if (playbackVideoRef.current) {
                            const target = ev.start_time_s ?? ev.first_seen_timestamp_s ?? 0;
                            playbackVideoRef.current.currentTime = Math.max(0, target);
                            playbackVideoRef.current.play();
                          }
                        }}
                        className="p-3 flex items-center justify-between text-xs gap-3 cursor-pointer hover:bg-surface-raised transition-colors group"
                      >
                        <div className="flex items-center gap-3">
                          {ev.thumbnail_base64 && (
                            <img
                              src={ev.thumbnail_base64}
                              alt="Defect thumbnail"
                              className="w-12 h-9 object-cover rounded-[2px] border border-rule shrink-0 group-hover:border-accent transition-colors"
                            />
                          )}
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="font-mono text-muted text-[11px]">
                                {tStart}s - {tEnd}s
                              </span>
                              <span className="font-medium text-text group-hover:text-accent transition-colors">
                                {formatDefectTitle(ev.label)}
                              </span>
                              <span className={`font-mono text-[10px] px-1.5 py-0.5 rounded-[2px] border ${getSeverityBadge(ev.severity).cls}`}>
                                {ev.severity}
                              </span>
                            </div>
                            {ev.action && (
                              <div className="text-[11px] text-muted mt-0.5">{ev.action}</div>
                            )}
                          </div>
                        </div>
                        <div className="flex items-center gap-2 shrink-0">
                          <span className="font-mono text-muted text-[11px]">
                            Tracked in {ev.total_detections} frames
                          </span>
                          <span className="opacity-0 group-hover:opacity-100 px-1.5 py-0.5 rounded-[2px] bg-accent/20 text-accent font-mono text-[10px] font-bold transition-opacity">
                            ▶ Play Defect
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          )}
        </div>
      ) : (
        /* Image & Camera Mode Workspace */
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          {/* Left: Canvas Area */}
          <div className="lg:col-span-8 border border-rule rounded-[4px] bg-surface p-3 space-y-3">
            <div className="flex items-center justify-between text-xs border-b border-rule pb-2">
              <div className="flex items-center gap-2 truncate">
                <span className="font-serif font-bold text-text truncate">{activeRoadName}</span>
                <span className="text-[11px] font-mono text-muted">({activeChainage})</span>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  onClick={() => setShowBoxes(!showBoxes)}
                  className="px-2 py-1 rounded-[4px] border border-rule text-muted hover:text-text text-xs font-mono cursor-pointer transition-colors flex items-center gap-1"
                >
                  {showBoxes ? <Eye className="w-3 h-3 text-accent" /> : <EyeOff className="w-3 h-3" />}
                  <span>{showBoxes ? "Hide Boxes" : "Show Boxes"}</span>
                </button>

                <button
                  type="button"
                  onClick={() => setIsFullscreen(true)}
                  className="p-1 rounded-[4px] border border-rule text-muted hover:text-text cursor-pointer transition-colors"
                  title="Fullscreen View"
                  aria-label="Fullscreen View"
                >
                  <Maximize2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {/* Canvas Container */}
            <div className="relative min-h-[380px] max-h-[500px] bg-[#121311] rounded-[4px] overflow-hidden flex items-center justify-center border border-rule">
              {inputMode === "camera" ? (
                <div className="relative w-full h-full flex flex-col items-center justify-center p-4">
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    className="w-full max-h-[420px] object-contain rounded"
                  />
                  <canvas ref={canvasRef} className="hidden" />
                  <button
                    type="button"
                    onClick={captureFrameAndScan}
                    className="mt-3 px-4 py-2 rounded-[4px] bg-text text-bg text-xs font-bold font-sans cursor-pointer flex items-center gap-2"
                  >
                    <Camera className="w-4 h-4" />
                    <span>Capture Frame</span>
                  </button>
                </div>
              ) : (
                <div className="relative w-full h-[460px] flex items-center justify-center select-none">
                  <div className="relative inline-block leading-none max-w-full max-h-full">
                    <img
                      src={activeImageSrc}
                      alt={activeRoadName}
                      className="block max-w-full select-none"
                      style={{ maxHeight: "460px", width: "auto", height: "auto" }}
                    />
                    <ScanLine isScanning={isScanning} stage={scanStage} />
                    {showBoxes && (
                      <BoxOverlay
                        detections={inspection.boxes.slice(0, 30)}
                        activeId={hoveredBoxId ?? selectedBoxId}
                        onHover={(id) => setHoveredBoxId(id)}
                        onSelect={(id) => setSelectedBoxId((prev) => (prev === id ? null : id))}
                        viewMode="boxes"
                      />
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Presets Control Bar */}
            <div className="flex flex-wrap items-center justify-between gap-3 text-xs border-t border-rule pt-3">
              <div className="flex items-center gap-1.5">
                <span className="font-mono text-xs uppercase text-muted font-bold">Preset:</span>
                <button
                  type="button"
                  onClick={() => {
                    setPreset("high_precision");
                    setConfThresh(0.40);
                  }}
                  className={`px-2.5 py-1 rounded-[4px] text-xs font-mono border transition-colors cursor-pointer ${
                    preset === "high_precision"
                      ? "bg-text text-bg border-text font-bold"
                      : "bg-surface border-rule text-muted hover:text-text"
                  }`}
                  title="High Precision (conf >= 0.40): lowest false alarm rate"
                >
                  High Precision
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setPreset("balanced");
                    setConfThresh(0.25);
                  }}
                  className={`px-2.5 py-1 rounded-[4px] text-xs font-mono border transition-colors cursor-pointer ${
                    preset === "balanced"
                      ? "bg-text text-bg border-text font-bold"
                      : "bg-surface border-rule text-muted hover:text-text"
                  }`}
                  title="Balanced (conf >= 0.25): calibrated optimal F1"
                >
                  Balanced (Default)
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setPreset("high_recall");
                    setConfThresh(0.15);
                  }}
                  className={`px-2.5 py-1 rounded-[4px] text-xs font-mono border transition-colors cursor-pointer ${
                    preset === "high_recall"
                      ? "bg-text text-bg border-text font-bold"
                      : "bg-surface border-rule text-muted hover:text-text"
                  }`}
                  title="High Recall (conf >= 0.15): catches faint fissures"
                >
                  High Recall
                </button>
              </div>

              <div className="text-[11px] font-mono text-muted flex items-center gap-2">
                <span>Cutoff: {(confThresh * 100).toFixed(0)}%</span>
                <span>·</span>
                <span>2px Outlines</span>
                <span>·</span>
                <span>Road Mask &ge; 35%</span>
              </div>
            </div>
          </div>

          {/* Right: Ruled Defect Listing Console */}
          <div className="lg:col-span-4 border border-rule rounded-[4px] bg-surface overflow-hidden flex flex-col">
            {/* Top Counts */}
            <div className="grid grid-cols-3 divide-x divide-rule border-b border-rule text-center py-3 bg-surface-raised">
              <div>
                <div className="text-[10px] font-mono uppercase text-muted font-bold">Potholes</div>
                <div className="text-xl font-mono font-bold text-[#D55E00] mt-0.5">
                  {inspection.potholeCount}
                </div>
              </div>
              <div>
                <div className="text-[10px] font-mono uppercase text-muted font-bold">Cracks</div>
                <div className="text-xl font-mono font-bold text-[#0072B2] mt-0.5">
                  {inspection.crackCount}
                </div>
              </div>
              <div>
                <div className="text-[10px] font-mono uppercase text-muted font-bold">Severity</div>
                <div className="text-xs font-mono font-bold text-text mt-1">
                  {inspection.error ? "Notice" : inspection.boxes.length === 0 ? "Good" : inspection.maxSeverity}
                </div>
              </div>
            </div>

            {/* Ruled Defect Table */}
            <div className="divide-y divide-rule max-h-[320px] overflow-y-auto">
              {inspection.boxes.length > 0 ? (
                inspection.boxes.map((b, idx) => {
                  const isSelected = selectedBoxId === b.id;
                  const isHovered = hoveredBoxId === b.id;
                  const badge = getSeverityBadge(b.severity);
                  return (
                    <div
                      key={b.id}
                      onMouseEnter={() => setHoveredBoxId(b.id)}
                      onMouseLeave={() => setHoveredBoxId(null)}
                      className={`p-3 space-y-1 text-xs transition-colors ${
                        isSelected || isHovered ? "bg-surface-raised border-l-2 border-accent" : "hover:bg-surface-raised/40"
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => setSelectedBoxId((prev) => (prev === b.id ? null : b.id))}
                        className="w-full flex items-center justify-between gap-2 cursor-pointer text-left"
                      >
                        <div className="flex items-center gap-1.5 min-w-0">
                          <span className="font-mono text-muted text-[11px]">#{idx + 1}</span>
                          <span className="font-medium text-text truncate">
                            {formatDefectTitle(b.label)}
                          </span>
                          <span className={`font-mono text-[10px] px-1 py-0.2 rounded-[2px] border ${badge.cls}`}>
                            {badge.label}
                          </span>
                        </div>
                        <span className="font-mono font-bold text-text shrink-0">
                          {Math.round(b.confidence * 100)}%
                        </span>
                      </button>

                      <div className="pt-1 flex items-center justify-between text-[11px] text-muted font-mono">
                        <span>Area: {b.area_pct ? `${b.area_pct}%` : `${b.areaPx} px`}</span>
                        <span className="text-emerald-600 dark:text-emerald-400 font-bold">On Road: Yes</span>
                      </div>
                    </div>
                  );
                })
              ) : inspection.error ? (
                <div className="p-6 text-center text-xs space-y-2">
                  <div className="font-bold text-[#D55E00]">Input Filter Notice</div>
                  <p className="text-muted leading-relaxed">{inspection.error}</p>
                  <button
                    type="button"
                    onClick={() => runDetection()}
                    className="px-3 py-1 rounded-[4px] text-xs font-mono border border-rule bg-surface text-text hover:bg-surface-raised cursor-pointer mt-2"
                  >
                    Retry Inspection
                  </button>
                </div>
              ) : (
                <div className="p-8 text-center text-xs space-y-1 text-muted">
                  <div className="font-serif font-medium text-text">Pristine Road Section</div>
                  <p>No bounding boxes detected on drivable road surface.</p>
                </div>
              )}
            </div>

            {/* Unsure Section for Review Items */}
            {unsureBoxes.length > 0 && (
              <div className="p-3 border-t border-rule bg-amber-500/5 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-bold text-amber-600 dark:text-amber-400 text-[11px] uppercase">
                    Unsure ({unsureBoxes.length} items)
                  </span>
                  <Link to="/review" className="text-[11px] text-link hover:underline font-mono">
                    Triage Queue &rarr;
                  </Link>
                </div>
                <p className="text-[11px] text-muted">
                  Confidence between 25% and 65%; flagged for human engineering sign-off.
                </p>
              </div>
            )}

            {/* Action Buttons: Create Work Order & Open Review */}
            <div className="p-3 border-t border-rule bg-surface-raised space-y-2">
              <Link
                to="/records"
                className="block w-full py-2 px-3 rounded-[4px] text-center text-xs font-sans font-semibold bg-text text-bg hover:opacity-90 transition-opacity"
              >
                Create Work Order
              </Link>
              <Link
                to="/review"
                className="block w-full py-1.5 px-3 rounded-[4px] text-center text-xs font-mono border border-rule bg-surface text-muted hover:text-text transition-colors"
              >
                Open Review Queue ({unsureBoxes.length} pending)
              </Link>
            </div>
          </div>
        </div>
      )}

      {/* Fullscreen Modal */}
      {isFullscreen && (
        <div className="fixed inset-0 z-50 bg-[#121311]/95 flex flex-col p-4 backdrop-blur-xs">
          <div className="flex items-center justify-between pb-3 border-b border-rule text-sm">
            <span className="font-serif font-bold text-white">{activeRoadName} ({activeChainage})</span>
            <button
              type="button"
              onClick={() => setIsFullscreen(false)}
              className="p-1 rounded-[4px] bg-surface text-text border border-rule cursor-pointer"
            >
              <Minimize2 className="w-4 h-4" />
            </button>
          </div>
          <div className="flex-1 flex items-center justify-center overflow-hidden mt-3">
            <div className="relative inline-block leading-none">
              <img
                src={activeImageSrc}
                alt={activeRoadName}
                className="block select-none"
                style={{ maxHeight: "calc(100vh - 100px)", maxWidth: "calc(100vw - 40px)" }}
              />
              {showBoxes && (
                <BoxOverlay
                  detections={inspection.boxes}
                  activeId={hoveredBoxId ?? selectedBoxId}
                  onHover={(id) => setHoveredBoxId(id)}
                  onSelect={(id) => setSelectedBoxId((prev) => (prev === id ? null : id))}
                  viewMode="boxes"
                />
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
