import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape


BASE_STATIC_DIR = "/app/static/fichas"
BASE_STATIC_URL = "/static/fichas"


def _limpiar_tema(texto: str) -> str:
    texto = (texto or "").strip()
    patrones = [
        r"ficha descargable\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"ficha educativa\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"ficha resumen\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"crear ficha\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"crea una ficha\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"genera una ficha\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"ficha\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]

    for patron in patrones:
        m = re.search(patron, texto, re.IGNORECASE)
        if m and m.group(1).strip():
            return m.group(1).strip()

    return texto if texto else "Ficha GENESIOS"


def _slug(texto: str) -> str:
    texto = texto.lower().strip()
    texto = texto.replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u").replace("ñ", "n")
    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    texto = texto.strip("-")
    return texto[:60] or "ficha-genesios"


def _limpiar_linea_visual(texto: str) -> str:
    texto = (texto or "").strip()
    texto = texto.replace("|", " ")
    texto = texto.replace("**", " ")
    texto = texto.replace("__", " ")
    texto = texto.replace("`", " ")
    texto = texto.replace("#", " ")
    texto = texto.replace(">", " ")
    texto = texto.replace("[", " ")
    texto = texto.replace("]", " ")
    texto = texto.replace("(", " ")
    texto = texto.replace(")", " ")
    texto = texto.replace("+", " ")
    texto = texto.replace(":", " ")
    texto = texto.strip("-•* 0123456789.").strip()
    texto = re.sub(r"\s+", " ", texto)

    prohibidos = [
        "entrada del usuario",
        "respuesta de genesios",
        "tabla",
        "estado",
        "resultado",
        "scripted",
        "output",
    ]

    normalizado = texto.lower().strip()

    if not normalizado:
        return ""

    if normalizado in prohibidos:
        return ""

    if len(texto) < 4:
        return ""

    return texto[:130]


def _linea_premium_valida(texto: str) -> bool:
    """NOVA&PABLO · FICHA LIMPIEZA PREMIUM SEGURA"""
    texto = (texto or "").strip()
    if not texto:
        return False

    normalizado = texto.lower()

    basura_directa = [
        "erespe",
        "placcien",
        "cótast",
        "hastado",
        "siste que",
        "no tiene acción",
        "conectado la informac",
        "conc ec",
        "noc v",
        "gest e",
        "día 24",
        "dia 24",
        "n d a c",
        "en n de",
        "assistant",
        "scripted",
        "output",
        "entrada del usuario",
        "respuesta de genesios",
    ]

    if any(b in normalizado for b in basura_directa):
        return False

    palabras = re.findall(r"[A-Za-zÁÉÍÓÚáéíóúÑñ0-9]+", texto)

    if len(palabras) < 3:
        return False

    letras_sueltas = re.findall(r"\b[A-Za-zÁÉÍÓÚáéíóúÑñ]\b", texto)
    if len(letras_sueltas) >= 4:
        return False

    palabras_cortas = [w for w in palabras if len(w) <= 2]
    if len(palabras_cortas) > max(5, len(palabras) // 2):
        return False

    letras = [c for c in texto if c.isalpha()]
    if letras:
        ratio_mayus = sum(1 for c in letras if c.isupper()) / max(len(letras), 1)
        if len(texto) > 35 and ratio_mayus > 0.50:
            return False

    return True


def _limpiar_contenido_ia(contenido: str) -> str:
    """NOVA&PABLO · FICHA LIMPIEZA PREMIUM SEGURA"""
    contenido = (contenido or "").replace("\r", "").strip()

    for corte in ["RESPUESTA DE GENESIOS:", "RESPUESTA:"]:
        if corte in contenido:
            contenido = contenido.split(corte)[-1]

    for corte in [
        "ENTRADA DEL USUARIO:",
        "INSTRUCCIÓN:",
        "INSTRUCCION:",
        "RECONOCIMIENTO DE PATRONES",
        "\nassistant",
        "assistant",
        "scripted",
        "#### Output:",
        "```",
        "[USUARIO]",
        "[GENESIOS]",
    ]:
        if corte in contenido:
            contenido = contenido.split(corte)[0]

    basura_saludo = [
        "¡Hola! Soy GENESIOS",
        "Hola! Soy GENESIOS",
        "Me diriges a ti",
        "¿Quieres saber más",
        "Si tienes alguna pregunta",
        "no dudes en preguntar",
    ]

    lineas = []
    vistas = set()

    for linea in contenido.splitlines():
        limpia = _limpiar_linea_visual(linea)
        if not limpia:
            continue
        if any(b in limpia for b in basura_saludo):
            continue
        if not _linea_premium_valida(limpia):
            continue
        if limpia in vistas:
            continue

        vistas.add(limpia)
        lineas.append(limpia[:150])

        if len(lineas) >= 8:
            break

    limpio = "\n".join(lineas).strip()

    if len(limpio) < 160:
        limpio = (
            "Resumen: ficha organizada por GENESIOS para consultar el tema de forma clara, breve y descargable.\n"
            "Utilidad: sirve para estudio, explicación, repaso, presentación y conservación del material generado.\n"
            "Puntos clave: resume la idea principal, ordena la información y facilita una revisión rápida.\n"
            "Límites: el contenido debe revisarse manualmente si se usa en un contexto profesional o público.\n"
            "Checklist: tema identificado, puntos clave revisados, utilidad comprendida, límites tenidos en cuenta y archivos descargados si procede."
        )

    return limpio


def _extraer_puntos(contenido: str, maximo: int = 6):
    """NOVA&PABLO · FICHA LIMPIEZA PREMIUM SEGURA"""
    puntos = []

    for linea in contenido.splitlines():
        limpia = _limpiar_linea_visual(linea)
        if not limpia:
            continue
        if not _linea_premium_valida(limpia):
            continue
        if 12 <= len(limpia) <= 150 and limpia not in puntos:
            puntos.append(limpia)
        if len(puntos) >= maximo:
            break

    base = [
        "Resumen claro del tema tratado",
        "Utilidad práctica para consulta y estudio",
        "Puntos clave organizados de forma breve",
        "Límites explicados sin exagerar",
        "Archivos reales disponibles para descarga",
        "Revisión humana recomendada antes de uso profesional",
    ]

    for item in base:
        if len(puntos) >= maximo:
            break
        if item not in puntos:
            puntos.append(item)

    return puntos[:maximo]



def _construir_markdown(tema: str, fecha: str, contenido_ia: str, puntos: list, enlaces: dict) -> str:
    puntos_md = "\n".join([f"- {p}" for p in puntos])

    return f"""# FICHA DESCARGABLE · GENESIOS

**Tema:** {tema}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero  
**Tipo:** Ficha descargable real

---

## 1. Título de la ficha

**{tema}**

---

## 2. Definición breve

{contenido_ia}

---

## 3. Puntos clave

{puntos_md}

---

## 4. Utilidad práctica

Esta ficha sirve para consultar el tema de forma rápida, ordenada y descargable. Está pensada para estudio, explicación, repaso, presentación o uso interno del usuario.

---

## 5. Pasos recomendados

1. Leer la definición breve.
2. Revisar los puntos clave.
3. Usar la ficha como apoyo.
4. Descargar el ZIP si se quiere conservar todo el material.
5. Revisar manualmente si se va a usar en un contexto profesional.

---

## 6. Checklist

- [ ] Tema identificado.
- [ ] Puntos clave revisados.
- [ ] Utilidad comprendida.
- [ ] Límites tenidos en cuenta.
- [ ] Archivo descargado si procede.

---

## 7. Archivos reales generados

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces['index']} |
| HTML | {enlaces['html']} |
| Markdown | {enlaces['markdown']} |
| TXT | {enlaces['txt']} |
| JSON | {enlaces['json']} |
| ZIP completo | {enlaces['zip']} |

---

## 8. Cierre de ficha

Ficha generada por GENESIOS como recurso descargable real, con HTML, Markdown, TXT, JSON, panel index y ZIP completo.
"""


def _html_ficha(tema: str, fecha: str, contenido_ia: str, puntos: list) -> str:
    lis = "\n".join([f"<li>{escape(p)}</li>" for p in puntos])

    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>{escape(tema)} · Ficha GENESIOS</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body {{
      margin: 0;
      padding: 28px;
      background: #020617;
      color: #f8fafc;
      font-family: Arial, sans-serif;
    }}
    .ficha {{
      max-width: 900px;
      margin: 0 auto;
      background: linear-gradient(180deg, rgba(15,23,42,.96), rgba(2,6,23,.98));
      border: 1px solid rgba(103,232,249,.38);
      border-radius: 26px;
      padding: 34px;
      box-shadow: 0 0 46px rgba(34,211,238,.18);
    }}
    h1 {{
      color: #67e8f9;
      margin-top: 0;
      font-size: 34px;
    }}
    h2 {{
      color: #a5f3fc;
      margin-top: 28px;
    }}
    .meta {{
      opacity: .8;
      margin-bottom: 26px;
    }}
    li {{
      margin: 10px 0;
      line-height: 1.45;
    }}
    .box {{
      border: 1px solid rgba(148,163,184,.35);
      border-radius: 18px;
      padding: 18px;
      background: rgba(15,23,42,.7);
      line-height: 1.55;
    }}
    @media print {{
      body {{ background: white; color: black; }}
      .ficha {{ box-shadow: none; border: 1px solid #222; color: black; }}
      h1, h2 {{ color: black; }}
    }}
  </style>
</head>
<body>
  <article class="ficha">
    <h1>Ficha descargable · GENESIOS</h1>
    <p class="meta"><strong>Tema:</strong> {escape(tema)} · <strong>Fecha:</strong> {escape(fecha)}</p>

    <h2>Definición breve</h2>
    <div class="box">{escape(contenido_ia).replace(chr(10), "<br>")}</div>

    <h2>Puntos clave</h2>
    <ul>
      {lis}
    </ul>

    <h2>Uso recomendado</h2>
    <p>Consulta rápida, estudio, explicación, repaso, presentación o descarga para conservar la información.</p>

    <h2>Cierre</h2>
    <p>NOVA&PABLO · correcto, real y verdadero · ficha generada como archivo real descargable.</p>
  </article>
</body>
</html>
"""


def _index_html(tema: str, ficha_id: str, enlaces: dict) -> str:
    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>{escape(tema)} · Ficha descargable GENESIOS</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body {{
      margin: 0;
      min-height: 100vh;
      font-family: Arial, sans-serif;
      background: radial-gradient(circle at top, #0f172a, #020617 70%);
      color: #f8fafc;
      display: flex;
      justify-content: center;
      align-items: center;
      padding: 28px;
    }}
    .card {{
      max-width: 880px;
      width: 100%;
      border: 1px solid rgba(103,232,249,.35);
      border-radius: 24px;
      padding: 30px;
      background: rgba(15,23,42,.9);
      box-shadow: 0 0 42px rgba(34,211,238,.18);
    }}
    h1 {{ color: #67e8f9; margin-top: 0; }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 14px;
      margin-top: 24px;
    }}
    .btn {{
      display: block;
      padding: 14px 16px;
      border-radius: 14px;
      text-decoration: none;
      color: #020617;
      background: #67e8f9;
      font-weight: 700;
      text-align: center;
    }}
    .meta {{ margin-top: 20px; opacity: .8; font-size: 14px; }}
  </style>
</head>
<body>
  <main class="card">
    <h1>FICHA DESCARGABLE · GENESIOS</h1>
    <p><strong>Tema:</strong> {escape(tema)}</p>
    <p>Ficha real generada con HTML, Markdown, TXT, JSON, panel index y ZIP descargable.</p>

    <section class="grid">
      <a class="btn" href="{enlaces['html']}">Abrir HTML</a>
      <a class="btn" href="{enlaces['markdown']}">Abrir Markdown</a>
      <a class="btn" href="{enlaces['txt']}">Abrir TXT</a>
      <a class="btn" href="{enlaces['json']}">Abrir JSON</a>
      <a class="btn" href="{enlaces['zip']}">Descargar ZIP</a>
    </section>

    <p class="meta">ID de ficha: {escape(ficha_id)}</p>
  </main>
</body>
</html>
"""


def generar_ficha(mensaje: str, contenido_ia: str = "") -> str:
    tema = _limpiar_tema(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")
    contenido_ia = _limpiar_contenido_ia(contenido_ia)
    puntos = _extraer_puntos(contenido_ia)

    ficha_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"
    carpeta = os.path.join(BASE_STATIC_DIR, ficha_id)
    os.makedirs(carpeta, exist_ok=True)

    enlaces = {
        "markdown": f"{BASE_STATIC_URL}/{ficha_id}/ficha.md",
        "txt": f"{BASE_STATIC_URL}/{ficha_id}/ficha.txt",
        "html": f"{BASE_STATIC_URL}/{ficha_id}/ficha.html",
        "json": f"{BASE_STATIC_URL}/{ficha_id}/ficha.json",
        "index": f"{BASE_STATIC_URL}/{ficha_id}/index.html",
        "zip": f"{BASE_STATIC_URL}/{ficha_id}/ficha_completa.zip",
    }

    markdown = _construir_markdown(tema, fecha, contenido_ia, puntos, enlaces)
    html = _html_ficha(tema, fecha, contenido_ia, puntos)
    index = _index_html(tema, ficha_id, enlaces)

    datos = {
        "id": ficha_id,
        "tema": tema,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "tipo": "ficha_descargable_real",
        "puntos_clave": puntos,
        "archivos": enlaces,
    }

    rutas = {
        "ficha.md": markdown,
        "ficha.txt": markdown,
        "ficha.html": html,
        "ficha.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "index.html": index,
    }

    for nombre, contenido in rutas.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    zip_path = os.path.join(carpeta, "ficha_completa.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for nombre in rutas:
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    return markdown
