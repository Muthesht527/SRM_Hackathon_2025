# detection_and_count.py
import os
import cv2
from ultralytics import YOLO
from collections import Counter

# load YOLO model once (nano = small & CPU friendly)
_MODEL = None

def load_model():
    global _MODEL
    if _MODEL is None:
        _MODEL = YOLO("yolov8n.pt")
    return _MODEL


def detect_and_count_objects(image_path, conf=0.35):
    """
    Detects all objects in the given image and counts how many of each class.
    Returns: (annotated_image_path, counts_dict, total_objects)
    """
    model = load_model()
    results = model.predict(source=image_path, conf=conf, verbose=False)

    r = results[0]
    img = cv2.imread(image_path)

    detections = []
    class_names = model.names

    for box, conf_score, cls in zip(r.boxes.xyxy, r.boxes.conf, r.boxes.cls):
        x1, y1, x2, y2 = map(int, box.tolist())
        cls_id = int(cls)
        cls_name = class_names.get(cls_id, str(cls_id))
        conf_score = float(conf_score)

        detections.append(cls_name)
        label = f"{cls_name} {conf_score:.2f}"

        cv2.rectangle(img, (x1, y1), (x2, y2), (0, 0, 255), 2)
        cv2.putText(img, label, (x1, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    # Count detected objects
    counts = Counter(detections)
    total = sum(counts.values())

    # Save annotated image
    detected_dir = os.path.join("static", "detected")
    os.makedirs(detected_dir, exist_ok=True)
    output_path = os.path.join(detected_dir, "detected_" + os.path.basename(image_path))
    cv2.imwrite(output_path, img)

    return output_path, dict(counts), total
