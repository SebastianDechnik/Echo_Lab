import os

import numpy as np
import soundfile as sf

SAVE_FORMATS = {".wav": ("WAV", None), ".flac": ("FLAC", "PCM_24"), ".mp3": ("MP3", "MPEG_LAYER_III")}
MP3_SAMPLE_RATES = {8000, 11025, 12000, 16000, 22050, 24000, 32000, 44100, 48000}
MP3_COMPRESSION = 0.0


def load_audio(path: str) -> tuple[np.ndarray, int]:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Nie znaleziono pliku „{path}”.")
    try:
        data, sample_rate = sf.read(path, dtype="float64")
    except sf.SoundFileError as error:
        raise ValueError(f"Plik „{os.path.basename(path)}” nie jest obsługiwanym plikiem dźwiękowym.") from error
    return data, sample_rate


def save_audio(path: str, signal: np.ndarray, sample_rate: int) -> None:
    extension = os.path.splitext(path)[1].lower()
    if extension not in SAVE_FORMATS:
        raise ValueError(f"Nieobsługiwany format „{extension or 'bez rozszerzenia'}”. Wybierz WAV, FLAC albo MP3.")
    file_format, subtype = SAVE_FORMATS[extension]
    options = {}
    if file_format == "MP3":
        if sample_rate not in MP3_SAMPLE_RATES:
            raise ValueError(f"MP3 nie obsługuje częstotliwości {sample_rate} Hz. Zapisz wynik jako WAV albo FLAC.")
        options["compression_level"] = MP3_COMPRESSION
    sf.write(path, np.clip(signal, -1.0, 1.0), sample_rate, subtype=subtype, format=file_format, **options)
