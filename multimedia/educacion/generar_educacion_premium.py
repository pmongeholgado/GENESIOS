import csv
import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape

BASE_STATIC_DIR = "/app/static/educacion_premium"
BASE_STATIC_URL = "/static/educacion_premium"

NIVELES = ["Básico", "Medio", "Avanzado", "Experto", "Máster"]

def _slug(texto):
    texto = (texto or "").lower().strip()
    for a,b in {"á":"a","é":"e","í":"i","ó":"o","ú":"u","ñ":"n"}.items():
        texto = texto.replace(a,b)
    texto = re.sub(r"[^a-z0-9]+","-",texto)
    return texto.strip("-")[:60] or "educacion-premium"

def _tema(mensaje):
    texto = (mensaje or "").strip()
    patrones = [
        r"modo educativo premium\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"educaci[oó]n premium por niveles\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"curso premium por niveles\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"aprendizaje premium por niveles\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"modo educativo por niveles premium\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]
    for p in patrones:
        m = re.search(p, texto, re.I)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return texto or "Tema educativo premium GENESIOS"

def _limpia_linea(texto):
    texto = (texto or "").strip()
    for x in ["|","**","__","`","#",">","+","[","]","(",")"]:
        texto = texto.replace(x," ")
    texto = texto.replace(":", " ")
    texto = texto.strip("-•* 0123456789. ")
    texto = re.sub(r"\s+"," ",texto).strip()
    basura_generica = [
        "módulo de información",
        "modulo de informacion",
        "niveles",
        "tema",
        "respuesta",
        "introducción",
        "introduccion"
    ]
    if texto.lower() in basura_generica:
        return ""
    return texto[:240]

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
        "El aprendizaje debe empezar con una explicación clara, útil y sin palabras innecesarias.",
        "Cada nivel debe aumentar dificultad, profundidad y autonomía del usuario.",
        "La teoría debe ir unida a ejemplos, ejercicios, revisión y aplicación real.",
        "El usuario debe poder comprobar si entiende antes de avanzar.",
        "La enseñanza debe respetar límites, contexto, ritmo y objetivo práctico.",
        "El contenido debe poder usarse para estudiar, enseñar, presentar o convertir en material descargable.",
        "La evaluación debe medir comprensión, aplicación, claridad, criterio y capacidad de explicar.",
        "El cierre debe transformar el aprendizaje en un plan de acción verificable."
    ]

    while len(lineas) < 12:
        lineas.append(base[len(lineas) % len(base)])

    return lineas[:16]

def _niveles_premium(tema, ideas):
    return {
        "Básico": {
            "objetivo": f"Comprender qué es {tema}, por qué existe y qué problema ayuda a resolver.",
            "explicacion": f"{tema} debe explicarse desde cero, con lenguaje sencillo, identificando idea principal, utilidad y límites iniciales.",
            "leccion": [
                f"Definición simple de {tema}.",
                "Para qué sirve en un contexto real.",
                "Qué no se debe prometer si todavía no está validado.",
                "Primer ejemplo fácil de entender."
            ],
            "ejemplo": f"Explicar {tema} a una persona sin conocimientos técnicos usando una frase clara y un ejemplo cotidiano.",
            "ejercicio": f"Escribe una definición de {tema} en 20 palabras y después otra en 60 palabras.",
            "autoevaluacion": [
                "¿Puedo explicarlo sin usar jerga?",
                "¿Sé para qué sirve?",
                "¿Sé qué límites tiene?"
            ],
            "criterio_paso": "El usuario pasa de nivel cuando puede explicarlo con sus palabras y dar un ejemplo."
        },
        "Medio": {
            "objetivo": f"Identificar partes, usuarios, usos, beneficios y límites de {tema}.",
            "explicacion": f"En nivel medio, {tema} se divide en componentes: quién lo usa, qué produce, qué problema resuelve y qué necesita para funcionar bien.",
            "leccion": [
                "Usuarios principales.",
                "Funciones o piezas principales.",
                "Beneficios prácticos.",
                "Riesgos de confusión o mal uso."
            ],
            "ejemplo": f"Separar {tema} en tres columnas: usuario, necesidad y resultado esperado.",
            "ejercicio": f"Crea una tabla con 5 usos reales de {tema}, indicando beneficio y límite de cada uno.",
            "autoevaluacion": [
                "¿Identifico usuarios reales?",
                "¿Diferencio utilidad de promesa?",
                "¿Puedo explicar beneficios y límites?"
            ],
            "criterio_paso": "El usuario pasa de nivel cuando puede ordenar el tema en partes y relacionarlo con necesidades reales."
        },
        "Avanzado": {
            "objetivo": f"Analizar estructura, calidad, riesgos, mejoras y validación de {tema}.",
            "explicacion": f"En nivel avanzado, {tema} se estudia como sistema: entradas, procesos, salidas, validación, errores posibles y mejoras necesarias.",
            "leccion": [
                "Mapa de funcionamiento.",
                "Riesgos técnicos, comunicativos o de uso.",
                "Mejoras prioritarias.",
                "Métodos de validación con evidencia."
            ],
            "ejemplo": f"Evaluar {tema} con una matriz: utilidad, claridad, viabilidad, riesgo, diferenciación y escalabilidad.",
            "ejercicio": f"Detecta 5 riesgos de {tema}, propone 5 mejoras y define cómo validar cada mejora.",
            "autoevaluacion": [
                "¿Sé detectar fallos sin destruir lo correcto?",
                "¿Propongo mejoras necesarias y no adornos?",
                "¿Tengo una forma de validar?"
            ],
            "criterio_paso": "El usuario pasa de nivel cuando puede analizar, mejorar y justificar con evidencia."
        },
        "Experto": {
            "objetivo": f"Convertir {tema} en explicación profesional, material publicable o proyecto aplicable.",
            "explicacion": f"En nivel experto, {tema} debe poder presentarse a usuarios, socios, alumnos o clientes con estructura, pruebas, ética y claridad.",
            "leccion": [
                "Narrativa profesional.",
                "Documento o presentación de apoyo.",
                "Demostración práctica.",
                "Comunicación ética y verificable."
            ],
            "ejemplo": f"Preparar una presentación de 8 diapositivas sobre {tema}, con problema, solución, utilidad, límites y siguiente paso.",
            "ejercicio": f"Crea un documento profesional de una página sobre {tema} y una presentación breve para explicarlo.",
            "autoevaluacion": [
                "¿Puedo presentarlo sin exagerar?",
                "¿Puedo responder dudas?",
                "¿Puedo mostrar evidencia o ejemplo real?"
            ],
            "criterio_paso": "El usuario domina este nivel cuando puede explicar, defender y presentar el tema con honestidad técnica."
        },
        "Máster": {
            "objetivo": f"Diseñar una ruta de enseñanza, aplicación o mejora continua para {tema}.",
            "explicacion": f"En nivel máster, {tema} se convierte en sistema educativo reutilizable: clases, ejercicios, rúbricas, casos, mejoras y seguimiento.",
            "leccion": [
                "Diseño de itinerario completo.",
                "Evaluación por competencias.",
                "Adaptación a distintos usuarios.",
                "Mejora continua basada en resultados."
            ],
            "ejemplo": f"Crear un programa de 30 días para enseñar {tema}, con sesiones, prácticas, revisión y proyecto final.",
            "ejercicio": f"Diseña un mini-curso completo de {tema} con 5 unidades, ejercicios, rúbrica y proyecto final.",
            "autoevaluacion": [
                "¿Puedo enseñarlo a otros?",
                "¿Puedo adaptar el nivel?",
                "¿Puedo medir progreso?",
                "¿Puedo mejorar el material con resultados reales?"
            ],
            "criterio_paso": "El usuario alcanza nivel máster cuando puede enseñar, adaptar, medir y mejorar el aprendizaje."
        }
    }

def _rubrica_premium():
    criterios = [
        ("Comprensión", "Define", "Relaciona", "Analiza", "Presenta", "Enseña"),
        ("Claridad", "Lenguaje simple", "Orden lógico", "Precisión", "Comunicación profesional", "Adaptación a públicos"),
        ("Aplicación", "Ejemplo básico", "Caso práctico", "Solución razonada", "Material publicable", "Proyecto formativo"),
        ("Validación", "Revisión simple", "Comprobación de utilidad", "Evidencia y límites", "Demostración", "Mejora continua"),
        ("Ética", "No exagera", "Reconoce límites", "Evita engaños", "Comunica con honestidad", "Forma con responsabilidad")
    ]
    return [
        {"criterio": c, "basico": b, "medio": m, "avanzado": a, "experto": e, "master": ma}
        for c,b,m,a,e,ma in criterios
    ]

def _plan_30_dias():
    bloques = [
        ("Día 1", "Básico", "Comprender definición principal"),
        ("Día 2", "Básico", "Crear explicación corta"),
        ("Día 3", "Básico", "Resolver ejemplo simple"),
        ("Día 4", "Básico", "Detectar límites iniciales"),
        ("Día 5", "Medio", "Identificar usuarios y necesidades"),
        ("Día 6", "Medio", "Separar partes del tema"),
        ("Día 7", "Medio", "Crear tabla de usos"),
        ("Día 8", "Medio", "Comparar beneficios y límites"),
        ("Día 9", "Revisión", "Repaso básico y medio"),
        ("Día 10", "Avanzado", "Crear mapa de funcionamiento"),
        ("Día 11", "Avanzado", "Detectar riesgos"),
        ("Día 12", "Avanzado", "Proponer mejoras"),
        ("Día 13", "Avanzado", "Definir validaciones"),
        ("Día 14", "Avanzado", "Resolver caso práctico"),
        ("Día 15", "Revisión", "Evaluación intermedia"),
        ("Día 16", "Experto", "Preparar explicación profesional"),
        ("Día 17", "Experto", "Crear documento de una página"),
        ("Día 18", "Experto", "Crear presentación breve"),
        ("Día 19", "Experto", "Responder preguntas difíciles"),
        ("Día 20", "Experto", "Validar claridad con otra persona"),
        ("Día 21", "Máster", "Diseñar mini-curso"),
        ("Día 22", "Máster", "Crear ejercicios por nivel"),
        ("Día 23", "Máster", "Crear rúbrica propia"),
        ("Día 24", "Máster", "Diseñar proyecto final"),
        ("Día 25", "Máster", "Adaptar contenido a otro público"),
        ("Día 26", "Máster", "Medir progreso"),
        ("Día 27", "Máster", "Mejorar material"),
        ("Día 28", "Cierre", "Checklist completo"),
        ("Día 29", "Cierre", "Preparar entrega final"),
        ("Día 30", "Cierre", "Plan de continuidad")
    ]
    return [{"dia":d, "nivel":n, "actividad":a} for d,n,a in bloques]

def _competencias():
    return [
        {"competencia": "Explicar", "descripcion": "Comunicar el tema con claridad y sin confusión."},
        {"competencia": "Aplicar", "descripcion": "Usar el conocimiento en un caso práctico."},
        {"competencia": "Analizar", "descripcion": "Detectar estructura, riesgos, límites y mejoras."},
        {"competencia": "Validar", "descripcion": "Comprobar utilidad con evidencia o revisión."},
        {"competencia": "Enseñar", "descripcion": "Transformar el tema en aprendizaje para otras personas."}
    ]

def _markdown(tema, fecha, ideas, niveles, rubrica, plan, competencias, enlaces):
    md = f"""# MODO EDUCATIVO PREMIUM POR NIVELES · GENESIOS

**Tema:** {tema}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero  
**Nivel:** Premium profundo educativo  
**Tipo:** Ruta educativa completa descargable

---

## 1. Objetivo maestro

Convertir **{tema}** en una ruta educativa premium: clara, progresiva, útil, evaluable y reutilizable para estudiar, enseñar, presentar o transformar en formación real.

---

## 2. Principios educativos

"""
    for idea in ideas[:8]:
        md += f"- {idea}\n"

    md += "\n---\n\n## 3. Competencias que trabaja\n\n"
    for c in competencias:
        md += f"- **{c['competencia']}:** {c['descripcion']}\n"

    md += "\n---\n\n## 4. Ruta por niveles\n\n"
    for nombre, data in niveles.items():
        md += f"""### Nivel {nombre}

**Objetivo:** {data['objetivo']}

**Explicación premium:** {data['explicacion']}

**Lecciones:**
"""
        for l in data["leccion"]:
            md += f"- {l}\n"
        md += f"""
**Ejemplo:** {data['ejemplo']}

**Ejercicio:** {data['ejercicio']}

**Autoevaluación:**
"""
        for a in data["autoevaluacion"]:
            md += f"- {a}\n"
        md += f"""
**Criterio para pasar de nivel:** {data['criterio_paso']}

"""

    md += "---\n\n## 5. Rúbrica premium de evaluación\n\n| Criterio | Básico | Medio | Avanzado | Experto | Máster |\n|---|---|---|---|---|---|\n"
    for r in rubrica:
        md += f"| {r['criterio']} | {r['basico']} | {r['medio']} | {r['avanzado']} | {r['experto']} | {r['master']} |\n"

    md += "\n---\n\n## 6. Plan de estudio premium de 30 días\n\n| Día | Nivel | Actividad |\n|---|---|---|\n"
    for p in plan:
        md += f"| {p['dia']} | {p['nivel']} | {p['actividad']} |\n"

    md += f"""
---

## 7. Proyecto final

Crear una entrega completa sobre **{tema}** que incluya:

- Explicación básica.
- Mapa de partes principales.
- Caso práctico.
- Riesgos y límites.
- Mejora propuesta.
- Presentación breve.
- Autoevaluación con rúbrica.
- Plan de continuidad.

---

## 8. Checklist premium

- [ ] Entiendo el tema desde cero.
- [ ] Puedo explicarlo a otra persona.
- [ ] Puedo separar componentes y usuarios.
- [ ] Puedo detectar utilidad y límites.
- [ ] Puedo aplicar el conocimiento a un caso.
- [ ] Puedo validar con evidencia.
- [ ] Puedo presentar el tema profesionalmente.
- [ ] Puedo enseñarlo a otros.
- [ ] Puedo mejorarlo con resultados reales.

---

## 9. Archivos reales generados

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces['index']} |
| HTML premium | {enlaces['html']} |
| Markdown premium | {enlaces['markdown']} |
| TXT premium | {enlaces['txt']} |
| JSON premium | {enlaces['json']} |
| CSV plan 30 días | {enlaces['csv']} |
| ZIP completo | {enlaces['zip']} |

---

## 10. Cierre premium

Este modo educativo premium no es una explicación suelta: es una estructura formativa completa con niveles, competencias, ejercicios, autoevaluación, rúbrica, plan de 30 días, proyecto final y materiales descargables reales.
"""
    return md

def _html(tema, fecha, md):
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Educación Premium GENESIOS</title>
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
<span class="badge">EDUCACIÓN PREMIUM</span>
<h1>Modo educativo premium por niveles · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)} · <strong>Fecha:</strong> {escape(fecha)}</p>
<pre>{escape(md)}</pre>
</main>
</body>
</html>"""

def _index(tema, eid, enlaces):
    botones = [
        ("html","Abrir HTML Premium"),
        ("markdown","Abrir Markdown"),
        ("txt","Abrir TXT"),
        ("json","Abrir JSON"),
        ("csv","Abrir CSV 30 días"),
        ("zip","Descargar ZIP Premium")
    ]
    links = "".join([f"<a class='btn' href='{enlaces[k]}'>{label}</a>" for k,label in botones])
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Educación Premium GENESIOS</title>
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
<h1>Modo educativo premium por niveles · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)}</p>
<p>Ruta educativa completa con 5 niveles, competencias, ejercicios, rúbrica premium, plan de 30 días, proyecto final y ZIP completo.</p>
<section class="grid">{links}</section>
<p class="meta">ID educativo premium: {escape(eid)}</p>
</main>
</body>
</html>"""

def generar_educacion_premium(mensaje, contenido_ia=""):
    tema = _tema(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")
    ideas = _limpia_ia(contenido_ia)
    niveles = _niveles_premium(tema, ideas)
    rubrica = _rubrica_premium()
    plan = _plan_30_dias()
    competencias = _competencias()

    eid = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"
    carpeta = os.path.join(BASE_STATIC_DIR, eid)
    os.makedirs(carpeta, exist_ok=True)

    enlaces = {
        "markdown": f"{BASE_STATIC_URL}/{eid}/educacion_premium.md",
        "txt": f"{BASE_STATIC_URL}/{eid}/educacion_premium.txt",
        "html": f"{BASE_STATIC_URL}/{eid}/educacion_premium.html",
        "json": f"{BASE_STATIC_URL}/{eid}/educacion_premium.json",
        "csv": f"{BASE_STATIC_URL}/{eid}/plan_30_dias.csv",
        "index": f"{BASE_STATIC_URL}/{eid}/index.html",
        "zip": f"{BASE_STATIC_URL}/{eid}/educacion_premium_completa.zip",
    }

    md = _markdown(tema, fecha, ideas, niveles, rubrica, plan, competencias, enlaces)
    html = _html(tema, fecha, md)
    index = _index(tema, eid, enlaces)

    datos = {
        "id": eid,
        "tema": tema,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "tipo": "modo_educativo_premium_por_niveles",
        "niveles": niveles,
        "competencias": competencias,
        "rubrica_premium": rubrica,
        "plan_30_dias": plan,
        "proyecto_final": [
            "Explicación básica",
            "Mapa de partes principales",
            "Caso práctico",
            "Riesgos y límites",
            "Mejora propuesta",
            "Presentación breve",
            "Autoevaluación con rúbrica",
            "Plan de continuidad"
        ],
        "archivos": enlaces,
    }

    rutas = {
        "educacion_premium.md": md,
        "educacion_premium.txt": md,
        "educacion_premium.html": html,
        "educacion_premium.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "index.html": index,
    }

    for nombre, contenido in rutas.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    csv_path = os.path.join(carpeta, "plan_30_dias.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dia", "nivel", "actividad"])
        for p in plan:
            w.writerow([p["dia"], p["nivel"], p["actividad"]])

    with zipfile.ZipFile(os.path.join(carpeta, "educacion_premium_completa.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in list(rutas.keys()) + ["plan_30_dias.csv"]:
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    return md
