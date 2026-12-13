"""Teste manual da etapa 1: busco os eventos da final de 1958 e mostro um resumo."""

from nucleo.dados import buscar_eventos_da_partida

# Final da Copa de 1958: Brasil 5 x 2 Suécia
ID_FINAL_1958 = 3888705

eventos = buscar_eventos_da_partida(ID_FINAL_1958)

print("Total de eventos:", len(eventos))
print("Total de colunas:", len(eventos.columns))

print("\nTipos de evento mais comuns:")
print(eventos["type"].value_counts().head(8))

print("\nGols (finalizações com resultado Goal):")
gols = eventos[(eventos["type"] == "Shot") & (eventos["shot_outcome"] == "Goal")]
print(gols[["minute", "team", "player"]].to_string(index=False))