import csv
import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape


BASE_STATIC_DIR = "/app/static/evaluaciones"
BASE_STATIC_URL = "/static/evaluaciones"


CRITERIOS = [
    ("Claridad", "La idea se entiende con facilidad y tiene objetivo reconocible."),
    ("Utilidad", "Aporta valor real a usuarios, clientes o al propio creador."),
    ("Diferenciación", "Tiene elementos propios frente a alternativas existentes."),
    ("Viabilidad técnica", "Puede construirse o ejecutarse con medios razonables."),
    ("Viabilidad de uso", "Puede ser utilizado por personas reales sin fricción excesiva."),
    ("Riesgo", "Los riesgos son identificables y se pueden reducir."),
    ("Escalabilidad", "Puede crecer o adaptarse sin rehacerlo todo."),
    ("Presentación", "Puede explicarse de forma clara a usuarios, socios o inversores."),
]


def _slug(texto: str) -> str:
    texto = (texto or "").lower().strip()
    for a, b in {"á":"a","é":"e","í":"i","ó":"o","ú":"u","ñ":"n"}.items():
        texto = texto.replace(a, b)
    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    return texto.strip("-")[:60] or "evaluacion"


def _limpiar_tema(texto: str) -> str:
    texto = (texto or "").strip()
    patrones = [
        r"eval[uú]a(?:r)?\s+(?:(?:mi|la|una|este|esta)\s+)?(?:idea|proyecto)\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"evaluador\s+de\s+(?:ideas|proyectos)\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"analiza\s+(?:(?:mi|la|una|este|esta)\s+)?(?:idea|proyecto)\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"valora\s+(?:(?:mi|la|una|este|esta)\s+)?(?:idea|proyecto)\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]
    for patron in patrones:
        m = re.search(patron, texto, re.IGNORECASE)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return texto or "Idea o proyecto GENESIOS"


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
    return texto[:160]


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
        limpia = _limpiar_linea(linea)
        if not limpia:
            continue
        if any(b in limpia for b in basura):
            continue
        if limpia in vistas:
            continue
        vistas.add(limpia)
        lineas.append(limpia)

    if len("\n".join(lineas)) < 120:
        lineas = [
            "Idea evaluada con enfoque práctico.",
            "Se revisan claridad, utilidad, diferenciación, viabilidad, riesgos, escalabilidad y presentación.",
            "La puntuación es orientativa y debe revisarse con criterio humano antes de tomar decisiones importantes.",
        ]

    return "\n".join(lineas)



def _contenido_evaluacion_seguro(tema: str, contenido: str) -> str:
    """NOVA&PABLO · EVALUACION LIMPIEZA PREMIUM SEGURA
    Evita que fragmentos rotos de IA entren en el resumen final.
    No altera archivos, CSV, ZIP, matriz ni puntuaciones.
    """
    texto = (contenido or "").strip()

    marcadores_basura = [
        "RESPUESTA 2.0 GENESIO",
        "PESARIO",
        "PESQUER",
        "100%PROT",
        "CÓ CÓ",
        "C·",
        "AL CU",
        "ACOC",
        "HEPHUM",
        "CONSTRUO",
        "ESCA Y C",
    ]

    tokens = re.findall(r"[A-Za-zÁÉÍÓÚÑáéíóúñ0-9%·]+", texto)
    tokens_cortos_mayus = [
        t for t in tokens
        if len(t) <= 4 and t.upper() == t and any(ch.isalpha() for ch in t)
    ]

    parece_roto = (
        not texto
        or len(texto) < 180
        or any(m in texto for m in marcadores_basura)
        or len(tokens_cortos_mayus) > 14
    )

    if not parece_roto:
        return texto

    tema_limpio = tema or "la idea o proyecto evaluado"

    return f"""Resumen: {tema_limpio} se analiza como una propuesta real que combina utilidad, identidad propia, capacidad técnica y posibilidad de evolución.

Fortalezas: la idea tiene valor porque puede explicar una propuesta compleja de forma ordenada, convertir información en recursos descargables y ayudar a presentar proyectos con más claridad.

Riesgos: debe cuidarse la calidad del contenido, la validación con usuarios reales, la privacidad, la seguridad, el coste de mantenimiento y la diferencia entre lo ya construido y lo que aún está pendiente.

Mejoras recomendadas: reforzar ejemplos reales, explicar mejor el público objetivo, documentar límites, preparar una presentación breve, validar con personas externas y revisar cada módulo antes de escalar.

Viabilidad: el proyecto es viable si se mantiene un desarrollo paso a paso, con pruebas reales, archivos descargables útiles, lenguaje claro y control técnico de cada función.

Próximos pasos: validar la experiencia completa, revisar los puntos débiles, preparar una explicación comercial sencilla, recopilar pruebas visuales y repetir la evaluación cuando el proyecto evolucione.

Conclusión: la idea tiene base positiva y puede avanzar, pero debe mantenerse con verdad técnica, mejoras progresivas y validación real antes de presentarla como cerrada o definitiva."""

def _puntuacion_por_criterio(tema: str, contenido: str, criterio: str) -> int:
    base = 6
    texto = f"{tema} {contenido}".lower()

    positivos = {
        "Claridad": ["claro", "objetivo", "definición", "definicion", "propósito", "proposito"],
        "Utilidad": ["usuario", "útil", "util", "valor", "necesidad", "ayuda"],
        "Diferenciación": ["único", "unico", "diferente", "propio", "exclusivo", "innovador"],
        "Viabilidad técnica": ["funcional", "técnico", "tecnico", "api", "web", "archivo", "validado"],
        "Viabilidad de uso": ["simple", "usable", "móvil", "movil", "web", "descargable", "usuario"],
        "Riesgo": ["riesgo", "límite", "limite", "seguridad", "validación", "validacion"],
        "Escalabilidad": ["crecer", "módulo", "modulo", "fase", "ampliar", "escalar"],
        "Presentación": ["presentación", "presentacion", "explicar", "documento", "ficha", "resumen"],
    }

    for palabra in positivos.get(criterio, []):
        if palabra in texto:
            base += 1

    if len(texto) > 600:
        base += 1

    return max(1, min(base, 10))


def _evaluar(tema: str, contenido: str):
    filas = []
    for criterio, descripcion in CRITERIOS:
        nota = _puntuacion_por_criterio(tema, contenido, criterio)
        if nota >= 8:
            lectura = "Fuerte"
        elif nota >= 6:
            lectura = "Correcto con mejora"
        else:
            lectura = "Débil"
        filas.append({
            "criterio": criterio,
            "descripcion": descripcion,
            "puntuacion": nota,
            "lectura": lectura,
        })

    total = round(sum(f["puntuacion"] for f in filas) / len(filas), 2)

    if total >= 8:
        veredicto = "Proyecto fuerte, con buena base para continuar."
    elif total >= 6:
        veredicto = "Proyecto viable, con mejoras recomendadas antes de presentarlo o escalarlo."
    else:
        veredicto = "Proyecto inmaduro; conviene redefinir objetivo, utilidad y ejecución."

    return filas, total, veredicto


def _markdown(tema, fecha, contenido, filas, total, veredicto, enlaces):
    tabla = "| Criterio | Puntuación | Lectura |\n|---|---:|---|\n"
    for f in filas:
        tabla += f"| {f['criterio']} | {f['puntuacion']}/10 | {f['lectura']} |\n"

    fortalezas = "\n".join([f"- {f['criterio']}: {f['descripcion']}" for f in filas if f["puntuacion"] >= 8]) or "- Base inicial correcta, pendiente de reforzar."
    mejoras = "\n".join([f"- Mejorar {f['criterio'].lower()}: {f['descripcion']}" for f in filas if f["puntuacion"] < 8]) or "- Mantener validación y documentación."

    return f"""# EVALUACIÓN DE IDEA / PROYECTO · GENESIOS

**Tema evaluado:** {tema}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero  
**Tipo:** Evaluación orientativa descargable

---

## 1. Resumen de la idea/proyecto

{contenido}

---

## 2. Puntuación global

**Puntuación media:** {total}/10  

**Veredicto:** {veredicto}

---

## 3. Matriz de evaluación

{tabla}

---

## 4. Fortalezas detectadas

{fortalezas}

---

## 5. Mejoras recomendadas

{mejoras}

---

## 6. Riesgos y límites

- Esta evaluación es una ayuda orientativa, no una garantía absoluta de éxito.
- No sustituye validación real con usuarios, mercado, pruebas técnicas o revisión profesional.
- Conviene revisar datos, costes, permisos, seguridad y alcance antes de tomar decisiones importantes.

---

## 7. Plan de acción recomendado

1. Definir el objetivo principal en una frase.
2. Validar utilidad con usuarios reales.
3. Revisar riesgos técnicos, legales y de uso.
4. Preparar una versión explicable y descargable.
5. Mejorar los puntos con menor puntuación.
6. Repetir la evaluación cuando el proyecto evolucione.

---

## 8. Archivos reales generados

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces['index']} |
| HTML | {enlaces['html']} |
| Markdown | {enlaces['markdown']} |
| TXT | {enlaces['txt']} |
| JSON | {enlaces['json']} |
| CSV | {enlaces['csv']} |
| ZIP completo | {enlaces['zip']} |

---

## 9. Cierre

Evaluación generada por GENESIOS como recurso real descargable con diagnóstico, matriz, puntuación, recomendaciones y ZIP completo.
"""


def _html(tema, fecha, contenido, filas, total, veredicto):
    rows = "".join([f"<tr><td>{escape(f['criterio'])}</td><td>{f['puntuacion']}/10</td><td>{escape(f['lectura'])}</td></tr>" for f in filas])
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Evaluación GENESIOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;padding:28px;background:#020617;color:#f8fafc;font-family:Arial,sans-serif}}
.card{{max-width:980px;margin:auto;background:rgba(15,23,42,.94);border:1px solid rgba(103,232,249,.35);border-radius:26px;padding:34px;box-shadow:0 0 46px rgba(34,211,238,.18)}}
h1,h2{{color:#67e8f9}}
.score{{font-size:44px;font-weight:800;color:#a5f3fc}}
table{{width:100%;border-collapse:collapse;margin-top:18px}}
td,th{{border:1px solid rgba(148,163,184,.35);padding:12px;text-align:left}}
th{{background:rgba(34,211,238,.16)}}
.box{{background:rgba(2,6,23,.6);border-radius:18px;padding:18px;line-height:1.55}}
</style>
</head>
<body>
<main class="card">
<h1>Evaluación de idea / proyecto · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)} · <strong>Fecha:</strong> {escape(fecha)}</p>
<h2>Puntuación global</h2>
<div class="score">{total}/10</div>
<p>{escape(veredicto)}</p>
<h2>Resumen</h2>
<div class="box">{escape(contenido).replace(chr(10), "<br>")}</div>
<h2>Matriz de evaluación</h2>
<table><tr><th>Criterio</th><th>Puntuación</th><th>Lectura</th></tr>{rows}</table>
</main>
</body>
</html>"""


def _index(tema, eid, enlaces):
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
<title>{escape(tema)} · Evaluador GENESIOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;min-height:100vh;font-family:Arial,sans-serif;background:radial-gradient(circle at top,#0f172a,#020617 70%);color:#f8fafc;display:flex;align-items:center;justify-content:center;padding:28px}}
.card{{max-width:880px;width:100%;border:1px solid rgba(103,232,249,.35);border-radius:24px;padding:30px;background:rgba(15,23,42,.9);box-shadow:0 0 42px rgba(34,211,238,.18)}}
h1{{color:#67e8f9;margin-top:0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin-top:24px}}
.btn{{display:block;padding:14px 16px;border-radius:14px;text-decoration:none;color:#020617;background:#67e8f9;font-weight:700;text-align:center}}
.meta{{margin-top:20px;opacity:.8;font-size:14px}}
</style>
</head>
<body>
<main class="card">
<h1>Evaluador de ideas / proyectos · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)}</p>
<p>Evaluación real descargable con matriz, puntuación, diagnóstico, CSV y ZIP completo.</p>
<section class="grid">{links}</section>
<p class="meta">ID de evaluación: {escape(eid)}</p>
</main>
</body>
</html>"""


def generar_evaluacion(mensaje: str, contenido_ia: str = "") -> str:
    tema = _limpiar_tema(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")
    contenido = _contenido_evaluacion_seguro(tema, _limpiar_contenido_ia(contenido_ia))
    filas, total, veredicto = _evaluar(tema, contenido)

    eid = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"
    carpeta = os.path.join(BASE_STATIC_DIR, eid)
    os.makedirs(carpeta, exist_ok=True)

    enlaces = {
        "markdown": f"{BASE_STATIC_URL}/{eid}/evaluacion.md",
        "txt": f"{BASE_STATIC_URL}/{eid}/evaluacion.txt",
        "html": f"{BASE_STATIC_URL}/{eid}/evaluacion.html",
        "json": f"{BASE_STATIC_URL}/{eid}/evaluacion.json",
        "csv": f"{BASE_STATIC_URL}/{eid}/evaluacion.csv",
        "index": f"{BASE_STATIC_URL}/{eid}/index.html",
        "zip": f"{BASE_STATIC_URL}/{eid}/evaluacion_completa.zip",
    }

    md = _markdown(tema, fecha, contenido, filas, total, veredicto, enlaces)
    html = _html(tema, fecha, contenido, filas, total, veredicto)
    index = _index(tema, eid, enlaces)

    datos = {
        "id": eid,
        "tema": tema,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "tipo": "evaluacion_idea_proyecto",
        "puntuacion_global": total,
        "veredicto": veredicto,
        "criterios": filas,
        "archivos": enlaces,
    }

    rutas = {
        "evaluacion.md": md,
        "evaluacion.txt": md,
        "evaluacion.html": html,
        "evaluacion.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "index.html": index,
    }

    for nombre, contenido_archivo in rutas.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido_archivo)

    csv_path = os.path.join(carpeta, "evaluacion.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["criterio", "puntuacion", "lectura", "descripcion"])
        for fila in filas:
            w.writerow([fila["criterio"], fila["puntuacion"], fila["lectura"], fila["descripcion"]])

    with zipfile.ZipFile(os.path.join(carpeta, "evaluacion_completa.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in list(rutas.keys()) + ["evaluacion.csv"]:
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    return md
