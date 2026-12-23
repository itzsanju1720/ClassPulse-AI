
from pathlib import Path
from datetime import date
import sys
import tempfile

import streamlit as st
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from video_processing import (
    analyze_video,
    stream_video_simulation
)
from attendance_logic import calculate_class_results


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="ClassPulse AI",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 ClassPulse AI")
st.caption("Teacher Presence & Punctuality Monitoring System")


# --------------------------------------------------
# SIDEBAR SETTINGS
# --------------------------------------------------

with st.sidebar:
    st.header("Project settings")

    camera = st.selectbox(
        "Camera",
        ["Camera 05", "Camera 7", "Camera 12"]
    )

    if camera == "Camera 7":
        model_path = ROOT / "models" / "best_camera7.pt"
        detection_class = "assigned_teacher_camera7"

    elif camera == "Camera 12":
        model_path = ROOT / "models" / "best_camera12.pt"
        detection_class = "assigned_teacher_camera12"

    else:
        model_path = ROOT / "models" / "best.pt"
        detection_class = "teacher"

    st.write(f"Detection class: `{detection_class}`")
    st.caption(f"Selected model: {camera}")

    confidence = st.slider(
        "Detection confidence threshold",
        0.10,
        0.90,
        0.20,
        0.05
    )

    sample_rate = st.selectbox(
        "Analyze one frame every",
        [0.5, 1.0, 2.0, 5.0],
        index=1
    )

    confirmation = st.number_input(
        "Absence confirmation (seconds)",
        30,
        600,
        120,
        30
    )


# --------------------------------------------------
# AUTHORISATION NOTICE
# --------------------------------------------------

st.info(
    "Use only authorised CCTV footage. This prototype is not "
    "an official attendance or disciplinary system."
)

if not model_path.exists():
    st.error(f"Model not found: {model_path}")


# --------------------------------------------------
# CLASS DETAILS
# --------------------------------------------------

st.subheader("1. Class details")

c1, c2, c3 = st.columns(3)

with c1:
    room = st.text_input("Room", "Block G")

with c2:
    camera_info = st.text_input("Camera location", camera)

with c3:
    teacher = st.text_input(
        "Assigned teacher ID/name",
        "TCH-01"
    )

c4, c5, c6 = st.columns(3)

with c4:
    class_date = st.date_input(
        "Class date",
        date(2026, 10, 31)
    )

with c5:
    scheduled_start = st.text_input(
        "Scheduled start (HH:MM)",
        "14:00"
    )

with c6:
    scheduled_end = st.text_input(
        "Scheduled end (HH:MM)",
        "17:08"
    )

video_start = st.text_input(
    "Wall-clock time of video frame 0 (HH:MM:SS)",
    "14:02:14"
)


# --------------------------------------------------
# VIDEO UPLOAD
# --------------------------------------------------

video = st.file_uploader(
    "Upload authorised classroom video",
    type=["mp4", "avi", "mov", "mkv"]
)


# --------------------------------------------------
# VIDEO-BASED LIVE SIMULATION
# --------------------------------------------------

st.divider()

st.subheader("2. Video-based Live Monitoring Simulation")

st.warning(
    "Simulation mode: this plays uploaded CCTV footage and "
    "runs detection on its frames. It is NOT a real-time "
    "CCTV or RTSP connection."
)

playback_speed = st.selectbox(
    "Simulation playback speed",
    [1.0, 2.0, 4.0],
    index=1,
    format_func=lambda x: f"{x:g}x"
)

if st.button(
    "Start Live Simulation",
    disabled=(video is None or not model_path.exists())
):

    simulation_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=Path(video.name).suffix
        ) as tmp:

            tmp.write(video.getbuffer())
            simulation_path = tmp.name

        st.info("Live simulation started.")

        frame_placeholder = st.empty()
        status_placeholder = st.empty()
        time_placeholder = st.empty()

        for packet in stream_video_simulation(
            simulation_path,
            model_path,
            confidence=float(confidence),
            playback_speed=float(playback_speed)
        ):

            frame_placeholder.image(
                packet["frame"],
                channels="BGR",
                caption="Live Monitoring Simulation",
                use_container_width=True
            )

            if packet["detected"]:

                status_placeholder.success(
                    "ASSIGNED TEACHER DETECTED | "
                    f"Confidence: {packet['confidence']:.2f}"
                )

            else:

                status_placeholder.warning(
                    "NOT VISIBLE / UNVERIFIED — "
                    "not confirmed absent"
                )

            time_placeholder.caption(
                "Video elapsed: "
                f"{packet['elapsed_seconds']:.1f} seconds"
            )

        st.success("Video simulation finished.")

    except Exception as e:

        st.error(f"Simulation failed: {e}")

    finally:

        if (
            simulation_path
            and Path(simulation_path).exists()
        ):
            Path(simulation_path).unlink()


# --------------------------------------------------
# COMPLETE VIDEO ANALYSIS
# --------------------------------------------------

st.divider()

st.subheader("3. Complete Classroom Video Analysis")

if st.button(
    "Analyze classroom video",
    type="primary",
    disabled=(video is None or not model_path.exists())
):

    video_path = None

    try:

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=Path(video.name).suffix
        ) as tmp:

            tmp.write(video.getbuffer())
            video_path = tmp.name

        with st.spinner(
            "Analyzing sampled video frames. "
            "Long CCTV videos may take time..."
        ):

            detections, preview_frames, duration = analyze_video(
                video_path,
                model_path,
                sample_every_seconds=float(sample_rate),
                confidence=float(confidence)
            )

            summary = calculate_class_results(
                detections,
                video_start,
                scheduled_start,
                scheduled_end,
                confirmation_seconds=int(confirmation)
            )

        # Save results for Streamlit reruns.

        st.session_state["classpulse_summary"] = summary
        st.session_state["classpulse_detections"] = detections
        st.session_state["classpulse_preview"] = preview_frames

        st.session_state["classpulse_metadata"] = {
            "date": str(class_date),
            "room": room,
            "camera": camera,
            "teacher": teacher,
            "scheduled_start": scheduled_start,
            "scheduled_end": scheduled_end,
            "video_start": video_start,
            "video_name": video.name,
            "video_duration_seconds": duration
        }

        st.success("Video analysis completed successfully.")

    except Exception as e:

        st.error(f"Analysis failed: {e}")

    finally:

        if video_path and Path(video_path).exists():
            Path(video_path).unlink()


# --------------------------------------------------
# DISPLAY LATEST ANALYSIS
# --------------------------------------------------

if "classpulse_summary" in st.session_state:

    summary = st.session_state["classpulse_summary"]

    detections = st.session_state["classpulse_detections"]

    preview_frames = st.session_state["classpulse_preview"]

    meta = st.session_state["classpulse_metadata"]

    st.divider()

    st.subheader("4. Class performance summary")

    a, b, c, d = st.columns(4)

    a.metric(
        "Estimated teacher presence",
        f"{summary['presence_percentage']}%"
    )

    b.metric(
        "75% criterion",
        summary["meets_75_percent"]
    )

    c.metric(
        "Estimated detected time",
        f"{summary['estimated_presence_minutes']} min"
    )

    d.metric(
        "Observed footage",
        f"{summary['observed_minutes']} min"
    )


    # --------------------------------------------------
    # CLASS STATUS
    # --------------------------------------------------

    st.subheader("5. Class status")

    s1, s2 = st.columns(2)

    with s1:

        st.write(
            "**Start status:**",
            summary["start_status"]
        )

        st.write(
            "**First detection:**",
            summary["actual_start"]
        )

        st.write(
            "**Scheduled start:**",
            meta["scheduled_start"]
        )

    with s2:

        st.write(
            "**End status:**",
            summary["end_status"]
        )

        st.write(
            "**Departure verification:**",
            summary["early_departure"]
        )

        st.write(
            "**Return verification:**",
            summary["return_time"]
        )


    if summary["footage_complete"]:

        st.success(
            "Footage covers the complete scheduled class period."
        )

    else:

        st.warning(
            "Incomplete footage: the full scheduled class period "
            "was not covered. Attendance and departure conclusions "
            "need review."
        )


    st.caption(
        "Presence is estimated from sampled model detections. "
        "A missed detection does not necessarily mean the teacher "
        "was absent."
    )


    # --------------------------------------------------
    # COMMON REPORT METADATA
    # --------------------------------------------------

    common = {
        "date": meta["date"],
        "room": meta["room"],
        "camera": meta["camera"],
        "assigned_teacher": meta["teacher"],
        "video_file": meta["video_name"],
        "scheduled_start": meta["scheduled_start"],
        "scheduled_end": meta["scheduled_end"],
        "footage_complete": summary["footage_complete"]
    }


    # --------------------------------------------------
    # CLASS START REPORT
    # --------------------------------------------------

    st.divider()

    st.subheader("6. Class Start Report")

    start_report = {
        **common,
        "actual_first_detection": summary["actual_start"],
        "class_start_status": summary["start_status"]
    }

    start_df = pd.DataFrame([start_report])

    st.dataframe(
        start_df,
        use_container_width=True
    )

    st.download_button(
        "Download Class Start Report",
        start_df.to_csv(index=False),
        file_name="classpulse_class_start_report.csv",
        mime="text/csv",
        key="download_start_report"
    )


    # --------------------------------------------------
    # EARLY END REPORT
    # --------------------------------------------------

    st.divider()

    st.subheader("7. Early End Report")

    early_report = {
        **common,
        "departure_verification": summary["early_departure"],
        "return_verification": summary["return_time"],
        "end_status": summary["end_status"],
        "confirmation_seconds": summary["confirmation_seconds"],
        "estimated_presence_minutes": summary["estimated_presence_minutes"],
        "presence_percentage": summary["presence_percentage"]
    }

    early_df = pd.DataFrame([early_report])

    st.dataframe(
        early_df,
        use_container_width=True
    )

    st.download_button(
        "Download Early End Report",
        early_df.to_csv(index=False),
        file_name="classpulse_early_end_report.csv",
        mime="text/csv",
        key="download_early_report"
    )


    # --------------------------------------------------
    # COMPLETE CLASS REPORT
    # --------------------------------------------------

    st.divider()

    st.subheader("8. Complete Class Report")

    class_report = {
        **common,
        "actual_start": summary["actual_start"],
        "start_status": summary["start_status"],
        "departure_verification": summary["early_departure"],
        "return_verification": summary["return_time"],
        "end_status": summary["end_status"],
        "estimated_presence_minutes": summary["estimated_presence_minutes"],
        "presence_percentage": summary["presence_percentage"],
        "meets_75_percent": summary["meets_75_percent"],
        "observed_minutes": summary["observed_minutes"],
        "sampling_interval_seconds": summary["sampling_interval_seconds"]
    }

    class_df = pd.DataFrame([class_report])

    st.dataframe(
        class_df,
        use_container_width=True
    )

    st.download_button(
        "Download Complete Class Report",
        class_df.to_csv(index=False),
        file_name="classpulse_complete_class_report.csv",
        mime="text/csv",
        key="download_class_report"
    )


    # --------------------------------------------------
    # PER-FRAME DETECTION REPORT
    # --------------------------------------------------

    st.subheader("9. Per-frame Detection Report")

    st.dataframe(
        detections.head(1000),
        use_container_width=True
    )

    st.download_button(
        "Download Per-frame Detection CSV",
        detections.to_csv(index=False),
        file_name="classpulse_frame_detections.csv",
        mime="text/csv",
        key="download_detections"
    )


    # --------------------------------------------------
    # ANNOTATED PREVIEW FRAMES
    # --------------------------------------------------

    st.subheader("10. Sample Annotated Frames")

    if preview_frames:

        valid_frames = [
            frame
            for frame in preview_frames
            if frame is not None
            and getattr(frame, "size", 0) > 0
        ]

        if valid_frames:

            cols = st.columns(min(4, len(valid_frames)))

            for i, frame in enumerate(valid_frames):

                cols[i % len(cols)].image(
                    frame,
                    channels="BGR",
                    caption=f"Sample {i + 1}",
                    use_container_width=True
                )

        else:

            st.warning(
                "No valid annotated preview frames were generated."
            )

    else:

        st.warning("No preview frames are available.")


# --------------------------------------------------
# MODEL LIMITATIONS
# --------------------------------------------------

st.divider()

camera_name = st.session_state.get(
    "classpulse_metadata", {}
).get("camera", "Unknown")


if camera_name == "Camera 12":

    limitation = (
        "Camera 12 experimental model: detects visual features of "
        "the assigned teacher, not verified personal identity. "
        "Desk occlusion and poor visibility can cause missed "
        "detections. Attendance requires manual review."
    )

elif camera_name == "Camera 7":

    limitation = (
        "Camera 7 experimental model: detects visual features "
        "associated with the assigned teacher, not verified "
        "personal identity. Missed detections and occlusion "
        "require manual review."
    )

else:

    limitation = (
        "Camera 05 V1 model: detects a visual teacher class and "
        "does not independently verify personal identity. "
        "Missed detections and occlusion require manual review."
    )


st.caption(limitation)
