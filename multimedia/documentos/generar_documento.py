import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape


BASE_STATIC_DIR = "/app/static/documentos"
BASE_STATIC_URL = "/static/documentos"


def _limpiar_tema(texto: str) -> str:
    texto = (texto or "").strip()

    patrones = [
        r"documento completo\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"genera un documento\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"crear documento\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"haz un documento\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]

    for patron in patrones:
        m = re.search(patron, texto, re.IGNORECASE)
        if m and m.group(1).strip():
            return m.group(1).strip()

    return texto if texto else "Documento GENESIOS"


def _slug(texto: str) -> str:
    texto = texto.lower().strip()
    texto = texto.replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u").replace("ñ", "n")
    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    texto = texto.strip("-")
    return texto[:60] or "documento-genesios"


def _limpiar_contenido_ia(contenido: str) -> str:
    contenido = (contenido or "").replace("\r", "").strip()

    cortes_inicio = [
        "RESPUESTA DE GENESIOS:",
        "RESPUESTA:",
    ]

    for corte in cortes_inicio:
        if corte in contenido:
            contenido = contenido.split(corte)[-1]

    cortes_final = [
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
    ]

    for corte in cortes_final:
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
            "GENESIOS prepara este documento como base completa y revisable. "
            "El contenido queda estructurado para explicar el tema con claridad, utilidad, límites, desarrollo, conclusiones y próximos pasos."
        )

    return limpio


def _construir_markdown(tema: str, fecha: str, contenido_ia: str) -> str:
    contenido_ia = _limpiar_contenido_ia(contenido_ia)

    return f"""# DOCUMENTO COMPLETO · GENESIOS

**Título:** {tema}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero  
**Tipo:** Documento completo descargable

---

## 1. Portada

**Documento:** {tema}

Este documento ha sido generado por GENESIOS como material completo, estructurado y descargable. Su finalidad es convertir una idea o tema en una pieza clara, organizada, revisable y útil para presentación, estudio, trabajo o desarrollo de proyecto.

---

## 2. Índice

1. Portada  
2. Índice  
3. Resumen ejecutivo  
4. Núcleo IA de GENESIOS  
5. Desarrollo completo  
6. Tabla de puntos clave  
7. Análisis de utilidad  
8. Riesgos, límites y mejoras  
9. Conclusiones  
10. Plan de acción  
11. Guion de lectura  
12. Checklist final  
13. Cierre del documento  

---

## 3. Resumen ejecutivo

El tema **{tema}** se organiza en este documento para que pueda entenderse sin depender de respuestas sueltas. El objetivo es ofrecer una base sólida, completa y útil, con estructura suficiente para ser leída, revisada, compartida o ampliada.

---

## 4. Núcleo IA de GENESIOS

{contenido_ia}

---

## 5. Desarrollo completo

### 5.1. Descripción general

**{tema}** debe explicarse con una estructura clara: qué es, para qué sirve, qué problema resuelve, a quién puede ayudar y cómo puede evolucionar.

### 5.2. Propósito

El propósito principal es transformar una idea en un contenido comprensible y accionable. Un documento completo no debe limitarse a describir: debe ordenar, explicar, orientar y permitir avanzar.

### 5.3. Valor principal

El valor de este documento está en reunir en un solo lugar:

- explicación clara,
- puntos clave,
- análisis práctico,
- conclusiones,
- plan de acción,
- guion de lectura,
- checklist de revisión.

### 5.4. Aplicación práctica

Este documento puede utilizarse como base para:

- presentar una idea,
- explicar un proyecto,
- preparar una propuesta,
- estudiar un tema,
- organizar una reunión,
- generar material complementario.

---

## 6. Tabla de puntos clave

| Área | Explicación | Utilidad |
|---|---|---|
| Tema central | {tema} | Define el foco del documento |
| Resumen | Síntesis inicial | Permite entender rápido |
| Desarrollo | Explicación completa | Da profundidad |
| Tabla | Orden visual | Facilita revisión |
| Conclusiones | Cierre razonado | Evita dispersión |
| Plan de acción | Pasos concretos | Convierte el texto en avance |
| Guion | Lectura preparada | Facilita presentación |
| Checklist | Control final | Evita cierre falso |

---

## 7. Análisis de utilidad

Este documento resulta útil cuando se necesita pasar de una idea general a un material ordenado. Su valor no está solo en el texto, sino en la estructura completa que permite revisar si el tema está suficientemente explicado.

---

## 8. Riesgos, límites y mejoras

| Riesgo | Consecuencia | Mejora recomendada |
|---|---|---|
| Texto demasiado general | Pierde fuerza | Añadir ejemplos concretos |
| Falta de evidencia | Puede parecer incompleto | Validar datos antes de publicar |
| Exceso de promesas | Rompe confianza | Mantener verdad técnica |
| Falta de estructura | Dificulta lectura | Respetar secciones |
| Cierre prematuro | Deja partes débiles | Revisar checklist |

---

## 9. Conclusiones

El tema **{tema}** queda desarrollado como documento completo inicial. El contenido permite comprender la idea, presentarla con orden y detectar mejoras antes de considerarla cerrada.

La conclusión principal es que un documento completo debe servir para avanzar, no solo para ocupar espacio con texto.

---

## 10. Plan de acción

### Paso 1 · Revisar
Leer el documento completo y comprobar si el tema queda claro.

### Paso 2 · Completar
Añadir datos propios, ejemplos reales o evidencias cuando sean necesarias.

### Paso 3 · Adaptar
Preparar una versión para el público concreto: usuario, cliente, equipo técnico, inversor, profesor o lector general.

### Paso 4 · Presentar
Usar el guion de lectura como base para explicar el documento.

### Paso 5 · Validar
Aplicar el checklist final antes de declarar el documento cerrado.

---

## 11. Guion de lectura

Hoy presentamos el documento **{tema}**.  
La finalidad de este material es ordenar la información de forma clara y útil.  
Primero se resume la idea principal. Después se desarrolla el contenido, se organizan los puntos clave, se revisan riesgos y límites, y se propone un plan de acción.  
Este documento no pretende cerrar sin revisión, sino servir como base completa para mejorar, presentar y avanzar.

---

## 12. Checklist final

- [ ] El título es claro.
- [ ] El resumen ejecutivo se entiende.
- [ ] El núcleo IA aporta contenido útil.
- [ ] El desarrollo explica el tema.
- [ ] La tabla resume puntos clave.
- [ ] Hay análisis de utilidad.
- [ ] Hay riesgos y mejoras.
- [ ] Hay conclusiones.
- [ ] Hay plan de acción.
- [ ] Hay guion de lectura.
- [ ] El documento puede descargarse.
- [ ] El ZIP contiene los archivos reales.
- [ ] No hay restos internos prohibidos.
- [ ] No se declara cerrado sin revisión humana.

---

## 13. Cierre del documento

Este documento queda generado como carpeta real dentro de GENESIOS, con archivos descargables y ZIP completo. Su estado debe validarse por contenido, peso de archivos y utilidad real.

**Estado:** documento completo generado por GENESIOS.
"""


def _markdown_a_html(markdown: str, titulo: str) -> str:
    html = []

    for linea in markdown.splitlines():
        limpia = linea.strip()

        if limpia.startswith("# "):
            html.append(f"<h1>{escape(limpia[2:])}</h1>")
        elif limpia.startswith("## "):
            html.append(f"<h2>{escape(limpia[3:])}</h2>")
        elif limpia.startswith("### "):
            html.append(f"<h3>{escape(limpia[4:])}</h3>")
        elif limpia.startswith("- [ ]"):
            html.append(f"<p>☐ {escape(limpia[5:].strip())}</p>")
        elif limpia.startswith("- "):
            html.append(f"<p>• {escape(limpia[2:])}</p>")
        elif limpia.startswith("|"):
            html.append(f"<pre>{escape(linea)}</pre>")
        elif limpia == "---":
            html.append("<hr>")
        elif limpia:
            html.append(f"<p>{escape(linea)}</p>")
        else:
            html.append("")

    cuerpo = "\n".join(html)

    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>{escape(titulo)} · GENESIOS</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body {{
      font-family: Arial, sans-serif;
      max-width: 980px;
      margin: 0 auto;
      padding: 32px;
      line-height: 1.65;
      background: #020617;
      color: #f8fafc;
    }}
    h1, h2, h3 {{ color: #67e8f9; }}
    p {{ font-size: 16px; }}
    pre {{
      white-space: pre-wrap;
      background: rgba(255,255,255,0.08);
      padding: 10px;
      border-radius: 10px;
      overflow-x: auto;
    }}
    hr {{
      border: 0;
      border-top: 1px solid rgba(255,255,255,0.2);
      margin: 28px 0;
    }}
  </style>
</head>
<body>
{cuerpo}
</body>
</html>
"""


def _construir_index_html(tema: str, documento_id: str, enlaces: dict) -> str:
    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>{escape(tema)} · Documento GENESIOS</title>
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
      max-width: 860px;
      width: 100%;
      border: 1px solid rgba(103,232,249,.35);
      border-radius: 24px;
      padding: 30px;
      background: rgba(15,23,42,.88);
      box-shadow: 0 0 42px rgba(34,211,238,.18);
    }}
    h1 {{ color: #67e8f9; margin-top: 0; }}
    p {{ line-height: 1.6; }}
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
    .meta {{
      margin-top: 20px;
      opacity: .8;
      font-size: 14px;
    }}
  </style>
</head>
<body>
  <main class="card">
    <h1>DOCUMENTO COMPLETO · GENESIOS</h1>
    <p><strong>Tema:</strong> {escape(tema)}</p>
    <p>Documento completo generado como carpeta real, con HTML, Markdown, TXT, JSON, panel index y ZIP descargable.</p>

    <section class="grid">
      <a class="btn" href="{enlaces['html']}">Abrir HTML</a>
      <a class="btn" href="{enlaces['markdown']}">Abrir Markdown</a>
      <a class="btn" href="{enlaces['txt']}">Abrir TXT</a>
      <a class="btn" href="{enlaces['json']}">Abrir JSON</a>
      <a class="btn" href="{enlaces['zip']}">Descargar ZIP</a>
    </section>

    <p class="meta">ID del documento: {escape(documento_id)}</p>
  </main>
</body>
</html>
"""


def generar_documento(mensaje: str, contenido_ia: str = "") -> str:
    tema = _limpiar_tema(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")
    documento_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"

    carpeta = os.path.join(BASE_STATIC_DIR, documento_id)
    os.makedirs(carpeta, exist_ok=True)

    enlaces = {
        "markdown": f"{BASE_STATIC_URL}/{documento_id}/documento.md",
        "txt": f"{BASE_STATIC_URL}/{documento_id}/documento.txt",
        "html": f"{BASE_STATIC_URL}/{documento_id}/documento.html",
        "json": f"{BASE_STATIC_URL}/{documento_id}/documento.json",
        "index": f"{BASE_STATIC_URL}/{documento_id}/index.html",
        "zip": f"{BASE_STATIC_URL}/{documento_id}/documento_completo.zip",
    }

    markdown = _construir_markdown(tema, fecha, contenido_ia)
    html = _markdown_a_html(markdown, tema)
    index_html = _construir_index_html(tema, documento_id, enlaces)

    datos = {
        "id": documento_id,
        "tema": tema,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "tipo": "documento_completo",
        "archivos": enlaces,
    }

    rutas = {
        "documento.md": markdown,
        "documento.txt": markdown,
        "documento.html": html,
        "documento.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "index.html": index_html,
    }

    for nombre, contenido in rutas.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    zip_path = os.path.join(carpeta, "documento_completo.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for nombre in rutas:
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    respuesta = markdown
    respuesta += f"""

---

## 14. Archivos reales generados

GENESIOS ha creado una carpeta real para este documento:

**ID del documento:** `{documento_id}`

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces['index']} |
| ZIP completo | {enlaces['zip']} |
| Markdown | {enlaces['markdown']} |
| TXT | {enlaces['txt']} |
| HTML | {enlaces['html']} |
| JSON | {enlaces['json']} |

**Estado real:** documento generado dentro de `{BASE_STATIC_URL}/{documento_id}/`.
"""

    return respuesta
