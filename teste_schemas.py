"""Teste dos modelos do Pydantic: pedidos inválidos e respostas com dados reais."""

from pydantic import ValidationError

from api.schemas import (
    Cartao,
    Gol,
    PedidoDePerfil,
    PedidoDeResumo,
    RespostaDoPerfil,
    RespostaDoResumo,
    Totais,
)
from nucleo.partida import carregar_partida
from nucleo.perfil import montar_perfil_do_jogador

ID_FINAL_1958 = 3888705
ID_FINAL_2022 = 3869685

print("1) Pedidos de entrada")
print("Pedido válido, estilo padrão:", PedidoDeResumo(match_id=ID_FINAL_1958).estilo)

pedidos_invalidos = [
    (PedidoDeResumo, {"match_id": -1}),
    (PedidoDeResumo, {"match_id": "abc"}),
    (PedidoDeResumo, {"match_id": ID_FINAL_1958, "estilo": "epico"}),
    (PedidoDePerfil, {"match_id": ID_FINAL_1958, "jogador": "a"}),
    (PedidoDePerfil, {"match_id": ID_FINAL_1958, "jogador": "   "}),
]

for modelo, dados in pedidos_invalidos:
    try:
        modelo(**dados)
        print("ATENÇÃO, aceitou um pedido inválido:", dados)
    except ValidationError as erro:
        print(f"Recusou {dados} -> {erro.errors()[0]['msg']}")

print()
print("2) Resposta de resumo com dados reais (final de 1958)")
partida = carregar_partida(ID_FINAL_1958)
principais = partida["principais"]

resposta = RespostaDoResumo(
    match_id=ID_FINAL_1958,
    estilo="resumo",
    resultado=principais["resumo_do_resultado"],
    vencedor=principais["vencedor"],
    totais=Totais(**principais["totais"]),
    gols=[Gol(**gol) for gol in partida["gols"]],
    cartoes=[Cartao(**cartao) for cartao in partida["cartoes"]],
    texto="Texto de teste, sem chamar o Gemini.",
)
print("Resultado:", resposta.resultado)
print("Vencedor:", resposta.vencedor)
print("Totais:", resposta.totais)
print("Gols validados:", len(resposta.gols), "| Cartões validados:", len(resposta.cartoes))

print()
print("3) Cartões da final de 2022")
partida_2022 = carregar_partida(ID_FINAL_2022)
cartoes = [Cartao(**cartao) for cartao in partida_2022["cartoes"]]
print("Cartões validados:", len(cartoes))
print("Primeiro:", cartoes[0])

print()
print("4) Perfil do jogador (Pelé na final de 1958)")
perfil = montar_perfil_do_jogador(partida["eventos"], partida["escalacoes"], "Pelé")
resposta_perfil = RespostaDoPerfil(match_id=ID_FINAL_1958, **perfil)
print(resposta_perfil.model_dump())