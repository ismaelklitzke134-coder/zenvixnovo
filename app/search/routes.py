from flask import Blueprint, render_template, request

search = Blueprint("search", __name__)

CATEGORY_ITEMS = (
    ("alvenaria", "Alvenaria e construção", "Estrutura, alvenaria e serviços de obra."),
    ("eletrica", "Instalações elétricas", "Instalação e serviços elétricos."),
    ("hidraulica", "Instalações hidráulicas", "Tubulações, conexões e reparos."),
    ("pintura", "Pintura", "Pintura e preparação de superfícies."),
    ("acabamentos", "Acabamentos e revestimentos", "Revestimentos e detalhes finais."),
    ("reformas", "Reformas e ampliações", "Renovação e ampliação de ambientes."),
)
CATEGORIES = {slug: title for slug, title, _ in CATEGORY_ITEMS}

SEARCH_TYPES = {
    "todos": "Profissionais e empresas",
    "profissional": "Profissionais",
    "empresa": "Empresas",
}


@search.get("/buscar")
def results():
    query = request.args.get("q", "").strip()
    location = request.args.get("localizacao", "").strip()
    search_type = request.args.get("tipo", "todos").strip().lower()
    category = request.args.get("categoria", "").strip().lower()
    error = None

    if category and category not in CATEGORIES:
        error = "Selecione uma categoria válida."
    elif search_type not in SEARCH_TYPES:
        error = "Selecione um tipo de resultado válido."
    elif len(query) > 100:
        error = "O serviço deve ter no máximo 100 caracteres."
    elif len(location) > 80:
        error = "A localização deve ter no máximo 80 caracteres."
    elif query and len(query) < 2:
        error = "Digite pelo menos 2 caracteres para o serviço."
    if category and category in CATEGORIES and not query:
        query = CATEGORIES[category]

    return (
        render_template(
            "search/results.html",
            query=query,
            location=location,
            search_type=search_type,
            search_type_label=SEARCH_TYPES.get(search_type, ""),
            category=category,
            categories=CATEGORIES,
            error=error,
        ),
        400 if error else 200,
    )
