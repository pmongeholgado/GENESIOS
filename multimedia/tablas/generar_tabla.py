import re
from typing import List, Dict


def _normalizar_texto(texto: str) -> str:
    return " ".join((texto or "").strip().split())


def _extraer_numero_patron(texto: str, patron: str, default: int) -> int:
    m = re.search(patron, texto, flags=re.IGNORECASE)
    if not m:
        return default

    try:
        valor = int(m.group(1))
        return max(1, min(valor, 20))
    except ValueError:
        return default


def _extraer_columnas_pedidas(texto: str, num_columnas: int) -> List[str]:
    """
    Solo usa columnas indicadas por el usuario si las escribe de forma clara.
    Si no, NO devuelve Columna 1 / Columna 2.
    """
    patrones = [
        r"con\s+columnas?\s+(.+)",
        r"columnas?\s*:\s*(.+)",
        r"campos?\s*:\s*(.+)",
    ]

    for patron in patrones:
        m = re.search(patron, texto, flags=re.IGNORECASE)
        if not m:
            continue

        bruto = m.group(1)
        bruto = bruto.split(".")[0]
        bruto = bruto.replace(" y ", ", ")
        bruto = bruto.replace(" e ", ", ")
        partes = [p.strip(" .,:;") for p in bruto.split(",") if p.strip(" .,:;")]

        partes_limpias = []
        for parte in partes:
            if parte and not parte.lower().startswith("sobre "):
                partes_limpias.append(parte[:40])

        if len(partes_limpias) >= num_columnas:
            return [p[:1].upper() + p[1:] for p in partes_limpias[:num_columnas]]

    return []


def _detectar_tema(texto: str) -> str:
    t = texto.lower()

    if (
        "plataforma nova" in t
        or "nova ia-humano" in t
        or "nova ia humano" in t
        or "ia-humano" in t
        or "ia humano" in t
    ):
        return "plataforma_nova"

    if "genesios" in t:
        return "genesios"

    if "chatnovap" in t or "chat novap" in t:
        return "chatnovap"

    if "presentacion" in t or "presentación" in t or "diapositiva" in t:
        return "presentaciones"

    if "seguridad" in t or "ciberseguridad" in t or "auditor" in t or "vulnerabilidad" in t:
        return "seguridad"

    if "base de datos" in t or "bases de datos" in t or "database" in t:
        return "bases_datos"

    if "empresa" in t and ("tecnologica" in t or "tecnológica" in t):
        return "empresas_tecnologicas"

    if "ia" in t or "inteligencia artificial" in t or "modelo" in t:
        return "ia"

    if "funcion" in t or "función" in t or "funcionalidad" in t:
        return "funciones"

    return "general"


def _columnas_por_tema(tema: str, num_columnas: int) -> List[str]:
    mapas = {
        "plataforma_nova": ["Área", "Función", "Utilidad", "Estado"],
        "genesios": ["Área", "Qué hace", "Valor para el usuario", "Estado"],
        "chatnovap": ["Módulo", "Función", "Resultado esperado", "Estado"],
        "presentaciones": ["Parte", "Contenido", "Objetivo", "Resultado"],
        "seguridad": ["Elemento", "Riesgo observado", "Acción recomendada", "Resultado"],
        "bases_datos": ["Tipo", "Uso principal", "Ejemplo", "Ventaja"],
        "empresas_tecnologicas": ["Nombre", "País", "Sector", "Ventaja"],
        "ia": ["Capacidad", "Descripción", "Uso práctico", "Beneficio"],
        "funciones": ["Función", "Descripción", "Uso", "Resultado"],
        "general": ["Elemento", "Descripción", "Utilidad", "Resultado"],
    }

    base = mapas.get(tema, mapas["general"])

    if num_columnas <= len(base):
        return base[:num_columnas]

    extras = ["Detalle", "Ejemplo", "Estado", "Observación", "Siguiente paso", "Prioridad"]
    columnas = base[:]

    for extra in extras:
        if len(columnas) >= num_columnas:
            break
        columnas.append(extra)

    return columnas[:num_columnas]


def _filas_base_por_tema(tema: str) -> List[Dict[str, str]]:
    if tema == "plataforma_nova":
        return [
            {
                "Área": "Ecosistema IA-Humano",
                "Función": "Unifica proyectos, herramientas y experiencias creadas dentro de Plataforma Nova.",
                "Utilidad": "Permite presentar el conjunto como una arquitectura común y no como piezas sueltas.",
                "Estado": "Activo y en revisión premium",
                "Resultado": "Ecosistema organizado",
                "Detalle": "Conecta identidad, programas y recursos bajo una misma raíz."
            },
            {
                "Área": "GENESIOS",
                "Función": "Actúa como núcleo generativo modular de recursos.",
                "Utilidad": "Crea textos, tablas, gráficos, imágenes premium, documentos, paquetes y paneles descargables.",
                "Estado": "Operativo y validado por módulos",
                "Resultado": "Motor proveedor de recursos",
                "Detalle": "Facilita materiales a usuario y chatNOVAP."
            },
            {
                "Área": "chatNOVAP",
                "Función": "Sirve como interfaz conversacional para pedir y recibir recursos.",
                "Utilidad": "Hace que el usuario pueda solicitar contenido de forma natural.",
                "Estado": "Conectado al flujo GENESIOS",
                "Resultado": "Puente de conversación",
                "Detalle": "Muestra respuestas, imágenes, gráficos y recursos premium."
            },
            {
                "Área": "Columna Vertebral Nova",
                "Función": "Organiza el intercambio entre NOVA&PABLO, GE&PA y CLAUDE&PABLO.",
                "Utilidad": "Da estructura raíz al ecosistema completo.",
                "Estado": "Creada y pendiente de evolución suprema",
                "Resultado": "Base común de intercambio",
                "Detalle": "No sustituye programas; los conecta y ordena."
            },
            {
                "Área": "Recursos Premium",
                "Función": "Entrega archivos reutilizables como HTML, JSON, CSV, Markdown, TXT y ZIP.",
                "Utilidad": "Permite descargar, revisar, compartir y reutilizar resultados.",
                "Estado": "Activo en módulos premium",
                "Resultado": "Material profesional descargable",
                "Detalle": "Cada recurso puede tener panel e ID propio."
            },
        ]

    if tema == "genesios":
        return [
            {
                "Área": "Texto",
                "Qué hace": "Responde solicitudes escritas del usuario de forma ordenada.",
                "Valor para el usuario": "Permite crear explicaciones, ideas y contenido útil.",
                "Estado": "Activo para prueba real",
                "Detalle": "Debe responder según lo pedido, no con texto genérico.",
                "Ejemplo": "Explicación breve de GENESIOS",
                "Resultado": "Respuesta escrita útil",
            },
            {
                "Área": "Tablas",
                "Qué hace": "Organiza información en filas y columnas con contenido relacionado.",
                "Valor para el usuario": "Facilita comparar, copiar y descargar datos.",
                "Estado": "Corrigiendo contenido real",
                "Detalle": "No debe generar Columna 1 ni datos de plantilla.",
                "Ejemplo": "Tabla de funciones de GENESIOS",
                "Resultado": "Tabla útil y legible",
            },
            {
                "Área": "Imágenes",
                "Qué hace": "Prepara o muestra contenido visual según una petición.",
                "Valor para el usuario": "Ayuda a convertir una idea en recurso gráfico.",
                "Estado": "Pendiente de validación visual",
                "Detalle": "Debe comprobarse con una petición real.",
                "Ejemplo": "Imagen futurista de GENESIOS",
                "Resultado": "Imagen visible o recurso descargable",
            },
            {
                "Área": "Gráficos",
                "Qué hace": "Representa datos o comparativas en formato visual.",
                "Valor para el usuario": "Hace más clara la lectura de información.",
                "Estado": "Pendiente de validación funcional",
                "Detalle": "Debe mostrar gráfico real, no solo una frase.",
                "Ejemplo": "Gráfico de uso por módulos",
                "Resultado": "Gráfico visible",
            },
            {
                "Área": "Descargas",
                "Qué hace": "Permite guardar los resultados generados.",
                "Valor para el usuario": "Conserva el trabajo creado en la sesión.",
                "Estado": "Debe probarse después de la generación",
                "Detalle": "La descarga debe contener el resultado correcto.",
                "Ejemplo": "Descargar tabla generada",
                "Resultado": "Archivo útil descargado",
            },
        ]

    if tema == "bases_datos":
        return [
            {"Tipo": "Relacional", "Uso principal": "Datos estructurados", "Ejemplo": "PostgreSQL / MySQL", "Ventaja": "Consultas SQL sólidas"},
            {"Tipo": "Documental", "Uso principal": "Documentos flexibles", "Ejemplo": "MongoDB", "Ventaja": "Estructura adaptable"},
            {"Tipo": "Clave-valor", "Uso principal": "Acceso rápido por clave", "Ejemplo": "Redis", "Ventaja": "Muy baja latencia"},
            {"Tipo": "Grafos", "Uso principal": "Relaciones entre entidades", "Ejemplo": "Neo4j", "Ventaja": "Conexiones complejas"},
            {"Tipo": "Columnar", "Uso principal": "Analítica masiva", "Ejemplo": "BigQuery / Cassandra", "Ventaja": "Lectura eficiente por columnas"},
        ]

    if tema == "empresas_tecnologicas":
        return [
            {"Nombre": "Amazon", "País": "EE.UU.", "Sector": "Tecnología y cloud", "Ventaja": "Escalabilidad global"},
            {"Nombre": "Google", "País": "EE.UU.", "Sector": "Búsqueda, IA y cloud", "Ventaja": "Procesamiento de información"},
            {"Nombre": "Microsoft", "País": "EE.UU.", "Sector": "Software y cloud", "Ventaja": "Integración empresarial"},
            {"Nombre": "Apple", "País": "EE.UU.", "Sector": "Hardware y servicios", "Ventaja": "Diseño y ecosistema"},
            {"Nombre": "Samsung", "País": "Corea del Sur", "Sector": "Electrónica", "Ventaja": "Fabricación y diversificación"},
        ]

    if tema == "seguridad":
        return [
            {"Elemento": "HTTPS", "Riesgo observado": "Conexión insegura si falta cifrado", "Acción recomendada": "Validar certificado TLS", "Resultado": "Comunicación protegida"},
            {"Elemento": "Cabeceras", "Riesgo observado": "Protección web incompleta", "Acción recomendada": "Revisar headers de seguridad", "Resultado": "Menor exposición"},
            {"Elemento": "CORS", "Riesgo observado": "Acceso externo no controlado", "Acción recomendada": "Limitar orígenes permitidos", "Resultado": "API más controlada"},
            {"Elemento": "Logs", "Riesgo observado": "Falta de trazabilidad", "Acción recomendada": "Registrar errores importantes", "Resultado": "Mejor diagnóstico"},
            {"Elemento": "Backups", "Riesgo observado": "Pérdida de datos", "Acción recomendada": "Mantener copias verificadas", "Resultado": "Recuperación posible"},
        ]

    if tema == "presentaciones":
        return [
            {"Parte": "Idea inicial", "Contenido": "Tema que quiere presentar el usuario", "Objetivo": "Definir dirección", "Resultado": "Base clara"},
            {"Parte": "Estructura", "Contenido": "Orden de diapositivas", "Objetivo": "Organizar el mensaje", "Resultado": "Presentación coherente"},
            {"Parte": "Diseño", "Contenido": "Estilo visual y jerarquía", "Objetivo": "Mejorar lectura", "Resultado": "Aspecto profesional"},
            {"Parte": "Texto", "Contenido": "Mensajes breves y directos", "Objetivo": "Explicar sin saturar", "Resultado": "Diapositivas limpias"},
            {"Parte": "Cierre", "Contenido": "Conclusión y llamada final", "Objetivo": "Rematar la presentación", "Resultado": "Final claro"},
        ]

    if tema == "ia":
        return [
            {"Capacidad": "Comprensión", "Descripción": "Interpreta la petición escrita", "Uso práctico": "Responder preguntas", "Beneficio": "Ahorra tiempo"},
            {"Capacidad": "Generación", "Descripción": "Crea contenido nuevo", "Uso práctico": "Textos, tablas o ideas", "Beneficio": "Aumenta productividad"},
            {"Capacidad": "Clasificación", "Descripción": "Ordena información por tipos", "Uso práctico": "Listas y análisis", "Beneficio": "Claridad"},
            {"Capacidad": "Síntesis", "Descripción": "Resume contenido amplio", "Uso práctico": "Documentos y explicaciones", "Beneficio": "Lectura rápida"},
            {"Capacidad": "Asistencia", "Descripción": "Guía paso a paso", "Uso práctico": "Trabajo técnico", "Beneficio": "Menos errores"},
        ]

    return [
        {"Elemento": "Objetivo", "Descripción": "Define lo que el usuario quiere conseguir.", "Utilidad": "Evita respuestas genéricas.", "Resultado": "Trabajo enfocado"},
        {"Elemento": "Contenido", "Descripción": "Aporta información relacionada con la petición.", "Utilidad": "Hace útil la tabla.", "Resultado": "Datos aprovechables"},
        {"Elemento": "Estructura", "Descripción": "Ordena los datos en columnas claras.", "Utilidad": "Mejora la lectura.", "Resultado": "Tabla comprensible"},
        {"Elemento": "Acción", "Descripción": "Indica qué puede hacer el usuario después.", "Utilidad": "Convierte la tabla en herramienta.", "Resultado": "Siguiente paso claro"},
        {"Elemento": "Validación", "Descripción": "Permite comprobar si el resultado sirve.", "Utilidad": "Evita cerrar algo falso.", "Resultado": "Revisión real"},
    ]


def _valor_para_columna(fila: Dict[str, str], columna: str, indice: int, tema: str) -> str:
    if columna in fila:
        return fila[columna]

    clave = columna.lower().strip()

    equivalencias = {
        "area": ["Área", "Elemento", "Módulo", "Parte", "Tipo", "Capacidad"],
        "área": ["Área", "Elemento", "Módulo", "Parte", "Tipo", "Capacidad"],
        "nombre": ["Nombre", "Elemento", "Área", "Función", "Parte", "Tipo", "Capacidad"],
        "descripcion": ["Descripción", "Qué hace", "Contenido"],
        "descripción": ["Descripción", "Qué hace", "Contenido"],
        "funcion": ["Función", "Qué hace", "Uso principal", "Uso práctico"],
        "función": ["Función", "Qué hace", "Uso principal", "Uso práctico"],
        "beneficio": ["Beneficio", "Valor para el usuario", "Ventaja", "Utilidad"],
        "utilidad": ["Utilidad", "Valor para el usuario", "Beneficio", "Ventaja"],
        "estado": ["Estado", "Resultado"],
        "ejemplo": ["Ejemplo"],
        "resultado": ["Resultado"],
        "uso": ["Uso principal", "Uso práctico", "Utilidad"],
    }

    for destino, posibles in equivalencias.items():
        if clave == destino:
            for posible in posibles:
                if posible in fila:
                    return fila[posible]

    if "estado" in clave and "Estado" in fila:
        return fila["Estado"]

    if "beneficio" in clave or "valor" in clave:
        return fila.get("Beneficio") or fila.get("Valor para el usuario") or fila.get("Ventaja") or "Aporta utilidad práctica."

    if "resultado" in clave:
        return fila.get("Resultado") or "Resultado útil para el usuario."

    if "ejemplo" in clave:
        return fila.get("Ejemplo") or f"Ejemplo aplicado {indice + 1}"

    return f"{columna}: información relacionada con {tema.replace('_', ' ')}"


def generar_tabla(prompt: str) -> str:
    texto = _normalizar_texto(prompt)

    num_columnas = _extraer_numero_patron(texto, r"(\d+)\s+columnas?", 4)
    num_filas = _extraer_numero_patron(texto, r"(\d+)\s+filas?", 5)

    tema = _detectar_tema(texto)

    columnas = _extraer_columnas_pedidas(texto, num_columnas)
    if not columnas:
        columnas = _columnas_por_tema(tema, num_columnas)

    filas_base = _filas_base_por_tema(tema)

    filas = []
    for i in range(num_filas):
        base = filas_base[i % len(filas_base)]
        filas.append([_valor_para_columna(base, col, i, tema) for col in columnas])

    cabecera = "| " + " | ".join(columnas) + " |"
    separador = "| " + " | ".join(["---"] * len(columnas)) + " |"
    cuerpo = ["| " + " | ".join(fila) + " |" for fila in filas]

    return "\n".join([cabecera, separador, *cuerpo]).strip()
