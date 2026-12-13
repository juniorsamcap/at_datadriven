"""Teste manual da etapa 4: mostro o perfil de alguns jogadores e os casos de erro."""

from nucleo.dados import buscar_escalacoes_da_partida, buscar_eventos_da_partida
from nucleo.perfil import montar_perfil_do_jogador

# Em cada partida, os nomes que vou digitar. "pele" sem acento, "Maradona" que não
# jogou e "a" que aparece em muitos nomes servem para testar os avisos de erro.
TESTES = [
    (3888705, ["Pelé", "pele", "Vava", "Zagallo", "Maradona", "a"]),
    (3869685, ["Messi", "Mbappé"]),
]

for id_partida, nomes in TESTES:
    eventos = buscar_eventos_da_partida(id_partida)
    escalacoes = buscar_escalacoes_da_partida(id_partida)

    print("=" * 60)
    print("Partida", id_partida)

    for nome_digitado in nomes:
        print(f"\nBusca por '{nome_digitado}':")
        try:
            perfil = montar_perfil_do_jogador(eventos, escalacoes, nome_digitado)
        except ValueError as erro:
            print("  Aviso:", erro)
            continue

        for campo, valor in perfil.items():
            print(f"  {campo}: {valor}")