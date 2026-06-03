import csv
import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape

BASE_STATIC_DIR = "/app/static/programacion_premium"
BASE_STATIC_URL = "/static/programacion_premium"

SECCIONES_CONTROL = [
    "Objetivo técnico",
    "Alcance permitido",
    "Archivos implicados",
    "Riesgos",
    "Plan paso a paso",
    "Pseudocódigo",
    "Código orientativo",
    "Pruebas recomendadas",
    "Checklist de validación",
    "Cierre controlado"
]

def _slug(texto):
    texto = (texto or "").lower().strip()
    for a,b in {"á":"a","é":"e","í":"i","ó":"o","ú":"u","ñ":"n"}.items():
        texto = texto.replace(a,b)
    texto = re.sub(r"[^a-z0-9]+","-",texto)
    return texto.strip("-")[:60] or "programacion-premium"

def _tema(mensaje):
    texto = (mensaje or "").strip()
    patrones = [
        r"asistente de programaci[oó]n controlado\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"programaci[oó]n controlada\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"ayuda de programaci[oó]n premium\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"programar de forma controlada\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"m[oó]dulo de programaci[oó]n\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]
    for p in patrones:
        m = re.search(p, texto, re.I)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return texto or "Solicitud de programación controlada"

def _limpia_linea(texto):
    texto = (texto or "").strip()
    for x in ["|","**","__","`","#",">","[","]"]:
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
        "modulo de informacion"
    ]
    if texto.lower() in basura:
        return ""
    return texto[:260]

def _limpia_ia(contenido):
    contenido = (contenido or "").replace("\r","").strip()

    for corte in ["RESPUESTA DE GENESIOS:", "RESPUESTA:"]:
        if corte in contenido:
            contenido = contenido.split(corte)[-1]

    for corte in ["ENTRADA DEL USUARIO:", "INSTRUCCIÓN:", "INSTRUCCION:", "```", "[USUARIO]", "[GENESIOS]"]:
        if corte in contenido:
            contenido = contenido.split(corte)[0]

    basura = [
        "¡Hola! Soy GENESIOS",
        "Me diriges a",
        "¿Quieres saber más",
        "no dudes en preguntar"
    ]

    lineas = []
    for l in contenido.splitlines():
        l = _limpia_linea(l)
        if l and not any(b in l for b in basura) and l not in lineas:
            lineas.append(l)

    base = [
        "Analizar primero antes de modificar cualquier archivo.",
        "Separar objetivo, alcance, riesgos y validación.",
        "No tocar código correcto sin necesidad técnica real.",
        "Proponer cambios mínimos, reversibles y verificables.",
        "No llamar cerrado a nada que no se haya probado.",
        "Distinguir entre código orientativo y código validado.",
        "Indicar pruebas concretas antes de pasar a producción.",
        "Mantener seguridad, claridad y control humano."
    ]

    while len(lineas) < 12:
        lineas.append(base[len(lineas) % len(base)])

    return lineas[:16]

def _detectar_lenguaje(tema):
    t = tema.lower()
    if "python" in t or "fastapi" in t or ".py" in t:
        return "Python"
    if "javascript" in t or "react" in t or "vite" in t or ".js" in t:
        return "JavaScript / React"
    if "html" in t or "css" in t:
        return "HTML / CSS"
    if "sql" in t or "sqlite" in t or "postgres" in t:
        return "SQL"
    if "docker" in t:
        return "Docker / DevOps"
    return "General / Multilenguaje"

def _riesgos_controlados():
    return [
        "Modificar archivos correctos sin copia previa.",
        "Cambiar demasiadas piezas a la vez.",
        "Declarar validado algo que solo se ha escrito.",
        "Ejecutar código sin entender alcance.",
        "Romper compatibilidad con módulos existentes.",
        "Introducir dependencias no necesarias.",
        "Mezclar solución real con texto de demostración.",
        "No separar prueba en servidor/contenedor/red de revisión visual."
    ]

def _plan_controlado(tema):
    return [
        {"paso": "1", "accion": "Leer el objetivo exacto", "criterio": "Debe quedar claro qué se quiere conseguir."},
        {"paso": "2", "accion": "Identificar archivos afectados", "criterio": "No tocar nada fuera del alcance."},
        {"paso": "3", "accion": "Crear copia de seguridad", "criterio": "Debe existir forma de volver atrás."},
        {"paso": "4", "accion": "Aplicar cambio mínimo", "criterio": "Solo modificar lo necesario."},
        {"paso": "5", "accion": "Compilar o revisar sintaxis", "criterio": "Sin errores básicos."},
        {"paso": "6", "accion": "Validar funcionalidad", "criterio": "Debe responder o comportarse como se espera."},
        {"paso": "7", "accion": "Comprobar que no se rompió lo anterior", "criterio": "Módulos correctos siguen funcionando."},
        {"paso": "8", "accion": "Declarar estado real", "criterio": "Cerrado solo con evidencia."}
    ]

def _pseudocodigo(tema):
    return [
        f"recibir solicitud sobre: {tema}",
        "analizar objetivo y contexto",
        "determinar lenguaje o tecnología",
        "separar archivos permitidos y archivos protegidos",
        "crear plan mínimo de intervención",
        "generar propuesta de código o comandos",
        "definir pruebas de validación",
        "marcar estado como pendiente hasta ejecutar y comprobar"
    ]

def _codigo_orientativo(lenguaje, tema):
    if lenguaje == "Python":
        return [
            "# Código orientativo Python, no ejecutado automáticamente",
            "def resolver_peticion(contexto):",
            "    objetivo = contexto.get('objetivo', '').strip()",
            "    if not objetivo:",
            "        return {'ok': False, 'error': 'Falta objetivo técnico'}",
            "    return {'ok': True, 'mensaje': 'Objetivo analizado de forma controlada'}"
        ]
    if lenguaje == "JavaScript / React":
        return [
            "// Código orientativo JavaScript/React, no ejecutado automáticamente",
            "export function analizarPeticion(contexto) {",
            "  const objetivo = String(contexto?.objetivo || '').trim();",
            "  if (!objetivo) return { ok: false, error: 'Falta objetivo técnico' };",
            "  return { ok: true, mensaje: 'Objetivo analizado de forma controlada' };",
            "}"
        ]
    if lenguaje == "SQL":
        return [
            "-- SQL orientativo, revisar antes de ejecutar",
            "BEGIN;",
            "-- aplicar cambio mínimo aquí",
            "-- validar resultado",
            "ROLLBACK; -- cambiar a COMMIT solo si está verificado"
        ]
    if lenguaje == "Docker / DevOps":
        return [
            "# Comandos orientativos, revisar antes de ejecutar",
            "docker ps",
            "docker logs --tail=80 <contenedor>",
            "# reiniciar solo si hay motivo real",
            "# docker restart <contenedor>"
        ]
    return [
        "/* Código orientativo general */",
        "1. Analizar objetivo.",
        "2. Crear copia.",
        "3. Cambiar lo mínimo.",
        "4. Validar sintaxis.",
        "5. Validar funcionalidad.",
        "6. Confirmar estado real."
    ]

def _pruebas(lenguaje):
    pruebas = [
        {"prueba": "Sintaxis", "comando": "Compilar o revisar el archivo correspondiente", "exito": "Sin errores."},
        {"prueba": "Funcionalidad", "comando": "Ejecutar petición o flujo afectado", "exito": "Respuesta correcta."},
        {"prueba": "No regresión", "comando": "Revisar módulos anteriores", "exito": "Nada correcto se rompe."},
        {"prueba": "Salida limpia", "comando": "Buscar restos internos o textos de prueba", "exito": "Sin residuos."}
    ]
    if lenguaje == "Python":
        pruebas.insert(0, {"prueba": "PyCompile", "comando": "python3 -m py_compile archivo.py", "exito": "Compila correctamente."})
    if lenguaje == "JavaScript / React":
        pruebas.insert(0, {"prueba": "Build", "comando": "npm run build", "exito": "Build correcto."})
    return pruebas

def _checklist():
    return [
        "Objetivo entendido.",
        "Alcance definido.",
        "Archivos protegidos identificados.",
        "Copia previa recomendada.",
        "Cambio mínimo propuesto.",
        "Código separado de explicación.",
        "Pruebas definidas.",
        "Riesgos indicados.",
        "Criterio de cierre indicado.",
        "No se declara validado sin ejecución."
    ]

def _markdown(tema, fecha, ideas, lenguaje, riesgos, plan, pseudo, codigo, pruebas, checklist, enlaces):
    md = f"""# ASISTENTE DE PROGRAMACIÓN CONTROLADO PREMIUM · GENESIOS

**Solicitud:** {tema}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero  
**Nivel:** Premium controlado  
**Tecnología detectada:** {lenguaje}

---

## 1. Objetivo técnico

Ayudar a resolver una solicitud de programación de forma controlada, sin romper lo correcto, separando análisis, alcance, propuesta, pruebas y criterio de cierre.

---

## 2. Análisis base

"""
    for idea in ideas[:8]:
        md += f"- {idea}\n"

    md += f"""
---

## 3. Alcance permitido

- Generar análisis técnico.
- Proponer estructura de solución.
- Crear pseudocódigo.
- Crear código orientativo.
- Proponer comandos de validación.
- Definir checklist y riesgos.
- Mantener control humano antes de ejecutar.

---

## 4. Límites de seguridad

- GENESIOS no debe ejecutar cambios destructivos automáticamente.
- GENESIOS no debe tocar archivos reales sin orden humana.
- GENESIOS no debe decir que algo está probado si no hay salida de ejecución.
- GENESIOS debe proteger lo que ya funciona.
- GENESIOS debe pedir archivos o evidencias si falta contexto.

---

## 5. Riesgos técnicos controlados

"""
    for r in riesgos:
        md += f"- {r}\n"

    md += "\n---\n\n## 6. Plan paso a paso\n\n| Paso | Acción | Criterio |\n|---|---|---|\n"
    for p in plan:
        md += f"| {p['paso']} | {p['accion']} | {p['criterio']} |\n"

    md += "\n---\n\n## 7. Pseudocódigo\n\n```text\n"
    md += "\n".join(pseudo)
    md += "\n```\n"

    md += "\n---\n\n## 8. Código orientativo controlado\n\n```text\n"
    md += "\n".join(codigo)
    md += "\n```\n"

    md += "\n---\n\n## 9. Pruebas recomendadas\n\n| Prueba | Comando / Acción | Criterio de éxito |\n|---|---|---|\n"
    for p in pruebas:
        md += f"| {p['prueba']} | {p['comando']} | {p['exito']} |\n"

    md += "\n---\n\n## 10. Checklist de validación\n\n"
    for c in checklist:
        md += f"- [ ] {c}\n"

    md += f"""
---

## 11. Criterio de cierre

Este módulo solo permite declarar una solución como cerrada cuando existe:

- Sintaxis correcta.
- Ejecución correcta.
- Prueba funcional.
- Prueba de no romper lo anterior.
- Salida limpia.
- Evidencia real de consola, servidor, contenedor o red.

---

## 12. Archivos reales generados

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces['index']} |
| HTML premium | {enlaces['html']} |
| Markdown premium | {enlaces['markdown']} |
| TXT premium | {enlaces['txt']} |
| JSON premium | {enlaces['json']} |
| CSV checklist | {enlaces['csv']} |
| ZIP completo | {enlaces['zip']} |

---

## 13. Cierre controlado

Este asistente no sustituye al programador ni ejecuta a ciegas: organiza la solución, reduce riesgos, protege lo correcto y deja pruebas claras antes de cerrar.
"""
    return md

def _html(tema, fecha, md):
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Programación Controlada GENESIOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;padding:28px;background:#020617;color:#f8fafc;font-family:Arial,sans-serif}}
.card{{max-width:1160px;margin:auto;background:linear-gradient(180deg,rgba(15,23,42,.96),rgba(2,6,23,.98));border:1px solid rgba(103,232,249,.42);border-radius:30px;padding:38px;box-shadow:0 0 58px rgba(34,211,238,.22)}}
h1{{color:#67e8f9}}
.badge{{display:inline-block;background:#67e8f9;color:#020617;font-weight:900;padding:9px 14px;border-radius:999px}}
pre{{white-space:pre-wrap;line-height:1.55;font-size:15px}}
</style>
</head>
<body>
<main class="card">
<span class="badge">PROGRAMACIÓN CONTROLADA PREMIUM</span>
<h1>Asistente de programación controlado · GENESIOS</h1>
<p><strong>Solicitud:</strong> {escape(tema)} · <strong>Fecha:</strong> {escape(fecha)}</p>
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
        ("csv","Abrir CSV Checklist"),
        ("zip","Descargar ZIP Premium")
    ]
    links = "".join([f"<a class='btn' href='{enlaces[k]}'>{label}</a>" for k,label in botones])
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Programación Premium GENESIOS</title>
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
<h1>Asistente de programación controlado · GENESIOS</h1>
<p><strong>Solicitud:</strong> {escape(tema)}</p>
<p>Pack premium con análisis, alcance, riesgos, pseudocódigo, código orientativo, pruebas, checklist y ZIP completo.</p>
<section class="grid">{links}</section>
<p class="meta">ID programación premium: {escape(pid)}</p>
</main>
</body>
</html>"""

def generar_programacion_premium(mensaje, contenido_ia=""):
    tema = _tema(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")
    ideas = _limpia_ia(contenido_ia)
    lenguaje = _detectar_lenguaje(tema)
    riesgos = _riesgos_controlados()
    plan = _plan_controlado(tema)
    pseudo = _pseudocodigo(tema)
    codigo = _codigo_orientativo(lenguaje, tema)
    pruebas = _pruebas(lenguaje)
    checklist = _checklist()

    pid = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"
    carpeta = os.path.join(BASE_STATIC_DIR, pid)
    os.makedirs(carpeta, exist_ok=True)

    enlaces = {
        "markdown": f"{BASE_STATIC_URL}/{pid}/programacion_premium.md",
        "txt": f"{BASE_STATIC_URL}/{pid}/programacion_premium.txt",
        "html": f"{BASE_STATIC_URL}/{pid}/programacion_premium.html",
        "json": f"{BASE_STATIC_URL}/{pid}/programacion_premium.json",
        "csv": f"{BASE_STATIC_URL}/{pid}/checklist_programacion.csv",
        "index": f"{BASE_STATIC_URL}/{pid}/index.html",
        "zip": f"{BASE_STATIC_URL}/{pid}/programacion_premium_completa.zip",
    }

    md = _markdown(tema, fecha, ideas, lenguaje, riesgos, plan, pseudo, codigo, pruebas, checklist, enlaces)
    html = _html(tema, fecha, md)
    index = _index(tema, pid, enlaces)

    datos = {
        "id": pid,
        "solicitud": tema,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "tipo": "asistente_programacion_controlado_premium",
        "tecnologia_detectada": lenguaje,
        "secciones_control": SECCIONES_CONTROL,
        "analisis_base": ideas,
        "riesgos": riesgos,
        "plan_controlado": plan,
        "pseudocodigo": pseudo,
        "codigo_orientativo": codigo,
        "pruebas": pruebas,
        "checklist": checklist,
        "limites": [
            "No ejecuta código automáticamente.",
            "No modifica archivos reales por sí solo.",
            "No declara validación sin evidencia.",
            "No sustituye revisión humana."
        ],
        "archivos": enlaces,
    }

    rutas = {
        "programacion_premium.md": md,
        "programacion_premium.txt": md,
        "programacion_premium.html": html,
        "programacion_premium.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "index.html": index,
    }

    for nombre, contenido in rutas.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    csv_path = os.path.join(carpeta, "checklist_programacion.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "estado"])
        for item in checklist:
            w.writerow([item, "pendiente"])

    with zipfile.ZipFile(os.path.join(carpeta, "programacion_premium_completa.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in list(rutas.keys()) + ["checklist_programacion.csv"]:
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    return md
