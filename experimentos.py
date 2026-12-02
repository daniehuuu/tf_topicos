"""Comparación por semillas emparejadas y sensibilidad factorial."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev
from time import perf_counter

from simulador import Mision


def episodio(semilla, politica, ruido, gamma, pasos):
    mision = Mision(semilla, politica, ruido, gamma)
    tiempos = []
    for _ in range(pasos):
        inicio = perf_counter()
        mision.paso()
        tiempos.append(1000 * (perf_counter() - inicio))
    datos = dict(mision.metricas)
    total = datos["lecturas"]
    entropia_total = datos.pop("entropia_total")
    datos["entropia_media"] = entropia_total / total if total else None
    datos["precision_perforacion"] = datos["exitos"] / max(1, datos["perforaciones"])
    return dict(politica=politica, ruido=ruido, gamma=gamma, semilla=semilla, pasos=pasos,
                **datos, ms_paso=mean(tiempos), delta_temperatura=mision.temperatura,
                delta_presion=mision.presion)


def promedio(filas):
    campos = ("gas", "utilidad", "perforaciones", "exitos", "fallos", "energia",
              "entropia_media", "lecturas", "mensajes", "precision_perforacion", "ms_paso")
    resumen = {}
    for campo in campos:
        valores = [fila[campo] for fila in filas if fila[campo] is not None]
        resumen[campo] = round(mean(valores), 4) if valores else None
    return resumen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodios", type=int, default=60)
    parser.add_argument("--pasos", type=int, default=220)
    parser.add_argument("--salida", type=Path, default=Path(__file__).parent / "resultados")
    args = parser.parse_args()
    if args.episodios < 2 or args.pasos < 1:
        parser.error("Se requieren al menos dos episodios y un paso")
    ruido_base = 0.18
    base = [("reactiva", ruido_base, 0.9), ("oraculo", ruido_base, 0.9)]
    factorial = [("pomdp", ruido, gamma) for ruido in (0.08, 0.18, 0.32)
                 for gamma in (0.5, 0.9, 0.99)]
    args.salida.mkdir(parents=True, exist_ok=True)
    detalle, resumen = [], []
    for politica, ruido, gamma in base + factorial:
        filas = [episodio(seed, politica, ruido, gamma, args.pasos)
                 for seed in range(args.episodios)]
        detalle.extend(filas)
        resumen.append(dict(politica=politica, ruido=ruido, gamma=gamma, **promedio(filas)))
    referencia = [r for r in detalle if r["politica"] == "reactiva"]
    propuesta = [r for r in detalle if (r["politica"], r["ruido"], r["gamma"])
                 == ("pomdp", ruido_base, 0.9)]
    diferencias = {}
    for k in ("gas", "utilidad", "perforaciones", "precision_perforacion", "energia"):
        cambios = [b[k] - a[k] for a, b in zip(referencia, propuesta)]
        ancho = 1.96 * stdev(cambios) / len(cambios) ** 0.5
        diferencias[k] = dict(media=round(mean(cambios), 4),
                              ic95=[round(mean(cambios) - ancho, 4),
                                    round(mean(cambios) + ancho, 4)])
    with (args.salida / "episodios.csv").open("w", newline="", encoding="utf-8") as archivo:
        writer = csv.DictWriter(archivo, fieldnames=list(detalle[0]))
        writer.writeheader()
        writer.writerows(detalle)
    datos = dict(episodios_por_configuracion=args.episodios, pasos=args.pasos,
                 resumen=resumen, diferencias_pareadas=diferencias)
    texto = json.dumps(datos, ensure_ascii=False, indent=2)
    (args.salida / "resumen.json").write_text(texto + "\n", encoding="utf-8")
    print(f"{len(detalle)} episodios completos; {args.pasos} ciclos por episodio")
    for fila in resumen:
        print(f"{fila['politica']:8} ruido={fila['ruido']:.2f} gamma={fila['gamma']:.2f}"
              f" gas={fila['gas']:.2f} utilidad={fila['utilidad']:.2f}"
              f" precisión={fila['precision_perforacion']:.3f}")
    print("Diferencias POMDP - reactiva:", diferencias)


if __name__ == "__main__":
    main()
