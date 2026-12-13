"""Teste manual da etapa 3: mostro os fatos enviados ao Gemini e o resumo gerado."""

from nucleo.dados import buscar_escalacoes_da_partida, buscar_eventos_da_partida
from nucleo.eventos import identificar_eventos_principais
from nucleo.llm import ErroDoLLM
from nucleo.resumo import formatar_fatos, gerar_resumo_da_partida, montar_apelidos

PARTIDAS = {
    "Final de 1958 (Brasil x Suécia)": 3888705,
    "Final de 2022 (Argentina x França)": 3869685,
}

for nome, id_partida in PARTIDAS.items():
    eventos = buscar_eventos_da_partida(id_partida)
    escalacoes = buscar_escalacoes_da_partida(id_partida)
    principais = identificar_eventos_principais(eventos)
    apelidos = montar_apelidos(escalacoes)

    print("=" * 60)
    print(nome)

    print("\nFatos enviados ao Gemini:")
    print(formatar_fatos(principais, apelidos))

    print("\nResumo gerado:")
    try:
        print(gerar_resumo_da_partida(principais, apelidos))
    except ErroDoLLM as erro:
        print("Aviso:", erro)
    print()