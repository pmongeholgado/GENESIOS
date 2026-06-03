import os


def transcribir_audio(ruta_audio: str) -> str:
    """
    Función base para transcribir audio a texto.
    De momento deja preparada la capa de voz sin tocar GENESIOS actual.
    """
    if not os.path.exists(ruta_audio):
        raise FileNotFoundError(f"No existe el archivo de audio: {ruta_audio}")

    # Base preparada: aquí conectaremos el motor real de transcripción
    return "TRANSCRIPCION_PENDIENTE"
