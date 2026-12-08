"""Pasa a texto el audio del reloj aqui en la PC (faster-whisper). El audio no sale ni se guarda."""
import io
import threading

MODELO = "small"  # ya descargado; no se baja nada
_candado = threading.Lock()
_modelo = None


def transcribir(audio):
    global _modelo
    with _candado:
        if _modelo is None:
            from faster_whisper import WhisperModel
            _modelo = WhisperModel(MODELO, device="cpu", compute_type="int8", local_files_only=True)
        partes, _ = _modelo.transcribe(io.BytesIO(audio), language="es", vad_filter=True, beam_size=1)
        return " ".join(p.text.strip() for p in partes).strip()
