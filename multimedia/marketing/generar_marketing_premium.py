import csv
import json
import os
import re
import uuid
import zipfile
from datetime import datetime
from html import escape

BASE_STATIC_DIR = "/app/static/marketing_premium"
BASE_STATIC_URL = "/static/marketing_premium"

CANALES = [
    "Instagram",
    "TikTok",
    "LinkedIn",
    "X / Twitter",
    "Facebook",
    "YouTube Shorts",
    "Email",
    "Landing",
    "Anuncio",
    "Comunidad"
]

def _slug(texto):
    texto = (texto or "").lower().strip()
    for a,b in {"á":"a","é":"e","í":"i","ó":"o","ú":"u","ñ":"n"}.items():
        texto = texto.replace(a,b)
    return re.sub(r"[^a-z0-9]+","-",texto).strip("-")[:60] or "marketing-premium"

def _tema(mensaje):
    texto = (mensaje or "").strip()
    patrones = [
        r"marketing premium\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"contenido premium para redes\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"campaña premium de marketing\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"campana premium de marketing\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"contenido para redes y marketing premium\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]
    for p in patrones:
        m = re.search(p, texto, re.I)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return texto or "Campaña premium GENESIOS"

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
        "Construir una narrativa clara que explique el valor real del proyecto sin exagerar.",
        "Convertir la propuesta en mensajes breves, humanos, verificables y adaptados a cada canal.",
        "Separar comunicación de atracción, explicación, confianza, prueba social y conversión.",
        "Reutilizar cada idea en varios formatos para no depender de una sola publicación.",
        "Medir señales simples: atención, interacción, clics, respuestas, visitas y conversiones.",
        "Mantener ética comunicativa: no prometer lo que no está validado y no manipular al usuario.",
        "Preparar contenido útil para móvil, lectura rápida y publicación progresiva.",
        "Construir autoridad explicando límites, pruebas, utilidad y próximos pasos.",
    ]

    while len(lineas) < 10:
        lineas.append(base[len(lineas) % len(base)])

    return lineas[:14]

def _hashtags(tema):
    palabras = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]+", tema)
    tags = []
    for p in palabras[:8]:
        p = p.replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u").replace("ñ","n")
        if len(p) >= 3:
            tags.append("#" + p)
    for b in ["#GENESIOS", "#NovaPablo", "#IAHumano", "#InnovacionReal", "#MarketingEtico", "#ProyectoDigital", "#TecnologiaHumana"]:
        if b not in tags:
            tags.append(b)
    return tags[:14]

def _estrategia(tema, ideas):
    return {
        "posicionamiento": f"{tema} debe comunicarse como una propuesta real, útil, verificable y humana.",
        "promesa_etica": "Explicar utilidad y valor sin prometer resultados no demostrados.",
        "publico_objetivo": [
            "Usuarios que buscan herramientas útiles y claras.",
            "Personas interesadas en IA aplicada a proyectos reales.",
            "Creadores, emprendedores, docentes, profesionales y pequeñas organizaciones.",
            "Usuarios móviles que necesitan entender rápido el valor del producto."
        ],
        "dolores": [
            "Saturación de herramientas confusas.",
            "Falta de confianza en promesas exageradas.",
            "Dificultad para explicar un proyecto de forma simple.",
            "Necesidad de contenido descargable, reutilizable y presentable."
        ],
        "valor_diferencial": [
            ideas[0],
            ideas[1],
            "Enfoque IA-humano con producción de archivos reales.",
            "Comunicación ética, directa y verificable.",
            "Capacidad de convertir una idea en múltiples salidas reutilizables."
        ],
        "tono": "Profesional, cercano, claro, humano, técnico cuando hace falta y nunca exagerado.",
        "cta_principal": "Ver el proyecto completo",
        "cta_secundaria": "Probar una función concreta"
    }

def _piezas(tema, ideas, hashtags):
    h = " ".join(hashtags)
    return {
        "instagram": {
            "post_carrusel": [
                f"Slide 1: {tema}",
                "Slide 2: El problema: demasiadas herramientas prometen mucho y explican poco.",
                f"Slide 3: La propuesta: {ideas[0]}",
                f"Slide 4: Valor real: {ideas[1]}",
                "Slide 5: Prueba: funciones descargables y reutilizables.",
                "Slide 6: CTA: entra, revisa y prueba una función concreta."
            ],
            "caption": f"{tema} explicado de forma clara, útil y real.\n\n{ideas[0]}\n\n{h}",
            "stories": [
                "¿Quieres entender el proyecto en 20 segundos?",
                "Mira qué puede crear GENESIOS en archivos reales.",
                "Documento, ficha, evaluación, marketing y más.",
                "Toca para ver el proyecto."
            ]
        },
        "tiktok": {
            "guion_30s": [
                "Gancho: La mayoría de proyectos de IA prometen demasiado.",
                f"Giro: {tema} se explica desde utilidad real.",
                f"Prueba: {ideas[1]}",
                "Cierre: si quieres verlo claro, prueba una función y revisa los archivos generados."
            ],
            "texto_pantalla": [
                "IA + humano",
                "Archivos reales",
                "Funciones descargables",
                "Marketing ético",
                "Proyecto verificable"
            ]
        },
        "linkedin": {
            "post_profesional": f"{tema}\n\n{ideas[0]}\n\nLa diferencia está en explicar utilidad, límites y resultado real. No se trata de prometer más, sino de demostrar mejor.\n\n{ideas[2]}\n\nCTA: revisar el proyecto o solicitar una explicación breve.",
            "titular": f"{tema}: tecnología útil explicada con claridad"
        },
        "x_twitter": {
            "hilo": [
                f"1/ {tema}: una propuesta que conviene explicar con claridad.",
                f"2/ Valor principal: {ideas[0]}",
                "3/ La clave no es prometer de más, sino enseñar utilidad real.",
                "4/ Formatos útiles: documento, ficha, presentación, evaluación y marketing.",
                "5/ Próximo paso: probar una función concreta y medir respuesta."
            ]
        },
        "email": {
            "asunto_1": f"{tema}: propuesta clara y verificable",
            "asunto_2": "Una forma más útil de explicar proyectos con IA",
            "cuerpo": f"Hola,\n\nTe comparto {tema}.\n\n{ideas[0]}\n\n{ideas[1]}\n\nLa propuesta se centra en utilidad real, archivos descargables y comunicación clara.\n\nSi te interesa, el siguiente paso es ver una función concreta en acción.\n\nUn saludo."
        },
        "landing": {
            "hero": tema,
            "subtitulo": ideas[0],
            "bloques": [
                "Qué problema resuelve",
                "Qué genera",
                "Para quién sirve",
                "Qué lo diferencia",
                "Qué se puede probar ahora"
            ],
            "cta": "Probar una función"
        },
        "anuncios": {
            "headline_1": f"Descubre {tema}",
            "headline_2": "IA útil con archivos reales",
            "texto_1": f"{ideas[0]} Proyecto claro, descargable y verificable.",
            "texto_2": "Convierte ideas en materiales útiles para explicar, presentar y publicar.",
            "cta": "Más información"
        }
    }

def _calendario_30(tema):
    fases = [
        ("Día 1", "LinkedIn", "Post manifiesto", "Presentar visión y valor"),
        ("Día 2", "Instagram", "Carrusel problema-solución", "Atraer atención visual"),
        ("Día 3", "TikTok", "Vídeo gancho 30s", "Explicar rápido"),
        ("Día 4", "X / Twitter", "Hilo de 5 puntos", "Difundir idea central"),
        ("Día 5", "Email", "Correo presentación", "Contacto directo"),
        ("Día 6", "Landing", "Hero + beneficios", "Convertir visitas"),
        ("Día 7", "Facebook", "Post cercano", "Explicar simple"),
    ]
    extra = []
    for i in range(8,31):
        canal = CANALES[(i-1) % len(CANALES)]
        if i % 5 == 0:
            pieza = "Prueba social / evidencia"
            objetivo = "Aumentar confianza"
        elif i % 4 == 0:
            pieza = "Caso práctico"
            objetivo = "Mostrar utilidad"
        elif i % 3 == 0:
            pieza = "Contenido educativo"
            objetivo = "Resolver dudas"
        else:
            pieza = "Recordatorio de valor"
            objetivo = "Mantener presencia"
        extra.append((f"Día {i}", canal, pieza, objetivo))
    return [{"dia":d,"canal":c,"pieza":p,"objetivo":o} for d,c,p,o in fases + extra]

def _metricas():
    return [
        {"metrica": "Atención", "como_medir": "Visualizaciones, tiempo de lectura, retención"},
        {"metrica": "Interacción", "como_medir": "Comentarios, guardados, respuestas, compartidos"},
        {"metrica": "Confianza", "como_medir": "Preguntas recibidas, solicitudes de explicación, mensajes privados"},
        {"metrica": "Conversión", "como_medir": "Clics, visitas, pruebas iniciadas, formularios"},
        {"metrica": "Reutilización", "como_medir": "Piezas que se pueden adaptar a nuevos canales"}
    ]

def _riesgos_eticos():
    return [
        "No prometer resultados económicos, ventas o éxito sin evidencia.",
        "No usar testimonios falsos.",
        "No manipular miedo o urgencia artificial.",
        "No ocultar límites técnicos.",
        "No publicar datos personales sin permiso.",
        "No usar imágenes, música o marcas sin derechos."
    ]

def _markdown(tema, fecha, estrategia, piezas, calendario, metricas, riesgos, enlaces):
    md = f"""# PACK PREMIUM DE REDES Y MARKETING · GENESIOS

**Tema:** {tema}  
**Fecha:** {fecha}  
**Modo:** NOVA&PABLO · correcto, real y verdadero  
**Nivel:** Premium profundo  
**Tipo:** Estrategia multicanal descargable

---

## 1. Estrategia de marca

**Posicionamiento:** {estrategia['posicionamiento']}

**Promesa ética:** {estrategia['promesa_etica']}

**Tono:** {estrategia['tono']}

**CTA principal:** {estrategia['cta_principal']}  
**CTA secundaria:** {estrategia['cta_secundaria']}

---

## 2. Público objetivo

"""
    for x in estrategia["publico_objetivo"]:
        md += f"- {x}\n"

    md += "\n---\n\n## 3. Dolores del usuario\n\n"
    for x in estrategia["dolores"]:
        md += f"- {x}\n"

    md += "\n---\n\n## 4. Valor diferencial\n\n"
    for x in estrategia["valor_diferencial"]:
        md += f"- {x}\n"

    md += "\n---\n\n## 5. Piezas premium por canal\n\n"
    for canal, data in piezas.items():
        md += f"### {canal.replace('_',' ').title()}\n"
        for k,v in data.items():
            md += f"- **{k}:**\n"
            if isinstance(v, list):
                for item in v:
                    md += f"  - {item}\n"
            else:
                md += f"  {v}\n"
        md += "\n"

    md += "---\n\n## 6. Calendario editorial de 30 días\n\n| Día | Canal | Pieza | Objetivo |\n|---|---|---|---|\n"
    for item in calendario:
        md += f"| {item['dia']} | {item['canal']} | {item['pieza']} | {item['objetivo']} |\n"

    md += "\n---\n\n## 7. Métricas recomendadas\n\n"
    for m in metricas:
        md += f"- **{m['metrica']}:** {m['como_medir']}\n"

    md += "\n---\n\n## 8. Riesgos éticos y límites\n\n"
    for r in riesgos:
        md += f"- {r}\n"

    md += f"""
---

## 9. Plan de reutilización

1. Convertir el post de LinkedIn en guion de vídeo.
2. Convertir el guion de TikTok en carrusel de Instagram.
3. Convertir el email en bloque de landing.
4. Convertir el calendario en publicaciones semanales.
5. Repetir los mejores mensajes con enfoque distinto.
6. Medir qué pieza genera más atención real.

---

## 10. Archivos reales generados

| Archivo | Enlace |
|---|---|
| Panel index | {enlaces['index']} |
| HTML | {enlaces['html']} |
| Markdown | {enlaces['markdown']} |
| TXT | {enlaces['txt']} |
| JSON | {enlaces['json']} |
| CSV calendario 30 días | {enlaces['csv']} |
| ZIP completo | {enlaces['zip']} |

---

## 11. Cierre premium

Este pack no es solo texto: es una estructura de marketing reutilizable, descargable, multicanal y ética para convertir una idea o proyecto en comunicación publicable.
"""
    return md

def _html(tema, fecha, md):
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(tema)} · Marketing Premium GENESIOS</title>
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
<span class="badge">PACK PREMIUM</span>
<h1>Contenido para redes y marketing · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)} · <strong>Fecha:</strong> {escape(fecha)}</p>
<pre>{escape(md)}</pre>
</main>
</body>
</html>"""

def _index(tema, mid, enlaces):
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
<title>{escape(tema)} · Marketing Premium GENESIOS</title>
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
<h1>Pack premium de redes y marketing · GENESIOS</h1>
<p><strong>Tema:</strong> {escape(tema)}</p>
<p>Estrategia de marca, público, dolores, valor diferencial, piezas por canal, calendario 30 días, métricas, ética y ZIP completo.</p>
<section class="grid">{links}</section>
<p class="meta">ID marketing premium: {escape(mid)}</p>
</main>
</body>
</html>"""

def generar_marketing_premium(mensaje, contenido_ia=""):
    tema = _tema(mensaje)
    fecha = datetime.now().strftime("%d/%m/%Y")
    ideas = _limpia_ia(contenido_ia)
    estrategia = _estrategia(tema, ideas)
    hashtags = _hashtags(tema)
    piezas = _piezas(tema, ideas, hashtags)
    calendario = _calendario_30(tema)
    metricas = _metricas()
    riesgos = _riesgos_eticos()

    mid = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"
    carpeta = os.path.join(BASE_STATIC_DIR, mid)
    os.makedirs(carpeta, exist_ok=True)

    enlaces = {
        "markdown": f"{BASE_STATIC_URL}/{mid}/marketing_premium.md",
        "txt": f"{BASE_STATIC_URL}/{mid}/marketing_premium.txt",
        "html": f"{BASE_STATIC_URL}/{mid}/marketing_premium.html",
        "json": f"{BASE_STATIC_URL}/{mid}/marketing_premium.json",
        "csv": f"{BASE_STATIC_URL}/{mid}/calendario_30_dias.csv",
        "index": f"{BASE_STATIC_URL}/{mid}/index.html",
        "zip": f"{BASE_STATIC_URL}/{mid}/marketing_premium_completo.zip",
    }

    md = _markdown(tema, fecha, estrategia, piezas, calendario, metricas, riesgos, enlaces)
    html = _html(tema, fecha, md)
    index = _index(tema, mid, enlaces)

    datos = {
        "id": mid,
        "tema": tema,
        "fecha": fecha,
        "modo": "NOVA&PABLO · correcto, real y verdadero",
        "tipo": "marketing_premium_profundo",
        "canales": CANALES,
        "hashtags": hashtags,
        "estrategia": estrategia,
        "piezas": piezas,
        "calendario_30_dias": calendario,
        "metricas": metricas,
        "riesgos_eticos": riesgos,
        "archivos": enlaces,
    }

    rutas = {
        "marketing_premium.md": md,
        "marketing_premium.txt": md,
        "marketing_premium.html": html,
        "marketing_premium.json": json.dumps(datos, ensure_ascii=False, indent=2),
        "index.html": index,
    }

    for nombre, contenido in rutas.items():
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    csv_path = os.path.join(carpeta, "calendario_30_dias.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dia", "canal", "pieza", "objetivo"])
        for item in calendario:
            w.writerow([item["dia"], item["canal"], item["pieza"], item["objetivo"]])

    with zipfile.ZipFile(os.path.join(carpeta, "marketing_premium_completo.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in list(rutas.keys()) + ["calendario_30_dias.csv"]:
            z.write(os.path.join(carpeta, nombre), arcname=nombre)

    return md
