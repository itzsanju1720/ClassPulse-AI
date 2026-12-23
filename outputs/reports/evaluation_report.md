# ClassPulse AI – Model Evaluation Report

## 1. Project Overview
ClassPulse AI is a camera-specific classroom CCTV monitoring prototype using YOLO11n, Python and Streamlit. It detects learned visual features of the assigned teacher and estimates detected presence from sampled frames. It does not independently verify personal identity.

## 2. Model Configuration
- Architecture: YOLO11n
- Task: Object detection
- Training epochs: 60
- Image size: 640
- Training device: Apple MPS
- Camera-specific models: Camera 05, Camera 7 and Camera 12

## 3. Camera 05 – Original Model
Weights: models/best.pt

Dataset: 225 images, 147 teacher instances.

| Split | Images | Instances |
|---|---:|---:|
| Train | 125 | 107 |
| Validation | 57 | 20 |
| Test | 43 | 20 |

Validation metrics:

| Metric | Result |
|---|---:|
| Precision | 94.7% |
| Recall | 89.5% |
| mAP@0.5 | 93.9% |
| mAP@0.5:0.95 | 57.1% |

Held-out test metrics:

| Metric | Result |
|---|---:|
| Precision | 100% |
| Recall | 94.5% |
| mAP@0.5 | 100% |
| mAP@0.5:0.95 | 43.2% |

## 4. Camera 7 – Experimental Model
Weights: models/best_camera7.pt
Dataset: dataset/v3_camera7/

| Split | Images | Positive images |
|---|---:|---:|
| Train | 276 | 98 |
| Validation | 96 | 32 |
| Test | 94 | 34 |

Test metrics:

| Metric | Result |
|---|---:|
| Precision | 80.89% |
| Recall | 70.59% |
| mAP@0.5 | 77.89% |
| mAP@0.5:0.95 | 32.28% |

## 5. Camera 12 – Experimental Model
Weights: models/best_camera12.pt
Dataset: dataset/v4_camera12/

| Split | Images | Positive images |
|---|---:|---:|
| Train | 124 | 51 |
| Validation | 27 | 11 |
| Test | 26 | 11 |

Test metrics:

| Metric | Result |
|---|---:|
| Precision | 85.4% |
| Recall | 63.6% |
| mAP@0.5 | 74.6% |
| mAP@0.5:0.95 | 37.1% |

Camera 7 and Camera 12 test sets are small. Camera 12 uses a random split from one source recording, so similar frames may occur across splits. These results are preliminary and do not establish independent real-world generalisation.

## 6. CCTV Demonstration and Attendance Estimation
The application processes sampled CCTV frames and calculates estimated detected-presence time and percentage.

A positive detection means the model detected the target visual appearance in a sampled frame. A missed detection does not prove that the teacher was absent.

The earlier Camera 05 demonstration reported 32.3% estimated detection and 60.73 minutes of detected time. These are historical model estimates, not verified attendance.

Departure and return cannot be confirmed from missed detections alone. Incomplete footage must be reported as incomplete, and the 75% criterion is an estimated detection threshold rather than ground-truth attendance.

## 7. Limitations
- Datasets are relatively small and camera-specific.
- Models detect visual features, not verified personal identity.
- Staff ID badge information is unavailable.
- Camera 12 has desk-occlusion and visibility limitations.
- Missed detections may occur due to occlusion, camera angle and lighting.
- Test metrics do not establish performance on unseen teachers or environments.
- Camera 12's random split may include visually similar frames across splits.
- Attendance estimates require manual review.
- Incomplete footage cannot establish full-class attendance.
- CCTV must be processed with institutional authorisation and privacy safeguards.

## 8. Conclusion
ClassPulse demonstrates camera-specific teacher-appearance detection, sampled CCTV analysis and downloadable monitoring reports. Further independent evaluation, more diverse annotated data and reliable identity verification are needed before operational deployment.

## Final Test Evaluation Evidence

Final test-set evaluation plots and prediction examples are saved in `outputs/evidence/evaluation/`.

Each camera folder contains:
- `BoxP_curve.png` — Precision curve
- `BoxR_curve.png` — Recall curve
- `BoxF1_curve.png` — F1 curve
- `BoxPR_curve.png` — Precision-Recall curve
- `confusion_matrix.png` and `confusion_matrix_normalized.png`
- `val_batch*_labels.jpg` and `val_batch*_pred.jpg` — ground-truth and model prediction examples

### Final test metrics

| Camera | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
|---|---:|---:|---:|---:|
| Camera 05 | 100.00% | 94.54% | 100.00% | 43.21% |
| Camera 7 | 80.89% | 70.59% | 77.89% | 32.28% |
| Camera 12 | 85.37% | 63.64% | 74.63% | 37.10% |

These results are from the available camera-specific test sets. The datasets are small, and the metrics should not be interpreted as proof of generalisation to unseen cameras or teachers.

## Test F1-Score

| Camera | Test Precision | Test Recall | Calculated F1-Score |
|---|---:|---:|---:|
| Camera 05 | 100% | 94.54% | 97.19% |
| Camera 7 | 80.89% | 70.59% | 75.39% |
| Camera 12 | 85.37% | 63.64% | 72.92% |

Note: F1-scores are calculated from the reported test precision and recall.

