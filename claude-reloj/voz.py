"""Pasa a texto el audio del reloj en este equipo (faster-whisper). El audio no sale ni se guarda."""
import gc
import io
import threading

MODELO = "small"  # ya descargado; no se baja nada
OCIO = 10 * 60    # sin uso se suelta la memoria (el VPS la comparte con otros proyectos)
_candado = threading.Lock()
_modelo = None
_reloj = None


def soltar():
    global _modelo
    with _candado:
        _modelo = None
        gc.collect()


def transcribir(audio):
    global _modelo, _reloj
    with _candado:
        if _reloj:
            _reloj.cancel()
        if _modelo is None:
            from faster_whisper import WhisperModel
            _modelo = WhisperModel(MODELO, device="cpu", compute_type="int8", local_files_only=True,
                                   cpu_threads=2)
        partes, _ = _modelo.transcribe(io.BytesIO(audio), language="es", vad_filter=True, beam_size=1)
        texto = " ".join(p.text.strip() for p in partes).strip()
        _reloj = threading.Timer(OCIO, soltar)
        _reloj.daemon = True
        _reloj.start()
        return texto
