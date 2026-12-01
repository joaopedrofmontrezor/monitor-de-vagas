from app.services.matching import tem_palavra_chave

OUTRAS = "Outras"

AREAS: dict[str, tuple[str, ...]] = {
    "Dados": (
        "dados",
        "data",
        "analytics",
        "bi",
        "business intelligence",
        "machine learning",
        "estatistica",
        "ia",
        "ai",
        "inteligencia artificial",
    ),
    "Desenvolvimento": (
        "desenvolvimento",
        "desenvolvedor",
        "desenvolvedora",
        "developer",
        "software",
        "programacao",
        "front-end",
        "frontend",
        "back-end",
        "backend",
        "full stack",
        "fullstack",
        "mobile",
        "devops",
        "sre",
        "qa",
        "quality assurance",
        "testes",
        "cloud",
        "infraestrutura",
        "seguranca",
        "security",
        "threat intelligence",
        "automation",
        "automacao",
    ),
    "Produto e design": ("produto", "product", "design", "designer", "ux", "ui"),
    "Negócios": (
        "financeiro",
        "financas",
        "finance",
        "comercial",
        "vendas",
        "sales",
        "marketing",
        "rh",
        "recursos humanos",
        "pessoas",
        "juridico",
        "contabil",
        "contabilidade",
        "operacoes",
        "operacional",
        "banking",
        "banker",
        "credito",
        "risco",
        "compliance",
        "auditoria",
    ),
}


def area_da_vaga(titulo: str) -> str:
    for area, palavras in AREAS.items():
        if tem_palavra_chave(titulo, palavras):
            return area
    return OUTRAS
