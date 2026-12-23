
cp src/attendance_logic.py src/attendance_logic_backup.py

cat > src/attendance_logic.py <<'PY'
"""ClassPulse attendance calculations with scheduled-time and footage checks."""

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
        sched_end += 24 * 3600

    if video_start_sec < sched_start - 12 * 3600:
        video_start_sec += 24 * 3600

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
    df["present"] = df["teacher_present"].astype(bool)

    if len(df) > 1:
        differences = df["elapsed_seconds"].diff().dropna()
        step = float(differences.median())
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

    # Count presence only inside the scheduled class period.
    present_seconds = 0.0
    runs = []
    current_state = None
    run_start = None
    run_end = None
    run_duration = 0.0
    previous_time = None

    for _, row in df.iterrows():
        timestamp = float(row["wall_seconds"])
        interval_start = max(timestamp, sched_start)
        interval_end = min(timestamp + step, sched_end)

        if interval_end <= interval_start:
            continue

        state = bool(row["present"])
        duration = interval_end - interval_start

        if state:
            present_seconds += duration

        continuous = (
            previous_time is not None
            and timestamp - previous_time <= step * 1.5
        )

        if current_state is None:
            current_state = state
            run_start = interval_start
            run_end = interval_end
            run_duration = duration

        elif state == current_state and continuous:
            run_end = interval_end
            run_duration += duration

        else:
            runs.append({
                "present": current_state,
                "start": run_start,
                "end": run_end,
                "duration": run_duration
            })
            current_state = state
            run_start = interval_start
            run_end = interval_end
            run_duration = duration

        previous_time = timestamp

    if current_state is not None:
        runs.append({
            "present": current_state,
            "start": run_start,
            "end": run_end,
            "duration": run_duration
        })

    presence_pct = min(
        100.0, present_seconds / class_duration * 100.0
    )

    # First detected presence within scheduled hours.
    present_runs = [r for r in runs if r["present"]]
    actual_start = (
        present_runs[0]["start"] if present_runs else None
    )

    if actual_start is None:
        if footage_start <= sched_start and footage_end >= sched_start + 900:
            start_status = "Not attended (no detection in first 15 minutes)"
        else:
            start_status = "No data / incomplete footage"
    elif actual_start <= sched_start + 300:
        start_status = "Started on time"
    elif actual_start <= sched_start + 900:
        start_status = "Late start"
    else:
        start_status = "Not attended (first detection after 15 minutes)"

    # Confirm departure only when absence is continuously observed.
    early_departure = None
    return_time = None
    confirmed_departure = False

    for run in runs:
        if (
            not run["present"]
            and not confirmed_departure
            and run["start"] > (actual_start if actual_start is not None else sched_start)
            and run["duration"] >= confirmation_seconds
            and run["start"] < sched_end - 300
        ):
            early_departure = run["start"]
            confirmed_departure = True

        elif (
            run["present"]
            and confirmed_departure
            and return_time is None
            and run["duration"] >= confirmation_seconds
        ):
            return_time = run["start"]

    if not footage_complete:
        end_status = "Incomplete footage"
    elif early_departure is not None:
        end_status = "Ended early"
    else:
        end_status = "Ended on time / no early departure confirmed"

    def fmt(seconds):
        if seconds is None:
            return "Not detected"
        seconds = int(seconds) % (24 * 3600)
        return (
            f"{seconds // 3600:02d}:"
            f"{(seconds % 3600) // 60:02d}:"
            f"{seconds % 60:02d}"
        )

    return {
        "start_status": start_status,
        "actual_start": fmt(actual_start),
        "end_status": end_status,
        "early_departure": fmt(early_departure),
        "return_time": fmt(return_time),
        "estimated_presence_minutes": round(present_seconds / 60, 2),
        "presence_percentage": round(presence_pct, 2),
        "meets_75_percent": "YES" if presence_pct >= 75 else "NO",
        "sampling_interval_seconds": round(step, 2),
        "confirmation_seconds": confirmation_seconds,
        "footage_complete": footage_complete,
        "observed_minutes": round(observed_seconds / 60, 2),
    }
PY

python -m py_compile src/attendance_logic.py
