"""Ferramentas que o agente usa para consultar os dados de uma partida.

Cada ferramenta é uma função comum com uma descrição. O agente lê a descrição
para decidir qual usar e com quais argumentos. As contas são feitas aqui, no
código, e o agente só escolhe a ferramenta e explica o resultado.
"""

import pandas as pd
from langchain.tools import tool

from nucleo.partida import carregar_partida
from nucleo.perfil import montar_perfil_do_jogador
from nucleo.resumo import formatar_fatos

# Períodos da StatsBomb: 1 e 2 são o tempo regular, 3 e 4 a prorrogação.
# O período 5 é a disputa de pênaltis e não entra em nenhuma contagem.
PERIODOS = {
    "todos": (1, 2, 3, 4),
    "tempo_regular": (1, 2),
    "primeiro_tempo": (1,),
    "segundo_tempo": (2,),
    "prorrogacao": (3, 4),
}
NOMES_DOS_PERIODOS = {
    "todos": "tempo regular e prorrogação",
    "tempo_regular": "tempo regular",
    "primeiro_tempo": "primeiro tempo",
    "segundo_tempo": "segundo tempo",
    "prorrogacao": "prorrogação",
}
TIPOS_DE_EVENTO = [
    "passes",
    "passes_certos",
    "finalizacoes",
    "gols",
    "desarmes",
    "faltas",
    "interceptacoes",
    "cartoes",
]
ESTATISTICAS_DA_COMPARACAO = [
    ("Minutos jogados", "minutos_jogados"),
    ("Passes", "passes"),
    ("Passes certos", "passes_certos"),
    ("Finalizações", "finalizacoes"),
    ("Gols", "gols"),
    ("Desarmes", "desarmes"),
]
LIMITE_DO_RANKING = 5
LIMITE_DA_MENSAGEM = 300


def _encurtar(mensagem: str) -> str:
    if len(mensagem) <= LIMITE_DA_MENSAGEM:
        return mensagem
    return mensagem[:LIMITE_DA_MENSAGEM].rstrip() + "..."


def _coluna(eventos: pd.DataFrame, nome: str) -> pd.Series:
    """Devolve a coluna pedida, ou uma coluna vazia se a partida não tiver esse dado."""
    if nome in eventos.columns:
        return eventos[nome]
    return pd.Series([None] * len(eventos), index=eventos.index, dtype="object")


def selecionar_eventos(eventos: pd.DataFrame, tipo: str) -> pd.DataFrame:
    """Separa só os eventos do tipo pedido (passes, finalizações, desarmes...)."""
    tipos = eventos["type"]

    if tipo == "passes":
        return eventos[tipos == "Pass"]
    if tipo == "passes_certos":
        return eventos[(tipos == "Pass") & _coluna(eventos, "pass_outcome").isna()]
    if tipo == "finalizacoes":
        return eventos[tipos == "Shot"]
    if tipo == "gols":
        return eventos[(tipos == "Shot") & (_coluna(eventos, "shot_outcome") == "Goal")]
    if tipo == "desarmes":
        return eventos[(tipos == "Duel") & (_coluna(eventos, "duel_type") == "Tackle")]
    if tipo == "faltas":
        return eventos[tipos == "Foul Committed"]
    if tipo == "interceptacoes":
        return eventos[tipos == "Interception"]

    # O último tipo possível é "cartoes": cartão por falta ou por mau comportamento.
    com_cartao = (
        _coluna(eventos, "foul_committed_card").notna()
        | _coluna(eventos, "bad_behaviour_card").notna()
    )
    return eventos[com_cartao]


def _montar_ranking(selecionados: pd.DataFrame, apelidos: dict) -> list:
    """Lista (jogador, time, quantidade) do que mais fez para o que menos fez."""
    contagem = (
        selecionados.groupby(["player", "team"])
        .size()
        .sort_values(ascending=False, kind="stable")
    )
    return [
        (apelidos.get(nome, nome), time_do_jogador, int(quantidade))
        for (nome, time_do_jogador), quantidade in contagem.items()
    ]


def criar_ferramentas(id_partida: int) -> list:
    """Cria as ferramentas já ligadas a uma partida.

    Assim o agente não precisa informar o ID da partida em cada chamada.
    """
    partida = carregar_partida(id_partida)
    eventos = partida["eventos"]
    escalacoes = partida["escalacoes"]
    principais = partida["principais"]
    apelidos = partida["apelidos"]
    times = sorted(eventos["team"].dropna().unique())

    @tool
    def resultado_e_gols_da_partida() -> str:
        """Devolve o resultado da partida, os gols (com minuto, autor e assistência),
        os cartões e as contagens principais. Use para perguntas sobre quem venceu,
        o placar, quem fez os gols, quem deu assistências ou como foi a decisão."""
        return formatar_fatos(principais, apelidos)

    @tool
    def contar_eventos(
        tipo: str, periodo: str = "todos", nome_do_time: str = "", jogador: str = ""
    ) -> str:
        """Conta eventos da partida e mostra quem mais fez cada um.

        Use para perguntas como quem deu mais passes, quem finalizou mais,
        quantos desarmes um time fez ou quantos passes um jogador deu.

        Argumentos:
        - tipo: passes, passes_certos, finalizacoes, gols, desarmes, faltas,
          interceptacoes ou cartoes.
        - periodo: todos (padrão, inclui a prorrogação), tempo_regular,
          primeiro_tempo, segundo_tempo ou prorrogacao.
        - nome_do_time: nome do time exatamente como aparece nos dados (opcional).
        - jogador: nome ou apelido do jogador (opcional). Quando informado,
          devolve só o total dele.
        """
        tipo = tipo.strip().lower()
        periodo = (periodo.strip().lower() or "todos")

        if tipo not in TIPOS_DE_EVENTO:
            return f"Tipo inválido. Use um destes: {', '.join(TIPOS_DE_EVENTO)}."
        if periodo not in PERIODOS:
            return f"Período inválido. Use um destes: {', '.join(PERIODOS)}."

        selecionados = selecionar_eventos(eventos, tipo)
        selecionados = selecionados[selecionados["period"].isin(PERIODOS[periodo])]
        filtro = f"período: {NOMES_DOS_PERIODOS[periodo]}"

        if nome_do_time.strip():
            escolhidos = [t for t in times if t.lower() == nome_do_time.strip().lower()]
            if not escolhidos:
                return f"Time inválido. Os times desta partida são: {', '.join(times)}."
            selecionados = selecionados[selecionados["team"] == escolhidos[0]]
            filtro += f", time: {escolhidos[0]}"

        if jogador.strip():
            try:
                perfil = montar_perfil_do_jogador(eventos, escalacoes, jogador)
            except ValueError as erro:
                return _encurtar(str(erro))
            linha = escalacoes[escalacoes["player_name"] == perfil["nome"]]
            selecionados = selecionados[selecionados["player_id"] == linha["player_id"].iloc[0]]
            nome_exibido = perfil["apelido"] or perfil["nome"]
            return (
                f"Total de {tipo} de {nome_exibido} ({filtro}): {len(selecionados)}."
            )

        if selecionados.empty:
            return f"Não encontrei nenhum evento de {tipo} ({filtro})."

        ranking = _montar_ranking(selecionados, apelidos)
        maximo = ranking[0][2]
        lideres = [f"{nome} ({time_do_jogador})" for nome, time_do_jogador, qtd in ranking if qtd == maximo]

        linhas = [
            f"Eventos de {tipo} ({filtro}).",
            f"Total na partida: {len(selecionados)}.",
            f"Quem mais fez: {', '.join(lideres)}, com {maximo}.",
            f"Ranking dos {LIMITE_DO_RANKING} primeiros:",
        ]
        for posicao, (nome, time_do_jogador, quantidade) in enumerate(ranking[:LIMITE_DO_RANKING], 1):
            linhas.append(f"{posicao}. {nome} ({time_do_jogador}): {quantidade}")
        return "\n".join(linhas)

    @tool
    def comparar_jogadores(jogador_a: str, jogador_b: str) -> str:
        """Compara dois jogadores da partida lado a lado: minutos jogados, passes,
        passes certos, finalizações, gols e desarmes. Use para perguntas do tipo
        "quem foi melhor entre A e B" ou "compare A e B". Aceita nome ou apelido."""
        try:
            perfil_a = montar_perfil_do_jogador(eventos, escalacoes, jogador_a)
            perfil_b = montar_perfil_do_jogador(eventos, escalacoes, jogador_b)
        except ValueError as erro:
            return _encurtar(str(erro))

        nome_a = perfil_a["apelido"] or perfil_a["nome"]
        nome_b = perfil_b["apelido"] or perfil_b["nome"]

        linhas = [
            f"Comparação entre {nome_a} ({perfil_a['time']}) e {nome_b} ({perfil_b['time']}):"
        ]
        for rotulo, chave in ESTATISTICAS_DA_COMPARACAO:
            valor_a = perfil_a[chave]
            valor_b = perfil_b[chave]
            if valor_a > valor_b:
                quem = nome_a
            elif valor_b > valor_a:
                quem = nome_b
            else:
                quem = "empate"
            linhas.append(f"- {rotulo}: {nome_a} {valor_a} x {valor_b} {nome_b} (mais: {quem})")
        return "\n".join(linhas)

    return [resultado_e_gols_da_partida, contar_eventos, comparar_jogadores]