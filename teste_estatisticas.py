"""Teste da tabela com as estatísticas de todos os jogadores da partida."""

from nucleo.estatisticas import tabela_da_partida
from nucleo.partida import carregar_partida

PARTIDAS = [
    (3888705, "Final de 1958", True),
    (3869685, "Final de 2022", False),
]

for id_partida, titulo, mostrar_tudo in PARTIDAS:
    partida = carregar_partida(id_partida)
    tabela = tabela_da_partida(id_partida)

    print(f"=== {titulo} ===")
    print(
        "Jogadores na escalação:", len(partida["escalacoes"]),
        "| na tabela (os que jogaram):", len(tabela),
    )
    print("Gols por time:", tabela.groupby("time")["gols"].sum().to_dict())

    if mostrar_tudo:
        print(tabela.to_string(index=False))
    else:
        print("Os 5 com mais passes:")
        print(tabela.sort_values("passes", ascending=False).head(5).to_string(index=False))
    print()