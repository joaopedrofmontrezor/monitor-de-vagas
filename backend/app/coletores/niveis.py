import re

from app.services.deduplicacao import normalizar_texto

_ESTAGIO = re.compile(r"\b(estagio|estagiari[oa]s?|interns?|internships?)\b")
_JUNIOR = re.compile(r"\b(junior|jr)\b")
_ACIMA = re.compile(
    r"\b(pleno|senior|sr|especialista|staff|principal|lead|lider|coordenador[a]?|gerente"
    r"|head|mid[\s-]?level|manager)\b"
)


def e_estagio(titulo: str | None) -> bool:
    return bool(_ESTAGIO.search(normalizar_texto(titulo)))


def nivel_do_titulo(titulo: str | None) -> str | None:
    texto = normalizar_texto(titulo)
    if _ESTAGIO.search(texto):
        return "estagio"
    if _JUNIOR.search(texto):
        return "junior"
    if _ACIMA.search(texto):
        return "acima"
    return None


def tipo_pelo_nivel(nivel: str | None, incluir_junior: bool) -> str | None:
    if nivel == "estagio":
        return "estagio"
    if nivel == "junior" and incluir_junior:
        return "junior"
    return None
