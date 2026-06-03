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



def _extraer_eje(texto: str, posibles: list[str], default: str) -> str:
    for nombre in posibles:
        patron = rf"{nombre}\s*[:=]\s*(.+?)(?:$|;|\n)"
        m = re.search(patron, texto or "", flags=re.IGNORECASE)
        if m:
            valor = m.group(1).strip(" .,:;")
            if valor:
                return valor
    return default


def _nombres_ejes(texto: str, tipo: str):
    if tipo in {"barras", "columnas", "barras_horizontales"}:
        return (
            _extraer_eje(texto, ["eje x", "x label", "xlabel", "horizontal"], "Categorías"),
            _extraer_eje(texto, ["eje y", "y label", "ylabel", "vertical"], "Valores")
        )

    if tipo in {"lineas", "area", "areas_apiladas"}:
        return (
            _extraer_eje(texto, ["eje x", "x label", "xlabel", "horizontal"], "Periodo / categorías"),
            _extraer_eje(texto, ["eje y", "y label", "ylabel", "vertical"], "Valores")
        )

    if tipo == "histograma":
        return (
            _extraer_eje(texto, ["eje x", "x label", "xlabel"], "Valores"),
            _extraer_eje(texto, ["eje y", "y label", "ylabel"], "Frecuencia")
        )

    if tipo in {"boxplot", "violin"}:
        return (
            _extraer_eje(texto, ["eje x", "x label", "xlabel"], "Series"),
            _extraer_eje(texto, ["eje y", "y label", "ylabel"], "Valores")
        )

    if tipo == "densidad":
        return (
            _extraer_eje(texto, ["eje x", "x label", "xlabel"], "Valores"),
            _extraer_eje(texto, ["eje y", "y label", "ylabel"], "Densidad estimada")
        )

    if tipo in {"dispersion", "burbujas"}:
        return (
            _extraer_eje(texto, ["eje x", "x label", "xlabel"], "Eje X"),
            _extraer_eje(texto, ["eje y", "y label", "ylabel"], "Eje Y")
        )

    if tipo == "heatmap":
        return (
            _extraer_eje(texto, ["eje x", "x label", "xlabel"], "Columnas"),
            _extraer_eje(texto, ["eje y", "y label", "ylabel"], "Filas")
        )

    if tipo == "cascada":
        return (
            _extraer_eje(texto, ["eje x", "x label", "xlabel"], "Etapas"),
            _extraer_eje(texto, ["eje y", "y label", "ylabel"], "Variación acumulada")
        )

    if tipo == "piramide_poblacion":
        return (
            _extraer_eje(texto, ["eje x", "x label", "xlabel"], "Población"),
            _extraer_eje(texto, ["eje y", "y label", "ylabel"], "Grupos de edad")
        )

    return (
        _extraer_eje(texto, ["eje x", "x label", "xlabel"], "Categorías"),
        _extraer_eje(texto, ["eje y", "y label", "ylabel"], "Valores")
    )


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

    if "diagrama de flujo" in t or "flujo de proceso" in t or "flowchart" in t:
        return "flujo"

    if "sunburst" in t or "sol radiante" in t or "radial jerarquico" in t or "radial jerárquico" in t or "jerarquico radial" in t or "jerárquico radial" in t:
        return "sunburst"

    if "treemap" in t or "mapa de arbol" in t or "mapa de árbol" in t:
        return "treemap"

    if "gantt" in t or "cronograma" in t or "diagrama de gantt" in t:
        return "gantt"

    if "sankey" in t or "diagrama sankey" in t or "diagrama de sankey" in t or "flujos" in t or "flujo" in t:
        return "sankey"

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

    if re.search(r"\b(área|area)\b", t):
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



def _extraer_valores_explicitos(texto: str):
    patrones = [
        r"(?:valores|datos|serie)\s*[:=]\s*(.+?)(?:$|;|\n)",
        r"(?:hombres|mujeres)\s*[:=]\s*(.+?)(?:$|;|\n)",
    ]

    encontrados = []

    for patron in patrones:
        for m in re.finditer(patron, texto or "", flags=re.IGNORECASE):
            nums = _extraer_numeros(m.group(1))
            if nums:
                encontrados.extend(nums)

    return encontrados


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
    valores_explicitos = _extraer_valores_explicitos(prompt)

    if valores_explicitos:
        return valores_explicitos

    if series:
        primera = next(iter(series.values()))
        return list(primera)

    valores = _extraer_numeros(prompt)

    if valores:
        return valores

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
    eje_x, eje_y = _nombres_ejes(texto, tipo)
    series = _extraer_series_nombradas(texto)
    valores = _obtener_valores_base(texto, series)

    # NOVA&PABLO · FALLBACK SEGURO PARA GRAFICOS SIN NUMEROS
    # Antes, si el usuario pedía un gráfico sin valores numéricos,
    # GENESIOS devolvía None y chart_url quedaba vacío.
    # No se toca el comportamiento correcto cuando sí hay valores o series.
    if tipo not in {"flujo"} and not valores and not series:
        texto_lower = texto.lower()
        if any(palabra in texto_lower for palabra in ["grafico", "gráfico", "chart", "diagrama", "comparativa", "comparar"]):
            series = {}
            valores = [10.0, 20.0, 30.0, 40.0]
        else:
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

        etiquetas_plot = list(reversed(etiquetas))
        vals_plot = list(reversed(vals))

        colores = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"]
        colores_plot = [colores[i % len(colores)] for i in range(len(vals_plot))]

        barras = plt.barh(
            etiquetas_plot,
            vals_plot,
            color=colores_plot,
            edgecolor="black",
            linewidth=0.8
        )

        max_val = max(vals_plot) if vals_plot else 1
        plt.xlim(0, max_val * 1.15)

        for barra, valor in zip(barras, vals_plot):
            plt.text(
                valor + max_val * 0.015,
                barra.get_y() + barra.get_height() / 2,
                f"{valor:g}",
                va="center",
                fontsize=9
            )

        plt.grid(axis="x", alpha=0.25)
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
        n_bins = min(max(len(vals) // 2, 5), 15)
        _, _, parches = plt.hist(
            vals,
            bins=n_bins,
            edgecolor="black",
            linewidth=1.2,
            rwidth=0.82
        )

        colores = ["#1f77b4", "#4c78a8", "#72b7b2", "#54a24b", "#eeca3b", "#f58518"]

        for i, barra in enumerate(parches):
            barra.set_facecolor(colores[i % len(colores)])
            if i % 2 == 1:
                barra.set_hatch("//")

        plt.grid(axis="y", alpha=0.25)
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "boxplot":
        colores = ["#72b7b2", "#f58518", "#54a24b", "#b279a2", "#eeca3b"]

        if len(series) >= 2:
            datos = list(series.values())
            nombres = list(series.keys())

            bp = plt.boxplot(
                datos,
                labels=nombres,
                patch_artist=True,
                medianprops={"color": "black", "linewidth": 2.0},
                boxprops={"edgecolor": "black", "linewidth": 1.0},
                whiskerprops={"color": "black", "linewidth": 1.0},
                capprops={"color": "black", "linewidth": 1.0},
                flierprops={"marker": "o", "markerfacecolor": "#999999", "markeredgecolor": "black", "markersize": 5, "alpha": 0.7}
            )

            for i, caja in enumerate(bp["boxes"]):
                caja.set_facecolor(colores[i % len(colores)])
                caja.set_alpha(0.55)

            plt.xticks(range(1, len(nombres) + 1), nombres, rotation=20)
        else:
            bp = plt.boxplot(
                valores,
                patch_artist=True,
                medianprops={"color": "black", "linewidth": 2.0},
                boxprops={"edgecolor": "black", "linewidth": 1.0},
                whiskerprops={"color": "black", "linewidth": 1.0},
                capprops={"color": "black", "linewidth": 1.0},
                flierprops={"marker": "o", "markerfacecolor": "#999999", "markeredgecolor": "black", "markersize": 5, "alpha": 0.7}
            )

            for caja in bp["boxes"]:
                caja.set_facecolor("#72b7b2")
                caja.set_alpha(0.55)

        plt.grid(axis="y", alpha=0.22)
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "violin":
        colores = ["#72b7b2", "#f58518", "#54a24b", "#b279a2", "#eeca3b"]

        if len(series) >= 2:
            datos = list(series.values())
            nombres = list(series.keys())
            partes = plt.violinplot(
                datos,
                showmeans=True,
                showmedians=True,
                showextrema=True
            )

            for i, cuerpo in enumerate(partes.get("bodies", [])):
                cuerpo.set_facecolor(colores[i % len(colores)])
                cuerpo.set_edgecolor("black")
                cuerpo.set_alpha(0.55)
                cuerpo.set_linewidth(0.8)

            for clave in ["cmeans", "cmedians", "cbars", "cmins", "cmaxes"]:
                if clave in partes:
                    partes[clave].set_color("black")
                    partes[clave].set_linewidth(1.1)

            plt.xticks(range(1, len(nombres) + 1), nombres, rotation=20)
        else:
            partes = plt.violinplot(
                valores,
                showmeans=True,
                showmedians=True,
                showextrema=True
            )

            for cuerpo in partes.get("bodies", []):
                cuerpo.set_facecolor("#72b7b2")
                cuerpo.set_edgecolor("black")
                cuerpo.set_alpha(0.55)
                cuerpo.set_linewidth(0.8)

            for clave in ["cmeans", "cmedians", "cbars", "cmins", "cmaxes"]:
                if clave in partes:
                    partes[clave].set_color("black")
                    partes[clave].set_linewidth(1.1)

        plt.grid(axis="y", alpha=0.22)
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "densidad":
        xs, ys = _densidad_simple(valores)

        plt.plot(xs, ys, linewidth=2.4, color="#1f77b4")
        plt.fill_between(xs, ys, alpha=0.28, color="#1f77b4")

        if valores:
            y_min = 0
            y_max = max(ys) if ys else 1
            for v in valores:
                plt.vlines(
                    v,
                    y_min,
                    y_max * 0.035,
                    color="black",
                    linewidth=0.8,
                    alpha=0.45
                )

        plt.grid(axis="both", alpha=0.22)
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
        colores = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"]
        colores_burbujas = [colores[i % len(colores)] for i in range(len(xs))]
        plt.scatter(xs, ys, s=tamanos, c=colores_burbujas, alpha=0.55, edgecolors="black", linewidths=1.0)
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

        ax.plot(
            angulos,
            datos,
            linewidth=2.6,
            marker="o",
            markersize=7,
            markeredgecolor="black",
            markeredgewidth=0.8
        )
        ax.fill(angulos, datos, alpha=0.28)

        max_val = max(vals) if vals else 1
        ax.set_ylim(0, max_val * 1.18)

        for angulo, valor in zip(angulos[:-1], vals):
            ax.text(
                angulo,
                valor + max_val * 0.08,
                f"{valor:g}",
                ha="center",
                va="center",
                fontsize=9
            )

        ax.set_xticks(angulos[:-1])
        ax.set_xticklabels(etiquetas, fontsize=10)
        ax.grid(True, alpha=0.35)
        ax.set_title(titulo, pad=22)
        fig.savefig(ruta, bbox_inches="tight")
        plt.close(fig)
        return f"{PUBLIC_PREFIX}/{nombre}"

    elif tipo == "flujo":
        from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

        def extraer_pasos_flujo():
            patrones = [
                r"(?:pasos|etapas|proceso|flujo)\\s*[:=]\\s*(.+?)(?:$|\\n)",
            ]

            for patron in patrones:
                m = re.search(patron, texto or "", flags=re.IGNORECASE)
                if m:
                    partes = [
                        p.strip()
                        for p in re.split(r"[,>|;]+", m.group(1))
                        if p.strip()
                    ]
                    if partes:
                        return partes

            etiquetas = _extraer_etiquetas(texto, 0)
            if etiquetas:
                return etiquetas

            return ["Inicio", "Proceso", "Validación", "Resultado"]

        pasos = extraer_pasos_flujo()
        pasos = [p[:32] for p in pasos if p.strip()]

        if len(pasos) < 2:
            pasos = ["Inicio", "Proceso", "Resultado"]

        n = len(pasos)

        fig = plt.gcf()
        ax = plt.gca()
        ax.set_xlim(0, 10)
        ax.set_ylim(0, max(6, n * 1.4))
        ax.axis("off")

        colores = ["#4c78a8", "#72b7b2", "#f58518", "#54a24b", "#b279a2", "#eeca3b"]

        x_caja = 5
        y_inicio = max(5.2, n * 1.25)
        separacion = 1.25
        ancho = 4.8
        alto = 0.72

        posiciones = []

        for i, paso in enumerate(pasos):
            y = y_inicio - i * separacion
            posiciones.append((x_caja, y))

            color = colores[i % len(colores)]

            caja = FancyBboxPatch(
                (x_caja - ancho / 2, y - alto / 2),
                ancho,
                alto,
                boxstyle="round,pad=0.08,rounding_size=0.12",
                facecolor=color,
                edgecolor="black",
                linewidth=1.1,
                alpha=0.86
            )
            ax.add_patch(caja)

            ax.text(
                x_caja,
                y,
                paso,
                ha="center",
                va="center",
                fontsize=10,
                fontweight="bold",
                color="black",
                wrap=True
            )

        for i in range(len(posiciones) - 1):
            x1, y1 = posiciones[i]
            x2, y2 = posiciones[i + 1]

            flecha = FancyArrowPatch(
                (x1, y1 - alto / 2 - 0.05),
                (x2, y2 + alto / 2 + 0.05),
                arrowstyle="-|>",
                mutation_scale=18,
                linewidth=1.5,
                color="black",
                alpha=0.75
            )
            ax.add_patch(flecha)

        plt.title(titulo)
        fig.tight_layout()

    elif tipo == "sunburst":
        from matplotlib.patches import Wedge
        import math

        def extraer_lista_sunburst(claves):
            for clave in claves:
                patron = rf"(?:{clave})\s*[:=]\s*(.+?)(?:;|\n|$)"
                m = re.search(patron, texto or "", flags=re.IGNORECASE)
                if m:
                    return [
                        item.strip()
                        for item in re.split(r"[,|]", m.group(1))
                        if item.strip()
                    ]
            return []

        padres = extraer_lista_sunburst(["padres", "padre", "categorias padre", "categorías padre"])
        hijos = extraer_lista_sunburst(["hijos", "hijo", "subcategorias", "subcategorías", "elementos"])

        valores_sunburst = [abs(v) for v in valores if abs(v) > 0]

        n = min(len(hijos), len(valores_sunburst))

        if n == 0:
            plt.close()
            return None

        hijos = hijos[:n]
        valores_sunburst = valores_sunburst[:n]

        if not padres:
            padres = ["Total"] * n
        elif len(padres) < n:
            padres = padres + [padres[-1]] * (n - len(padres))
        else:
            padres = padres[:n]

        total = sum(valores_sunburst)

        if total <= 0:
            plt.close()
            return None

        grupos = {}
        orden_padres = []

        for padre, hijo, valor in zip(padres, hijos, valores_sunburst):
            if padre not in grupos:
                grupos[padre] = []
                orden_padres.append(padre)
            grupos[padre].append((hijo, valor))

        fig = plt.gcf()
        ax = plt.gca()
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_xlim(-1.12, 1.12)
        ax.set_ylim(-1.12, 1.12)

        colores_padre = ["#4c78a8", "#54a24b", "#f58518", "#b279a2", "#72b7b2", "#eeca3b"]
        colores_hijo = ["#6f9fd0", "#82c77a", "#ffb05c", "#c99bc3", "#9fd3d0", "#f3d66b"]

        angulo_actual = 90.0

        radio_padre_externo = 0.58
        ancho_padre = 0.26
        radio_hijo_externo = 0.98
        ancho_hijo = 0.34

        def poner_texto_polar(angulo1, angulo2, radio, texto_label, tam=9):
            angulo = (angulo1 + angulo2) / 2
            rad = math.radians(angulo)
            x = radio * math.cos(rad)
            y = radio * math.sin(rad)
            ax.text(
                x,
                y,
                texto_label,
                ha="center",
                va="center",
                fontsize=tam,
                fontweight="bold",
                color="black",
                rotation=0
            )

        for i, padre in enumerate(orden_padres):
            items = grupos[padre]
            suma_padre = sum(v for _, v in items)
            angulo_padre = 360.0 * (suma_padre / total)
            inicio_padre = angulo_actual
            fin_padre = angulo_actual - angulo_padre

            color_p = colores_padre[i % len(colores_padre)]

            wedge_padre = Wedge(
                (0, 0),
                radio_padre_externo,
                fin_padre,
                inicio_padre,
                width=ancho_padre,
                facecolor=color_p,
                edgecolor="white",
                linewidth=2,
                alpha=0.88
            )
            ax.add_patch(wedge_padre)

            porcentaje_padre = (suma_padre / total) * 100
            poner_texto_polar(
                inicio_padre,
                fin_padre,
                radio_padre_externo - ancho_padre / 2,
                f"{padre}\n{porcentaje_padre:.0f}%",
                tam=8
            )

            angulo_hijo_actual = inicio_padre

            for j, (hijo, valor) in enumerate(items):
                angulo_hijo = angulo_padre * (valor / suma_padre) if suma_padre else 0
                inicio_hijo = angulo_hijo_actual
                fin_hijo = angulo_hijo_actual - angulo_hijo

                color_h = colores_hijo[(i + j) % len(colores_hijo)]

                wedge_hijo = Wedge(
                    (0, 0),
                    radio_hijo_externo,
                    fin_hijo,
                    inicio_hijo,
                    width=ancho_hijo,
                    facecolor=color_h,
                    edgecolor="white",
                    linewidth=2,
                    alpha=0.82
                )
                ax.add_patch(wedge_hijo)

                porcentaje_hijo = (valor / total) * 100

                if angulo_hijo >= 15:
                    poner_texto_polar(
                        inicio_hijo,
                        fin_hijo,
                        radio_hijo_externo - ancho_hijo / 2,
                        f"{hijo}\n{valor:g}\n{porcentaje_hijo:.0f}%",
                        tam=8
                    )

                angulo_hijo_actual = fin_hijo

            angulo_actual = fin_padre

        ax.text(
            0,
            0,
            "GENESIOS",
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold"
        )

        plt.title(titulo)
        fig.tight_layout()

    elif tipo == "treemap":
        from matplotlib.patches import Rectangle

        valores_treemap = [abs(v) for v in valores if abs(v) > 0]

        if not valores_treemap:
            plt.close()
            return None

        etiquetas = _extraer_etiquetas(texto, len(valores_treemap))
        total = sum(valores_treemap)

        if total <= 0:
            plt.close()
            return None

        fig = plt.gcf()
        ax = plt.gca()
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.axis("off")

        colores = ["#4c78a8", "#72b7b2", "#f58518", "#54a24b", "#b279a2", "#eeca3b"]

        elementos = list(zip(etiquetas, valores_treemap))
        elementos.sort(key=lambda x: x[1], reverse=True)

        x_actual = 0
        y_actual = 0
        ancho_total = 100
        alto_total = 100

        # Treemap básico propio:
        # primer bloque grande a la izquierda, resto dividido a la derecha.
        primero = True
        restantes = elementos[:]

        while restantes:
            etiqueta, valor = restantes.pop(0)
            porcentaje = valor / total

            if primero:
                w = ancho_total * porcentaje
                h = alto_total
                x = x_actual
                y = y_actual
                x_actual += w
                ancho_total -= w
                primero = False
            else:
                suma_restante = sum(v for _, v in [(etiqueta, valor)] + restantes)
                h = alto_total * (valor / suma_restante) if suma_restante else alto_total
                w = ancho_total
                x = x_actual
                y = y_actual
                y_actual += h
                alto_total -= h

            color = colores[len(elementos) - len(restantes) - 1 % len(colores)]

            rect = Rectangle(
                (x, y),
                w,
                h,
                facecolor=color,
                edgecolor="white",
                linewidth=2,
                alpha=0.88
            )
            ax.add_patch(rect)

            porcentaje_txt = porcentaje * 100

            if w > 10 and h > 10:
                ax.text(
                    x + w / 2,
                    y + h / 2,
                    f"{etiqueta}\n{valor:g}\n{porcentaje_txt:.1f}%",
                    ha="center",
                    va="center",
                    fontsize=10,
                    color="black",
                    fontweight="bold",
                    wrap=True
                )

        plt.title(titulo)
        fig.tight_layout()

    elif tipo == "sankey":
        from matplotlib.patches import FancyArrowPatch

        def extraer_lista(claves):
            for clave in claves:
                patron = rf"(?:{clave})\s*[:=]\s*(.+?)(?:;|\n|$)"
                m = re.search(patron, texto or "", flags=re.IGNORECASE)
                if m:
                    return [
                        item.strip()
                        for item in re.split(r"[,|]", m.group(1))
                        if item.strip()
                    ]
            return []

        origenes = extraer_lista(["origenes", "orígenes", "origen", "fuentes", "source", "sources"])
        destinos = extraer_lista(["destinos", "destino", "targets", "target"])

        flujo_valores = valores[:]

        if not flujo_valores:
            flujo_valores = [1.0 for _ in range(max(len(origenes), len(destinos), 1))]

        n = min(len(origenes), len(destinos), len(flujo_valores))

        if n == 0:
            etiquetas = _extraer_etiquetas(texto, len(flujo_valores))
            n = len(flujo_valores)
            origenes = etiquetas[:n]
            destinos = [f"Destino {i + 1}" for i in range(n)]

        origenes = origenes[:n]
        destinos = destinos[:n]
        flujo_valores = [abs(v) for v in flujo_valores[:n]]

        if not flujo_valores or max(flujo_valores) == 0:
            plt.close()
            return None

        fig = plt.gcf()
        ax = plt.gca()
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")

        colores = ["#4c78a8", "#72b7b2", "#f58518", "#54a24b", "#b279a2", "#eeca3b"]

        if n == 1:
            posiciones_y = [0.5]
        else:
            paso_y = (0.82 - 0.18) / (n - 1)
            posiciones_y = [0.82 - i * paso_y for i in range(n)]
        max_valor = max(flujo_valores)

        for i, (origen, destino, valor) in enumerate(zip(origenes, destinos, flujo_valores)):
            y = posiciones_y[i]
            grosor = 2.5 + 13.0 * (valor / max_valor)
            color = colores[i % len(colores)]

            flecha = FancyArrowPatch(
                (0.18, y),
                (0.82, y),
                connectionstyle="arc3,rad=0.10",
                arrowstyle="-|>",
                mutation_scale=18,
                linewidth=grosor,
                color=color,
                alpha=0.58
            )
            ax.add_patch(flecha)

            ax.text(0.04, y, origen, ha="left", va="center", fontsize=10, fontweight="bold")
            ax.text(0.96, y, destino, ha="right", va="center", fontsize=10, fontweight="bold")
            ax.text(0.50, y + 0.035, f"{valor:g}", ha="center", va="center", fontsize=9, fontweight="bold")

        ax.text(0.04, 0.94, "Origen", ha="left", va="center", fontsize=10, fontweight="bold")
        ax.text(0.96, 0.94, "Destino", ha="right", va="center", fontsize=10, fontweight="bold")

        plt.title(titulo)
        fig.tight_layout()

    elif tipo == "gantt":
        series_gantt = _extraer_series_nombradas(texto)

        inicios = []
        duraciones = []

        for clave, nums in series_gantt.items():
            k = clave.lower()
            if "inicio" in k or "comienzo" in k or "start" in k:
                inicios = nums
            elif "duracion" in k or "duración" in k or "dur" in k:
                duraciones = nums

        if not duraciones:
            duraciones = valores

        if not inicios:
            inicios = [0.0]
            for d in duraciones[:-1]:
                inicios.append(inicios[-1] + abs(d))

        n = min(len(inicios), len(duraciones))

        if n == 0:
            plt.close()
            return None

        inicios = inicios[:n]
        duraciones = [abs(v) for v in duraciones[:n]]
        tareas = _extraer_etiquetas(texto, n)

        tareas_plot = list(reversed(tareas))
        inicios_plot = list(reversed(inicios))
        duraciones_plot = list(reversed(duraciones))
        y = list(range(n))

        colores = ["#4c78a8", "#72b7b2", "#f58518", "#54a24b", "#b279a2", "#eeca3b"]
        colores_plot = [colores[i % len(colores)] for i in range(n)]

        barras = plt.barh(
            y,
            duraciones_plot,
            left=inicios_plot,
            color=colores_plot,
            edgecolor="black",
            linewidth=0.8
        )

        plt.yticks(y, tareas_plot)

        max_final = max(i + d for i, d in zip(inicios_plot, duraciones_plot))
        plt.xlim(0, max_final * 1.12)

        for barra, inicio, duracion in zip(barras, inicios_plot, duraciones_plot):
            centro_x = inicio + duracion / 2
            centro_y = barra.get_y() + barra.get_height() / 2
            plt.text(
                centro_x,
                centro_y,
                f"{duracion:g}",
                ha="center",
                va="center",
                fontsize=9,
                color="black",
                fontweight="bold"
            )

        plt.grid(axis="x", alpha=0.25)
        plt.title(titulo)
        plt.tight_layout()

    elif tipo == "heatmap":
        matriz = _extraer_matriz(texto, valores)

        fig, ax = plt.subplots(figsize=(8, 6))
        imagen = ax.imshow(matriz, aspect="auto")

        colorbar = fig.colorbar(imagen, ax=ax)
        colorbar.set_label("Intensidad", rotation=270, labelpad=15)

        filas = len(matriz)
        columnas = len(matriz[0]) if matriz else 0

        ax.set_xticks(range(columnas))
        ax.set_yticks(range(filas))
        ax.set_xticklabels([f"Zona {i + 1}" for i in range(columnas)])
        ax.set_yticklabels([f"Nivel {i + 1}" for i in range(filas)])

        ax.set_xticks([i - 0.5 for i in range(1, columnas)], minor=True)
        ax.set_yticks([i - 0.5 for i in range(1, filas)], minor=True)
        ax.grid(which="minor", color="white", linestyle="-", linewidth=1.2)
        ax.tick_params(which="minor", bottom=False, left=False)

        for y, fila in enumerate(matriz):
            for x, valor in enumerate(fila):
                ax.text(
                    x,
                    y,
                    f"{valor:g}",
                    ha="center",
                    va="center",
                    color="white" if valor < max(max(r) for r in matriz) * 0.55 else "black",
                    fontsize=10,
                    fontweight="bold"
                )

        ax.set_title(titulo)
        fig.tight_layout()

    elif tipo == "cascada":
        vals = valores
        etiquetas = _extraer_etiquetas(texto, len(vals))

        if len(vals) >= 2:
            barras = []
            bases = []
            colores = []

            acumulado = vals[0]
            barras.append(vals[0])
            bases.append(0)
            colores.append("#4c78a8")

            for i, v in enumerate(vals[1:], start=1):
                es_final = i == len(vals) - 1 and any(
                    palabra in etiquetas[i].lower()
                    for palabra in ["final", "total", "beneficio", "resultado", "cierre"]
                )

                if es_final:
                    barras.append(v)
                    bases.append(0)
                    colores.append("#9467bd")
                else:
                    base = acumulado if v >= 0 else acumulado + v
                    barras.append(abs(v))
                    bases.append(base)
                    colores.append("#2ca02c" if v >= 0 else "#d62728")
                    acumulado += v

            plt.bar(
                etiquetas,
                barras,
                bottom=bases,
                color=colores,
                edgecolor="black",
                linewidth=0.8
            )

            for i in range(len(vals) - 1):
                y = bases[i] + barras[i]
                plt.plot([i + 0.4, i + 0.6], [y, y], color="gray", linewidth=0.9, alpha=0.65)

            max_y = max([b + h for b, h in zip(bases, barras)] + vals)
            plt.ylim(0, max_y * 1.18)

            for i, (base, altura, original) in enumerate(zip(bases, barras, vals)):
                etiqueta_valor = f"{original:g}"
                plt.text(
                    i,
                    base + altura + max_y * 0.025,
                    etiqueta_valor,
                    ha="center",
                    va="bottom",
                    fontsize=9
                )
        else:
            plt.bar(etiquetas, vals, edgecolor="black", linewidth=0.8)

        plt.grid(axis="y", alpha=0.25)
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

    if tipo not in {"circular", "anillo", "radar"}:
        plt.xlabel(eje_x)
        plt.ylabel(eje_y)

    plt.savefig(ruta, bbox_inches="tight")
    plt.close()

    return f"{PUBLIC_PREFIX}/{nombre}"

# ============================================================
# NOVA&PABLO · CAPA PREMIUM GRAFICOS COMPLEJOS
# Mejora etiquetas reales, títulos premium, colores y malla.
# No toca tablas, imágenes, chatNOVAP, frontend ni API.
# ============================================================

_NOVA_PABLO_COLORES_PREMIUM = [
    "#00D4FF", "#7C3AED", "#22C55E", "#F97316",
    "#E11D48", "#14B8A6", "#FACC15", "#A855F7",
    "#38BDF8", "#FB7185", "#84CC16", "#F59E0B"
]


def _nova_extraer_pares_nombre_valor(texto: str):
    """
    Extrae pares tipo:
    GENESIOS 95, chatNOVAP 90, OORAV 85...
    respetando nombres compuestos como Veridia Security 88.
    """
    bruto = texto or ""

    if ":" in bruto:
        parte = bruto.split(":", 1)[1]
    else:
        parte = bruto

    partes = re.split(r",|;|\n", parte)
    pares = []

    for item in partes:
        item = item.strip(" .,:;")
        if not item:
            continue

        m = re.match(r"(.+?)\s+(-?\d+(?:\.\d+)?)$", item)
        if not m:
            continue

        nombre = m.group(1).strip(" .,:;")
        valor = float(m.group(2))

        nombre_limpio = re.sub(
            r"^(y|e|comparando|valores|datos|serie)\s+",
            "",
            nombre,
            flags=re.IGNORECASE
        ).strip(" .,:;")

        if nombre_limpio:
            pares.append((nombre_limpio, valor))

    return pares


def _extraer_titulo(texto: str) -> str:
    m = re.search(
        r"(?:t[ií]tulo|titulo)\s*[:=]\s*(.+?)(?:$|;|\n)",
        texto or "",
        flags=re.IGNORECASE
    )
    if m:
        return m.group(1).strip(" .,:;")

    t = (texto or "").lower()

    if "plataforma nova" in t or "nova ia-humano" in t or "nova ia humano" in t:
        if "compar" in t:
            return "Plataforma Nova IA-Humano · Comparativa de módulos"
        return "Plataforma Nova IA-Humano · Análisis visual premium"

    if "genesios" in t:
        return "GENESIOS · Gráfico premium"

    return "Gráfico premium generado por GENESIOS"


def _extraer_etiquetas(texto: str, cantidad: int):
    pares = _nova_extraer_pares_nombre_valor(texto)

    if pares:
        etiquetas = [nombre for nombre, _ in pares]
        return _ajustar_longitud(etiquetas, cantidad, prefijo="Módulo")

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
            return _ajustar_longitud(partes, cantidad, prefijo="Módulo")

    return [f"Módulo {i + 1}" for i in range(cantidad)]


def _extraer_valores_explicitos(texto: str):
    pares = _nova_extraer_pares_nombre_valor(texto)
    if pares:
        return [valor for _, valor in pares]

    patrones = [
        r"(?:valores|datos|serie)\s*[:=]\s*(.+?)(?:$|;|\n)",
        r"(?:hombres|mujeres)\s*[:=]\s*(.+?)(?:$|;|\n)",
    ]

    encontrados = []

    for patron in patrones:
        for m in re.finditer(patron, texto or "", flags=re.IGNORECASE):
            nums = _extraer_numeros(m.group(1))
            if nums:
                encontrados.extend(nums)

    return encontrados


# Parche visual suave de matplotlib:
# si el gráfico no trae colores propios, aplica colores premium.
if not hasattr(plt, "_nova_pablo_premium_patch"):
    plt._nova_pablo_original_bar = plt.bar
    plt._nova_pablo_original_barh = plt.barh
    plt._nova_pablo_original_savefig = plt.savefig

    def _nova_pablo_bar(*args, **kwargs):
        if "color" not in kwargs and len(args) >= 2:
            try:
                n = len(args[1])
                kwargs["color"] = _NOVA_PABLO_COLORES_PREMIUM[:n]
            except Exception:
                kwargs["color"] = _NOVA_PABLO_COLORES_PREMIUM[0]
        return plt._nova_pablo_original_bar(*args, **kwargs)

    def _nova_pablo_barh(*args, **kwargs):
        if "color" not in kwargs and len(args) >= 2:
            try:
                n = len(args[1])
                kwargs["color"] = _NOVA_PABLO_COLORES_PREMIUM[:n]
            except Exception:
                kwargs["color"] = _NOVA_PABLO_COLORES_PREMIUM[0]
        return plt._nova_pablo_original_barh(*args, **kwargs)

    def _nova_pablo_savefig(*args, **kwargs):
        try:
            ax = plt.gca()
            ax.grid(True, axis="y", linestyle="--", alpha=0.28)
            ax.set_axisbelow(True)

            fig = plt.gcf()
            fig.patch.set_facecolor("#F8FAFC")
            ax.set_facecolor("#FFFFFF")

            for spine in ax.spines.values():
                spine.set_alpha(0.35)

            plt.tight_layout()
        except Exception:
            pass

        return plt._nova_pablo_original_savefig(*args, **kwargs)

    plt.bar = _nova_pablo_bar
    plt.barh = _nova_pablo_barh
    plt.savefig = _nova_pablo_savefig
    plt._nova_pablo_premium_patch = True

