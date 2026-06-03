# GENESIOS · NOVA&PABLO · GRAFICOS FASE A
# Archivo temporal de construcción segura.
# No sustituye todavía al generar_grafico.py real.

import os
import uuid
import re
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


STATIC_DIR = "/app/static/charts"
PUBLIC_PREFIX = "/static/charts"


def _asegurar_directorio():
    os.makedirs(STATIC_DIR, exist_ok=True)


def _normalizar_texto(texto: str) -> str:
    return " ".join((texto or "").strip().split())


def _extraer_numeros(texto: str):
    numeros = re.findall(r"-?\d+(?:\.\d+)?", texto or "")
    return [float(n) for n in numeros]


def _extraer_titulo(texto: str) -> str:
    m = re.search(
        r"(?:t[ií]tulo|titulo)\s*[:=]\s*(.+?)(?:$|;|\n)",
        texto or "",
        flags=re.IGNORECASE
    )
    if m:
        return m.group(1).strip(" .,:;")
    return "Gráfico generado por GENESIOS"


def _ajustar_longitud(lista, cantidad, prefijo="Dato", relleno=0.0):
    lista = list(lista or [])

    if len(lista) >= cantidad:
        return lista[:cantidad]

    if lista and isinstance(lista[0], str):
        while len(lista) < cantidad:
            lista.append(f"{prefijo} {len(lista) + 1}")
    else:
        while len(lista) < cantidad:
            lista.append(relleno)

    return lista


def _extraer_etiquetas(texto: str, cantidad: int):
    patrones = [
        r"(?:etiquetas|categor[ií]as|labels?)\s*[:=]\s*(.+?)(?:$|;|\n)",
        r"(?:edades|grupos)\s*[:=]\s*(.+?)(?:$|;|\n)",
    ]

    for patron in patrones:
        m = re.search(patron, texto or "", flags=re.IGNORECASE)
        if not m:
            continue

        bruto = m.group(1)
        bruto = bruto.replace(" y ", ", ")
        bruto = bruto.replace(" e ", ", ")

        partes = [
            p.strip(" .,:;")
            for p in bruto.split(",")
            if p.strip(" .,:;")
        ]

        if partes:
            return _ajustar_longitud(partes, cantidad, prefijo="Dato")

    return [f"Dato {i + 1}" for i in range(cantidad)]


def _detectar_tipo(texto: str) -> str:
    t = (texto or "").lower()

    if "pirámide" in t or "piramide" in t or "población" in t or "poblacion" in t:
        return "piramide_poblacion"

    if "histograma" in t:
        return "histograma"

    if "caja" in t or "bigotes" in t or "boxplot" in t:
        return "boxplot"

    if "violín" in t or "violin" in t:
        return "violin"

    if "densidad" in t:
        return "densidad"

    if "áreas apiladas" in t or "areas apiladas" in t or "stacked area" in t:
        return "areas_apiladas"

    if "área" in t or "area" in t:
        return "area"

    if "dispersión" in t or "dispersion" in t or "scatter" in t:
        return "dispersion"

    if "burbuja" in t or "burbujas" in t or "bubble" in t:
        return "burbujas"

    if "radar" in t or "araña" in t or "arana" in t:
        return "radar"

    if "anillo" in t or "donut" in t:
        return "anillo"

    if "circular" in t or "pastel" in t or "sectores" in t or "pie" in t:
        return "circular"

    if "heatmap" in t or "mapa de calor" in t:
        return "heatmap"

    if "cascada" in t or "waterfall" in t:
        return "cascada"

    if "horizontal" in t:
        return "barras_horizontales"

    if "línea" in t or "linea" in t or "líneas" in t or "lineas" in t:
        return "lineas"

    if "columna" in t or "columnas" in t:
        return "columnas"

    return "barras"


def _extraer_series_nombradas(texto: str):
    series = {}
    bloques = re.split(r"[;\n]+", texto or "")

    claves_ignoradas = {
        "titulo", "título", "etiquetas", "categorias", "categorías",
        "labels", "matriz", "grupos", "edades", "grafico", "gráfico",
        "x", "y", "z", "burbujas", "tamaños", "tamanos"
    }

    for bloque in bloques:
        if ":" not in bloque and "=" not in bloque:
            continue

        partes = re.split(r"[:=]", bloque, maxsplit=1)
        if len(partes) != 2:
            continue

        clave_original = partes[0].strip(" .,:;")
        clave = clave_original.lower()
        valor = partes[1]

        if clave in claves_ignoradas:
            continue

        nums = _extraer_numeros(valor)
        if nums:
            series[clave_original.title()] = nums

    return series


def _obtener_valores_base(prompt: str, series: dict):
    valores = _extraer_numeros(prompt)

    if valores:
        return valores

    if series:
        primera = next(iter(series.values()))
        return list(primera)

    return []


def _extraer_matriz(texto: str, valores: list[float]):
    m = re.search(r"matriz\s*[:=]\s*(.+)", texto or "", flags=re.IGNORECASE)

    if m:
        bruto = m.group(1).strip()
        filas_txt = [f.strip() for f in bruto.split(";") if f.strip()]
        matriz = []

        for fila in filas_txt:
            nums = _extraer_numeros(fila)
            if nums:
                matriz.append(nums)

        if matriz:
            ancho = max(len(f) for f in matriz)
            return [_ajustar_longitud(f, ancho, relleno=0.0) for f in matriz]

    if not valores:
        return [[1.0, 2.0], [3.0, 4.0]]

    n = len(valores)
    lado = int(math.sqrt(n))

    if lado * lado < n:
        lado += 1

    matriz = []
    idx = 0

    for _ in range(lado):
        fila = []
        for _ in range(lado):
            if idx < n:
                fila.append(valores[idx])
            else:
                fila.append(0.0)
            idx += 1
        matriz.append(fila)

    return matriz


def _pares_xy_desde_texto(texto: str, valores: list[float]):
    x_match = re.search(r"\bx\s*[:=]\s*([^\n;]+)", texto or "", flags=re.IGNORECASE)
    y_match = re.search(r"\by\s*[:=]\s*([^\n;]+)", texto or "", flags=re.IGNORECASE)
    z_match = re.search(
        r"\b(?:z|tama[nñ]os?|burbujas?)\s*[:=]\s*([^\n;]+)",
        texto or "",
        flags=re.IGNORECASE
    )

    xs = _extraer_numeros(x_match.group(1)) if x_match else []
    ys = _extraer_numeros(y_match.group(1)) if y_match else []
    zs = _extraer_numeros(z_match.group(1)) if z_match else []

    if xs and ys:
        n = min(len(xs), len(ys))
        xs = xs[:n]
        ys = ys[:n]

        if zs:
            zs = _ajustar_longitud(zs, n, relleno=200.0)

        return xs, ys, zs

    if len(valores) >= 4:
        mitad = len(valores) // 2
        xs = valores[:mitad]
        ys = valores[mitad:mitad + mitad]
        n = min(len(xs), len(ys))
        return xs[:n], ys[:n], []

    return [], [], []


def _densidad_simple(valores: list[float]):
    if not valores:
        return [0.0, 1.0], [0.0, 0.0]

    minimo = min(valores)
    maximo = max(valores)

    if minimo == maximo:
        minimo -= 1
        maximo += 1

    ancho = max((maximo - minimo) / 10.0, 0.5)

    xs = [
        minimo + (maximo - minimo) * i / 100
        for i in range(101)
    ]

    ys = []

    for x in xs:
        suma = 0.0

        for v in valores:
            u = (x - v) / ancho
            suma += math.exp(-0.5 * u * u)

        y = suma / (len(valores) * ancho * math.sqrt(2 * math.pi))
        ys.append(y)

    return xs, ys


def _extraer_series_piramide(texto: str, valores: list[float]):
    series = _extraer_series_nombradas(texto)

    hombres = []
    mujeres = []

    for clave, nums in series.items():
        k = clave.lower()

        if "hombre" in k or "mascul" in k or "varon" in k or "varón" in k:
            hombres = nums

        elif "mujer" in k or "femen" in k:
            mujeres = nums

    if hombres and mujeres:
        n = min(len(hombres), len(mujeres))
        return hombres[:n], mujeres[:n]

    if len(valores) >= 4:
        mitad = len(valores) // 2
        hombres = valores[:mitad]
        mujeres = valores[mitad:mitad + mitad]
        n = min(len(hombres), len(mujeres))
        return hombres[:n], mujeres[:n]

    return [], []


def generar_grafico(prompt: str) -> str | None:
    _asegurar_directorio()

    texto = _normalizar_texto(prompt)
    tipo = _detectar_tipo(texto)
    titulo = _extraer_titulo(texto)
    series = _extraer_series_nombradas(texto)
    valores = _obtener_valores_base(texto, series)

    if not valores and not series:
        return None

    nombre = f"grafico_{uuid.uuid4().hex}.png"
    ruta = os.path.join(STATIC_DIR, nombre)

    plt.figure(figsize=(10, 6))

    if tipo in {"barras", "columnas"}:
        vals = valores
        etiquetas = _extraer_etiquetas(texto, len(vals))
        plt.bar(etiquetas, vals)
        plt.xticks(rotation=20)
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "barras_horizontales":
        vals = valores
        etiquetas = _extraer_etiquetas(texto, len(vals))
        plt.barh(etiquetas, vals)
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "lineas":
        vals = valores
        etiquetas = _extraer_etiquetas(texto, len(vals))
        plt.plot(etiquetas, vals, marker="o")
        plt.xticks(rotation=20)
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "area":
        vals = valores
        etiquetas = _extraer_etiquetas(texto, len(vals))
        x = list(range(len(vals)))
        plt.fill_between(x, vals, alpha=0.45)
        plt.plot(x, vals, marker="o")
        plt.xticks(x, etiquetas, rotation=20)
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "areas_apiladas":
        if len(series) >= 2:
            nombres = list(series.keys())
            datos = list(series.values())
            n = max(len(v) for v in datos)
            datos = [_ajustar_longitud(v, n, relleno=0.0) for v in datos]
            etiquetas = _extraer_etiquetas(texto, n)
            x = list(range(n))
            plt.stackplot(x, *datos, labels=nombres, alpha=0.8)
            plt.xticks(x, etiquetas, rotation=20)
            plt.legend(loc="upper left")
        else:
            vals = valores
            etiquetas = _extraer_etiquetas(texto, len(vals))
            x = list(range(len(vals)))
            plt.fill_between(x, vals, alpha=0.45)
            plt.plot(x, vals, marker="o")
            plt.xticks(x, etiquetas, rotation=20)

        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "circular":
        vals = valores
        etiquetas = _extraer_etiquetas(texto, len(vals))
        plt.pie(vals, labels=etiquetas, autopct="%1.1f%%")
        plt.title(titulo)

    elif tipo == "anillo":
        vals = valores
        etiquetas = _extraer_etiquetas(texto, len(vals))
        plt.pie(
            vals,
            labels=etiquetas,
            autopct="%1.1f%%",
            wedgeprops={"width": 0.45}
        )
        plt.title(titulo)
    elif tipo == "histograma":
        vals = valores
        plt.hist(vals, bins=min(max(len(vals) // 2, 5), 15))
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "boxplot":
        if len(series) >= 2:
            datos = list(series.values())
            nombres = list(series.keys())
            plt.boxplot(datos, tick_labels=nombres)
        else:
            plt.boxplot(valores)

        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "violin":
        if len(series) >= 2:
            datos = list(series.values())
            nombres = list(series.keys())
            plt.violinplot(datos, showmeans=True, showmedians=True)
            plt.xticks(range(1, len(nombres) + 1), nombres, rotation=20)
        else:
            plt.violinplot(valores, showmeans=True, showmedians=True)

        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "densidad":
        xs, ys = _densidad_simple(valores)
        plt.plot(xs, ys)
        plt.fill_between(xs, ys, alpha=0.35)
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "dispersion":
        xs, ys, _ = _pares_xy_desde_texto(texto, valores)

        if not xs or not ys:
            plt.close()
            return None

        plt.scatter(xs, ys)
        plt.xlabel("X")
        plt.ylabel("Y")
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "burbujas":
        xs, ys, zs = _pares_xy_desde_texto(texto, valores)

        if not xs or not ys:
            plt.close()
            return None

        if not zs:
            zs = [200.0] * len(xs)

        tamanos = [max(abs(z) * 40, 60) for z in zs]
        plt.scatter(xs, ys, s=tamanos, alpha=0.5)
        plt.xlabel("X")
        plt.ylabel("Y")
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "radar":
        vals = valores
        etiquetas = _extraer_etiquetas(texto, len(vals))

        angulos = [
            n / float(len(vals)) * 2 * math.pi
            for n in range(len(vals))
        ]
        angulos += angulos[:1]
        datos = list(vals) + [vals[0]]

        plt.close()
        fig = plt.figure(figsize=(8, 8))
        ax = fig.add_subplot(111, polar=True)
        ax.plot(angulos, datos, linewidth=2)
        ax.fill(angulos, datos, alpha=0.25)
        ax.set_xticks(angulos[:-1])
        ax.set_xticklabels(etiquetas)
        ax.set_title(titulo)
        fig.savefig(ruta, bbox_inches="tight")
        plt.close(fig)
        return f"{PUBLIC_PREFIX}/{nombre}"

    elif tipo == "heatmap":
        matriz = _extraer_matriz(texto, valores)
        plt.imshow(matriz, aspect="auto")
        plt.colorbar()
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "cascada":
        vals = valores
        etiquetas = _extraer_etiquetas(texto, len(vals))

        acumulado = 0.0
        bases = []

        for v in vals:
            bases.append(acumulado if v >= 0 else acumulado + v)
            acumulado += v

        plt.bar(etiquetas, vals, bottom=bases)
        plt.xticks(rotation=20)
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "piramide_poblacion":
        hombres, mujeres = _extraer_series_piramide(texto, valores)

        if not hombres or not mujeres:
            plt.close()
            return None

        n = min(len(hombres), len(mujeres))
        hombres = hombres[:n]
        mujeres = mujeres[:n]
        etiquetas = _extraer_etiquetas(texto, n)
        y = list(range(n))

        plt.barh(y, [-abs(v) for v in hombres], label="Hombres")
        plt.barh(y, [abs(v) for v in mujeres], label="Mujeres")
        plt.yticks(y, etiquetas)
        plt.xlabel("Población")
        plt.legend()
        plt.title(titulo)
        plt.tight_layout()

    else:
        vals = valores
        etiquetas = _extraer_etiquetas(texto, len(vals))
        plt.bar(etiquetas, vals)
        plt.xticks(rotation=20)
        plt.title(titulo)
        plt.tight_layout()

    plt.savefig(ruta, bbox_inches="tight")
    plt.close()

    return f"{PUBLIC_PREFIX}/{nombre}"
