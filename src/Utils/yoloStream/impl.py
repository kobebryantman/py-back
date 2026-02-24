# detectors/ultralytics_impl.py
from ultralytics import YOLO
from typing import Optional, Sequence, List
import cv2
import numpy as np
from interfaces import Detector, Detection

class UltralyticsDetector(Detector):
    def __init__(
            self,
            model_path: str,
            device: Optional[str] = None,
            conf: float = 0.25,
            iou: float = 0.45,
    ):
        self._model = YOLO(model_path)
        self._device = device
        self._conf = conf
        self._iou = iou

    def detect(self, frame: np.ndarray) -> List[Detection]:
        results = self._model.predict(
            source=frame,
            verbose=False,
            conf=self._conf,
            iou=self._iou,
            device=self._device,
        )
        if not results or not results[0].boxes:
            return []

        result = results[0]
        names = result.names or {}

        return [
            Detection(
                label=names.get(int(box.cls.item()), str(int(box.cls.item()))),
                confidence=float(box.conf.item()),
                bbox=tuple(int(v) for v in box.xyxy[0].tolist())
            )
            for box in result.boxes
        ]


class OpenCVDnnDetector(Detector):
    def __init__(
            self,
            model_path: str,
            input_size: int = 640,
            conf: float = 0.25,
            iou: float = 0.45,
            class_names: Optional[Sequence[str]] = None,
    ):
        self._net = cv2.dnn.readNetFromONNX(model_path)
        self._input_size = input_size
        self._conf = conf
        self._iou = iou
        self._class_names = list(class_names) if class_names else []

    def detect(self, frame: np.ndarray) -> List[Detection]:
        h, w = frame.shape[:2]
        blob = cv2.dnn.blobFromImage(
            frame, 1 / 255.0, (self._input_size, self._input_size),
            swapRB=True, crop=False
        )
        self._net.setInput(blob)
        outputs = self._net.forward()
        return self._parse(outputs, w, h)

    def _parse(self, outputs, img_w: int, img_h: int) -> List[Detection]:
        preds = np.squeeze(outputs[0] if isinstance(outputs, (list, tuple)) else outputs)
        if preds.ndim == 1:
            preds = preds.reshape(1, -1)
        if preds.shape[0] < preds.shape[1]:
            preds = preds.T
        if preds.shape[1] < 6:
            return []

        boxes, confs, class_ids = [], [], []
        for pred in preds:
            scores = pred[4:]
            class_id = int(np.argmax(scores))
            conf = float(scores[class_id])
            if conf < self._conf:
                continue

            cx, cy, bw, bh = pred[:4]
            x1 = int((cx - bw / 2) / self._input_size * img_w)
            y1 = int((cy - bh / 2) / self._input_size * img_h)
            x2 = int((cx + bw / 2) / self._input_size * img_w)
            y2 = int((cy + bh / 2) / self._input_size * img_h)

            boxes.append([x1, y1, x2 - x1, y2 - y1])
            confs.append(conf)
            class_ids.append(class_id)

        if not boxes:
            return []

        indices = cv2.dnn.NMSBoxes(boxes, confs, self._conf, self._iou)
        detections = []
        for idx in np.array(indices).flatten():
            x, y, bw, bh = boxes[idx]
            label = self._class_names[class_ids[idx]] if class_ids[idx] < len(self._class_names) else str(
                class_ids[idx])
            detections.append(Detection(label=label, confidence=confs[idx], bbox=(x, y, x + bw, y + bh)))

        return detections