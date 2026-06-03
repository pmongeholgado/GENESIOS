import random
import re
import urllib.parse

BASE_IMAGE_URL = "https://image.pollinations.ai/prompt"


def limpiar_prompt(prompt: str) -> str:
    texto = (prompt or "").strip()

    if not texto:
        return "Una escena futurista única, detallada y visualmente impactante"

    texto = re.sub(r"\s+", " ", texto)
    return texto


def construir_prompt_visual(prompt: str) -> str:
    prompt_base = limpiar_prompt(prompt)

    refuerzo_visual = (
        " imagen única, original, exclusiva, alta calidad, muy detallada, "
        "composición cuidada, iluminación cinematográfica, excelente definición, "
        "estilo visual potente, sin repetición, bien construida, profesional"
    )

    return f"{prompt_base}, {refuerzo_visual}"


def generar_imagen(prompt: str) -> str:
    prompt_final = construir_prompt_visual(prompt)
    prompt_codificado = urllib.parse.quote(prompt_final, safe="")

    seed = random.SystemRandom().randint(100000, 999999999)

    query = urllib.parse.urlencode({
        "width": 1024,
        "height": 1024,
        "seed": seed,
        "nologo": "true"
    })

    return f"{BASE_IMAGE_URL}/{prompt_codificado}?{query}"
