"""Protótipo de comparação de notícias com um mapa conceitual de desinformação.

A similaridade indica presença de sinais para checagem; não comprova que uma
notícia seja falsa.
"""

from typing import Dict, Iterable, Optional, Set, Tuple


class GrafoConceitual:
    """Grafo direcionado simples, sem dependências externas."""

    def __init__(
        self,
        nos: Iterable[str] = (),
        arestas: Iterable[Tuple[str, str]] = (),
    ) -> None:
        self.nos: Set[str] = set(nos)
        self.arestas: Set[Tuple[str, str]] = set()
        for origem, destino in arestas:
            self.adicionar_aresta(origem, destino)

    def adicionar_no(self, no: str) -> None:
        self.nos.add(no)

    def adicionar_aresta(self, origem: str, destino: str) -> None:
        self.nos.update((origem, destino))
        self.arestas.add((origem, destino))

    def para_dict(self) -> Dict[str, list]:
        return {
            "nos": sorted(self.nos),
            "arestas": [list(aresta) for aresta in sorted(self.arestas)],
        }


PESOS_INDICIOS = {
    "sem_fonte_identificavel": 0.20,
    "sem_evidencias_verificaveis": 0.25,
    "contradita_por_fontes_confiaveis": 0.40,
    "contexto_incompleto": 0.10,
    "linguagem_sensacionalista": 0.05,
}


def criar_mapa_referencia() -> GrafoConceitual:
    """Cria o mapa de referência com sinais que justificam checagem."""
    mapa = GrafoConceitual(
        nos=(
            "noticia",
            "alegacao",
            "fonte",
            "evidencia",
            "checagem",
            "contexto",
            "linguagem",
            *PESOS_INDICIOS.keys(),
        ),
        arestas=(
            ("noticia", "alegacao"),
            ("alegacao", "fonte"),
            ("alegacao", "evidencia"),
            ("alegacao", "checagem"),
            ("alegacao", "contexto"),
            ("noticia", "linguagem"),
            ("fonte", "sem_fonte_identificavel"),
            ("evidencia", "sem_evidencias_verificaveis"),
            ("checagem", "contradita_por_fontes_confiaveis"),
            ("contexto", "contexto_incompleto"),
            ("linguagem", "linguagem_sensacionalista"),
        ),
    )
    return mapa


def criar_grafo_noticia(
    alegacao: str,
    fonte: Optional[str] = None,
    evidencia_verificavel: Optional[bool] = None,
    contradita_por_fontes_confiaveis: bool = False,
    contexto_incompleto: bool = False,
    linguagem_sensacionalista: bool = False,
) -> GrafoConceitual:
    """Representa uma notícia e os sinais informados por quem a está avaliando."""
    if not alegacao.strip():
        raise ValueError("A alegação da notícia não pode estar vazia.")

    grafo = GrafoConceitual(
        nos=("noticia", "alegacao", "fonte", "evidencia", "checagem", "contexto", "linguagem"),
        arestas=(
            ("noticia", "alegacao"),
            ("alegacao", "fonte"),
            ("alegacao", "evidencia"),
            ("alegacao", "checagem"),
            ("alegacao", "contexto"),
            ("noticia", "linguagem"),
        ),
    )
    grafo.adicionar_no("alegacao:" + alegacao.strip())
    if fonte:
        grafo.adicionar_no("fonte:" + fonte.strip())
    else:
        grafo.adicionar_aresta("fonte", "sem_fonte_identificavel")

    if evidencia_verificavel is False:
        grafo.adicionar_aresta("evidencia", "sem_evidencias_verificaveis")
    if contradita_por_fontes_confiaveis:
        grafo.adicionar_aresta("checagem", "contradita_por_fontes_confiaveis")
    if contexto_incompleto:
        grafo.adicionar_aresta("contexto", "contexto_incompleto")
    if linguagem_sensacionalista:
        grafo.adicionar_aresta("linguagem", "linguagem_sensacionalista")
    return grafo


def comparar_com_mapa(
    grafo_noticia: GrafoConceitual,
    mapa_referencia: Optional[GrafoConceitual] = None,
) -> Dict[str, object]:
    """Compara os sinais e relações da notícia com o mapa de referência."""
    mapa = mapa_referencia or criar_mapa_referencia()
    indicios_presentes = {
        no
        for origem, no in grafo_noticia.arestas
        if no in PESOS_INDICIOS and (origem, no) in mapa.arestas
    }
    similaridade = sum(PESOS_INDICIOS[indicio] for indicio in indicios_presentes)

    if similaridade >= 0.65:
        avaliacao = "muitos sinais; priorize a checagem"
    elif similaridade >= 0.35:
        avaliacao = "alguns sinais; verifique as fontes e evidências"
    else:
        avaliacao = "poucos sinais identificados; isso não confirma a notícia"

    return {
        "similaridade_estrutural": round(similaridade, 2),
        "avaliacao": avaliacao,
        "indicios": sorted(indicios_presentes),
        "observacao": (
            "A pontuação é uma heurística, não uma probabilidade nem uma "
            "confirmação de que a notícia seja verdadeira ou falsa."
        ),
    }


def analisar_noticia(
    alegacao: str,
    fonte: Optional[str] = None,
    evidencia_verificavel: Optional[bool] = None,
    contradita_por_fontes_confiaveis: bool = False,
    contexto_incompleto: bool = False,
    linguagem_sensacionalista: bool = False,
) -> Dict[str, object]:
    """Monta o grafo da notícia e retorna a comparação com o mapa de referência."""
    mapa = criar_mapa_referencia()
    noticia = criar_grafo_noticia(
        alegacao=alegacao,
        fonte=fonte,
        evidencia_verificavel=evidencia_verificavel,
        contradita_por_fontes_confiaveis=contradita_por_fontes_confiaveis,
        contexto_incompleto=contexto_incompleto,
        linguagem_sensacionalista=linguagem_sensacionalista,
    )
    resultado = comparar_com_mapa(noticia, mapa)
    resultado["grafo_noticia"] = noticia.para_dict()
    resultado["mapa_referencia"] = mapa.para_dict()
    return resultado


if __name__ == "__main__":
    from pprint import pprint

    pprint(
        analisar_noticia(
            alegacao="Exemplo de alegação a ser verificada",
            fonte=None,
            evidencia_verificavel=False,
            contradita_por_fontes_confiaveis=True,
            contexto_incompleto=True,
            linguagem_sensacionalista=False,
        )
    )
