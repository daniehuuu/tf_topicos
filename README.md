# Enjambre de agentes autónomos para la terraformación de Marte

Trabajo final de **Topics in Computer Science**, Universidad Peruana de Ciencias Aplicadas. Alternativa 1.

**Integrantes** · Sebastián Cuadrado y Daniel Huapaya

## Ejecutar la demostración

Desde esta carpeta, en PowerShell o Terminal:

```powershell
python demo.py
```

Se requiere Python 3.10 o superior con Tkinter. En Windows, Tkinter se instala con la opción **Tcl/Tk and IDLE** del instalador de Python. Para comprobarlo, ejecutar `python -m tkinter`. El simulador y los experimentos usan la biblioteca estándar.

1. Mantener la semilla **7**, la política **pomdp**, el ruido **0.18** y **gamma 0.90**. Pulsar **Iniciar / Pausar**.
2. Usar **Un ciclo** hasta el ciclo 8 para ver la lectura positiva de R1 (p ≈ 0.71). Entre los ciclos 9 y 10, el panel registra las primeras adjudicaciones. La baliza amarilla de (7, 6) queda visible en el ciclo 17.
3. Avanzar al ciclo 36 para ver seis unidades de gas si la flota sigue intacta. Observar los indicadores de temperatura y presión, junto con la telemetría del dron. Con **Mostrar depósitos al público**, los puntos celestes revelan depósitos restantes en la vista.
4. Usar **Retirar D1** e **Incorporar D1** para mostrar el cambio de miembros durante la misión. Los demás agentes siguen avanzando.
5. Para comparar políticas con el mismo mapa, elegir **reactiva** y pulsar **Reiniciar**. Usar los resultados agregados para interpretar el cambio de rendimiento.

Los dos indicadores atmosféricos usan unidades de simulación. El consumo y la evolución atmosférica son supuestos de un escenario didáctico.

## Reproducir los experimentos

```powershell
python -X utf8 experimentos.py | Tee-Object resultados/ejecucion.log
```

La ejecución predeterminada simula **660 episodios**, con 60 semillas compartidas por configuración y 220 ciclos por episodio. Escribe `resultados/episodios.csv`, `resultados/resumen.json` y, con la canalización del ejemplo, `resultados/ejecucion.log`. Para guardar una ejecución rápida en otra ruta, usar `python experimentos.py --episodios 5 --pasos 100 --salida resultados_prueba`.

| Archivo | Contenido |
|---|---|
| `demo.py` | Interfaz Tkinter con mapa, controles y registro de eventos |
| `simulador.py` | Entorno, navegación, cuatro roles y adjudicación de tareas |
| `planificador.py` | Actualización de Bayes y horizonte local por Bellman |
| `experimentos.py` | Comparación, sensibilidad e intervalos emparejados |
| `resultados/` | Registros de los episodios y resumen reproducible |

La política **reactiva** lee una vez y solicita tras una señal positiva. **pomdp** puede volver a medir y planifica localmente sobre la creencia. **oraculo** recibe el estado del candidato y aplica una regla de despacho con información privilegiada. Las tres políticas conservan la navegación, los demás roles y el protocolo de adjudicación. El tiempo de CPU puede variar entre máquinas y por el estado de las cachés.

## Guion de sustentación y demo

| Tiempo | Responsable sugerido | Evidencia |
|---|---|---|
| 0:00–4:25 | Sebastián | Problema, roles, causas y comparación de alternativas |
| 4:25–9:05 | Daniel | Bayes, horizonte, coordinación y diseño experimental |
| 9:05–12:00 | Sebastián | Comparación, intervalos y sensibilidad |
| 12:00–15:00 | Ambos | Simulación en vivo, apertura del enjambre y cierre |
| 15:00–20:00 | Respuestas individuales | Preguntas del jurado |

Para preparar la defensa individual, ambos deberían poder explicar por qué una señal positiva con probabilidad previa 0.35 y acierto 0.82 produce una creencia de aproximadamente 0.71, cómo una reserva impide una doble perforación y qué implica un intervalo compatible con cero. También conviene practicar qué sucede con mucho ruido y un factor de descuento bajo, y distinguir el retorno del planificador local de la utilidad de la misión.
