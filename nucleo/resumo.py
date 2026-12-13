"""Resumo da partida com o LLM.

Etapa 3 do enunciado: pego os eventos principais que o código já identificou
e peço ao LLM um texto descritivo. O LLM só escreve, os fatos vêm do código.
"""

from nucleo.llm import gerar_texto

INSTRUCOES_DO_RESUMO = """Você é um jornalista esportivo que escreve em português do Brasil.
Escreva um resumo curto da partida, com 4 a 6 frases, usando SOMENTE os fatos que vou enviar.

Regras:
- Não invente gols, jogadores, minutos, cartões nem resultados. O que não estiver nos fatos, não cite.
- Comece pelo resultado e trate a linha "Resultado" como verdade absoluta.
- Se houve prorrogação ou disputa de pênaltis, deixe isso claro. Os gols da disputa de pênaltis não são gols do jogo.
- Destaque os gols e as assistências. Cite cartões só se forem relevantes.
- Escreva os nomes dos países em português e use o nome dos jogadores exatamente como aparece nos fatos.
- Escreva um único parágrafo, sem listas, sem títulos e sem emojis."""


def montar_apelidos(escalacoes) -> dict:
    """Crio um dicionário {nome completo: apelido}, para o texto usar o nome conhecido."""
    apelidos = {}
    for _, jogador in escalacoes.iterrows():
        apelido = jogador["player_nickname"]
        if isinstance(apelido, str):
            apelidos[jogador["player_name"]] = apelido
    return apelidos


def _nome(jogador, apelidos) -> str:
    """Devolvo o apelido do jogador, se ele tiver, ou o nome completo."""
    return apelidos.get(jogador, jogador)


def _placar_em_texto(placar: dict) -> str:
    """Escrevo o placar no formato 'Brazil 5, Sweden 2'."""
    return ", ".join(f"{time} {gols}" for time, gols in placar.items())


def _formatar_gol(gol, apelidos) -> str:
    texto = f"- Minuto {gol['minuto']}: {_nome(gol['jogador'], apelidos)} ({gol['time']})"
    if gol["contra"]:
        texto += ", gol contra"
    elif gol["penalti"]:
        texto += ", de pênalti"
    if gol["assistencia"]:
        texto += f", assistência de {_nome(gol['assistencia'], apelidos)}"
    return texto


def _formatar_cartao(cartao, apelidos) -> str:
    return (
        f"- Minuto {cartao['minuto']}: {cartao['cartao']} para "
        f"{_nome(cartao['jogador'], apelidos)} ({cartao['time']})"
    )


def _formatar_cobranca(cobranca, apelidos) -> str:
    resultado = "converteu" if cobranca["resultado"] == "Goal" else "perdeu"
    return f"- {_nome(cobranca['jogador'], apelidos)} ({cobranca['time']}) {resultado}"


def _formatar_fase(titulo, fase, apelidos) -> list[str]:
    """Escrevo uma fase do jogo em linhas de texto, ou aviso que ela não aconteceu."""
    if fase is None:
        return [f"{titulo}: não houve."]

    linhas = [f"{titulo} (gols marcados nesta fase: {_placar_em_texto(fase['placar'])}):"]
    for gol in fase.get("gols", []):
        linhas.append(_formatar_gol(gol, apelidos))
    for cartao in fase.get("cartoes", []):
        linhas.append(_formatar_cartao(cartao, apelidos))
    for cobranca in fase.get("cobrancas", []):
        linhas.append(_formatar_cobranca(cobranca, apelidos))
    return linhas


def formatar_fatos(principais: dict, apelidos: dict) -> str:
    """Junto os eventos principais em um texto simples, que é o que o LLM vai ler."""
    totais = principais["totais"]

    linhas = [
        f"Resultado: {principais['resumo_do_resultado']}",
        f"Vencedor: {principais['vencedor'] or 'ninguém (empate)'}",
        (
            f"Total de gols: {totais['gols_tempo_regular']} no tempo regular, "
            f"{totais['gols_prorrogacao']} na prorrogação e "
            f"{totais['penaltis_convertidos']} pênaltis convertidos na disputa."
        ),
        "",
    ]
    linhas += _formatar_fase("TEMPO REGULAR", principais["tempo_regular"], apelidos)
    linhas.append("")
    linhas += _formatar_fase("PRORROGAÇÃO", principais["prorrogacao"], apelidos)
    linhas.append("")
    linhas += _formatar_fase("DISPUTA DE PÊNALTIS", principais["penaltis"], apelidos)
    return "\n".join(linhas)


def gerar_resumo_da_partida(principais: dict, apelidos: dict | None = None) -> str:
    """Peço ao LLM um resumo da partida a partir dos eventos principais."""
    fatos = formatar_fatos(principais, apelidos or {})
    return gerar_texto(INSTRUCOES_DO_RESUMO, fatos)