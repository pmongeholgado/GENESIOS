import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape

from multimedia.imagenes.generar_imagen import generar_imagen, construir_prompt_visual

BASE_STATIC_DIR = "/app/static/imagenes_premium"
BASE_STATIC_URL = "/static/imagenes_premium"

def _slug(texto):
    texto = (texto or "").lower().strip()
    for a,b in {"á":"a","é":"e","í":"i","ó":"o","ú":"u","ñ":"n"}.items():
        texto = texto.replace(a,b)
    texto = re.sub(r"[^a-z0-9]+","-",texto)
    return texto.strip("-")[:70] or "imagen-premium"

def _limpiar_tema(mensaje):
    texto = (mensaje or "").strip()
    patrones = [
        r"crea una imagen\s*(?:premium)?\s*(?:de|sobre|para)?\s*[:\-]?\s*(.+)",
        r"genera una imagen\s*(?:premium)?\s*(?:de|sobre|para)?\s*[:\-]?\s*(.+)",
        r"haz una imagen\s*(?:premium)?\s*(?:de|sobre|para)?\s*[:\-]?\s*(.+)",
        r"crea una ilustraci[oó]n\s*(?:premium)?\s*(?:de|sobre|para)?\s*[:\-]?\s*(.+)",
        r"genera una ilustraci[oó]n\s*(?:premium)?\s*(?:de|sobre|para)?\s*[:\-]?\s*(.+)",
    ]
    for p in patrones:
        m = re.search(p, texto, re.I)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return texto or "Imagen premium GENESIOS"

def _crear_prompt_premium(tema):
    return (
        f"{tema}, imagen premium cinematográfica, composición profesional, "
        "iluminación dramática, alto detalle, profundidad visual, enfoque nítido, "
        "estética tecnológica avanzada, acabado de portada profesional, "
        "equilibrio de color, sin texto deformado, sin marcas de agua, sin ruido visual, "
        "calidad editorial, presentación visual de alto impacto"
    )

def _markdown(tema, fecha, image_url, prompt_premium, prompt_tecnico, enlaces):
    return f"""# IMAGEN PREMIUM · GENESIOS

**Tema:** {tema}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero  
**Tipo:** Paquete premium de imagen

---

## 1. Imagen generada

![Imagen premium]({image_url})

---

## 2. Enlace directo de imagen

{image_url}

---

## 3. Prompt premium usado

{prompt_premium}

---

## 4. Prompt técnico final

{prompt_tecnico}

---

## 5. Uso recomendado

- Portada de proyecto.
- Presentación visual.
- Apoyo para dossier.
- Imagen de campaña.
- Imagen para explicar una idea.
- Material base para chatNOVAP cuando necesite apoyo visual desde GENESIOS.

---

## 6. Criterio de calidad

- Imagen generada con URL directa.
- Prompt reforzado de forma premium.
- Archivos locales creados.
- Metadata disponible en JSON.
- Panel index descargable.
- ZIP completo disponible.
- Se conserva image_url para compatibilidad con chatNOVAP.

---

## 7. Archivos reales generados

| Archivo | Enlace |
|---|---|
| Panel premium | {enlaces['index']} |
| Markdown | {enlaces['markdown']} |
| TXT | {enlaces['txt']} |
| JSON | {enlaces['json']} |
| Prompt premium | {enlaces['prompt']} |
| ZIP completo | {enlaces['zip']} |

---

## 8. Cierre premium

La imagen queda asociada a un paquete premium descargable sin romper el sistema anterior de generación por image_url.
"""

def _html(tema, fecha, image_url, md):
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Imagen Premium GENESIOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;padding:28px;background:#020617;color:#f8fafc;font-family:Arial,sans-serif}}
.card{{max-width:1120px;margin:auto;background:linear-gradient(180deg,rgba(15,23,42,.96),rgba(2,6,23,.98));border:1px solid rgba(103,232,249,.42);border-radius:30px;padding:34px;box-shadow:0 0 58px rgba(34,211,238,.22)}}
h1{{color:#67e8f9}}
.badge{{display:inline-block;background:#67e8f9;color:#020617;font-weight:900;padding:9px 14px;border-radius:999px}}
img{{max-width:100%;border-radius:24px;border:1px solid rgba(103,232,249,.35);box-shadow:0 0 35px rgba(34,211,238,.20)}}
pre{{white-space:pre-wrap;line-height:1.55;font-size:15px}}
a{{color:#67e8f9}}
</style>
</head>
<body>
<main class="card">
<span class="badge">IMAGEN PREMIUM</span>
<h1>Imagen premium · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)} · <strong>Fecha:</strong> {escape(fecha)}</p>
<p><a href="{escape(image_url)}" target="_blank" rel="noopener">Abrir imagen directa</a></p>
<img src="{escape(image_url)}" alt="Imagen premium GENESIOS">
<pre>{escape(md)}</pre>
</main>
</body>
</html>"""

def _index(tema, pid, image_url, enlaces):
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Imagen Premium GENESIOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;min-height:100vh;font-family:Arial,sans-serif;background:radial-gradient(circle at top,#164e63,#020617 70%);color:#f8fafc;display:flex;align-items:center;justify-content:center;padding:28px}}
.card{{max-width:980px;width:100%;border:1px solid rgba(103,232,249,.42);border-radius:28px;padding:34px;background:rgba(15,23,42,.94);box-shadow:0 0 56px rgba(34,211,238,.23)}}
h1{{color:#67e8f9;margin-top:0}}
img{{width:100%;max-height:720px;object-fit:contain;border-radius:22px;border:1px solid rgba(103,232,249,.35);background:#020617}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin-top:22px}}
.btn{{display:block;padding:14px 15px;border-radius:14px;text-decoration:none;color:#020617;background:#67e8f9;font-weight:900;text-align:center}}
.meta{{margin-top:18px;opacity:.8;font-size:14px}}
</style>
</head>
<body>
<main class="card">
<h1>Imagen premium · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)}</p>
<img src="{escape(image_url)}" alt="Imagen premium GENESIOS">
<section class="grid">
<a class="btn" href="{escape(image_url)}" target="_blank" rel="noopener">Abrir Imagen</a>
<a class="btn" href="{enlaces['html']}">Abrir HTML Premium</a>
<a class="btn" href="{enlaces['markdown']}">Abrir Markdown</a>
<a class="btn" href="{enlaces['txt']}">Abrir TXT</a>
<a class="btn" href="{enlaces['json']}">Abrir JSON</a>
<a class="btn" href="{enlaces['prompt']}">Abrir Prompt</a>
<a class="btn" href="{enlaces['zip']}">Descargar ZIP Premium</a>
</section>
<p class="meta">ID imagen premium: {escape(pid)}</p>
</main>
</body>
</html>"""

def generar_imagen_premium(mensaje, contenido_ia=""):
    tema = _limpiar_tema(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")

    prompt_premium = _crear_prompt_premium(tema)
    prompt_tecnico = construir_prompt_visual(prompt_premium)
    image_url = generar_imagen(prompt_premium)

    pid = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"
    carpeta = os.path.join(BASE_STATIC_DIR, pid)
    os.makedirs(carpeta, exist_ok=True)

    enlaces = {
        "index": f"{BASE_STATIC_URL}/{pid}/index.html",
        "markdown": f"{BASE_STATIC_URL}/{pid}/imagen_premium.md",
        "txt": f"{BASE_STATIC_URL}/{pid}/imagen_premium.txt",
        "html": f"{BASE_STATIC_URL}/{pid}/imagen_premium.html",
        "json": f"{BASE_STATIC_URL}/{pid}/imagen_premium.json",
        "prompt": f"{BASE_STATIC_URL}/{pid}/prompt_premium.txt",
        "zip": f"{BASE_STATIC_URL}/{pid}/imagen_premium_completa.zip",
    }

    md = _markdown(tema, fecha, image_url, prompt_premium, prompt_tecnico, enlaces)
    html = _html(tema, fecha, image_url, md)
    index = _index(tema, pid, image_url, enlaces)

    datos = {
        "id": pid,
        "tema": tema,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "tipo": "imagen_premium_genesios",
        "image_url": image_url,
        "panel_url": enlaces["index"],
        "prompt_premium": prompt_premium,
        "prompt_tecnico": prompt_tecnico,
        "compatibilidad_chatnovap": {
            "image_url_se_mantiene": True,
            "panel_premium_disponible": True,
            "no_rompe_respuesta_anterior": True
        },
        "archivos": enlaces
    }

    archivos = {
        "imagen_premium.md": md,
        "imagen_premium.txt": md,
        "imagen_premium.html": html,
        "imagen_premium.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "prompt_premium.txt": prompt_premium,
        "index.html": index,
    }

    for nombre, contenido in archivos.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    zip_path = os.path.join(carpeta, "imagen_premium_completa.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in archivos:
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    respuesta = (
        "Aquí tienes tu imagen premium GENESIOS.\n\n"
        f"Imagen directa:\n{image_url}\n\n"
        f"Panel premium descargable:\n{enlaces['index']}\n\n"
        f"ZIP premium:\n{enlaces['zip']}"
    )

    return {
        "respuesta": respuesta,
        "image_url": image_url,
        "panel_url": enlaces["index"],
        "zip_url": enlaces["zip"],
        "id": pid
    }
