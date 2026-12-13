"""Teste manual da etapa 3 (parte de dados): mostro os eventos principais por fase."""

from nucleo.dados import buscar_eventos_da_partida
from nucleo.eventos import identificar_eventos_principais

# A de 1958 foi decidida no tempo normal. A de 2022 teve prorrogação e pênaltis.
PARTIDAS = {
    "Final de 1958 (Brasil x Suécia)": 3888705,
    "Final de 2022 (Argentina x França)": 3869685,
}


def mostrar_fase(titulo, fase):
    """Mostro uma fase do jogo, ou aviso que ela não aconteceu."""
    print(f"\n{titulo}")
    if fase is None:
        print("  Não houve.")
        return

    print("  Placar da fase:", fase["placar"])
    for gol in fase.get("gols", []):
        print("  Gol:", gol)
    for cartao in fase.get("cartoes", []):
        print("  Cartão:", cartao)
    for cobranca in fase.get("cobrancas", []):
        print("  Cobrança:", cobranca)


for nome, id_partida in PARTIDAS.items():
    eventos = buscar_eventos_da_partida(id_partida)
    principais = identificar_eventos_principais(eventos)

    print("=" * 60)
    print(nome)
    print("Resultado:", principais["resumo_do_resultado"])
    print("Vencedor:", principais["vencedor"])
    print("Totais:", principais["totais"])

    mostrar_fase("TEMPO REGULAR", principais["tempo_regular"])
    mostrar_fase("PRORROGAÇÃO", principais["prorrogacao"])
    mostrar_fase("PÊNALTIS", principais["penaltis"])
    print()