
"""FFmpeg-based video inference helpers for ClassPulse."""

from pathlib import Path
import json
import shutil
import subprocess
import tempfile

import cv2
import numpy as np
import pandas as pd
from ultralytics import YOLO


def analyze_video(
    video_path,
    model_path,
    sample_every_seconds=1.0,
    confidence=0.20
):
    """
    Analyse sampled video frames using FFmpeg and YOLO.

    FFmpeg handles video decoding to avoid the OpenCV HEVC
    sequential-decoding issue found in the original CCTV footage.

    Returns:
        detections DataFrame, annotated preview frames, video duration
    """

    video_path = str(video_path)
    model_path = str(model_path)

    if shutil.which("ffmpeg") is None:
        raise RuntimeError("FFmpeg is not installed or not available in PATH.")

    if shutil.which("ffprobe") is None:
        raise RuntimeError("FFprobe is not installed or not available in PATH.")

    if sample_every_seconds <= 0:
        raise ValueError("Sample interval must be greater than zero.")

    # Get video information using FFprobe.
    probe_command = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height:format=duration",
        "-of", "json",
        video_path
    ]

    probe = subprocess.run(
        probe_command,
        capture_output=True,
        text=True,
        check=True
    )

    video_info = json.loads(probe.stdout)

    if not video_info.get("streams"):
        raise RuntimeError("No video stream found in the uploaded file.")

    width = int(video_info["streams"][0]["width"])
    height = int(video_info["streams"][0]["height"])
    duration = float(video_info["format"]["duration"])

    # Load trained YOLO model.
    model = YOLO(model_path)

    # FFmpeg extracts sampled video frames as raw BGR images.
    output_fps = 1.0 / float(sample_every_seconds)

    ffmpeg_command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-i", video_path,
        "-map", "0:v:0",
        "-an",
        "-vf", f"fps={output_fps:.8g}",
        "-f", "rawvideo",
        "-pix_fmt", "bgr24",
        "pipe:1"
    ]

    rows = []
    annotated = []

    frame_size = width * height * 3
    frame_number = 0

    # Store FFmpeg error output temporarily.
    with tempfile.TemporaryFile() as error_log:

        process = subprocess.Popen(
            ffmpeg_command,
            stdout=subprocess.PIPE,
            stderr=error_log
        )

        try:
            while True:
                # Read one complete raw frame from FFmpeg.
                frame_data = bytearray()

                while len(frame_data) < frame_size:
                    chunk = process.stdout.read(
                        frame_size - len(frame_data)
                    )

                    if not chunk:
                        break

                    frame_data.extend(chunk)

                if len(frame_data) == 0:
                    break

                if len(frame_data) != frame_size:
                    raise RuntimeError(
                        "Incomplete video frame received from FFmpeg."
                    )

                frame = np.frombuffer(
                    frame_data,
                    dtype=np.uint8
                ).reshape((height, width, 3)).copy()

                # Run YOLO inference.
                result = model.predict(
                    frame,
                    conf=float(confidence),
                    imgsz=640,
                    verbose=False
                )[0]

                found = False
                best_conf = None

                if result.boxes is not None:
                    for box in result.boxes:
                        cls_id = int(box.cls[0].item())
                        label = result.names.get(
                            cls_id, str(cls_id)
                        )

                        if label.lower() in ("teacher", "assigned_teacher_camera7", "assigned_teacher_camera12"):
                            found = True

                            current_conf = float(
                                box.conf[0].item()
                            )

                            if (
                                best_conf is None
                                or current_conf > best_conf
                            ):
                                best_conf = current_conf

                elapsed = frame_number * float(
                    sample_every_seconds
                )

                rows.append({
                    "elapsed_seconds": elapsed,
                    "elapsed_time": str(
                        pd.to_timedelta(elapsed, unit="s")
                    ),
                    "teacher_present": found,
                    "confidence": best_conf
                })

                # Keep only the first 8 annotated frames.
                if len(annotated) < 8:
                    annotated.append(result.plot())

                frame_number += 1

        finally:
            if process.stdout:
                process.stdout.close()

            return_code = process.wait()

        if return_code != 0:
            error_log.seek(0)
            error_message = error_log.read().decode(
                "utf-8", errors="replace"
            )

            raise RuntimeError(
                "FFmpeg video processing failed: "
                + error_message[-2000:]
            )

    detections = pd.DataFrame(rows)

    if detections.empty:
        raise RuntimeError("No video frames were processed.")

    # Verify that sampled frames cover almost the full video.
    last_sample_time = float(
        detections.iloc[-1]["elapsed_seconds"]
    )

    if duration - last_sample_time > (
        sample_every_seconds + 2
    ):
        raise RuntimeError(
            f"Video processing appears incomplete. "
            f"Video duration: {duration:.1f}s, "
            f"last sampled frame: {last_sample_time:.1f}s."
        )

    return detections, annotated, duration


def stream_video_simulation(
    video_path,
    model_path,
    confidence=0.20,
    playback_speed=1.0
):
    """
    Generate annotated frames for video-based live simulation.
    This is not an actual live CCTV/RTSP stream.
    """
    import time

    video_path = str(video_path)
    model = YOLO(str(model_path))

    probe_command = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "json", video_path
    ]

    probe = subprocess.run(
        probe_command,
        capture_output=True,
        text=True,
        check=True
    )

    info = json.loads(probe.stdout)
    width = int(info["streams"][0]["width"])
    height = int(info["streams"][0]["height"])

    ffmpeg_command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-i", video_path,
        "-map", "0:v:0", "-an",
        "-vf", "fps=2",
        "-f", "rawvideo", "-pix_fmt", "bgr24",
        "pipe:1"
    ]

    frame_size = width * height * 3
    frame_number = 0

    with tempfile.TemporaryFile() as error_log:
        process = subprocess.Popen(
            ffmpeg_command,
            stdout=subprocess.PIPE,
            stderr=error_log
        )

        try:
            while True:
                data = bytearray()

                while len(data) < frame_size:
                    chunk = process.stdout.read(
                        frame_size - len(data)
                    )
                    if not chunk:
                        break
                    data.extend(chunk)

                if not data:
                    break

                if len(data) != frame_size:
                    raise RuntimeError("Incomplete frame received.")

                frame = np.frombuffer(
                    data, dtype=np.uint8
                ).reshape((height, width, 3)).copy()

                result = model.predict(
                    frame,
                    conf=float(confidence),
                    imgsz=640,
                    verbose=False
                )[0]

                found = False
                best_conf = None

                for box in result.boxes or []:
                    cls_id = int(box.cls[0].item())
                    label = result.names.get(cls_id, str(cls_id))

                    if label.lower() in (
                        "teacher",
                        "assigned_teacher_camera7",
                        "assigned_teacher_camera12"
                    ):
                        found = True
                        score = float(box.conf[0].item())
                        best_conf = max(
                            best_conf or 0.0, score
                        )

                elapsed = frame_number * 0.5
                annotated_frame = result.plot()

                yield {
                    "frame": annotated_frame,
                    "detected": found,
                    "confidence": best_conf,
                    "elapsed_seconds": elapsed
                }

                frame_number += 1
                time.sleep(0.5 / max(float(playback_speed), 0.1))

        finally:
            if process.stdout:
                process.stdout.close()

            return_code = process.wait()

        if return_code != 0:
            error_log.seek(0)
            message = error_log.read().decode(
                "utf-8", errors="replace"
            )
            raise RuntimeError(
                "Simulation decoding failed: " + message[-1500:]
            )
