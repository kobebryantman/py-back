# sources/cv2_source.py
import time
from typing import Iterator, Optional, Union
import cv2
import numpy as np
from interfaces import VideoSource


class CV2VideoSource(VideoSource):
    def __init__(
            self,
            source: Union[int, str],
            fps_limit: Optional[float] = None,
            backend: Optional[str] = None,
    ):
        self._source = source
        self._fps_limit = fps_limit
        self._backend = self._parse_backend(backend)
        self._cap: Optional[cv2.VideoCapture] = None

    def _parse_backend(self, name: Optional[str]) -> int:
        if name == "dshow":
            return cv2.CAP_DSHOW
        if name == "msmf":
            return cv2.CAP_MSMF
        return cv2.CAP_ANY

    def _open(self):
        if isinstance(self._source, int):
            self._cap = cv2.VideoCapture(self._source, self._backend)
        else:
            self._cap = cv2.VideoCapture(self._source)

        if not self._cap.isOpened():
            raise RuntimeError(f"打开失败: {self._source}")

    def frames(self) -> Iterator[np.ndarray]:
        self._open()
        wait = 1.0 / self._fps_limit if self._fps_limit else 0

        while True:
            ok, frame = self._cap.read()
            if not ok:
                break
            if wait:
                time.sleep(wait)
            yield frame

    def close(self):
        if self._cap:
            self._cap.release()
            self._cap = None