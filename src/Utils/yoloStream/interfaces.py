# core/interfaces.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Iterator, List, Tuple, Optional
import numpy as np


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    bbox: Tuple[int, int, int, int]


class Detector(ABC):
    @abstractmethod
    def detect(self, frame: np.ndarray) -> List[Detection]:
        raise NotImplementedError

    def close(self) -> None:
        pass


class VideoSource(ABC):
    @abstractmethod
    def frames(self) -> Iterator[np.ndarray]:
        raise NotImplementedError

    def close(self) -> None:
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()