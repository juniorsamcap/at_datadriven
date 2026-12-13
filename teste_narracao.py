"""Teste manual da etapa 6: narro a partida nos três estilos e testo um estilo que não existe."""

from nucleo.dados import buscar_escalacoes_da_partida, buscar_eventos_da_partida
from nucleo.eventos import identificar_eventos_principais
from nucleo.llm import ErroDoLLM
from nucleo.narracao import listar_estilos, narrar_partida
from nucleo.resumo import montar_apelidos

# A final de 1958 nos três estilos. A de 2022 só no técnico, que é o que mostra as fases.
TESTES = [
    ("Final de 1958 (Brasil x Suécia)", 3888705, listar_estilos()),
    ("Final de 2022 (Argentina x França)", 3869685, ["tecnico"]),
]

for nome, id_partida, estilos in TESTES:
    eventos = buscar_eventos_da_partida(id_partida)
    escalacoes = buscar_escalacoes_da_partida(id_partida)
    principais = identificar_eventos_principais(eventos)
    apelidos = montar_apelidos(escalacoes)

    print("=" * 60)
    print(nome)

    for estilo in estilos:
        print(f"\n--- Estilo: {estilo} ---")
        try:
            print(narrar_partida(principais, apelidos, estilo))
        except ErroDoLLM as erro:
            print("Aviso:", erro)

print("\n" + "=" * 60)
print("Estilo que não existe:")
try:
    narrar_partida(principais, apelidos, "epico")
except ValueError as erro:
    print("Aviso:", erro)