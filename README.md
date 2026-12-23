# ClassPulse AI – Assigned Teacher Monitoring System

## 1. Project Overview

ClassPulse AI is a classroom CCTV monitoring prototype developed using YOLO11n, Python and Streamlit.

It analyses sampled CCTV video frames to detect camera-specific assigned-teacher visual features and estimate teacher visibility/presence over the observed footage.

The prototype currently includes three camera-specific models:

- Camera 05: Teacher wearing a pink suit.
- Camera 7: Assigned teacher associated with green clothing.
- Camera 12: Assigned teacher associated with light-purple clothing.

These models detect learned visual features. They do not independently verify a person's identity.

## 2. Main Features

- Camera-specific YOLO11n detection models.
- Streamlit dashboard for CCTV video analysis.
- Annotated frame previews.
- Estimated detection percentage and detected duration.
- Class start status estimation.
- Conservative departure and return verification.
- Missed detections treated as Not Visible / Unverified, not confirmed absence.
- Manual class schedule and video start-time inputs.
- Class Start, Early End and Complete Class report downloads.
- Per-frame detection output.
- Evaluation report and model weights.

## 3. Technology Stack

- Python
- YOLO11n
- Ultralytics
- PyTorch
- OpenCV
- Streamlit
- Pandas
- NumPy
- FFmpeg

## 4. Project Structure

```text
ClassPulse_AI_Submission_Starter/
├── app.py
├── timetable.csv
├── requirements.txt
├── README.md
├── ANNOTATION_GUIDE.md
├── SUBMISSION_STATUS.md
├── models/
│   ├── best.pt
│   ├── best_camera7.pt
│   └── best_camera12.pt
├── dataset/
│   ├── final/
│   ├── v2_candidates/
│   ├── v2_source_frames/
│   ├── v3_camera7/
│   ├── v4_camera12/
│   └── identity_reference/
├── outputs/
│   ├── evidence/
│   └── reports/
├── runs/
│   └── detect/
└── src/
    ├── attendance_logic.py
    └── video_processing.py
```

## 5. Installation

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install FFmpeg if it is not already available.

On macOS:

```bash
brew install ffmpeg
```

## 6. Run the Dashboard

Start the application:

```bash
streamlit run app.py
```

Open the local Streamlit URL displayed in the terminal.

Select the appropriate camera/model, upload an authorised CCTV video, and enter the video start time and class schedule.

The current verified workflow analyses uploaded CCTV videos. Actual live camera or RTSP monitoring has not yet been verified.

The schedule values are entered manually. The included timetable.csv is a project data file and is not automatically loaded by the dashboard.

## 7. Model Weights

| Camera | Model weights | Target visual features |
|---|---|---|
| Camera 05 | models/best.pt | Pink-suit teacher |
| Camera 7 | models/best_camera7.pt | Green-clothing teacher |
| Camera 12 | models/best_camera12.pt | Light-purple-cl