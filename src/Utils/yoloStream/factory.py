# factory.py
from typing import Optional, Union
from interfaces import Detector, VideoSource
from impl import UltralyticsDetector, OpenCVDnnDetector
from cv2_source import CV2VideoSource


class DetectorFactory:
    @staticmethod
    def create(
        backend: str,
        model_path: str,
        **kwargs
    ) -> Detector:
        backend = backend.lower()
        if backend == "ultralytics":
            return UltralyticsDetector(model_path=model_path, **kwargs)
        if backend in ("opencv", "onnx"):
            return OpenCVDnnDetector(model_path=model_path, **kwargs)
        raise ValueError(f"不支持: {backend}")


class SourceFactory:
    @staticmethod
    def create(
        source: Union[int, str, VideoSource],
        fps_limit: Optional[float] = None,
        backend: Optional[str] = None,
    ) -> VideoSource:
        if isinstance(source, VideoSource):
            return source
        return CV2VideoSource(source=source, fps_limit=fps_limit, backend=backend)
