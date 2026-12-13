"""Narração personalizada da partida.

Etapa 6 do enunciado: os mesmos fatos podem ser contados em três estilos
(formal, humorístico e técnico). Os fatos são os mesmos do resumo, e o que
muda é a instrução que dou ao LLM.
"""

from nucleo.llm import gerar_texto
from nucleo.resumo import formatar_fatos

# Regras que valem para qualquer estilo, para a graça ou a análise nunca mudarem os fatos
REGRAS_COMUNS = """Você escreve em português do Brasil e usa SOMENTE os fatos que vou enviar.

Regras que valem para qualquer estilo:
- Não invente gols, jogadores, minutos, cartões nem resultados. O que não estiver nos fatos, não cite.
- Trate a linha "Resultado" como verdade absoluta.
- Se houve prorrogação ou disputa de pênaltis, deixe isso claro. Os gols da disputa de pênaltis não são gols do jogo.
- Escreva os nomes dos países em português e use o nome dos jogadores exatamente como aparece nos fatos.
- Piadas e comentários não podem afirmar como fato nada que não esteja nos fatos, como motivos dos gols, tática ou posicionamento.
- Não use emojis, listas nem títulos. Escreva em parágrafos."""

# Para criar um estilo novo, basta acrescentar uma entrada aqui
ESTILOS = {
    "formal": """Estilo: FORMAL. Técnico e objetivo, como uma nota oficial de federação.
- Use linguagem sóbria e direta, sem gírias e sem exageros.
- Conte a partida em ordem cronológica, em 2 ou 3 parágrafos curtos.
- Priorize o resultado, os gols e os fatos decisivos.""",
    "humoristico": """Estilo: HUMORÍSTICO. Descontraído e criativo, como um narrador de resenha entre amigos.
- Use trocadilhos leves, comparações criativas e um tom brincalhão.
- A graça nunca pode mudar os fatos: gols, minutos e resultado continuam exatos.
- Brinque com as situações do jogo, sem ofender nem ridicularizar jogadores, times ou torcidas.
- Escreva de 2 a 3 parágrafos curtos.""",
    "tecnico": """Estilo: TÉCNICO. Análise detalhada dos eventos, como um analista de desempenho.
- Organize o texto por fase do jogo (tempo regular, prorrogação e pênaltis, quando houver).
- Cite os minutos, as assistências, a origem das jogadas (contra-ataque, escanteio, pênalti etc.) e os cartões.
- Use as ESTATÍSTICAS JÁ CALCULADAS para destacar quem mais marcou, quem mais deu assistências, os gols de bola parada e os cartões. Copie esses números exatamente como estão e não faça contas por conta própria.
- Não fale de tática, posicionamento, jogadas aéreas, flancos, pressão nem domínio do jogo, e não use nenhum dado que não esteja escrito nos fatos, como posse de bola. Se uma conclusão não puder ser provada pelos fatos, não a escreva.
- Escreva de 3 a 4 parágrafos.""",
}


def listar_estilos() -> list[str]:
    """Devolvo os nomes dos estilos que existem."""
    return list(ESTILOS)


def narrar_partida(principais: dict, apelidos: dict | None = None, estilo: str = "formal") -> str:
    """Peço ao LLM a narração da partida no estilo escolhido."""
    if estilo not in ESTILOS:
        raise ValueError(f"O estilo '{estilo}' não existe. Use um destes: {', '.join(ESTILOS)}.")

    instrucoes = REGRAS_COMUNS + "\n\n" + ESTILOS[estilo]
    fatos = formatar_fatos(principais, apelidos or {})
    return gerar_texto(instrucoes, fatos)