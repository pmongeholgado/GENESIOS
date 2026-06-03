import csv
import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape

BASE_STATIC_DIR = "/app/static/proyectos_premium"
BASE_STATIC_URL = "/static/proyectos_premium"

SECCIONES = [
    "Resumen ejecutivo",
    "Problema",
    "Solución",
    "Público objetivo",
    "Propuesta de valor",
    "Diferenciación",
    "Modelo de uso / negocio",
    "Roadmap",
    "Riesgos",
    "Métricas",
    "Pitch",
    "Guion de presentación",
    "Checklist"
]

def _slug(texto):
    texto = (texto or "").lower().strip()
    for a,b in {"á":"a","é":"e","í":"i","ó":"o","ú":"u","ñ":"n"}.items():
        texto = texto.replace(a,b)
    texto = re.sub(r"[^a-z0-9]+","-",texto)
    return texto.strip("-")[:60] or "proyecto-premium"

def _tema(mensaje):
    texto = (mensaje or "").strip()
    patrones = [
        r"paquete completo de presentaci[oó]n de proyectos\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"presentaci[oó]n completa de proyecto\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"dossier completo de proyecto\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"pack completo de proyecto\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"presentar proyecto premium\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]
    for p in patrones:
        m = re.search(p, texto, re.I)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return texto or "Proyecto premium GENESIOS"

def _limpia_linea(texto):
    texto = (texto or "").strip()

    patrones_conversacionales = [
        r"^¡?hola!?\s*[,\.\- ]*",
        r"^como\s+genesios\s*[,\.\- ]*",
        r"^soy\s+genesios\s*[,\.\- ]*",
        r"^te\s+propongo\s*[,\.\- ]*",
        r"^aquí\s+tienes\s*[,\.\- ]*",
        r"^aqui\s+tienes\s*[,\.\- ]*",
        r"^claro\s*[,\.\- ]*",
        r"^por\s+supuesto\s*[,\.\- ]*"
    ]

    cambio = True
    while cambio:
        original = texto
        for patron in patrones_conversacionales:
            texto = re.sub(patron, "", texto, flags=re.I).strip()
        cambio = texto != original

    for x in ["|","**","__","`","#",">","+","[","]"]:
        texto = texto.replace(x," ")

    texto = texto.replace(":", " ")
    texto = texto.strip("-•* ")
    texto = re.sub(r"\s+"," ",texto).strip()

    basura = [
        "respuesta",
        "entrada del usuario",
        "instrucción",
        "instruccion",
        "módulo de información",
        "modulo de informacion",
        "resumen ejecutivo",
        "problema",
        "solución",
        "solucion",
        "público objetivo",
        "publico objetivo",
        "propuesta de valor",
        "diferenciación",
        "diferenciacion",
        "roadmap",
        "pitch",
        "checklist"
    ]

    if texto.lower() in basura:
        return ""

    if "¡hola" in texto.lower() or "como genesios" in texto.lower() or "te propongo" in texto.lower():
        texto = re.sub(r".*?(paquete completo premium|paquete completo|presentación del proyecto|presentacion del proyecto)", "", texto, flags=re.I).strip()
        texto = texto.strip(" .,-")

    return texto[:260]

def _limpia_ia(contenido):
    contenido = (contenido or "").replace("\r","").strip()
    for corte in ["RESPUESTA DE GENESIOS:", "RESPUESTA:"]:
        if corte in contenido:
            contenido = contenido.split(corte)[-1]
    for corte in ["ENTRADA DEL USUARIO:", "INSTRUCCIÓN:", "INSTRUCCION:", "```", "[USUARIO]", "[GENESIOS]"]:
        if corte in contenido:
            contenido = contenido.split(corte)[0]

    basura = ["¡Hola! Soy GENESIOS", "Me diriges a", "¿Quieres saber más", "no dudes en preguntar"]
    lineas = []
    for l in contenido.splitlines():
        l = _limpia_linea(l)
        if l and not any(b in l for b in basura) and l not in lineas:
            lineas.append(l)

    base = [
        "El proyecto debe explicarse con claridad, utilidad real y límites honestos.",
        "La presentación debe mostrar problema, solución, usuario, valor y siguiente paso.",
        "No se debe prometer impacto, ventas o éxito sin evidencia verificable.",
        "El dossier debe servir para usuarios, socios, colaboradores, prensa o posibles inversores.",
        "Cada sección debe poder reutilizarse en web, presentación, correo, pitch o documento.",
        "El cierre debe incluir roadmap, riesgos, métricas y checklist de validación.",
        "La narrativa debe ser profesional, directa, humana y técnicamente prudente.",
        "El paquete debe convertir una idea en material presentable y descargable."
    ]

    while len(lineas) < 12:
        lineas.append(base[len(lineas) % len(base)])

    return lineas[:16]

def _crear_dossier(tema, ideas):
    idea_resumen = ideas[0] if ideas and ideas[0].strip() else "El proyecto debe explicarse con claridad, utilidad real y límites honestos."
    idea_valor = ideas[1] if len(ideas) > 1 and ideas[1].strip() else "Aporta una estructura completa para comunicar, presentar y revisar el proyecto."

    return {
        "resumen_ejecutivo": f"{tema} se presenta como un proyecto con enfoque real, útil y verificable. {idea_resumen}",
        "problema": [
            "Dificultad para explicar proyectos complejos de forma clara.",
            "Falta de materiales completos y reutilizables.",
            "Desconfianza ante promesas tecnológicas exageradas.",
            "Necesidad de convertir una idea en una presentación ordenada."
        ],
        "solucion": [
            f"Organizar {tema} en un paquete completo de presentación.",
            "Crear documentos descargables, pitch, roadmap, métricas y checklist.",
            "Explicar utilidad, límites, riesgos y próximos pasos.",
            "Preparar contenido reutilizable para distintos públicos."
        ],
        "publico_objetivo": [
            "Usuarios interesados en entender el proyecto.",
            "Colaboradores o socios potenciales.",
            "Prensa, entidades o instituciones.",
            "Clientes, alumnos, equipos técnicos o inversores.",
            "Personas que necesitan una explicación clara y verificable."
        ],
        "propuesta_valor": [
            idea_valor,
            "Convierte una idea en material presentable.",
            "Reduce dispersión y mejora claridad.",
            "Incluye estructura, pitch, roadmap y validación.",
            "Genera archivos reales descargables."
        ],
        "diferenciacion": [
            "Enfoque IA-humano.",
            "Materiales completos, no respuestas sueltas.",
            "Estructura reusable para presentación, web, email y dossier.",
            "Comunicación ética sin exageración.",
            "Cierre con checklist y evidencia."
        ],
        "modelo": [
            "Uso como dossier de proyecto.",
            "Uso como base para pitch.",
            "Uso como material de comunicación.",
            "Uso como documento de mejora interna.",
            "Uso como paquete descargable para revisión."
        ],
        "metricas": [
            "Claridad del mensaje.",
            "Número de personas que entienden el proyecto tras leerlo.",
            "Interés generado.",
            "Preguntas recibidas.",
            "Contactos o respuestas.",
            "Pruebas o validaciones realizadas."
        ],
        "riesgos": [
            "Prometer más de lo validado.",
            "Explicar demasiado y confundir.",
            "No adaptar el mensaje al público.",
            "No mostrar límites técnicos.",
            "No tener evidencia suficiente.",
            "Cerrar sin revisión humana."
        ]
    }

def _roadmap():
    fases = [
        ("Fase 1", "Definir proyecto", "Objetivo, público y problema claros"),
        ("Fase 2", "Crear material base", "Documento, pitch, propuesta y dossier"),
        ("Fase 3", "Validar comprensión", "Usuarios reales entienden el valor"),
        ("Fase 4", "Mejorar presentación", "Ajustar mensaje, ejemplos y pruebas"),
        ("Fase 5", "Preparar difusión", "Web, email, redes, prensa o socios"),
        ("Fase 6", "Medir respuesta", "Revisar interés, dudas, contactos y conversiones"),
        ("Fase 7", "Cerrar versión", "Solo cerrar con evidencia suficiente")
    ]
    return [{"fase":f, "accion":a, "criterio":c} for f,a,c in fases]

def _pitch(tema, dossier):
    return {
        "pitch_15s": f"{tema} convierte una idea en una presentación clara, útil y verificable, lista para explicar, compartir y mejorar.",
        "pitch_60s": f"{tema} nace para resolver un problema habitual: muchas ideas tienen valor, pero se explican de forma dispersa. Este paquete organiza el proyecto en resumen, problema, solución, público, valor, roadmap, riesgos, métricas y guion. El objetivo no es prometer de más, sino presentar mejor, con claridad y evidencia.",
        "pitch_3min": [
            f"Primero, explicamos qué es {tema}.",
            "Después, mostramos el problema que resuelve.",
            "Luego, presentamos la solución y el público objetivo.",
            "A continuación, explicamos valor diferencial, modelo y roadmap.",
            "Finalmente, cerramos con riesgos, métricas, checklist y siguiente paso."
        ]
    }

def _checklist():
    return [
        "Resumen ejecutivo claro.",
        "Problema definido.",
        "Solución explicada.",
        "Público objetivo identificado.",
        "Propuesta de valor concreta.",
        "Diferenciación honesta.",
        "Modelo de uso o negocio explicado.",
        "Roadmap realista.",
        "Riesgos indicados.",
        "Métricas definidas.",
        "Pitch preparado.",
        "Guion de presentación incluido.",
        "Archivos descargables generados.",
        "No se declara éxito sin evidencia."
    ]

def _markdown(tema, fecha, ideas, dossier, roadmap, pitch, checklist, enlaces):
    md = f"""# PAQUETE COMPLETO DE PRESENTACIÓN DE PROYECTO · GENESIOS

**Proyecto:** {tema}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero  
**Nivel:** Premium profundo  
**Tipo:** Dossier completo descargable de presentación de proyecto

---

## 1. Resumen ejecutivo

{dossier['resumen_ejecutivo']}

---

## 2. Problema

"""
    for x in dossier["problema"]:
        md += f"- {x}\n"

    md += "\n---\n\n## 3. Solución\n\n"
    for x in dossier["solucion"]:
        md += f"- {x}\n"

    md += "\n---\n\n## 4. Público objetivo\n\n"
    for x in dossier["publico_objetivo"]:
        md += f"- {x}\n"

    md += "\n---\n\n## 5. Propuesta de valor\n\n"
    for x in dossier["propuesta_valor"]:
        md += f"- {x}\n"

    md += "\n---\n\n## 6. Diferenciación\n\n"
    for x in dossier["diferenciacion"]:
        md += f"- {x}\n"

    md += "\n---\n\n## 7. Modelo de uso / negocio\n\n"
    for x in dossier["modelo"]:
        md += f"- {x}\n"

    md += "\n---\n\n## 8. Roadmap\n\n| Fase | Acción | Criterio |\n|---|---|---|\n"
    for r in roadmap:
        md += f"| {r['fase']} | {r['accion']} | {r['criterio']} |\n"

    md += "\n---\n\n## 9. Riesgos y límites\n\n"
    for x in dossier["riesgos"]:
        md += f"- {x}\n"

    md += "\n---\n\n## 10. Métricas recomendadas\n\n"
    for x in dossier["metricas"]:
        md += f"- {x}\n"

    md += f"""
---

## 11. Pitch

### Pitch de 15 segundos

{pitch['pitch_15s']}

### Pitch de 60 segundos

{pitch['pitch_60s']}

### Pitch de 3 minutos

"""
    for x in pitch["pitch_3min"]:
        md += f"- {x}\n"

    md += f"""
---

## 12. Guion de presentación

Presento **{tema}**.

El objetivo de este proyecto es explicar una propuesta de forma clara, útil y verificable.  
Primero vamos a ver qué problema resuelve.  
Después veremos la solución, el público objetivo y la propuesta de valor.  
También revisaremos diferenciación, modelo de uso, roadmap, riesgos y métricas.  
La finalidad no es prometer de más, sino presentar el proyecto con estructura, evidencia y honestidad.

---

## 13. Checklist de cierre

"""
    for c in checklist:
        md += f"- [ ] {c}\n"

    md += f"""
---

## 14. Archivos reales generados

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces['index']} |
| HTML premium | {enlaces['html']} |
| Markdown premium | {enlaces['markdown']} |
| TXT premium | {enlaces['txt']} |
| JSON premium | {enlaces['json']} |
| CSV roadmap | {enlaces['csv']} |
| ZIP completo | {enlaces['zip']} |

---

## 15. Cierre premium

Este paquete convierte un proyecto en un dossier presentable, reutilizable, descargable y preparado para explicar con rigor, claridad y verdad técnica.
"""
    return md

def _html(tema, fecha, md):
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Proyecto Premium GENESIOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;padding:28px;background:#020617;color:#f8fafc;font-family:Arial,sans-serif}}
.card{{max-width:1180px;margin:auto;background:linear-gradient(180deg,rgba(15,23,42,.96),rgba(2,6,23,.98));border:1px solid rgba(103,232,249,.42);border-radius:30px;padding:38px;box-shadow:0 0 58px rgba(34,211,238,.22)}}
h1{{color:#67e8f9}}
.badge{{display:inline-block;background:#67e8f9;color:#020617;font-weight:900;padding:9px 14px;border-radius:999px}}
pre{{white-space:pre-wrap;line-height:1.55;font-size:15px}}
</style>
</head>
<body>
<main class="card">
<span class="badge">PROYECTO PREMIUM</span>
<h1>Paquete completo de presentación de proyecto · GENESIOS</h1>
<p><strong>Proyecto:</strong> {escape(tema)} · <strong>Fecha:</strong> {escape(fecha)}</p>
<pre>{escape(md)}</pre>
</main>
</body>
</html>"""

def _index(tema, pid, enlaces):
    botones = [
        ("html","Abrir HTML Premium"),
        ("markdown","Abrir Markdown"),
        ("txt","Abrir TXT"),
        ("json","Abrir JSON"),
        ("csv","Abrir CSV Roadmap"),
        ("zip","Descargar ZIP Premium")
    ]
    links = "".join([f"<a class='btn' href='{enlaces[k]}'>{label}</a>" for k,label in botones])
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Proyecto Premium GENESIOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;min-height:100vh;font-family:Arial,sans-serif;background:radial-gradient(circle at top,#164e63,#020617 70%);color:#f8fafc;display:flex;align-items:center;justify-content:center;padding:28px}}
.card{{max-width:960px;width:100%;border:1px solid rgba(103,232,249,.42);border-radius:28px;padding:36px;background:rgba(15,23,42,.93);box-shadow:0 0 56px rgba(34,211,238,.23)}}
h1{{color:#67e8f9;margin-top:0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin-top:24px}}
.btn{{display:block;padding:15px 16px;border-radius:14px;text-decoration:none;color:#020617;background:#67e8f9;font-weight:900;text-align:center}}
.meta{{margin-top:20px;opacity:.8;font-size:14px}}
</style>
</head>
<body>
<main class="card">
<h1>Paquete completo de presentación de proyecto · GENESIOS</h1>
<p><strong>Proyecto:</strong> {escape(tema)}</p>
<p>Dossier premium con resumen ejecutivo, problema, solución, público, valor, roadmap, riesgos, métricas, pitch, guion, checklist y ZIP completo.</p>
<section class="grid">{links}</section>
<p class="meta">ID proyecto premium: {escape(pid)}</p>
</main>
</body>
</html>"""

def generar_proyecto_premium(mensaje, contenido_ia=""):
    tema = _tema(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")
    ideas = _limpia_ia(contenido_ia)
    dossier = _crear_dossier(tema, ideas)
    roadmap = _roadmap()
    pitch = _pitch(tema, dossier)
    checklist = _checklist()

    pid = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"
    carpeta = os.path.join(BASE_STATIC_DIR, pid)
    os.makedirs(carpeta, exist_ok=True)

    enlaces = {
        "markdown": f"{BASE_STATIC_URL}/{pid}/proyecto_premium.md",
        "txt": f"{BASE_STATIC_URL}/{pid}/proyecto_premium.txt",
        "html": f"{BASE_STATIC_URL}/{pid}/proyecto_premium.html",
        "json": f"{BASE_STATIC_URL}/{pid}/proyecto_premium.json",
        "csv": f"{BASE_STATIC_URL}/{pid}/roadmap_proyecto.csv",
        "index": f"{BASE_STATIC_URL}/{pid}/index.html",
        "zip": f"{BASE_STATIC_URL}/{pid}/proyecto_premium_completo.zip",
    }

    md = _markdown(tema, fecha, ideas, dossier, roadmap, pitch, checklist, enlaces)
    html = _html(tema, fecha, md)
    index = _index(tema, pid, enlaces)

    datos = {
        "id": pid,
        "proyecto": tema,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "tipo": "paquete_presentacion_proyecto_premium",
        "secciones": SECCIONES,
        "dossier": dossier,
        "roadmap": roadmap,
        "pitch": pitch,
        "checklist": checklist,
        "archivos": enlaces,
    }

    rutas = {
        "proyecto_premium.md": md,
        "proyecto_premium.txt": md,
        "proyecto_premium.html": html,
        "proyecto_premium.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "index.html": index,
    }

    for nombre, contenido in rutas.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    csv_path = os.path.join(carpeta, "roadmap_proyecto.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["fase", "accion", "criterio"])
        for r in roadmap:
            w.writerow([r["fase"], r["accion"], r["criterio"]])

    with zipfile.ZipFile(os.path.join(carpeta, "proyecto_premium_completo.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in list(rutas.keys()) + ["roadmap_proyecto.csv"]:
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    return md
