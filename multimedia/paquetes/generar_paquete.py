import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape


BASE_STATIC_DIR = "/app/static/paquetes"
BASE_STATIC_URL = "/static/paquetes"


def _limpiar_tema(texto: str) -> str:
    texto = (texto or "").strip()

    patrones = [
        r"paquete completo\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"proyecto completo\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"documento completo\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"presentaci[oó]n completa\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"paquete inteligente\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"pack completo\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"material completo\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]

    for patron in patrones:
        m = re.search(patron, texto, flags=re.IGNORECASE)
        if m and m.group(1).strip():
            return m.group(1).strip(" .,:;")

    return texto.strip(" .,:;") or "Idea principal"


def _slug(texto: str) -> str:
    texto = texto.lower()
    reemplazos = {
        "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u",
        "ñ": "n", "ü": "u"
    }
    for origen, destino in reemplazos.items():
        texto = texto.replace(origen, destino)

    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    texto = texto.strip("-")
    return texto[:60] or "paquete"


def _detectar_enfoque(texto: str) -> str:
    t = (texto or "").lower()

    if any(p in t for p in ["empresa", "startup", "negocio", "clientes", "venta", "marketing"]):
        return "estratégico y comercial"

    if any(p in t for p in ["clase", "educativo", "alumnos", "formación", "curso", "aprender"]):
        return "educativo y formativo"

    if any(p in t for p in ["app", "web", "software", "saas", "programa", "plataforma", "ia"]):
        return "técnico y de producto digital"

    if any(p in t for p in ["libro", "historia", "película", "guion", "creativo"]):
        return "creativo y narrativo"

    return "general, claro y estructurado"


def _construir_markdown(tema: str, enfoque: str, fecha: str, contenido_ia: str = '') -> str:
    return f"""# PAQUETE INTELIGENTE COMPLETO · GENESIOS

**Tema:** {tema}  
**Enfoque:** {enfoque}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero

---

## 1. Resumen ejecutivo

{tema} se presenta como una propuesta que debe explicarse de forma clara, ordenada y útil para una persona real. El objetivo de este paquete es convertir la idea en un material completo: entendible, presentable, accionable y preparado para revisión.

---

## 2. Objetivo principal

Construir una explicación completa de **{tema}** que permita comprender qué es, para qué sirve, a quién ayuda, qué valor aporta, cómo puede presentarse y qué pasos necesita para avanzar.

---

## 3. Audiencia recomendada

| Audiencia | Qué necesita entender | Enfoque recomendado |
|---|---|---|
| Usuario general | Utilidad y claridad | Lenguaje simple |
| Cliente potencial | Valor y beneficio | Resultado práctico |
| Equipo técnico | Funcionamiento y límites | Precisión |
| Inversor o colaborador | Diferenciación y viabilidad | Estrategia |
| Entorno educativo | Aprendizaje y estructura | Paso a paso |

---

## 4. Núcleo IA real de GENESIOS

Esta sección recoge el contenido generado por la IA de GENESIOS para el tema solicitado.

{contenido_ia if contenido_ia.strip() else 'La IA no devolvió contenido adicional en esta generación. Se mantiene el paquete estructurado base.'}

---

## 5. Documento estructurado

### 4.1. Descripción

**{tema}** debe explicarse como una propuesta organizada, no como una frase suelta. Debe tener identidad, utilidad y una estructura que permita entenderla desde el primer minuto.

### 4.2. Valor diferencial

- claridad de propósito,
- utilidad real,
- orden interno,
- facilidad de explicación,
- posibilidad de crecer por fases,
- coherencia entre lo que promete y lo que entrega.

### 4.3. Funcionamiento básico

1. **Entrada:** la persona plantea una idea, necesidad o tema.
2. **Procesamiento:** GENESIOS organiza, estructura y transforma esa entrada.
3. **Salida:** se entrega un paquete útil con documento, tabla, plan, ideas y material de presentación.

---

## 6. Tabla estratégica

| Área | Función | Resultado esperado | Estado |
|---|---|---|---|
| Idea central | Definir el núcleo | Evitar confusión | Necesario |
| Documento | Ordenar explicación | Texto presentable | Incluido |
| Tabla | Resumir partes clave | Visión rápida | Incluido |
| Gráfico recomendado | Visualizar mejor | Apoyo visual | Recomendado |
| Plan de acción | Marcar próximos pasos | Ejecución clara | Incluido |
| Revisión final | Detectar mejoras | Evitar cierre falso | Obligatorio |

---

## 7. Mapa conceptual textual

**{tema}**

├── Identidad  
│   ├── Qué es  
│   ├── Para qué sirve  
│   └── Qué lo diferencia  

├── Utilidad  
│   ├── Usuario final  
│   ├── Aplicación práctica  
│   └── Beneficio directo  

├── Desarrollo  
│   ├── Fase inicial  
│   ├── Validación  
│   └── Mejora progresiva  

└── Presentación  
    ├── Resumen  
    ├── Tabla  
    ├── Gráfico recomendado  
    └── Guion de explicación  

---

## 8. Gráfico recomendado

| Intención | Gráfico recomendado |
|---|---|
| Comparar partes | Barras |
| Ver evolución | Líneas |
| Mostrar fases | Gantt |
| Mostrar flujo | Diagrama de flujo |
| Mostrar proporciones jerárquicas | Treemap o Sunburst |
| Mostrar relaciones entrada/salida | Sankey |

**Prompt sugerido:**

Crea un diagrama de flujo. titulo: PLAN {tema}; pasos: Idea, Organización, Desarrollo, Validación, Presentación

---

## 9. Plan de acción

### Paso 1 · Definir
Escribir en una frase qué es exactamente **{tema}**.

### Paso 2 · Ordenar
Separar la idea en objetivo, público, utilidad, funcionamiento y resultado.

### Paso 3 · Crear material
Preparar texto, tabla y gráfico recomendado.

### Paso 4 · Validar
Comprobar que no hay promesas falsas, datos inventados o partes sin explicar.

### Paso 5 · Presentar
Usar el resumen ejecutivo y el guion final como base de exposición.

---

## 10. Riesgos y mejoras

| Riesgo | Por qué importa | Corrección |
|---|---|---|
| Explicar demasiado | Puede confundir | Resumir por niveles |
| Prometer de más | Rompe confianza | Validar evidencia |
| Falta de estructura | Dificulta presentar | Usar secciones fijas |
| No definir público | Pierde fuerza | Adaptar audiencia |
| Cierre falso | Da sensación incompleta | Revisar antes de cerrar |

---

## 11. Texto listo para presentar

Hoy presentamos **{tema}** como una propuesta organizada para convertir una idea en un material completo, claro y útil. Su objetivo es ayudar a comprender, explicar y preparar la información de forma estructurada, evitando respuestas sueltas o incompletas.

---

## 12. Checklist final

- [ ] La idea está clara.
- [ ] El objetivo está definido.
- [ ] La audiencia está identificada.
- [ ] El documento está estructurado.
- [ ] La tabla resume bien.
- [ ] El gráfico recomendado tiene sentido.
- [ ] El plan de acción es útil.
- [ ] No hay promesas falsas.
- [ ] No hay cierre sin revisión.
- [ ] El material se puede presentar.

---

## 13. Cierre GENESIOS

Este paquete queda generado como carpeta real dentro de GENESIOS con archivos Markdown, TXT, HTML, JSON, manifiesto, panel index y ZIP descargable.

**Estado:** paquete generado correctamente por GENESIOS.
"""


def _markdown_a_html(markdown: str, tema: str) -> str:
    partes = []

    for linea in markdown.splitlines():
        limpia = linea.strip()

        if limpia.startswith("# "):
            partes.append(f"<h1>{escape(limpia[2:])}</h1>")
        elif limpia.startswith("## "):
            partes.append(f"<h2>{escape(limpia[3:])}</h2>")
        elif limpia.startswith("### "):
            partes.append(f"<h3>{escape(limpia[4:])}</h3>")
        elif limpia.startswith("- [ ]"):
            partes.append(f"<li>{escape(limpia[5:].strip())}</li>")
        elif limpia.startswith("- "):
            partes.append(f"<li>{escape(limpia[2:].strip())}</li>")
        elif limpia.startswith("|"):
            partes.append(f"<pre>{escape(linea)}</pre>")
        elif limpia == "---":
            partes.append("<hr>")
        elif limpia:
            partes.append(f"<p>{escape(linea)}</p>")
        else:
            partes.append("")

    cuerpo = "\n".join(partes)

    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>{escape(tema)} · GENESIOS</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body {{
      font-family: Arial, sans-serif;
      max-width: 980px;
      margin: 0 auto;
      padding: 32px;
      line-height: 1.6;
      background: #0b1020;
      color: #f4f7ff;
    }}
    h1, h2, h3 {{ color: #8ee8ff; }}
    pre {{
      white-space: pre-wrap;
      background: rgba(255,255,255,0.08);
      padding: 10px;
      border-radius: 10px;
      overflow-x: auto;
    }}
    p, li {{ font-size: 16px; }}
    hr {{ border: 0; border-top: 1px solid rgba(255,255,255,0.2); margin: 28px 0; }}
  </style>
</head>
<body>
{cuerpo}
</body>
</html>
"""


def _construir_index_html(tema: str, paquete_id: str, enlaces: dict) -> str:
    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>{escape(tema)} · Paquete GENESIOS</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body {{
      margin: 0;
      font-family: Arial, sans-serif;
      background: radial-gradient(circle at top, #172554, #020617 70%);
      color: #f8fafc;
      min-height: 100vh;
    }}
    .wrap {{
      max-width: 980px;
      margin: 0 auto;
      padding: 42px 22px;
    }}
    .card {{
      background: rgba(15, 23, 42, 0.88);
      border: 1px solid rgba(148, 163, 184, 0.32);
      border-radius: 22px;
      padding: 28px;
      box-shadow: 0 24px 70px rgba(0,0,0,0.35);
    }}
    h1 {{
      margin-top: 0;
      color: #67e8f9;
      font-size: 34px;
    }}
    p {{
      color: #dbeafe;
      line-height: 1.65;
      font-size: 17px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px;
      margin-top: 24px;
    }}
    a.btn {{
      display: block;
      text-decoration: none;
      color: #f8fafc;
      border: 1px solid rgba(103, 232, 249, 0.45);
      background: rgba(14, 165, 233, 0.12);
      border-radius: 16px;
      padding: 16px;
      font-weight: bold;
      text-align: center;
    }}
    a.btn:hover {{
      background: rgba(14, 165, 233, 0.24);
    }}
    .id {{
      margin-top: 22px;
      color: #93c5fd;
      font-size: 14px;
      word-break: break-all;
    }}
    .note {{
      margin-top: 24px;
      padding: 16px;
      border-radius: 16px;
      background: rgba(255,255,255,0.06);
      color: #e0f2fe;
    }}
  </style>
</head>
<body>
  <main class="wrap">
    <section class="card">
      <h1>Paquete Inteligente Completo · GENESIOS</h1>
      <p><strong>Tema:</strong> {escape(tema)}</p>
      <p>Este panel reúne los archivos reales generados por GENESIOS para consultar, copiar, revisar o descargar el paquete completo.</p>

      <div class="grid">
        <a class="btn" href="{enlaces["html"]}">Abrir HTML</a>
        <a class="btn" href="{enlaces["markdown"]}">Abrir Markdown</a>
        <a class="btn" href="{enlaces["txt"]}">Abrir TXT</a>
        <a class="btn" href="{enlaces["json"]}">Abrir JSON</a>
        <a class="btn" href="{enlaces["manifest"]}">Abrir Manifest</a>
        <a class="btn" href="{enlaces["zip"]}">Descargar ZIP</a>
      </div>

      <div class="note">
        Estado: paquete generado con archivos reales dentro de GENESIOS. Revisar siempre antes de usar como documento final.
      </div>

      <div class="id">ID del paquete: {escape(paquete_id)}</div>
    </section>
  </main>
</body>
</html>
"""


def generar_paquete(mensaje: str, contenido_ia: str = '') -> str:
    os.makedirs(BASE_STATIC_DIR, exist_ok=True)

    tema = _limpiar_tema(mensaje)
    enfoque = _detectar_enfoque(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")
    paquete_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"

    carpeta = os.path.join(BASE_STATIC_DIR, paquete_id)
    os.makedirs(carpeta, exist_ok=True)

    markdown = _construir_markdown(tema, enfoque, fecha, contenido_ia)
    html = _markdown_a_html(markdown, tema)

    datos = {
        "id": paquete_id,
        "tema": tema,
        "enfoque": enfoque,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "archivos": {
            "markdown": f"{BASE_STATIC_URL}/{paquete_id}/paquete.md",
            "txt": f"{BASE_STATIC_URL}/{paquete_id}/paquete.txt",
            "html": f"{BASE_STATIC_URL}/{paquete_id}/paquete.html",
            "json": f"{BASE_STATIC_URL}/{paquete_id}/paquete.json",
            "manifest": f"{BASE_STATIC_URL}/{paquete_id}/manifest.json",
            "index": f"{BASE_STATIC_URL}/{paquete_id}/index.html",
            "zip": f"{BASE_STATIC_URL}/{paquete_id}/paquete_completo.zip",
        },
    }

    enlaces = datos["archivos"]
    index_html = _construir_index_html(tema, paquete_id, enlaces)

    rutas = {
        "paquete.md": markdown,
        "paquete.txt": markdown,
        "paquete.html": html,
        "paquete.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "manifest.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "index.html": index_html,
    }

    for nombre, contenido in rutas.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    zip_path = os.path.join(carpeta, "paquete_completo.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for nombre in rutas.keys():
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    respuesta = markdown + f"""

---

## 14. Archivos reales generados

GENESIOS ha creado una carpeta real para este paquete:

**ID del paquete:** `{paquete_id}`

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces["index"]} |
| ZIP completo | {enlaces["zip"]} |
| Markdown | {enlaces["markdown"]} |
| TXT | {enlaces["txt"]} |
| HTML | {enlaces["html"]} |
| JSON | {enlaces["json"]} |
| Manifest | {enlaces["manifest"]} |

**Estado real:** archivos generados dentro de `/static/paquetes/{paquete_id}/`.
"""

    return respuesta
