import sys
from pathlib import Path
from typing import List

import cv2

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from interfaces import Detection
from stream import (
    StreamConfig,
    create_detector,
    create_source,
    detection_video_stream,
)


def draw_detections(frame, detections: List[Detection]):
    output = frame.copy()
    for det in detections:
        x1, y1, x2, y2 = det.bbox
        cv2.rectangle(output, (x1, y1), (x2, y2), (0, 200, 255), 2)
        label = f"{det.label} {det.confidence:.2f}"
        cv2.putText(
            output,
            label,
            (x1, max(0, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 200, 255),
            2,
            cv2.LINE_AA,
        )
    return output


def main():
    config = StreamConfig(
        model_path=r"D:\store\code\visual-interview\visual-interview-back\py-back\src\utils\yolostream\yolo11n.pt",
        device="cude",
    )
    detector = create_detector(config)
    source = create_source(config)

    cv2.namedWindow("Raw", cv2.WINDOW_NORMAL)
    cv2.namedWindow("Detected", cv2.WINDOW_NORMAL)
    try:
        for frame, detections, json_text in detection_video_stream(detector, source):
            print(json_text)
            cv2.imshow("Raw", frame)
            cv2.imshow("Detected", draw_detections(frame, detections))
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q")):
                break
    finally:
        if hasattr(detector, "close"):
            detector.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
