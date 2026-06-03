import json, os, re, uuid, zipfile
from datetime import datetime
from html import escape

BASE_STATIC_DIR = "/app/static/presentaciones"
BASE_STATIC_URL = "/static/presentaciones"

def _slug(t):
    t=(t or "").lower()
    for a,b in {"á":"a","é":"e","í":"i","ó":"o","ú":"u","ñ":"n"}.items(): t=t.replace(a,b)
    return re.sub(r"[^a-z0-9]+","-",t).strip("-")[:60] or "presentacion"

def _tema(m):
    m=(m or "").strip()
    for p in [
        r"presentaci[oó]n base completa\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"presentaci[oó]n completa\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"crear presentaci[oó]n\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
        r"genera una presentaci[oó]n\s*(?:sobre|de|para)?\s*[:\-]?\s*(.+)",
    ]:
        x=re.search(p,m,re.I)
        if x and x.group(1).strip(): return x.group(1).strip()
    return m or "Presentación GENESIOS"

def _limpia(txt):
    txt=(txt or "").replace("\r","").strip()
    for c in ["RESPUESTA DE GENESIOS:","RESPUESTA:"]:
        if c in txt: txt=txt.split(c)[-1]
    for c in ["ENTRADA DEL USUARIO:","INSTRUCCIÓN:","INSTRUCCION:","```","[USUARIO]","[GENESIOS]"]:
        if c in txt: txt=txt.split(c)[0]
    basura=["¡Hola! Soy GENESIOS","Me diriges a","¿Quieres saber más","no dudes en preguntar"]
    out=[]
    for l in txt.splitlines():
        l=l.strip().replace("|"," ").replace("**"," ").replace("#"," ").replace("+"," ").replace(":"," ")
        l=re.sub(r"\s+"," ",l).strip("-•* 0123456789. ")
        if l and not any(b in l for b in basura) and l not in out:
            out.append(l[:120])
    if len("\n".join(out)) < 120:
        out=["Idea central clara","Problema o necesidad","Solución propuesta","Valor diferencial","Plan de acción","Cierre y siguiente paso"]
    return out[:8]

def generar_presentacion(mensaje, contenido_ia=""):
    tema=_tema(mensaje)
    fecha=datetime.now().strftime("%d/%m/%Y")
    puntos=_limpia(contenido_ia)
    pid=f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{_slug(tema)}_{uuid.uuid4().hex[:8]}"
    carpeta=os.path.join(BASE_STATIC_DIR,pid); os.makedirs(carpeta,exist_ok=True)

    enlaces={
        "markdown":f"{BASE_STATIC_URL}/{pid}/presentacion.md",
        "txt":f"{BASE_STATIC_URL}/{pid}/presentacion.txt",
        "html":f"{BASE_STATIC_URL}/{pid}/presentacion.html",
        "diapositivas":f"{BASE_STATIC_URL}/{pid}/diapositivas.html",
        "json":f"{BASE_STATIC_URL}/{pid}/presentacion.json",
        "index":f"{BASE_STATIC_URL}/{pid}/index.html",
        "zip":f"{BASE_STATIC_URL}/{pid}/presentacion_completa.zip",
    }

    slides=[
        ("Portada", tema),
        ("Resumen ejecutivo", puntos[0]),
        ("Problema / necesidad", puntos[1] if len(puntos)>1 else "Necesidad principal"),
        ("Solución", puntos[2] if len(puntos)>2 else "Solución propuesta"),
        ("Valor diferencial", puntos[3] if len(puntos)>3 else "Valor diferencial"),
        ("Estructura", puntos[4] if len(puntos)>4 else "Estructura de trabajo"),
        ("Plan de acción", puntos[5] if len(puntos)>5 else "Próximos pasos"),
        ("Cierre", "NOVA&PABLO · correcto, real y verdadero"),
    ]

    md=f"# PRESENTACIÓN BASE COMPLETA · GENESIOS\n\n**Tema:** {tema}\n**Fecha:** {fecha}\n\n---\n"
    for i,(t,c) in enumerate(slides,1):
        md+=f"\n## Diapositiva {i} · {t}\n\n{c}\n"
    md+=f"\n---\n\n## Archivos reales generados\n\n| Archivo | Enlace |\n|---|---|\n| Panel index | {enlaces['index']} |\n| Diapositivas HTML | {enlaces['diapositivas']} |\n| HTML | {enlaces['html']} |\n| Markdown | {enlaces['markdown']} |\n| TXT | {enlaces['txt']} |\n| JSON | {enlaces['json']} |\n| ZIP completo | {enlaces['zip']} |\n"

    html="<html><head><meta charset='utf-8'><title>"+escape(tema)+" · Presentación GENESIOS</title><style>body{font-family:Arial;background:#020617;color:#f8fafc;max-width:980px;margin:auto;padding:32px}h1,h2{color:#67e8f9}pre{white-space:pre-wrap}</style></head><body><pre>"+escape(md)+"</pre></body></html>"

    deck="<html><head><meta charset='utf-8'><title>"+escape(tema)+" · Diapositivas</title><style>body{margin:0;background:#020617;color:#f8fafc;font-family:Arial}.slide{min-height:100vh;display:flex;flex-direction:column;justify-content:center;padding:70px;border-bottom:1px solid #164e63}h1{font-size:52px;color:#67e8f9}p{font-size:28px;line-height:1.4}</style></head><body>"
    for t,c in slides:
        deck+=f"<section class='slide'><h1>{escape(t)}</h1><p>{escape(c)}</p></section>"
    deck+="</body></html>"

    index="<html><head><meta charset='utf-8'><title>Presentación GENESIOS</title><style>body{font-family:Arial;background:#020617;color:white;display:flex;min-height:100vh;align-items:center;justify-content:center}.card{max-width:850px;padding:30px;border:1px solid #67e8f9;border-radius:22px}.btn{display:block;background:#67e8f9;color:#020617;padding:14px;margin:10px;border-radius:12px;text-decoration:none;font-weight:bold}</style></head><body><main class='card'><h1>Presentación base completa · GENESIOS</h1><p>"+escape(tema)+"</p>"
    for k,label in [("diapositivas","Abrir Diapositivas"),("html","Abrir HTML"),("markdown","Abrir Markdown"),("txt","Abrir TXT"),("json","Abrir JSON"),("zip","Descargar ZIP")]:
        index+=f"<a class='btn' href='{enlaces[k]}'>{label}</a>"
    index+="</main></body></html>"

    datos={"id":pid,"tema":tema,"fecha":fecha,"tipo":"presentacion_base_completa","diapositivas":[{"titulo":t,"contenido":c} for t,c in slides],"archivos":enlaces}

    rutas={
        "presentacion.md":md,
        "presentacion.txt":md,
        "presentacion.html":html,
        "diapositivas.html":deck,
        "presentacion.json":json.dumps(datos,ensure_ascii=False,indent=2),
        "index.html":index,
    }
    for n,c in rutas.items():
        open(os.path.join(carpeta,n),"w",encoding="utf-8").write(c)

    with zipfile.ZipFile(os.path.join(carpeta,"presentacion_completa.zip"),"w",zipfile.ZIP_DEFLATED) as z:
        for n in rutas: z.write(os.path.join(carpeta,n),arcname=n)

    return md
