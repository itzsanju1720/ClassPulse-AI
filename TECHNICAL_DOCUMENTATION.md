# ClassPulse AI – Technical Documentation

## 1. Project Overview
ClassPulse AI is a camera-specific AI classroom monitoring application.
It uses YOLO11 object detection models to detect the assigned teacher
in classroom CCTV video footage.

## 2. System Architecture
1. User selects a classroom camera and uploads CCTV footage.
2. The application selects the corresponding trained YOLO model.
3. Video frames are processed using FFmpeg and computer vision.
4. The model detects the assigned teacher's visual features.
5. Attendance logic calculates estimated detected presence.
6. The Streamlit dashboard displays results and generates reports.

## 3. Models
- Camera 05: models/best.pt
- Camera 7: models/best_camera7.pt
- Camera 12: models/best_camera12.pt

All models use YOLO11n architecture.

## 4. Dataset
Camera 05:
- Train: 125 images
- Validation: 57 images
- Test: 43 images

Camera 7:
- Train: 276 images
- Validation: 96 images
- Test: 94 images

Camera 12:
- Train: 124 images
- Validation: 27 images
- Test: 26 images

Datasets contain annotated teacher images and negative/background samples.

## 5. Test Evaluation

| Camera | Precision | Recall | F1 | mAP50 | mAP50-95 |
|---|---:|---:|---:|---:|---:|
| Camera 05 | 100% | 94.54% | 97.19% | 100% | 43.21% |
| Camera 7 | 80.89% | 70.59% | 75.39% | 77.89% | 32.28% |
| Camera 12 | 85.37% | 63.64% | 72.92% | 74.63% | 37.10% |

F1 scores are calculated from the reported test precision and recall.

## 6. Application Features
- Camera-specific teacher detection.
- Video-based monitoring simulation.
- Per-frame detection output.
- Estimated class presence percentage.
- 75% threshold indicator.
- Class Start Report.
- Early End Report.
- Complete Class Report.

## 7. Technology Stack
Python, YOLO11, PyTorch, OpenCV, FFmpeg, Streamlit and Pandas.

## 8. Assumptions and Limitations
- Models detect camera-specific visual appearance, not verified personal identity.
- Staff ID badge recognition is not implemented.
- Camera 12 has desk occlusion and visibility limitations.
- Missed detections are treated as unverified, not confirmed absence.
- Presence percentage is an estimate and requires manual review.
- Camera 7 and Camera 12 datasets are small.
- Camera 12 random split may contain visually similar frames across splits.
- Current application analyses uploaded CCTV videos.
- Video-based live simulation is provided; actual RTSP/live CCTV integration
  has not been verified.
- Incomplete footage cannot establish full-class attendance.

## 9. Execution
Install dependencies:

pip install -r requirements.txt

Run application:

streamlit run app.py
