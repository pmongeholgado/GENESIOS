import csv
import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape

BASE_STATIC_DIR = "/app/static/educacion"
BASE_STATIC_URL = "/static/educacion"

NIVELES = ["Básico", "Medio", "Avanzado", "Experto"]

def _slug(texto):
    texto = (texto or "").lower().strip()
    for a,b in {"á":"a","é":"e","í":"i","ó":"o","ú":"u","ñ":"n"}.items():
        texto = texto.replace(a,b)
    return re.sub(r"[^a-z0-9]+","-",texto).strip("-")[:60] or "modo-educativo"

def _tema(mensaje):
    texto = (mensaje or "").strip()
    patrones = [
        r"modo educativo por niveles\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"educativo por niveles\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"curso por niveles\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"plan educativo\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"modo educativo\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]
    for p in patrones:
        m = re.search(p, texto, re.I)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return texto or "Tema educativo GENESIOS"

def _limpia_linea(texto):
    texto = (texto or "").strip()
    for x in ["|","**","__","`","#",">","+","[","]","(",")"]:
        texto = texto.replace(x," ")
    texto = texto.replace(":", " ")
    texto = texto.strip("-•* 0123456789. ")
    texto = re.sub(r"\s+"," ",texto).strip()
    return texto[:220]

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
        "Explicar el tema desde cero con claridad y sin saltos.",
        "Organizar el aprendizaje por niveles progresivos.",
        "Combinar teoría, ejemplos, ejercicios y autoevaluación.",
        "Evitar prometer dominio absoluto sin práctica real.",
        "Preparar materiales reutilizables para estudiar, enseñar o repasar.",
        "Validar cada nivel antes de pasar al siguiente.",
        "Adaptar el lenguaje al usuario y al objetivo educativo.",
        "Cerrar con plan de estudio, rúbrica y próximos pasos."
    ]

    while len(lineas) < 10:
        lineas.append(base[len(lineas) % len(base)])

    return lineas[:14]

def _crear_niveles(tema, ideas):
    return {
        "Básico": {
            "objetivo": f"Entender qué es {tema} y para qué sirve.",
            "explicacion": ideas[0],
            "ejemplo": f"Ejemplo simple: explicar {tema} a una persona que nunca lo ha visto.",
            "ejercicio": f"Escribe una definición breve de {tema} en una frase.",
            "autoevaluacion": "¿Podrías explicarlo sin usar palabras técnicas?"
        },
        "Medio": {
            "objetivo": f"Comprender componentes, utilidad y aplicación práctica de {tema}.",
            "explicacion": ideas[1],
            "ejemplo": f"Ejemplo medio: separar {tema} en partes, usuarios y beneficios.",
            "ejercicio": f"Crea una tabla con 3 usos posibles de {tema}.",
            "autoevaluacion": "¿Identificas utilidad, límites y público?"
        },
        "Avanzado": {
            "objetivo": f"Analizar estructura, riesgos, mejoras y validación de {tema}.",
            "explicacion": ideas[2],
            "ejemplo": f"Ejemplo avanzado: valorar cómo se podría mejorar {tema} sin romper lo correcto.",
            "ejercicio": f"Detecta 3 riesgos y 3 mejoras para {tema}.",
            "autoevaluacion": "¿Puedes justificar por qué esas mejoras son necesarias?"
        },
        "Experto": {
            "objetivo": f"Preparar {tema} para explicación profesional, publicación o proyecto real.",
            "explicacion": ideas[3],
            "ejemplo": f"Ejemplo experto: convertir {tema} en presentación, ficha, evaluación o pack completo.",
            "ejercicio": f"Diseña un plan de aplicación real de {tema} en 5 pasos.",
            "autoevaluacion": "¿El plan es viable, claro, ético y verificable?"
        }
    }

def _rubrica():
    return [
        {"criterio":"Comprensión", "basico":"Define el tema", "medio":"Explica partes", "avanzado":"Analiza relaciones", "experto":"Lo aplica con criterio"},
        {"criterio":"Claridad", "basico":"Usa lenguaje simple", "medio":"Ordena ideas", "avanzado":"Evita ambigüedad", "experto":"Comunica para públicos distintos"},
        {"criterio":"Aplicación", "basico":"Da un ejemplo", "medio":"Propone usos", "avanzado":"Resuelve un caso", "experto":"Diseña plan real"},
        {"criterio":"Validación", "basico":"Revisa definición", "medio":"Comprueba utilidad", "avanzado":"Detecta límites", "experto":"Valida con evidencia"},
    ]

def _plan_14_dias():
    acciones = [
        ("Día 1", "Básico", "Leer definición y resumen"),
        ("Día 2", "Básico", "Crear definición propia"),
        ("Día 3", "Básico", "Resolver ejercicio básico"),
        ("Día 4", "Medio", "Identificar componentes"),
        ("Día 5", "Medio", "Crear tabla de usos"),
        ("Día 6", "Medio", "Explicar utilidad a otra persona"),
        ("Día 7", "Revisión", "Repaso básico y medio"),
        ("Día 8", "Avanzado", "Detectar riesgos"),
        ("Día 9", "Avanzado", "Proponer mejoras"),
        ("Día 10", "Avanzado", "Crear caso práctico"),
        ("Día 11", "Experto", "Diseñar plan real"),
        ("Día 12", "Experto", "Preparar presentación breve"),
        ("Día 13", "Experto", "Revisar con rúbrica"),
        ("Día 14", "Cierre", "Checklist final y próximos pasos"),
    ]
    return [{"dia":d, "nivel":n, "actividad":a} for d,n,a in acciones]

def _markdown(tema, fecha, ideas, niveles, rubrica, plan, enlaces):
    md = f"""# MODO EDUCATIVO POR NIVELES · GENESIOS

**Tema:** {tema}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero  
**Nivel:** Premium profundo educativo  
**Tipo:** Pack educativo descargable por niveles

---

## 1. Objetivo educativo

Convertir **{tema}** en un recorrido de aprendizaje claro, progresivo y útil, separado por niveles para que el usuario pueda estudiar, enseñar, practicar y validar.

---

## 2. Resumen base

"""
    for idea in ideas[:6]:
        md += f"- {idea}\n"

    md += "\n---\n\n## 3. Niveles de aprendizaje\n\n"

    for nombre, data in niveles.items():
        md += f"""### Nivel {nombre}

**Objetivo:** {data['objetivo']}

**Explicación:** {data['explicacion']}

**Ejemplo:** {data['ejemplo']}

**Ejercicio:** {data['ejercicio']}

**Autoevaluación:** {data['autoevaluacion']}

"""

    md += "---\n\n## 4. Ejercicios progresivos\n\n"
    for nombre, data in niveles.items():
        md += f"- **{nombre}:** {data['ejercicio']}\n"

    md += "\n---\n\n## 5. Rúbrica de evaluación\n\n| Criterio | Básico | Medio | Avanzado | Experto |\n|---|---|---|---|---|\n"
    for r in rubrica:
        md += f"| {r['criterio']} | {r['basico']} | {r['medio']} | {r['avanzado']} | {r['experto']} |\n"

    md += "\n---\n\n## 6. Plan de estudio de 14 días\n\n| Día | Nivel | Actividad |\n|---|---|---|\n"
    for p in plan:
        md += f"| {p['dia']} | {p['nivel']} | {p['actividad']} |\n"

    md += f"""
---

## 7. Checklist final

- [ ] Entiendo el tema en nivel básico.
- [ ] Puedo explicarlo con mis palabras.
- [ ] Puedo identificar sus partes.
- [ ] Puedo aplicarlo a un caso práctico.
- [ ] Puedo detectar riesgos y límites.
- [ ] Puedo proponer mejoras.
- [ ] Puedo presentarlo de forma clara.
- [ ] Tengo un plan de estudio o uso real.

---

## 8. Archivos reales generados

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces['index']} |
| HTML | {enlaces['html']} |
| Markdown | {enlaces['markdown']} |
| TXT | {enlaces['txt']} |
| JSON | {enlaces['json']} |
| CSV plan 14 días | {enlaces['csv']} |
| ZIP completo | {enlaces['zip']} |

---

## 9. Cierre educativo

Este módulo convierte un tema en una ruta de aprendizaje por niveles, con teoría, ejercicios, autoevaluación, rúbrica, plan de estudio y archivos reales descargables.
"""
    return md

def _html(tema, fecha, md):
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Educación GENESIOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;padding:28px;background:#020617;color:#f8fafc;font-family:Arial,sans-serif}}
.card{{max-width:1120px;margin:auto;background:linear-gradient(180deg,rgba(15,23,42,.96),rgba(2,6,23,.98));border:1px solid rgba(103,232,249,.38);border-radius:28px;padding:36px;box-shadow:0 0 54px rgba(34,211,238,.2)}}
h1{{color:#67e8f9}}
.badge{{display:inline-block;background:#67e8f9;color:#020617;font-weight:800;padding:8px 12px;border-radius:999px}}
pre{{white-space:pre-wrap;line-height:1.55;font-size:15px}}
</style>
</head>
<body>
<main class="card">
<span class="badge">MODO EDUCATIVO PREMIUM</span>
<h1>Modo educativo por niveles · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)} · <strong>Fecha:</strong> {escape(fecha)}</p>
<pre>{escape(md)}</pre>
</main>
</body>
</html>"""

def _index(tema, eid, enlaces):
    botones = [
        ("html","Abrir HTML Educativo"),
        ("markdown","Abrir Markdown"),
        ("txt","Abrir TXT"),
        ("json","Abrir JSON"),
        ("csv","Abrir CSV 14 días"),
        ("zip","Descargar ZIP Educativo")
    ]
    links = "".join([f"<a class='btn' href='{enlaces[k]}'>{label}</a>" for k,label in botones])
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Modo Educativo GENESIOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;min-height:100vh;font-family:Arial,sans-serif;background:radial-gradient(circle at top,#164e63,#020617 70%);color:#f8fafc;display:flex;align-items:center;justify-content:center;padding:28px}}
.card{{max-width:940px;width:100%;border:1px solid rgba(103,232,249,.4);border-radius:26px;padding:34px;background:rgba(15,23,42,.92);box-shadow:0 0 52px rgba(34,211,238,.22)}}
h1{{color:#67e8f9;margin-top:0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin-top:24px}}
.btn{{display:block;padding:15px 16px;border-radius:14px;text-decoration:none;color:#020617;background:#67e8f9;font-weight:800;text-align:center}}
.meta{{margin-top:20px;opacity:.8;font-size:14px}}
</style>
</head>
<body>
<main class="card">
<h1>Modo educativo por niveles · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)}</p>
<p>Pack educativo premium con niveles, ejercicios, autoevaluación, rúbrica, plan de 14 días, JSON, CSV y ZIP completo.</p>
<section class="grid">{links}</section>
<p class="meta">ID educativo: {escape(eid)}</p>
</main>
</body>
</html>"""

def generar_educacion(mensaje, contenido_ia=""):
    tema = _tema(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")
    ideas = _limpia_ia(contenido_ia)
    niveles = _crear_niveles(tema, ideas)
    rubrica = _rubrica()
    plan = _plan_14_dias()

    eid = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"
    carpeta = os.path.join(BASE_STATIC_DIR, eid)
    os.makedirs(carpeta, exist_ok=True)

    enlaces = {
        "markdown": f"{BASE_STATIC_URL}/{eid}/educacion.md",
        "txt": f"{BASE_STATIC_URL}/{eid}/educacion.txt",
        "html": f"{BASE_STATIC_URL}/{eid}/educacion.html",
        "json": f"{BASE_STATIC_URL}/{eid}/educacion.json",
        "csv": f"{BASE_STATIC_URL}/{eid}/plan_14_dias.csv",
        "index": f"{BASE_STATIC_URL}/{eid}/index.html",
        "zip": f"{BASE_STATIC_URL}/{eid}/educacion_completa.zip",
    }

    md = _markdown(tema, fecha, ideas, niveles, rubrica, plan, enlaces)
    html = _html(tema, fecha, md)
    index = _index(tema, eid, enlaces)

    datos = {
        "id": eid,
        "tema": tema,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "tipo": "modo_educativo_por_niveles",
        "niveles": niveles,
        "rubrica": rubrica,
        "plan_14_dias": plan,
        "archivos": enlaces,
    }

    rutas = {
        "educacion.md": md,
        "educacion.txt": md,
        "educacion.html": html,
        "educacion.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "index.html": index,
    }

    for nombre, contenido in rutas.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    csv_path = os.path.join(carpeta, "plan_14_dias.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dia", "nivel", "actividad"])
        for p in plan:
            w.writerow([p["dia"], p["nivel"], p["actividad"]])

    with zipfile.ZipFile(os.path.join(carpeta, "educacion_completa.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in list(rutas.keys()) + ["plan_14_dias.csv"]:
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    return md
