from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class SynthesisConfig:
    voice: str = "xiaoyun"
    volume: int = 50
    speech_rate: int = 0
    pitch_rate: int = 0
    format: str = "wav"
    sample_rate: int = 16000
    enable_subtitle: bool = False


class AudioStreamHandler(ABC):
    @abstractmethod
    def on_data_received(self, audio_chunk: bytes) -> None:
        pass

    @abstractmethod
    def on_completed(self) -> None:
        pass

    @abstractmethod
    def on_error(self, error_msg: str) -> None:
        pass


class SpeechSynthesizer(ABC):
    @abstractmethod
    def start_synthesis(self, text: str, config: SynthesisConfig, handler: AudioStreamHandler) -> None:
        pass

    @abstractmethod
    def stop_synthesis(self) -> None:
        pass
