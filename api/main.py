from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from fastapi import UploadFile, File
import sys
import os
import re
import threading
import uuid
import traceback
from datetime import datetime
from dotenv import load_dotenv

# 1. Cargar las variables de entorno del archivo .env
load_dotenv()

# 2. Configuración de rutas dinámicas para la red
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from multimedia.voz.texto_a_voz import generar_audio
from agents.duplicativo_beta import BotDuplicativo
from multimedia.imagenes.generar_imagen import generar_imagen
from multimedia.imagenes.generar_imagen_premium import generar_imagen_premium
from multimedia.graficos.generar_grafico import generar_grafico
from multimedia.tablas.generar_tabla import generar_tabla
from multimedia.paquetes.generar_paquete import generar_paquete
from multimedia.documentos.generar_documento import generar_documento
from multimedia.esquemas.generar_esquema import generar_esquema
from multimedia.fichas.generar_ficha import generar_ficha
from multimedia.presentaciones.generar_presentacion import generar_presentacion
from multimedia.evaluador.generar_evaluacion import generar_evaluacion
from multimedia.marketing.generar_marketing import generar_marketing
from multimedia.marketing.generar_marketing_premium import generar_marketing_premium
from multimedia.educacion.generar_educacion import generar_educacion
from multimedia.educacion.generar_educacion_premium import generar_educacion_premium
from multimedia.programacion.generar_programacion_premium import generar_programacion_premium
from multimedia.proyectos.generar_proyecto_premium import generar_proyecto_premium
from multimedia.videos.generar_video_premium import generar_video_premium

# 🔥 SELLO DE ÉLITE: El nombre oficial y tu autoría en la raíz de la API
app = FastAPI(
    title="ALTEGRIOS - Sistema de IA Generativa de Pablo Monge",
    description="IA Real Generativa 100% Gratuita. Creado en Cáceres, España."
)

from fastapi.responses import RedirectResponse, HTMLResponse, FileResponse

@app.get("/")
def root():
    return FileResponse("static/index.html")

# 3. Servir imágenes estáticas (para que el bot sea "físico" y muestre su icono en la red)
if os.path.exists("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

# 4. Obtener configuración desde el entorno
BOT_ID = os.getenv("BOT_ID", "bot_alpha_01")
MODEL_PATH = os.getenv("MODEL_PATH", "/app/brain/modelos/llm-local.bin")

# 5. Inicializamos el bot con la configuración de red
bot = BotDuplicativo(bot_id=BOT_ID, model_path=MODEL_PATH)


# NOVA&PABLO · CAMINO B · VIDEO EN SEGUNDO PLANO
VIDEO_JOBS = {}
VIDEO_JOBS_LOCK = threading.Lock()

def _video_job_set(job_id: str, data: dict):
    with VIDEO_JOBS_LOCK:
        actual = VIDEO_JOBS.get(job_id, {})
        actual.update(data)
        VIDEO_JOBS[job_id] = actual

def _video_job_get(job_id: str):
    with VIDEO_JOBS_LOCK:
        return VIDEO_JOBS.get(job_id)

def _trabajo_video_segundo_plano(job_id: str, mensaje: str):
    _video_job_set(job_id, {
        "status": "running",
        "respuesta": "GENESIOS está creando tu vídeo con imágenes reales y audio. El proceso sigue activo en la red.",
        "updated_at": datetime.now().isoformat()
    })

    try:
        try:
            contenido_ia_video = bot.interact(
                "Crea una base breve para un vídeo corto premium de 20 segundos de GENESIOS. "
                "Incluye idea principal, escenas, texto en pantalla y cierre. Tema: " + mensaje
            )
        except Exception as e:
            print("GENESIOS · aviso video segundo plano: bot.interact no disponible:", repr(e))
            contenido_ia_video = ""

        respuesta_limpia = generar_video_premium(mensaje, contenido_ia_video)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Vídeo corto premium de 20 segundos generado por GENESIOS. MP4 real y ZIP descargable creados correctamente."

        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso video segundo plano: audio no generado, video sigue vivo:", repr(e))

        resultado = {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": "",
            "chart_url": "",
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

        _video_job_set(job_id, {
            "status": "done",
            "respuesta": respuesta_limpia,
            "result": resultado,
            "updated_at": datetime.now().isoformat()
        })

    except Exception as e:
        print("GENESIOS · ERROR video segundo plano:", repr(e))
        traceback.print_exc()
        error_texto = repr(e)
        mensaje_usuario = (
            "GENESIOS no ha podido terminar el vídeo correctamente.\n\n"
            "No se muestra HTTP 504 al usuario.\n"
            "No se ha creado un vídeo falso.\n\n"
            "La fuente de imágenes reales no ha respondido correctamente en este intento. "
            "Puedes volver a intentarlo más tarde."
        )

        if "402" in error_texto or "Payment Required" in error_texto:
            mensaje_usuario = (
                "GENESIOS no ha podido crear las imágenes reales del vídeo en este intento.\n\n"
                "La fuente de imágenes ha rechazado la generación.\n"
                "No se ha creado un vídeo falso ni una simulación pobre.\n\n"
                "Puedes intentarlo más tarde cuando la fuente de imágenes vuelva a responder correctamente."
            )

        _video_job_set(job_id, {
            "status": "error",
            "respuesta": mensaje_usuario,
            "error": "fuente_imagenes_no_disponible",
            "updated_at": datetime.now().isoformat()
        })

@app.get("/video-status/{job_id}")
def video_status(job_id: str):
    job = _video_job_get(job_id)
    if not job:
        return {
            "status": "not_found",
            "respuesta": "No se encontró ese trabajo de vídeo."
        }
    return job

class UserRequest(BaseModel):
    mensaje: str

def construir_tabla_si_falla(user_input: str, respuesta_limpia: str) -> str:
    texto_usuario = (user_input or "").lower()

    if "tabla" not in texto_usuario:
        return respuesta_limpia

    texto = (respuesta_limpia or "").replace("\r", "").strip()
    if not texto:
        return texto

    lineas = [linea.rstrip() for linea in texto.splitlines()]

    indice_inicio = None
    for i, linea in enumerate(lineas):
        if "|" in linea:
            indice_inicio = i
            break

    if indice_inicio is None:
        return texto

    tabla = []
    for linea in lineas[indice_inicio:]:
        limpia = linea.strip()

        if not limpia:
            if tabla:
                break
            continue

        if "|" not in limpia:
            if tabla:
                break
            continue

        tabla.append(limpia)

    if len(tabla) < 2:
        return texto

    filas_datos = None
    import re
    m = re.search(r"(\d+)\s+filas", texto_usuario)
    if m:
        try:
            filas_datos = int(m.group(1))
        except ValueError:
            filas_datos = None

    cabecera = tabla[0]
    separador = tabla[1]
    datos = tabla[2:]

    if filas_datos is not None and filas_datos >= 0:
        datos = datos[:filas_datos]

    tabla_final = [cabecera, separador, *datos]
    return "\n".join(tabla_final).strip()







# NOVA&PABLO · PASO 13.4 · VIDEO PREMIUM API
def es_peticion_video_premium(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = [
        "video premium",
        "vídeo premium",
        "video corto",
        "vídeo corto",
        "crear video",
        "crear vídeo",
        "crea video",
        "crea vídeo",
        "generar video",
        "generar vídeo",
        "genera video",
        "genera vídeo",
        "mp4",
        "video de 20 segundos",
        "vídeo de 20 segundos"
    ]
    tiene_video = ("video" in texto) or ("vídeo" in texto) or ("mp4" in texto)
    return tiene_video and any(c in texto for c in claves)


def es_peticion_proyecto_premium(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = [
        "paquete completo de presentación de proyectos",
        "paquete completo de presentacion de proyectos",
        "presentación completa de proyecto",
        "presentacion completa de proyecto",
        "dossier completo de proyecto",
        "pack completo de proyecto",
        "presentar proyecto premium",
        "proyecto premium",
        "paquete de proyecto"
    ]
    return any(c in texto for c in claves)


def es_peticion_programacion_controlada_premium(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = [
        "asistente de programación controlado",
        "asistente de programacion controlado",
        "programación controlada",
        "programacion controlada",
        "ayuda de programación premium",
        "ayuda de programacion premium",
        "programar de forma controlada",
        "módulo de programación",
        "modulo de programacion",
        "programacion premium",
        "programación premium"
    ]
    return any(c in texto for c in claves)


def es_peticion_modo_educativo_premium(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = [
        "modo educativo premium",
        "educación premium por niveles",
        "educacion premium por niveles",
        "curso premium por niveles",
        "aprendizaje premium por niveles",
        "modo educativo por niveles premium",
        "educativo premium profundo"
    ]
    return any(c in texto for c in claves)


def es_peticion_modo_educativo(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = [
        "modo educativo por niveles",
        "modo educativo",
        "educativo por niveles",
        "curso por niveles",
        "plan educativo",
        "aprendizaje por niveles",
        "enseñar por niveles",
        "ensenar por niveles"
    ]
    return any(c in texto for c in claves)


def es_peticion_marketing_premium(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = [
        "marketing premium",
        "contenido premium para redes",
        "campaña premium de marketing",
        "campana premium de marketing",
        "contenido para redes y marketing premium",
        "pack premium de marketing",
        "marketing profundo",
        "redes y marketing profundo"
    ]
    return any(c in texto for c in claves)


def es_peticion_marketing_redes(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = [
        "contenido para redes y marketing",
        "contenido para redes",
        "pack de marketing",
        "campaña de marketing",
        "campana de marketing",
        "marketing para redes",
        "crear posts",
        "crear contenido social",
        "contenido social",
        "calendario de marketing"
    ]
    return any(c in texto for c in claves)


def es_peticion_evaluacion_idea(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = [
        "evaluador de ideas",
        "evaluador de proyectos",
        "evalua mi idea",
        "evalúa mi idea",
        "evalua la idea",
        "evalúa la idea",
        "evalua la idea de",
        "evalúa la idea de",
        "evalua una idea",
        "evalúa una idea",
        "evalua mi proyecto",
        "evalúa mi proyecto",
        "evalua este proyecto",
        "evalúa este proyecto",
        "evaluar idea",
        "evaluar proyecto",
        "analiza mi idea",
        "analiza la idea",
        "analiza mi proyecto",
        "analiza este proyecto",
        "valora mi idea",
        "valora la idea",
        "valora mi proyecto"
    ]
    return any(c in texto for c in claves)


def es_peticion_presentacion_base(mensaje: str) -> bool:
    texto=(mensaje or "").lower()
    return any(c in texto for c in ["presentación base","presentacion base","presentación completa","presentacion completa","crear presentación","crear presentacion","genera una presentación","genera una presentacion"])

def es_peticion_ficha_descargable(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = [
        "ficha descargable",
        "ficha educativa",
        "ficha resumen",
        "crea una ficha",
        "crear ficha",
        "genera una ficha",
        "haz una ficha",
        "ficha sobre"
    ]
    return any(c in texto for c in claves)


def es_peticion_esquema_conceptual(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = [
        "mapa conceptual",
        "esquema conceptual",
        "esquema completo",
        "crea un esquema",
        "genera un esquema",
        "esquema sobre",
        "mapa mental"
    ]
    return any(c in texto for c in claves)


def es_peticion_documento_completo(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = [
        "documento completo",
        "genera un documento",
        "crear documento",
        "haz un documento",
        "documento descargable",
        "documento completo descargable"
    ]
    return any(c in texto for c in claves)


def es_peticion_paquete(mensaje: str) -> bool:
    texto = (mensaje or "").lower()

    patrones = [
        r"\bpaquete completo\b",
        r"\bpaquete\b.*\bcompleto\b",
        r"\bpaquete\b.*\bzip\b",
        r"\bpaquete\b.*\bdescargable\b",
        r"\bproyecto completo\b",
        r"\bdocumento completo\b",
        r"\bpresentaci[oó]n completa\b",
        r"\bpaquete inteligente\b",
        r"\bpack completo\b",
        r"\bpack\b.*\bzip\b",
        r"\bmaterial completo\b",
    ]

    return any(re.search(patron, texto) for patron in patrones)


def es_peticion_grafico(mensaje: str) -> bool:
    texto = (mensaje or "").lower()

    palabras = [
        "gráfico",
        "sankey",
        "diagrama sankey",
        "diagrama de sankey",
        "flujos",
        "treemap",
        "mapa de arbol",
        "mapa de árbol",
        "sunburst",
        "sol radiante",
        "radial jerarquico",
        "radial jerárquico",
        "jerarquico radial",
        "jerárquico radial",
        "diagrama de flujo",
        "flujo de proceso",
        "flowchart",
        "proceso",
        "grafico",
        "gráfica",
        "grafica",
        "chart",
        "barras",
        "barra",
        "horizontal",
        "columnas",
        "columna",
        "línea",
        "linea",
        "líneas",
        "lineas",
        "área",
        "area",
        "áreas apiladas",
        "areas apiladas",
        "histograma",
        "boxplot",
        "caja",
        "bigotes",
        "violín",
        "violin",
        "densidad",
        "dispersión",
        "dispersion",
        "scatter",
        "burbuja",
        "burbujas",
        "bubble",
        "radar",
        "araña",
        "arana",
        "circular",
        "pie",
        "pastel",
        "sectores",
        "anillo",
        "donut",
        "heatmap",
        "mapa de calor",
        "cascada",
        "waterfall",
        "pirámide",
        "piramide",
        "población",
        "poblacion"
    ]

    return any(palabra in texto for palabra in palabras)


def es_peticion_tabla(mensaje: str) -> bool:
    texto = (mensaje or "").lower()

    patrones = [
        r"\bcrea una tabla\b",
        r"\bgenera una tabla\b",
        r"\bhaz una tabla\b",
        r"\btabla de\b",
        r"\btabla sobre\b",
        r"\btabla con\b",
        r"\btabla para\b",
        r"\btabla comparativa\b",
    ]

    return any(re.search(patron, texto) for patron in patrones)


def es_peticion_imagen(mensaje: str) -> bool:
    texto = (mensaje or "").lower()

    patrones = [
        r"\bcrea una imagen\b",
        r"\bgenera una imagen\b",
        r"\bhaz una imagen\b",
        r"\bdibuja\b",
        r"\bdibujar\b",
        r"\bcrea una foto\b",
        r"\bgenera una foto\b",
        r"\bcrea un render\b",
        r"\bgenera un render\b",
        r"\bcrea una ilustraci[oó]n\b",
        r"\bgenera una ilustraci[oó]n\b",
        r"\bcrea una escena\b",
        r"\bgenera una escena\b",
        r"\bportada visual\b"
    ]

    return any(re.search(patron, texto) for patron in patrones)


def obtener_modos_detectados(mensaje: str):
    modos = []

    if es_peticion_imagen(mensaje):
        modos.append("imagen")

    if es_peticion_tabla(mensaje):
        modos.append("tabla")

    if es_peticion_grafico(mensaje):
        modos.append("grafico")

    return modos


def es_peticion_mixta_explicita(mensaje: str, modos_detectados) -> bool:
    if len(modos_detectados) < 2:
        return False

    texto = (mensaje or "").lower()
    conectores = [
        " y ",
        " además ",
        " ademas ",
        " junto con ",
        " + ",
        " combinado",
        " combinada",
        " combinar",
        " también ",
        " tambien "
    ]

    return any(c in texto for c in conectores)

@app.post("/interactuar")
async def interactuar_con_bot(request: UserRequest):
    print(f"Procesando interacción en la red para: {request.mensaje}")

    mensaje = (request.mensaje or "").strip()
    modos_detectados = obtener_modos_detectados(mensaje)
    modo_mixto = es_peticion_mixta_explicita(mensaje, modos_detectados)

    image_url = None
    chart_url = None

    # PROYECTO PREMIUM GENESIOS · salida directa
    # Añadido sin eliminar ni sustituir módulos anteriores.
    # NOVA&PABLO · CAMINO B · VIDEO EN SEGUNDO PLANO SIN HTTP 504
    if es_peticion_video_premium(mensaje):
        job_id = "video_" + uuid.uuid4().hex[:12]

        _video_job_set(job_id, {
            "status": "pending",
            "respuesta": "GENESIOS ha recibido tu solicitud de vídeo. Está preparando imágenes reales, audio y MP4 sin bloquear la web.",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        })

        hilo = threading.Thread(
            target=_trabajo_video_segundo_plano,
            args=(job_id, mensaje),
            daemon=True
        )
        hilo.start()

        return {
            "bot_id": bot.bot_id,
            "respuesta": (
                "GENESIOS está creando tu vídeo en la red.\n\n"
                "Este proceso genera imágenes reales, audio y MP4 de 20 segundos. "
                "La web seguirá consultando el estado y mostrará el vídeo cuando esté listo."
            ),
            "video_job_id": job_id,
            "video_status_url": f"/video-status/{job_id}",
            "audio_url": "",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": "",
            "chart_url": "",
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    if es_peticion_proyecto_premium(mensaje):
        contenido_ia_proyecto = bot.interact(
            "Crea un paquete completo premium de presentación de proyecto para GENESIOS. "
            "No inventes datos externos no verificados. Desarrolla resumen ejecutivo, problema, solución, público, propuesta de valor, diferenciación, modelo, roadmap, riesgos, métricas, pitch, guion, checklist y cierre. Tema: " + mensaje
        )

        respuesta_limpia = generar_proyecto_premium(mensaje, contenido_ia_proyecto)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Paquete completo de presentación de proyecto generado por GENESIOS. Archivos reales creados con dossier, roadmap, pitch, JSON, CSV, panel index y ZIP descargable."
        # NOVA&PABLO · EVALUACION AUDIO SEGURO
        # La evaluación de idea/proyecto no puede caer por fallo externo de gTTS.
        # No se toca el audio general; solo se protege esta rama.
        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso evaluacion: audio no generado, evaluacion sigue viva:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # PROGRAMACION CONTROLADA PREMIUM GENESIOS · salida directa
    # Añadido sin eliminar ni sustituir módulos anteriores.
    if es_peticion_programacion_controlada_premium(mensaje):
        contenido_ia_programacion = bot.interact(
            "Crea una respuesta premium de programación controlada para GENESIOS. "
            "No ejecutes nada. No inventes validaciones. Separa objetivo, alcance, riesgos, plan, pseudocódigo, código orientativo, pruebas y checklist. Tema: " + mensaje
        )

        respuesta_limpia = generar_programacion_premium(mensaje, contenido_ia_programacion)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Asistente de programación controlado generado por GENESIOS. Archivos reales creados con análisis, riesgos, pruebas, checklist, JSON, CSV, panel index y ZIP descargable."
        # NOVA&PABLO · PASO 12 PROGRAMACION CONTROLADA AUDIO SEGURO
        # Programación controlada no puede caer por fallo externo de gTTS.
        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso programacion controlada: audio no generado, programacion sigue viva:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # MODO EDUCATIVO PREMIUM GENESIOS · salida directa
    # Añadido sin eliminar ni sustituir el modo educativo existente.
    if es_peticion_modo_educativo_premium(mensaje):
        contenido_ia_educacion_premium = bot.interact(
            "Crea una ruta educativa premium profunda para GENESIOS. "
            "No inventes datos externos no verificados. Desarrolla principios educativos, competencias, cinco niveles, ejercicios, autoevaluación, rúbrica premium, plan de treinta días, proyecto final y checklist. Tema: " + mensaje
        )

        respuesta_limpia = generar_educacion_premium(mensaje, contenido_ia_educacion_premium)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Modo educativo premium por niveles generado por GENESIOS. Archivos reales creados con cinco niveles, rúbrica, plan de treinta días, JSON, CSV, panel index y ZIP descargable."
        # NOVA&PABLO · PASO 11 FIX DEFINITIVO EDUCACION PREMIUM
        # Educación premium no puede caer por fallo externo de gTTS.
        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso educacion premium definitivo: audio no generado, educacion sigue viva:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # MODO EDUCATIVO GENESIOS · salida directa
    # Añadido sin eliminar ni sustituir módulos anteriores.
    if es_peticion_modo_educativo(mensaje):
        contenido_ia_educacion = bot.interact(
            "Crea una ruta educativa premium por niveles para GENESIOS. "
            "No inventes datos externos no verificados. Desarrolla explicación básica, media, avanzada y experta, ejercicios, autoevaluación, rúbrica, plan de estudio y checklist. Tema: " + mensaje
        )

        respuesta_limpia = generar_educacion(mensaje, contenido_ia_educacion)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Modo educativo por niveles generado por GENESIOS. Archivos reales creados con rúbrica, plan de estudio, JSON, CSV, panel index y ZIP descargable."

        # NOVA&PABLO · PASO 11 EDUCACION PREMIUM AUDIO SEGURO
        # Educación premium por niveles no puede caer por fallo externo de gTTS.
        # No se toca el audio general; solo se protege esta rama.
        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso educacion premium: audio no generado, educacion sigue viva:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # MARKETING PREMIUM GENESIOS · salida directa
    # Añadido sin eliminar ni sustituir el marketing existente.
    if es_peticion_marketing_premium(mensaje):
        contenido_ia_marketing_premium = bot.interact(
            "Crea una estrategia premium profunda de redes y marketing para GENESIOS. "
            "No inventes datos externos no verificados. Desarrolla posicionamiento, público, dolores, valor diferencial, canales, piezas, calendario 30 días, métricas, riesgos éticos y plan de reutilización. Tema: " + mensaje
        )

        respuesta_limpia = generar_marketing_premium(mensaje, contenido_ia_marketing_premium)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Pack premium profundo de redes y marketing generado por GENESIOS. Archivos reales creados con calendario de treinta días, JSON, panel index y ZIP descargable."

        # NOVA&PABLO · PASO 10 MARKETING PREMIUM AUDIO SEGURO
        # Marketing premium no puede caer por fallo externo de gTTS.
        # No se toca el audio general; solo se protege esta rama.
        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso marketing premium: audio no generado, marketing sigue vivo:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # MARKETING REDES GENESIOS · salida directa
    # No toca módulos anteriores ni frontend.
    if es_peticion_marketing_redes(mensaje):
        contenido_ia_marketing = bot.interact(
            "Crea una base estratégica clara, ética y útil para un pack de contenido de redes y marketing de GENESIOS. "
            "No inventes datos externos no verificados. Incluye propuesta de valor, público, tono, mensajes clave, canales, riesgos y llamadas a la acción. Tema: " + mensaje
        )

        respuesta_limpia = generar_marketing(mensaje, contenido_ia_marketing)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Pack de contenido para redes y marketing generado por GENESIOS. Archivos reales creados con calendario, JSON, panel index y ZIP descargable."

        # NOVA&PABLO · ESTABILIDAD GLOBAL MINIMA · MARKETING NORMAL
        # Marketing normal no puede caer por fallo externo de gTTS.
        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso marketing normal: audio no generado, marketing sigue vivo:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # EVALUADOR IDEAS GENESIOS · salida directa
    # No toca paquetes, documentos, esquemas, fichas, presentaciones, tablas, imágenes, gráficos, voz ni frontend.
    if es_peticion_evaluacion_idea(mensaje):
        contenido_ia_evaluacion = bot.interact(
            "Analiza esta idea o proyecto para una evaluación clara, útil y prudente de GENESIOS. "
            "No inventes datos externos no verificados. Resume idea, utilidad, riesgos, mejoras, viabilidad y próximos pasos. Tema: " + mensaje
        )

        respuesta_limpia = generar_evaluacion(mensaje, contenido_ia_evaluacion)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Evaluación de idea o proyecto generada por GENESIOS. Archivos reales creados con matriz, CSV, panel index y ZIP descargable."

        # NOVA&PABLO · PASO 9 EVALUACION MINIMA SEGURA
        # La evaluación de idea/proyecto no puede caer por fallo externo de gTTS.
        # No se toca el audio general; solo se protege esta rama real.
        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso evaluacion real: audio no generado, evaluacion sigue viva:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # PRESENTACION BASE GENESIOS · salida directa
    if es_peticion_presentacion_base(mensaje):
        contenido_ia_presentacion = bot.interact(
            "Desarrolla puntos claros y breves para una presentación base completa de GENESIOS. "
            "No inventes datos externos no verificados. Tema: " + mensaje
        )
        respuesta_limpia = generar_presentacion(mensaje, contenido_ia_presentacion)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Presentación base completa generada por GENESIOS. Archivos reales creados con diapositivas HTML, panel index y ZIP descargable."

        # NOVA&PABLO · PRESENTACION AUDIO SEGURO
        # La presentación base no puede caer por fallo externo de gTTS.
        # No se toca el audio general; solo se protege esta rama.
        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso presentacion: audio no generado, presentacion sigue viva:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # FICHA DESCARGABLE GENESIOS · salida directa
    # No toca paquetes, documentos, esquemas, tablas, imágenes, gráficos, voz ni frontend.
    if es_peticion_ficha_descargable(mensaje):
        contenido_ia_ficha = bot.interact(
            "Desarrolla de forma breve, clara y útil este tema para convertirlo en una ficha descargable de GENESIOS. "
            "No inventes datos externos no verificados. Entrega definición breve, puntos clave, utilidad, límites y checklist. Tema: " + mensaje
        )

        respuesta_limpia = generar_ficha(mensaje, contenido_ia_ficha)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Ficha descargable generada por GENESIOS. Archivos reales creados con panel index y ZIP descargable."

        # NOVA&PABLO · FICHA AUDIO SEGURO
        # La ficha descargable no puede caer por fallo externo de gTTS.
        # No se toca el audio general; solo se protege esta rama.
        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso ficha: audio no generado, ficha sigue viva:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # ESQUEMA CONCEPTUAL GENESIOS · salida directa
    # No toca paquetes, documentos, tablas, imágenes, gráficos, voz ni frontend.
    if es_peticion_esquema_conceptual(mensaje):
        contenido_ia_esquema = bot.interact(
            "Desarrolla de forma clara y estructurada los conceptos principales de este tema para integrarlos en un mapa conceptual real de GENESIOS. "
            "No inventes datos externos no verificados. Resume conceptos, relaciones, utilidad, límites y validación. Tema: " + mensaje
        )

        respuesta_limpia = generar_esquema(mensaje, contenido_ia_esquema)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Esquema y mapa conceptual generado por GENESIOS. Archivos reales creados con SVG, panel index y ZIP descargable."

        # NOVA&PABLO · ESQUEMA AUDIO SEGURO
        # El esquema / mapa conceptual no puede caer por fallo externo de gTTS.
        # No se toca el audio general; solo se protege esta rama.
        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso esquema: audio no generado, esquema sigue vivo:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # DOCUMENTO COMPLETO GENESIOS · salida directa
    # No toca paquetes, tablas, imágenes, gráficos, voz ni frontend.
    if es_peticion_documento_completo(mensaje):
        contenido_ia_documento = bot.interact(
            "Desarrolla de forma clara, útil y estructurada este tema para integrarlo en un documento completo de GENESIOS. "
            "No inventes datos externos no verificados. Explica con orden, utilidad, límites, conclusiones y pasos reales. Tema: " + mensaje
        )

        respuesta_limpia = generar_documento(mensaje, contenido_ia_documento)

        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        audio_corto = "Documento completo generado por GENESIOS. Archivos reales creados con panel index y ZIP descargable."

        # NOVA&PABLO · DOCUMENTO AUDIO SEGURO
        # El documento completo no puede caer por fallo externo de gTTS.
        # No se toca el audio general; solo se protege esta rama.
        try:
            generar_audio(audio_corto, ruta_salida)
        except Exception as e:
            print("GENESIOS · aviso documento: audio no generado, documento sigue vivo:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # PAQUETE INTELIGENTE COMPLETO · salida directa
    # No toca tablas, imágenes ni gráficos cerrados.
    if es_peticion_paquete(mensaje):
        contenido_ia_paquete = bot.interact(
            "Desarrolla de forma clara, útil y estructurada este tema para integrarlo en un paquete completo de GENESIOS. "
            "No inventes datos externos no verificados. Explica con orden, valor, límites y utilidad real. Tema: " + mensaje
        )

        contenido_ia_paquete = (contenido_ia_paquete or "").replace("\r", "")

        # LIMPIEZA NOVA&PABLO · núcleo IA para paquete completo
        for corte_inicio in [
            "RESPUESTA DE GENESIOS:",
            "RESPUESTA:",
        ]:
            if corte_inicio in contenido_ia_paquete:
                contenido_ia_paquete = contenido_ia_paquete.split(corte_inicio)[-1]

        for corte_final in [
            "ENTRADA DEL USUARIO:",
            "INSTRUCCIÓN:",
            "INSTRUCCION:",
            "RECONOCIMIENTO DE PATRONES",
            "\nassistant",
            "assistant",
            "scripted",
            "#### Output:",
            "#### Conclusión:",
            "```",
            "###",
            "[USUARIO]",
            "[GENESIOS]"
        ]:
            if corte_final in contenido_ia_paquete:
                contenido_ia_paquete = contenido_ia_paquete.split(corte_final)[0]

        lineas_limpias = []
        vistas = set()

        for linea in contenido_ia_paquete.splitlines():
            limpia = linea.strip()

            if not limpia:
                continue

            basura = [
                "¡Hola! Soy GENESIOS",
                "Hola! Soy GENESIOS",
                "Me diriges a ti",
                "¿Quieres saber más",
                "Si tienes alguna pregunta",
                "no dudes en preguntar",
            ]

            if any(b in limpia for b in basura):
                continue

            if limpia in vistas:
                continue

            vistas.add(limpia)
            lineas_limpias.append(limpia)

        contenido_ia_paquete = "\n\n".join(lineas_limpias).strip()

        if len(contenido_ia_paquete) < 120:
            contenido_ia_paquete = (
                "La IA de GENESIOS ha identificado el tema solicitado y lo integra como núcleo del paquete. "
                "El contenido debe revisarse como base inicial, manteniendo siempre la validación humana y la mejora progresiva."
            )

        respuesta_limpia = generar_paquete(mensaje, contenido_ia_paquete)
        # NOVA&PABLO · PAQUETE RETURN ANTES DE GRAFICO
        # El paquete completo premium debe devolverse aquí.
        # No puede seguir bajando al flujo de tabla/imagen/gráfico.
        print("GENESIOS · paquete completo premium generado y devuelto antes de gráfico.")

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": None,
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": None,
            "chart_url": None,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }


        ruta_salida = "/app/static/audio/respuesta_genesios.mp3"

        # NOVA&PABLO · ESTABILIDAD GLOBAL MINIMA · RESPUESTA GENERICA
        # Si ninguna rama premium/normal anterior ha creado respuesta_limpia,
        # GENESIOS debe responder de forma genérica sin caer por variable no definida.
        if "respuesta_limpia" not in locals():
            try:
                respuesta_limpia = bot.interact(mensaje)
            except Exception as e:
                print("GENESIOS · aviso respuesta generica: bot.interact no disponible:", repr(e))
                respuesta_limpia = (
                    "GENESIOS ha recibido la solicitud, pero no ha podido clasificarla en un módulo premium concreto. "
                    "Prueba indicando si necesitas imagen, tabla, gráfico, documento, esquema, ficha, presentación, evaluación, marketing, educación o programación controlada."
                )

        # NOVA&PABLO · AUDIO NO ROMPE PAQUETE PREMIUM
    # El audio es secundario. Si gTTS falla por 429, no puede tumbar la respuesta web.
    try:
        # NOVA&PABLO · LIMPIEZA FINAL GENERICA GLOBAL
        # GENESIOS debe responder limpio en frases libres, sin restos internos ni conversación simulada.
        if "ruta_salida" not in locals():
            ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
        if not str(locals().get("respuesta_limpia") or "").strip():
            respuesta_limpia = (
                "# GENESIOS ACTIVO · RESPUESTA GENERAL\n\n"
                "GENESIOS ha recibido tu solicitud correctamente.\n\n"
                "Puedo ayudarte a crear contenido en sus módulos principales: imagen premium, tabla premium, gráficos, paquete completo, documento, esquema, ficha descargable, presentación base, evaluación de idea, marketing, educación por niveles y programación controlada.\n\n"
                "Para obtener una creación completa y descargable, escribe claramente el tipo de creación que necesitas. Ejemplo: crea una ficha, crea una presentación, crea marketing, crea programación controlada o crea un modo educativo.\n\n"
                "NOVA&PABLO · correcto, real y verdadero."
            )
        # NOVA&PABLO · FIX FINAL RESPUESTA GENERICA UNBOUNDLOCALERROR
        # Si ninguna rama anterior creó respuesta_limpia, GENESIOS crea una respuesta segura.
        try:
            respuesta_audio_check = str(respuesta_limpia or "")
        except UnboundLocalError:
            try:
                respuesta_limpia = bot.interact(mensaje)
            except Exception as e:
                print("GENESIOS · aviso respuesta generica final: bot.interact no disponible:", repr(e))
                respuesta_limpia = (
                    "GENESIOS ha recibido la solicitud, pero no ha podido clasificarla en un módulo concreto. "
                    "Puedes pedir imagen, tabla, gráfico, paquete, documento, esquema, ficha, presentación, evaluación, marketing, educación o programación controlada."
                )
            respuesta_audio_check = str(respuesta_limpia or "")
        es_paquete_premium = (
            "/static/paquetes/" in respuesta_audio_check
            or "paquete_completo.zip" in respuesta_audio_check
            or "PAQUETE INTELIGENTE COMPLETO" in respuesta_audio_check
        )

        if es_paquete_premium:
            print("GENESIOS · paquete premium detectado: audio omitido para no romper la respuesta web.")
        else:
            generar_audio(respuesta_limpia, ruta_salida)

    except Exception as e:
        print("GENESIOS · aviso: audio no generado, pero la respuesta sigue viva:", repr(e))

        return {
            "bot_id": bot.bot_id,
            "respuesta": respuesta_limpia,
            "audio_url": "/static/audio/respuesta_genesios.mp3",
            "visual": "/static/images/genesis_resonator_manifestation.webp",
            "image_url": image_url,
            "chart_url": chart_url,
            "autor": "Pablo Monge (Cáceres, España)",
            "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
        }

    # 1. Respuesta real de GENESIOS
    # Solo llamamos al bot de texto cuando NO sea imagen/tabla/gráfico exclusivo.
    if not modos_detectados or modo_mixto:
        respuesta = bot.interact(mensaje)
    else:
        respuesta = ""

    # 2. Limpiar lo interno para que el usuario solo vea y oiga lo correcto
    respuesta_limpia = (respuesta or "").replace("\r", "")

    if "RESPUESTA:" in respuesta_limpia:
        partes = respuesta_limpia.split("RESPUESTA:")
        respuesta_limpia = partes[-1]

    for corte in [
        "INSTRUCCIÓN:",
        "INSTRUCCION:",
        "RECONOCIMIENTO DE PATRONES",
        "\nassistant",
        "assistant",
        "scripted",
        "#### Output:",
        "#### Conclusión:",
        "```",
        "###",
        "[USUARIO]",
        "[GENESIOS]"
    ]:
        if corte in respuesta_limpia:
            respuesta_limpia = respuesta_limpia.split(corte)[0]

    respuesta_limpia = construir_tabla_si_falla(mensaje, respuesta_limpia)

    if not modo_mixto:
        if "tabla" in modos_detectados:
            tabla_generada = generar_tabla(mensaje)
            respuesta_limpia = "Aquí tienes tu tabla.\n\n" + (tabla_generada or "").strip()

        elif "imagen" in modos_detectados:
            imagen_premium = generar_imagen_premium(mensaje, respuesta_limpia)
            image_url = imagen_premium.get("image_url")
            respuesta_limpia = imagen_premium.get("respuesta", "Aquí tienes tu imagen premium GENESIOS.")

        elif "grafico" in modos_detectados:
            chart_url = generar_grafico(mensaje)
            respuesta_limpia = "Aquí tienes tu gráfico."

    else:
        partes = []

        if "tabla" in modos_detectados:
            tabla_generada = generar_tabla(mensaje)
            partes.append("Aquí tienes tu tabla.\n\n" + (tabla_generada or "").strip())

        if "imagen" in modos_detectados:
            imagen_premium = generar_imagen_premium(mensaje, respuesta_limpia)
            image_url = imagen_premium.get("image_url")
            partes.append(imagen_premium.get("respuesta", "Aquí tienes tu imagen premium GENESIOS."))

        if "grafico" in modos_detectados:
            chart_url = generar_grafico(mensaje)
            partes.append("Aquí tienes tu gráfico.")

        if partes:
            respuesta_limpia = "\n\n".join(partes)

    # 3. Generar audio SOLO con la respuesta limpia
    ruta_salida = "/app/static/audio/respuesta_genesios.mp3"
    # NOVA&PABLO · SEGUNDA LLAMADA AUDIO PAQUETE PROTEGIDA
    # Si la respuesta es paquete completo premium, el audio externo se omite.
    # gTTS no puede romper la respuesta web con HTTP 500.
    try:
        respuesta_audio_check_2 = str(respuesta_limpia or "")
        es_paquete_premium_2 = (
            "/static/paquetes/" in respuesta_audio_check_2
            or "paquete_completo.zip" in respuesta_audio_check_2
            or "PAQUETE INTELIGENTE COMPLETO" in respuesta_audio_check_2
        )

        if es_paquete_premium_2:
            print("GENESIOS · paquete premium detectado en segunda llamada: audio omitido.")
        else:
            generar_audio(respuesta_limpia, ruta_salida)

    except Exception as e:
        print("GENESIOS · aviso: segunda llamada de audio no generada, respuesta web sigue viva:", repr(e))

    # 4. Devolver al frontend SOLO la respuesta limpia
    return {
        "bot_id": bot.bot_id,
        "respuesta": respuesta_limpia,
        "audio_url": "/static/audio/respuesta_genesios.mp3",
        "visual": "/static/images/genesis_resonator_manifestation.webp",
	"image_url": image_url,
        "chart_url": chart_url,
        "autor": "Pablo Monge (Cáceres, España)",
        "tecnologia": "ALTEGRIOS - Uso libre y gratuito"
    }

@app.post("/texto-a-voz")
async def texto_a_voz_endpoint(request: UserRequest):
    ruta_salida = "/app/static/audio/respuesta_genesios.mp3"

    # NOVA&PABLO · ESTABILIDAD GLOBAL MINIMA · TEXTO A VOZ
    # El endpoint de voz no puede tumbar GENESIOS por fallo externo de gTTS.
    try:
        generar_audio(request.mensaje, ruta_salida)
        ok_audio = True
        aviso_audio = None
    except Exception as e:
        print("GENESIOS · aviso texto-a-voz: audio no generado:", repr(e))
        ok_audio = False
        aviso_audio = "Audio no generado por servicio externo, GENESIOS sigue operativo."

    return {
        "ok": ok_audio,
        "audio_url": "/static/audio/respuesta_genesios.mp3",
        "mensaje": request.mensaje,
        "aviso": aviso_audio
    }

if __name__ == "__main__":
    import uvicorn
    # En la red, el puerto suele ser definido por el orquestador
    puerto = int(os.getenv("PORT", 8000))
    print(f"--- NÚCLEO GENERATIVO ALTEGRIOS ACTIVO EN PUERTO {puerto} ---")
    uvicorn.run(app, host="0.0.0.0", port=puerto)
