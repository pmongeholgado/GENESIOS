from gtts import gTTS
import os


def generar_audio(texto: str, ruta_salida: str) -> str:
    carpeta = os.path.dirname(ruta_salida)
    os.makedirs(carpeta, exist_ok=True)

    tts = gTTS(text=texto, lang="es")
    tts.save(ruta_salida)

    return ruta_salida
