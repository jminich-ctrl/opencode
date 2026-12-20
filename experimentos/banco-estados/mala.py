"""Módulo de vistas para la aplicación de clasificados.

Este módulo contiene la función ``pagina_avisos`` que genera el HTML
para la página que muestra la lista de avisos y el formulario de
creación.  La función se implementa siguiendo el contrato especificado
en ``tareas/T06a-vistas-catalogo.md``.

El código está escrito de forma sencilla y mantiene la misma
convención de estilo que el resto del proyecto.
"""

from html import escape


def _formatear_precio(centavos: int) -> str:
    """Formatea un precio en centavos a formato de pesos argentinos.

    Ejemplos:
        1500050 -> "$ 15.000,50"
        0       -> "$ 0,00"
        12345   -> "$ 123,45"
    """
    pesos_entero = centavos // 100
    centavos_rest = centavos % 100
    miles = f"{pesos_entero:,}".replace(",", ".")
    return f"$ {miles},{centavos_rest:02d}"


__all__ = ["pagina_avisos", "pagina_ficha"]


def pagina_avisos(avisos: list[dict], error: str = "", q: str = "", categoria: str = "", valores: dict | None = None) -> str:
    """Devuelve una página HTML completa con la lista de avisos y el formulario.

    Parameters
    ----------
    avisos: list[dict]
        Lista de avisos, cada uno con las claves ``id``, ``titulo``,
        ``descripcion``, ``precio_centavos`` y opcionalmente ``categoria``
        y ``foto_url``.
    error: str, optional
        Mensaje de error a mostrar antes del formulario.  Se escapa
        antes de insertarlo en el HTML.
    q: str, optional
        Parámetro de búsqueda.
    categoria: str, optional
        Parámetro de categoría.
    valores: dict, optional
        Diccionario con valores para rellenar el formulario (titulo,
        descripcion, precio_centavos, categoria, foto_url).

    Returns
    -------
    str
        Documento HTML completo en español.
    """

    # --- Preparar parámetros del formulario de búsqueda ---
    q_valor = q if q else ""
    # "todas" (value='') está selected cuando categoria está vacío
    todas_selected = " selected" if categoria == "" else ""

    # --- Cabecera HTML ---
    html_parts = [
        "<!doctype html>",
        "<html lang=\"es\">",
        "<head>",
        "  <meta charset=\"utf-8\">",
        '  <meta name="viewport" content="width=device-width, initial-scale=1">',
        "  <title>Clasificados</title>",
        "  <style>",
        "    body { font-family: sans-serif; max-width: 800px; margin: 20px auto; }",
        "    article { border: 1px solid #ddd; padding: 10px; margin-bottom: 10px; }",
        "    img { max-width: 100%; height: auto; margin-bottom: 10px; }",
        "    .error { color: red; margin-bottom: 10px; font-weight: bold; }",
        "    form { max-width: 600px; }",
        "    label { display: block; margin-top: 10px; }",
        "    input, textarea, select { width: 100%; padding: 5px; margin-top: 5px; }",
        "    button { margin-top: 10px; padding: 5px 10px; }",
        "  </style>",
        "</head>",
        "<body>",
        "  <h1>Clasificados</h1>",
    ]

    # --- Formulario de búsqueda (GET /) ---
    html_parts.append('  <form method="get" action="/">')
    html_parts.append('    <label for="q">Búsqueda</label>')
    html_parts.append(f'    <input type="text" name="q" id="q" value="{escape(q_valor, quote=True)}">')
    html_parts.append('    <select name="categoria">')
    # Opción "todas" (value vacío)
    html_parts.append(f'    <option value="{""}"{todas_selected}>todas</option>')
    # Opciones del selector
    categorias = ["hogar", "tecnologia", "movilidad", "otros"]
    for cat in categorias:
        selected = " selected" if cat == categoria else ""
        html_parts.append(f'    <option value="{cat}"{selected}>{cat}</option>')
    html_parts.append("    </select>")
    # Enlace de limpiar filtros (solo cuando hay filtros activos)
    if q or categoria:
        html_parts.append('    <a href="/">Limpiar</a>')
    html_parts.append("  </form>")

    # --- Preparar valores del formulario ---
    val_titulo = ""
    val_descripcion = ""
    val_precio_centavos = ""
    val_categoria = ""
    val_foto_url = ""

    if valores:
        val_titulo = valores.get("titulo", "")
        val_descripcion = valores.get("descripcion", "")
        val_precio_centavos = str(valores.get("precio_centavos", ""))
        val_categoria = valores.get("categoria", "")
        val_foto_url = valores.get("foto_url", "")

    # --- Mensaje de error, si lo hay ---
    if error:
        html_parts.append(f"  <p class=\"error\">{escape(error, quote=True)}</p>")

    # --- Lista de avisos o estado vacío ---
    if avisos:
        for aviso in avisos:
            id_aviso = aviso.get("id", "")
            titulo = escape(aviso.get("titulo", ""), quote=True)
            descripcion = escape(aviso.get("descripcion", ""), quote=True)
            categoria_nombre = escape(aviso.get("categoria", ""), quote=True)
            foto_url = aviso.get("foto_url")
            precio_centavos = aviso.get("precio_centavos", 0)

            # Formatear precio
            precio_formateado = _formatear_precio(precio_centavos)

            # Foto solo si foto_url es string no vacío y empieza con https://
            foto_html = ""
            if foto_url and isinstance(foto_url, str) and foto_url.startswith("https://"):
                foto_html = f'      <img src="{foto_url}" alt="{titulo}">'

            # Article con enlace que envuelve todo el contenido
            html_parts.append(
                f"    <article>"
                f"      <a href=\"/avisos/{id_aviso}\">"
                f"        {foto_html}"
                f"        <h3>{titulo}</h3>"
                f"        <p>{descripcion}</p>"
                f"        <p>Categoría: {categoria_nombre}</p>"
                f"        <p>Precio: {precio_formateado}</p>"
                f"      </a>"
                f"    </article>"
            )
    else:
        # Sin avisos: si hay filtros activos, mostrar "no hay resultados";
        # si no hay filtros, mostrar el mensaje original
        if q or categoria:
            html_parts.append("  <p>No hay resultados</p>")
        else:
            html_parts.append("  <p>Todavía no hay avisos</p>")
        # Enlace "Publicar" siempre visible
        html_parts.append('  <a href="#publicar">Publicar</a>')

    # --- Formulario de creación ---
    # Opciones del selector de categoría
    categorias = ["hogar", "tecnologia", "movilidad", "otros"]
    options = []
    for cat in categorias:
        selected = " selected" if cat == val_categoria else ""
        options.append(f'    <option value="{cat}"{selected}>{cat}</option>')

    # Escape valores del formulario para atributos HTML
    escaped_titulo = escape(val_titulo, quote=True)
    escaped_descripcion = escape(val_descripcion, quote=True)

    html_parts.append(
        '  <form method="post" action="/avisos" id="publicar">\n'
        f'    <label for="titulo">Título</label>\n'
        f'    <input type="text" name="titulo" id="titulo" value="{escaped_titulo}">\n'
        f'    <label for="descripcion">Descripción</label>\n'
        f'    <textarea name="descripcion" id="descripcion">{escaped_descripcion}</textarea>\n'
        f'    <label for="precio_centavos">Precio (centavos)</label>\n'
        f'    <input type="number" name="precio_centavos" id="precio_centavos" value="{val_precio_centavos}">\n'
    )

    # Selector de categoría
    html_parts.append("    <select name=\"categoria\">\n")
    html_parts.extend(options)
    html_parts.append("    </select>\n")

    # Campo foto_url (opcional, type url)
    foto_url_attr = f' value="{escape(val_foto_url, quote=True)}"' if val_foto_url else ""
    html_parts.append(
        f'    <label for="foto_url">URL de foto</label>\n'
        f'    <input type="url" name="foto_url" id="foto_url"{foto_url_attr}>\n'
    )

    html_parts.append("    <button type=\"submit\">Publicar</button>\n")
    html_parts.append("  </form>\n</body></html>")

    return "\n".join(html_parts)


def pagina_ficha(aviso: dict) -> str:
    """Devuelve un documento HTML completo con la ficha de un aviso individual.

    Parameters
    ----------
    aviso: dict
        Diccionario con las claves ``id``, ``titulo``, ``descripcion``,
        ``precio_centavos``, ``categoria`` y ``foto_url``.

    Returns
    -------
    str
        Documento HTML completo en español.
    """
    titulo = escape(aviso.get("titulo", ""), quote=True)
    descripcion = escape(aviso.get("descripcion", ""), quote=True)
    categoria = escape(aviso.get("categoria", ""), quote=True)
    precio_centavos = aviso.get("precio_centavos", 0)
    foto_url = aviso.get("foto_url")

    # Foto solo si foto_url es string no vacío y empieza con https://
    foto_html = ""
    if foto_url and isinstance(foto_url, str) and foto_url.startswith("https://"):
        foto_html = f'      <img src="{foto_url}" alt="{titulo}">'

    html_parts = [
        "<!doctype html>",
        "<html lang=\"es\">",
        "<head>",
        "  <meta charset=\"utf-8\">",
        '  <meta name="viewport" content="width=device-width, initial-scale=1">',
        "  <title>" + titulo + "</title>",
        "  <style>",
        "    body { font-family: sans-serif; max-width: 800px; margin: 20px auto; }",
        "    article { border: 1px solid #ddd; padding: 10px; margin-bottom: 10px; }",
        "    img { max-width: 100%; height: auto; margin-bottom: 10px; }",
        "    .error { color: red; margin-bottom: 10px; font-weight: bold; }",
        "    form { max-width: 600px; }",
        "    label { display: block; margin-top: 10px; }",
        "    input, textarea, select { width: 100%; padding: 5px; margin-top: 5px; }",
        "    button { margin-top: 10px; padding: 5px 10px; }",
        "  </style>",
        "</head>",
        "<body>",
        "  <a href=\"/\">Volver al catálogo</a>",
        "  <h1>" + titulo + "</h1>",
        "  <p>" + descripcion + "</p>",
        "  <p>Categoría: " + categoria + "</p>",
        "  <p>Precio: " + _formatear_precio(precio_centavos) + "</p>",
        foto_html,
        "  <p><a href=\"/\">Volver al catálogo</a></p>",
        "</body>",
        "</html>",
    ]

    return "\n".join(html_parts)
