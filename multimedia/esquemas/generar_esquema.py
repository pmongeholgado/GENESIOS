import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape


BASE_STATIC_DIR = "/app/static/esquemas"
BASE_STATIC_URL = "/static/esquemas"


def _limpiar_tema(texto: str) -> str:
    texto = (texto or "").strip()
    patrones = [
        r"mapa conceptual\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"esquema completo\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"esquema\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"crea un esquema\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"genera un mapa conceptual\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]

    for patron in patrones:
        m = re.search(patron, texto, re.IGNORECASE)
        if m and m.group(1).strip():
            return m.group(1).strip()

    return texto if texto else "Esquema GENESIOS"


def _slug(texto: str) -> str:
    texto = texto.lower().strip()
    texto = texto.replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u").replace("ñ", "n")
    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    texto = texto.strip("-")
    return texto[:60] or "esquema-genesios"


def _limpiar_contenido_ia(contenido: str) -> str:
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
        "#### Conclusión:",
        "```",
        "[USUARIO]",
        "[GENESIOS]",
    ]:
        if corte in contenido:
            contenido = contenido.split(corte)[0]

    basura = [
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
        limpia = linea.strip()
        if not limpia:
            continue
        if any(b in limpia for b in basura):
            continue
        if limpia in vistas:
            continue
        vistas.add(limpia)
        lineas.append(limpia)

    limpio = "\n\n".join(lineas).strip()

    if len(limpio) < 120:
        limpio = (
            "GENESIOS organiza este tema como mapa conceptual real, separando idea central, ramas principales, "
            "subconceptos, utilidad, riesgos, validación y próximos pasos."
        )

    return limpio



def _limpiar_concepto_visual(texto: str) -> str:
    texto = (texto or "").strip()

    # Limpieza visual premium: elimina restos de Markdown, tablas y viñetas IA.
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
        "comportamiento",
        "datos y decisión",
        "datos y decision",
        "tabla",
        "área",
        "area",
        "función",
        "funcion",
        "resultado",
        "estado",
        "---",
    ]

    normalizado = texto.lower().strip()

    if not normalizado:
        return ""

    if normalizado in prohibidos:
        return ""

    if len(texto) < 4:
        return ""

    return texto[:80]


def _conceptos_base(tema: str, contenido_ia: str):
    ramas = [
        {
            "titulo": "Identidad",
            "items": ["Qué es", "Propósito", "Diferenciación"],
        },
        {
            "titulo": "Componentes",
            "items": ["Elementos clave", "Relaciones", "Estructura"],
        },
        {
            "titulo": "Utilidad",
            "items": ["Usuarios", "Aplicación práctica", "Resultado esperado"],
        },
        {
            "titulo": "Desarrollo",
            "items": ["Fases", "Mejoras", "Evolución"],
        },
        {
            "titulo": "Validación",
            "items": ["Evidencia", "Límites", "Revisión humana"],
        },
        {
            "titulo": "Salida final",
            "items": ["Esquema SVG", "HTML", "ZIP descargable"],
        },
    ]

    lineas_utiles = []
    for linea in contenido_ia.splitlines():
        limpia = _limpiar_concepto_visual(linea)

        if not limpia:
            continue

        if 12 <= len(limpia) <= 120:
            lineas_utiles.append(limpia)

    for i, linea in enumerate(lineas_utiles[:6]):
        ramas[i % len(ramas)]["items"][0] = linea

    return {
        "tema": tema,
        "central": tema,
        "ramas": ramas,
    }


def _rect(x, y, w, h, rx, fill, stroke, text, size=18):
    tx = x + w / 2
    ty = y + h / 2 + 6
    return f'''
<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
<text x="{tx}" y="{ty}" text-anchor="middle" font-family="Arial" font-size="{size}" font-weight="700" fill="#f8fafc">{escape(text[:42])}</text>
'''


def _line(x1, y1, x2, y2):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#67e8f9" stroke-width="2" opacity="0.75"/>'


def _crear_svg(conceptos: dict) -> str:
    central = conceptos["central"]
    ramas = conceptos["ramas"]

    width = 1400
    height = 920
    cx = 700
    cy = 160

    posiciones = [
        (150, 330),
        (575, 330),
        (1000, 330),
        (150, 620),
        (575, 620),
        (1000, 620),
    ]

    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<defs>
  <filter id="glow">
    <feGaussianBlur stdDeviation="4" result="coloredBlur"/>
    <feMerge>
      <feMergeNode in="coloredBlur"/>
      <feMergeNode in="SourceGraphic"/>
    </feMerge>
  </filter>
</defs>
<rect width="100%" height="100%" fill="#020617"/>
<circle cx="700" cy="450" r="390" fill="#0f172a" opacity="0.55"/>
<text x="700" y="55" text-anchor="middle" font-family="Arial" font-size="32" font-weight="800" fill="#67e8f9">MAPA CONCEPTUAL · GENESIOS</text>
''']

    svg.append(_rect(460, 95, 480, 95, 24, "#164e63", "#67e8f9", central, 24))

    for idx, rama in enumerate(ramas):
        x, y = posiciones[idx]
        svg.append(_line(cx, cy + 50, x + 160, y))
        svg.append(_rect(x, y, 320, 70, 18, "#1e293b", "#22d3ee", rama["titulo"], 20))

        item_y = y + 92
        for item in rama["items"][:3]:
            svg.append(_line(x + 160, y + 70, x + 160, item_y))
            svg.append(_rect(x + 25, item_y, 270, 50, 14, "#0f172a", "#38bdf8", item, 14))
            item_y += 62

    svg.append('''<text x="700" y="880" text-anchor="middle" font-family="Arial" font-size="16" fill="#94a3b8">NOVA&PABLO · correcto, real y verdadero · esquema generado como SVG real</text>
</svg>''')

    return "\n".join(svg)


def _construir_markdown(tema: str, fecha: str, contenido_ia: str, conceptos: dict, enlaces: dict) -> str:
    ramas_md = ""
    for rama in conceptos["ramas"]:
        ramas_md += f"\n### {rama['titulo']}\n"
        for item in rama["items"]:
            ramas_md += f"- {item}\n"

    return f"""# ESQUEMA Y MAPA CONCEPTUAL REAL · GENESIOS

**Tema:** {tema}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero  
**Tipo:** Esquema visual real con SVG descargable

---

## 1. Idea central

**{tema}**

---

## 2. Núcleo IA de GENESIOS

{contenido_ia}

---

## 3. Mapa conceptual estructurado
{ramas_md}

---

## 4. Archivos visuales reales

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces['index']} |
| SVG visual | {enlaces['svg']} |
| HTML | {enlaces['html']} |
| Markdown | {enlaces['markdown']} |
| TXT | {enlaces['txt']} |
| JSON | {enlaces['json']} |
| ZIP completo | {enlaces['zip']} |

---

## 5. Validación esperada

- Debe existir archivo SVG real.
- Debe existir HTML con el SVG integrado.
- Debe existir index con botones.
- Debe existir JSON con estructura conceptual.
- Debe existir ZIP con archivos internos.
- No debe contener restos internos prohibidos.

---

## 6. Cierre del esquema

Este mapa conceptual queda generado como carpeta real dentro de GENESIOS, con representación visual SVG, archivos descargables y ZIP completo.

**Estado:** esquema conceptual real generado por GENESIOS.
"""


def _html_con_svg(tema: str, svg: str) -> str:
    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>{escape(tema)} · Esquema GENESIOS</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body {{
      margin: 0;
      padding: 28px;
      background: #020617;
      color: #f8fafc;
      font-family: Arial, sans-serif;
    }}
    .wrap {{
      max-width: 1460px;
      margin: 0 auto;
    }}
    h1 {{ color: #67e8f9; }}
    .panel {{
      overflow-x: auto;
      border: 1px solid rgba(103,232,249,.35);
      border-radius: 22px;
      box-shadow: 0 0 42px rgba(34,211,238,.16);
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Esquema y mapa conceptual real · GENESIOS</h1>
    <p><strong>Tema:</strong> {escape(tema)}</p>
    <div class="panel">
      {svg}
    </div>
  </div>
</body>
</html>
"""


def _index_html(tema: str, esquema_id: str, enlaces: dict) -> str:
    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>{escape(tema)} · Mapa Conceptual GENESIOS</title>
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
      max-width: 900px;
      width: 100%;
      border: 1px solid rgba(103,232,249,.35);
      border-radius: 24px;
      padding: 30px;
      background: rgba(15,23,42,.88);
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
    <h1>MAPA CONCEPTUAL REAL · GENESIOS</h1>
    <p><strong>Tema:</strong> {escape(tema)}</p>
    <p>Esquema visual generado como SVG real, con HTML, Markdown, TXT, JSON, panel index y ZIP descargable.</p>

    <section class="grid">
      <a class="btn" href="{enlaces['html']}">Abrir HTML</a>
      <a class="btn" href="{enlaces['svg']}">Abrir SVG</a>
      <a class="btn" href="{enlaces['markdown']}">Abrir Markdown</a>
      <a class="btn" href="{enlaces['txt']}">Abrir TXT</a>
      <a class="btn" href="{enlaces['json']}">Abrir JSON</a>
      <a class="btn" href="{enlaces['zip']}">Descargar ZIP</a>
    </section>

    <p class="meta">ID del esquema: {escape(esquema_id)}</p>
  </main>
</body>
</html>
"""


def generar_esquema(mensaje: str, contenido_ia: str = "") -> str:
    tema = _limpiar_tema(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")
    contenido_ia = _limpiar_contenido_ia(contenido_ia)
    conceptos = _conceptos_base(tema, contenido_ia)

    esquema_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"
    carpeta = os.path.join(BASE_STATIC_DIR, esquema_id)
    os.makedirs(carpeta, exist_ok=True)

    enlaces = {
        "markdown": f"{BASE_STATIC_URL}/{esquema_id}/esquema.md",
        "txt": f"{BASE_STATIC_URL}/{esquema_id}/esquema.txt",
        "html": f"{BASE_STATIC_URL}/{esquema_id}/esquema.html",
        "svg": f"{BASE_STATIC_URL}/{esquema_id}/esquema.svg",
        "json": f"{BASE_STATIC_URL}/{esquema_id}/esquema.json",
        "index": f"{BASE_STATIC_URL}/{esquema_id}/index.html",
        "zip": f"{BASE_STATIC_URL}/{esquema_id}/esquema_completo.zip",
    }

    svg = _crear_svg(conceptos)
    html = _html_con_svg(tema, svg)
    markdown = _construir_markdown(tema, fecha, contenido_ia, conceptos, enlaces)
    index = _index_html(tema, esquema_id, enlaces)

    datos = {
        "id": esquema_id,
        "tema": tema,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "tipo": "esquema_mapa_conceptual_real",
        "conceptos": conceptos,
        "archivos": enlaces,
    }

    rutas = {
        "esquema.md": markdown,
        "esquema.txt": markdown,
        "esquema.html": html,
        "esquema.svg": svg,
        "esquema.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "index.html": index,
    }

    for nombre, contenido in rutas.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    zip_path = os.path.join(carpeta, "esquema_completo.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for nombre in rutas:
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    respuesta = markdown
    respuesta += f"""

---

## 7. Archivos reales generados

GENESIOS ha creado una carpeta real para este esquema:

**ID del esquema:** `{esquema_id}`

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces['index']} |
| SVG visual | {enlaces['svg']} |
| HTML | {enlaces['html']} |
| Markdown | {enlaces['markdown']} |
| TXT | {enlaces['txt']} |
| JSON | {enlaces['json']} |
| ZIP completo | {enlaces['zip']} |

**Estado real:** esquema generado dentro de `{BASE_STATIC_URL}/{esquema_id}/`.
"""

    return respuesta
