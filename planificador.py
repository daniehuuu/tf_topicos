"""Modelo local de decisión para un candidato geológico."""
from functools import lru_cache
from math import log2

PRIOR = 0.35


def posterior(p, positivo, acierto):
    a = acierto if positivo else 1 - acierto
    b = 1 - a
    return p * a / (p * a + (1 - p) * b)


def entropia(p):
    return -sum(x * log2(x) for x in (p, 1 - p) if x)


@lru_cache(maxsize=150_000)
def decidir(p, acierto, gamma, energia, horizonte, costo_envio):
    # El despacho termina esta decisión local. Recargar repone el presupuesto
    # local de lecturas y consume un paso del horizonte.
    opciones = [(0.0, "descartar"), (14 * p - 7 * (1 - p) - costo_envio, "solicitar")]
    if horizonte > 1:
        if energia:
            prob_pos = p * acierto + (1 - p) * (1 - acierto)
            esperado = sum(
                peso * decidir(round(posterior(p, z, acierto), 7), acierto, gamma,
                               energia - 1, horizonte - 1, costo_envio)[0]
                for z, peso in ((True, prob_pos), (False, 1 - prob_pos))
            )
            opciones.append((-0.65 + gamma * esperado, "medir"))
        if energia < 3:
            valor = decidir(p, acierto, gamma, 3, horizonte - 1, costo_envio)[0]
            opciones.append((-3.0 + gamma * valor, "recargar"))
    return max(opciones, key=lambda par: par[0])
