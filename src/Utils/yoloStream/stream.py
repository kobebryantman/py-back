import json
from dataclasses import dataclass
from typing import Dict, Iterable, Iterator, List, Optional, Tuple, Union

from factory import DetectorFactory, SourceFactory
from interfaces import Detection, Detector, VideoSource
from cv2_source import CV2VideoSource


@dataclass(frozen=True)
class StreamConfig:
    model_path: str
    backend: str = "ultralytics"
    device: Optional[str] = None
    conf: float = 0.5
    iou: float = 0.45
    source: Union[int, str, VideoSource] = 0
    fps_limit: Optional[float] = 30.0
    cv_backend: Optional[str] = "dshow"


class FrameSource(VideoSource):
    pass


class Cv2VideoCaptureSource(CV2VideoSource):
    pass


class IterableFrameSource(VideoSource):
    def __init__(self, frames: Iterable):
        self._frames = frames

    def frames(self) -> Iterator:
        for frame in self._frames:
            yield frame


class VideoStreamRecognizer:
    def __init__(
        self,
        detector: Detector,
        source: VideoSource,
        max_frames: Optional[int] = None,
    ):
        self._detector = detector
        self._source = source
        self._max_frames = max_frames

    def raw_stream(self) -> Iterator:
        with self._source:
            for frame in self._source.frames():
                yield frame

    def run(self):
        index = 0
        with self._source:
            for frame in self._source.frames():
                if self._max_frames and index >= self._max_frames:
                    break
                detections = self._detector.detect(frame)
                json_text = detections_to_json(detections)
                yield index, detections, frame, json_text
                index += 1


def detections_to_dicts(detections: Iterable[Detection]) -> List[Dict]:
    return [
        {
            "label": det.label,
            "confidence": det.confidence,
            "bbox": {
                "x1": det.bbox[0],
                "y1": det.bbox[1],
                "x2": det.bbox[2],
                "y2": det.bbox[3],
            },
        }
        for det in detections
    ]


def detections_to_json(detections: Iterable[Detection]) -> str:
    payload = {"detections": detections_to_dicts(detections)}
    return json.dumps(payload, ensure_ascii=False)


def create_detector(config: StreamConfig) -> Detector:
    return DetectorFactory.create(
        config.backend,
        config.model_path,
        device=config.device,
        conf=config.conf,
        iou=config.iou,
    )


def create_source(config: StreamConfig) -> VideoSource:
    return SourceFactory.create(
        config.source,
        fps_limit=config.fps_limit,
        backend=config.cv_backend,
    )


def raw_video_stream(source: VideoSource) -> Iterator:
    with source:
        for frame in source.frames():
            yield frame


def detection_video_stream(detector: Detector, source: VideoSource):
    with source:
        for frame in source.frames():
            detections = detector.detect(frame)
            json_text = detections_to_json(detections)
            yield frame, detections, json_text
