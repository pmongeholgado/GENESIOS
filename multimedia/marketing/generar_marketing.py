import csv
import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape

BASE_STATIC_DIR = "/app/static/marketing"
BASE_STATIC_URL = "/static/marketing"

PLATAFORMAS = [
    "Instagram",
    "TikTok",
    "X / Twitter",
    "LinkedIn",
    "Facebook",
    "YouTube Shorts",
    "Email",
    "Landing"
]

def _slug(texto: str) -> str:
    texto = (texto or "").lower().strip()
    for a, b in {"á":"a","é":"e","í":"i","ó":"o","ú":"u","ñ":"n"}.items():
        texto = texto.replace(a, b)
    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    return texto.strip("-")[:60] or "marketing"

def _tema(mensaje: str) -> str:
    texto = (mensaje or "").strip()
    patrones = [
        r"contenido\s+para\s+redes\s+y\s+marketing\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"marketing\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"campaña\s+de\s+marketing\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"campana\s+de\s+marketing\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"crea\s+contenido\s+para\s+redes\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]
    for patron in patrones:
        m = re.search(patron, texto, re.IGNORECASE)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return texto or "Campaña GENESIOS"

def _limpiar_linea(texto: str) -> str:
    texto = (texto or "").strip()
    texto = texto.replace("|", " ")
    texto = texto.replace("**", " ")
    texto = texto.replace("__", " ")
    texto = texto.replace("`", " ")
    texto = texto.replace("#", " ")
    texto = texto.replace(">", " ")
    texto = texto.replace("+", " ")
    texto = texto.replace(":", " ")
    texto = texto.strip("-•* 0123456789. ").strip()
    texto = re.sub(r"\s+", " ", texto)
    return texto[:180]

def _limpiar_ia(contenido: str):
    contenido = (contenido or "").replace("\r", "").strip()
    for corte in ["RESPUESTA DE GENESIOS:", "RESPUESTA:"]:
        if corte in contenido:
            contenido = contenido.split(corte)[-1]
    for corte in ["ENTRADA DEL USUARIO:", "INSTRUCCIÓN:", "INSTRUCCION:", "```", "[USUARIO]", "[GENESIOS]"]:
        if corte in contenido:
            contenido = contenido.split(corte)[0]

    basura = [
        "¡Hola! Soy GENESIOS",
        "Hola! Soy GENESIOS",
        "Me diriges a ti",
        "¿Quieres saber más",
        "no dudes en preguntar",
    ]

    lineas = []
    vistas = set()
    for linea in contenido.splitlines():
        limpia = _limpiar_linea(linea)
        if not limpia:
            continue
        if any(b in limpia for b in basura):
            continue
        if limpia in vistas:
            continue
        vistas.add(limpia)
        lineas.append(limpia)

    base = [
        "Mensaje claro centrado en utilidad real para el usuario.",
        "Propuesta de valor explicada sin exagerar ni prometer resultados imposibles.",
        "Comunicación directa, humana, ética y fácil de entender.",
        "Contenido preparado para captar atención y llevar a una acción concreta.",
        "Campaña pensada para web, móvil y redes sociales.",
        "Tono profesional, cercano y verificable.",
    ]

    while len(lineas) < 8:
        lineas.append(base[len(lineas) % len(base)])

    return lineas[:10]

def _hashtags(tema: str):
    palabras = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]+", tema)
    tags = []
    for p in palabras[:8]:
        limpio = p.strip().replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u").replace("ñ","n")
        if len(limpio) >= 3:
            tags.append("#" + limpio)
    base = ["#GENESIOS", "#NovaPablo", "#IAHumano", "#Innovacion", "#MarketingDigital", "#ProyectoReal"]
    for b in base:
        if b not in tags:
            tags.append(b)
    return tags[:12]

def _crear_piezas(tema: str, ideas: list):
    h = " ".join(_hashtags(tema))

    return {
        "instagram_post": {
            "titulo": f"{tema}: una propuesta que merece atención",
            "copy": f"{ideas[0]}\\n\\n{ideas[1]}\\n\\n👉 Descubre cómo puede ayudarte.\\n\\n{h}",
            "cta": "Descubrir más"
        },
        "instagram_story": {
            "pantalla_1": f"¿Conoces {tema}?",
            "pantalla_2": ideas[2],
            "pantalla_3": "Toca para saber más / visitar la web"
        },
        "tiktok_guion": {
            "gancho": f"Esto puede cambiar cómo entiendes {tema}",
            "desarrollo": f"{ideas[0]} {ideas[3]}",
            "cierre": "Guárdalo, compártelo y revisa el proyecto completo."
        },
        "x_twitter": {
            "post_1": f"{tema}: {ideas[0]}",
            "post_2": f"Valor principal: {ideas[1]}",
            "post_3": f"Próximo paso: probar, validar y explicar con claridad. {h}"
        },
        "linkedin": {
            "titulo": f"{tema} · enfoque profesional",
            "copy": f"{ideas[0]}\\n\\n{ideas[2]}\\n\\nLa clave no es prometer de más: es mostrar utilidad, límites y resultado real.\\n\\n{h}",
            "cta": "Conectar / solicitar información"
        },
        "facebook": {
            "copy": f"Presentamos {tema}.\\n\\n{ideas[0]}\\n\\nUna propuesta pensada para usuarios reales, con comunicación clara y utilidad práctica.\\n\\n{h}"
        },
        "youtube_shorts": {
            "titulo": f"{tema} en menos de un minuto",
            "guion": f"Inicio: {ideas[0]}\\nDesarrollo: {ideas[1]}\\nCierre: Si quieres entenderlo mejor, revisa el proyecto completo."
        },
        "email": {
            "asunto": f"{tema}: propuesta clara para usuarios reales",
            "cuerpo": f"Hola,\\n\\nTe presento {tema}.\\n\\n{ideas[0]}\\n\\n{ideas[1]}\\n\\nLa propuesta se basa en utilidad, claridad y validación real.\\n\\nUn saludo."
        },
        "landing": {
            "hero": f"{tema}",
            "subtitulo": ideas[0],
            "beneficios": [ideas[1], ideas[2], ideas[3]],
            "cta": "Ver proyecto"
        },
        "anuncio": {
            "headline": f"Descubre {tema}",
            "texto": f"{ideas[0]} Solución clara, útil y preparada para usuarios reales.",
            "cta": "Más información"
        }
    }

def _calendario(piezas):
    return [
        {"dia": "Día 1", "canal": "LinkedIn", "pieza": "Post profesional", "objetivo": "Presentar autoridad y contexto"},
        {"dia": "Día 2", "canal": "Instagram", "pieza": "Post + story", "objetivo": "Atraer atención visual"},
        {"dia": "Día 3", "canal": "TikTok", "pieza": "Guion corto", "objetivo": "Explicar rápido la idea"},
        {"dia": "Día 4", "canal": "X / Twitter", "pieza": "Hilo breve", "objetivo": "Difundir mensajes clave"},
        {"dia": "Día 5", "canal": "Email", "pieza": "Correo directo", "objetivo": "Contactar interesados"},
        {"dia": "Día 6", "canal": "Landing", "pieza": "Bloque hero + beneficios", "objetivo": "Convertir visita en acción"},
        {"dia": "Día 7", "canal": "Facebook / Comunidad", "pieza": "Post cercano", "objetivo": "Explicar en lenguaje simple"},
    ]

def _markdown(tema, fecha, ideas, piezas, calendario, enlaces):
    md = f"""# CONTENIDO PARA REDES Y MARKETING · GENESIOS

**Tema:** {tema}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero  
**Tipo:** Pack de marketing descargable

---

## 1. Estrategia principal

{ideas[0]}

**Posicionamiento:** comunicar utilidad real, claridad, confianza y acción concreta.

**Tono recomendado:** profesional, cercano, directo, humano y verificable.

---

## 2. Mensajes clave

"""
    for idea in ideas[:6]:
        md += f"- {idea}\n"

    md += "\n---\n\n## 3. Contenido por canal\n\n"

    for canal, datos in piezas.items():
        md += f"### {canal.replace('_', ' ').title()}\n"
        if isinstance(datos, dict):
            for k, v in datos.items():
                if isinstance(v, list):
                    md += f"- **{k}:** " + "; ".join(v) + "\n"
                else:
                    md += f"- **{k}:** {v}\n"
        md += "\n"

    md += "---\n\n## 4. Calendario de 7 días\n\n| Día | Canal | Pieza | Objetivo |\n|---|---|---|---|\n"
    for item in calendario:
        md += f"| {item['dia']} | {item['canal']} | {item['pieza']} | {item['objetivo']} |\n"

    md += f"""
---

## 5. Recomendaciones de uso

- Adaptar cada texto al estilo real de la marca o proyecto.
- No prometer resultados imposibles.
- Usar imágenes propias o legalmente autorizadas.
- Medir qué canal funciona mejor.
- Repetir la campaña mejorando los mensajes.

---

## 6. Archivos reales generados

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces['index']} |
| HTML | {enlaces['html']} |
| Markdown | {enlaces['markdown']} |
| TXT | {enlaces['txt']} |
| JSON | {enlaces['json']} |
| CSV calendario | {enlaces['csv']} |
| ZIP completo | {enlaces['zip']} |

---

## 7. Cierre

Pack de marketing generado por GENESIOS con contenido multicanal, calendario, estrategia, copies y archivos descargables reales.
"""
    return md

def _html(tema, fecha, md):
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Marketing GENESIOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;padding:28px;background:#020617;color:#f8fafc;font-family:Arial,sans-serif}}
.card{{max-width:1040px;margin:auto;background:rgba(15,23,42,.94);border:1px solid rgba(103,232,249,.35);border-radius:26px;padding:34px;box-shadow:0 0 46px rgba(34,211,238,.18)}}
h1{{color:#67e8f9}}
pre{{white-space:pre-wrap;line-height:1.55;font-size:15px}}
</style>
</head>
<body>
<main class="card">
<h1>Contenido para redes y marketing · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)} · <strong>Fecha:</strong> {escape(fecha)}</p>
<pre>{escape(md)}</pre>
</main>
</body>
</html>"""

def _index(tema, mid, enlaces):
    botones = [
        ("html", "Abrir HTML"),
        ("markdown", "Abrir Markdown"),
        ("txt", "Abrir TXT"),
        ("json", "Abrir JSON"),
        ("csv", "Abrir CSV"),
        ("zip", "Descargar ZIP"),
    ]
    links = "".join([f"<a class='btn' href='{enlaces[k]}'>{label}</a>" for k, label in botones])
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Marketing GENESIOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;min-height:100vh;font-family:Arial,sans-serif;background:radial-gradient(circle at top,#0f172a,#020617 70%);color:#f8fafc;display:flex;align-items:center;justify-content:center;padding:28px}}
.card{{max-width:900px;width:100%;border:1px solid rgba(103,232,249,.35);border-radius:24px;padding:30px;background:rgba(15,23,42,.9);box-shadow:0 0 42px rgba(34,211,238,.18)}}
h1{{color:#67e8f9;margin-top:0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin-top:24px}}
.btn{{display:block;padding:14px 16px;border-radius:14px;text-decoration:none;color:#020617;background:#67e8f9;font-weight:700;text-align:center}}
.meta{{margin-top:20px;opacity:.8;font-size:14px}}
</style>
</head>
<body>
<main class="card">
<h1>Contenido para redes y marketing · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)}</p>
<p>Pack real multicanal con posts, stories, guiones, email, landing, anuncio, calendario CSV y ZIP completo.</p>
<section class="grid">{links}</section>
<p class="meta">ID marketing: {escape(mid)}</p>
</main>
</body>
</html>"""

def generar_marketing(mensaje: str, contenido_ia: str = "") -> str:
    tema = _tema(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")
    ideas = _limpiar_ia(contenido_ia)
    piezas = _crear_piezas(tema, ideas)
    calendario = _calendario(piezas)

    mid = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"
    carpeta = os.path.join(BASE_STATIC_DIR, mid)
    os.makedirs(carpeta, exist_ok=True)

    enlaces = {
        "markdown": f"{BASE_STATIC_URL}/{mid}/marketing.md",
        "txt": f"{BASE_STATIC_URL}/{mid}/marketing.txt",
        "html": f"{BASE_STATIC_URL}/{mid}/marketing.html",
        "json": f"{BASE_STATIC_URL}/{mid}/marketing.json",
        "csv": f"{BASE_STATIC_URL}/{mid}/calendario_marketing.csv",
        "index": f"{BASE_STATIC_URL}/{mid}/index.html",
        "zip": f"{BASE_STATIC_URL}/{mid}/marketing_completo.zip",
    }

    md = _markdown(tema, fecha, ideas, piezas, calendario, enlaces)
    html = _html(tema, fecha, md)
    index = _index(tema, mid, enlaces)

    datos = {
        "id": mid,
        "tema": tema,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "tipo": "contenido_redes_marketing",
        "plataformas": PLATAFORMAS,
        "hashtags": _hashtags(tema),
        "ideas_base": ideas,
        "piezas": piezas,
        "calendario": calendario,
        "archivos": enlaces,
    }

    rutas = {
        "marketing.md": md,
        "marketing.txt": md,
        "marketing.html": html,
        "marketing.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "index.html": index,
    }

    for nombre, contenido in rutas.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    csv_path = os.path.join(carpeta, "calendario_marketing.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dia", "canal", "pieza", "objetivo"])
        for item in calendario:
            w.writerow([item["dia"], item["canal"], item["pieza"], item["objetivo"]])

    with zipfile.ZipFile(os.path.join(carpeta, "marketing_completo.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in list(rutas.keys()) + ["calendario_marketing.csv"]:
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    return md
