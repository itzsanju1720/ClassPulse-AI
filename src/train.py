"""
Fine-tune a small YOLO detector for the custom class: teacher.
Run from the project root: python src/train.py
Requires annotated images in dataset/final/images and YOLO-format labels.
"""
from ultralytics import YOLO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dataset" / "final" / "data.yaml"

def main():
    model = YOLO("yolo11n.pt")  # lightweight pretrained starting point
    model.train(
        data=str(DATA),
        epochs=60,
        imgsz=640,
        batch=2,
        device="mps",
        patience=15,
        seed=42,
        project=str(ROOT / "runs"),
        name="classpulse_teacher",
        plots=True,
        pretrained=True,
    )
    best = ROOT / "runs" / "classpulse_teacher" / "weights" / "best.pt"
    if best.exists():
        (ROOT / "models").mkdir(exist_ok=True)
        import shutil
        shutil.copy2(best, ROOT / "models" / "best.pt")
        print(f"Saved trained model to {ROOT / 'models' / 'best.pt'}")
    else:
        print("Training finished, but best.pt was not found. Check the runs folder.")

if __name__ == "__main__":
    main()
