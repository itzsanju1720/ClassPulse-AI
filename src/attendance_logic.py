"""Conservative ClassPulse attendance calculations.

A missed visual detection is NOT treated as confirmed absence.
"""

import pandas as pd


def _clock_to_seconds(value):
    parts = list(map(int, str(value).split(":")))
    if len(parts) not in (2, 3):
        raise ValueError("Time must be HH:MM or HH:MM:SS")

    h, m = parts[:2]
    s = parts[2] if len(parts) == 3 else 0

    if h > 23 or m > 59 or s > 59:
        raise ValueError("Invalid clock time")

    return h * 3600 + m * 60 + s


def calculate_class_results(
    detections,
    video_start_clock,
    scheduled_start,
    scheduled_end,
    confirmation_seconds=120
):
    if detections.empty:
        raise ValueError("No detection rows to summarize.")

    required = {"elapsed_seconds", "teacher_present"}
    if not required.issubset(detections.columns):
        raise ValueError("Detection data is missing required columns.")

    video_start_sec = _clock_to_seconds(video_start_clock)
    sched_start = _clock_to_seconds(scheduled_start)
    sched_end = _clock_to_seconds(scheduled_end)

    if sched_end <= sched_start:
        sched_end += 86400

    if video_start_sec < sched_start - 43200:
        video_start_sec += 86400

    class_duration = sched_end - sched_start

    df = detections.copy()
    df["elapsed_seconds"] = pd.to_numeric(
        df["elapsed_seconds"], errors="coerce"
    )
    df = df.dropna(subset=["elapsed_seconds"])
    df = df.sort_values("elapsed_seconds")
    df = df.drop_duplicates(subset=["elapsed_seconds"])

    if df.empty:
        raise ValueError("No valid detection timestamps.")

    df["wall_seconds"] = video_start_sec + df["elapsed_seconds"]
    df["present"] = df["teacher_present"].fillna(False).astype(bool)

    if len(df) > 1:
        step = float(df["elapsed_seconds"].diff().dropna().median())
    else:
        step = 1.0

    step = max(0.1, min(step, 10.0))

    footage_start = video_start_sec
    footage_end = (
        video_start_sec + float(df["elapsed_seconds"].max()) + step
    )

    observed_start = max(footage_start, sched_start)
    observed_end = min(footage_end, sched_end)
    observed_seconds = max(0.0, observed_end - observed_start)

    footage_complete = (
        footage_start <= sched_start
        and footage_end >= sched_end
    )

    present_seconds = 0.0
    first_detection = None

    for _, row in df.iterrows():
        timestamp = float(row["wall_seconds"])
        interval_start = max(timestamp, sched_start)
        interval_end = min(timestamp + step, sched_end)

        if interval_end <= interval_start:
            continue

        if bool(row["present"]):
            present_seconds += interval_end - interval_start

            if first_detection is None:
                first_detection = interval_start

    presence_pct = min(
        100.0,
        present_seconds / class_duration * 100.0
    )

    def fmt(seconds):
        if seconds is None:
            return "Not detected"

        seconds = int(seconds) % 86400
        return (
            f"{seconds // 3600:02d}:"
            f"{(seconds % 3600) // 60:02d}:"
            f"{seconds % 60:02d}"
        )

    if first_detection is None:
        start_status = "Unverified - no visual detection"
    elif first_detection <= sched_start + 300:
        start_status = "First visual detection on time"
    else:
        start_status = "First visual detection late; punctuality unverified"

    if not footage_complete:
        end_status = "Incomplete footage - departure unverified"
    else:
        end_status = "Departure cannot be verified from visual detections"

    return {
        "start_status": start_status,
        "actual_start": fmt(first_detection),
        "end_status": end_status,
        "early_departure": "Not verifiable",
        "return_time": "Not verifiable",
        "estimated_presence_minutes": round(present_seconds / 60, 2),
        "presence_percentage": round(presence_pct, 2),
        "meets_75_percent": "YES" if presence_pct >= 75 else "NO",
        "sampling_interval_seconds": round(step, 2),
        "confirmation_seconds": confirmation_seconds,
        "footage_complete": footage_complete,
        "observed_minutes": round(observed_seconds / 60, 2),
    }
