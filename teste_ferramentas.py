"""Teste das ferramentas do agente, chamadas direto, sem o LLM."""

from nucleo.estatisticas import tabela_da_partida
from nucleo.ferramentas import criar_ferramentas

ID_FINAL_1958 = 3888705
ID_FINAL_2022 = 3869685


def montar(id_partida: int) -> dict:
    return {ferramenta.name: ferramenta for ferramenta in criar_ferramentas(id_partida)}


def mostrar(titulo: str, ferramenta, argumentos: dict):
    print(f"--- {titulo}")
    print(ferramenta.invoke(argumentos))
    print()


print("===== Final de 1958 =====")
f1958 = montar(ID_FINAL_1958)
print("Ferramentas:", list(f1958))
print()

resultado = f1958["resultado_e_gols_da_partida"].invoke({})
print("--- Resultado e gols (só o começo)")
print(resultado[:500])
print()

contar = f1958["contar_eventos"]
mostrar("Quem deu mais passes na partida?", contar, {"tipo": "passes"})
print("Conferência: soma dos passes na tabela de jogadores =", tabela_da_partida(ID_FINAL_1958)["passes"].sum())
print()
mostrar("Quem finalizou mais no primeiro tempo?", contar, {"tipo": "finalizacoes", "periodo": "primeiro_tempo"})
mostrar("Desarmes do Brazil", contar, {"tipo": "desarmes", "nome_do_time": "Brazil"})
mostrar("Passes do Pelé", contar, {"tipo": "passes", "jogador": "Pelé"})
mostrar("Pelé x Garrincha", f1958["comparar_jogadores"], {"jogador_a": "Pelé", "jogador_b": "Garrincha"})

print("Pedidos errados (a ferramenta responde com uma mensagem, sem quebrar):")
print(contar.invoke({"tipo": "chutes"}))
print(contar.invoke({"tipo": "passes", "periodo": "terceiro_tempo"}))
print(contar.invoke({"tipo": "passes", "nome_do_time": "Brasil"}))
print()

print("===== Final de 2022 =====")
f2022 = montar(ID_FINAL_2022)
contar_2022 = f2022["contar_eventos"]
mostrar("Cartões", contar_2022, {"tipo": "cartoes"})
mostrar("Gols (a disputa de pênaltis não conta)", contar_2022, {"tipo": "gols"})
mostrar("Gols na prorrogação", contar_2022, {"tipo": "gols", "periodo": "prorrogacao"})