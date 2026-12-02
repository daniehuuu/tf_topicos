"""Entorno estocástico y agentes con control local."""
from collections import deque
from dataclasses import dataclass, field
from functools import lru_cache
import random

from planificador import PRIOR, decidir, entropia, posterior

LADO = 12
ESTACIONES = ((0, 5), (11, 6))
POLITICAS = ("reactiva", "pomdp", "oraculo")
MAX_BATERIA = 44


def distancia(p, q):
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


def vecinos(p):
    x, y = p
    return ((x + 1, y), (x, y + 1), (x - 1, y), (x, y - 1))


@lru_cache(maxsize=20_000)
def ruta(origen, destino, obstaculos):
    cola = deque([origen])
    padres = {origen: None}
    while cola:
        p = cola.popleft()
        if p == destino:
            recorrido = []
            while p != origen:
                recorrido.append(p)
                p = padres[p]
            return tuple(reversed(recorrido))
        for q in vecinos(p):
            if (0 <= q[0] < LADO and 0 <= q[1] < LADO
                    and q not in padres and q not in obstaculos):
                padres[q] = p
                cola.append(q)
    raise ValueError("El mapa generó una celda inaccesible")


@dataclass
class Agente:
    nombre: str
    rol: str
    pos: tuple
    base: tuple
    bateria: int = MAX_BATERIA
    desgaste: int = 0
    averia: int = 0
    objetivo: tuple | None = None
    creencia: dict = field(default_factory=dict)
    lecturas: int = 0
    carga: tuple = (0, 0)
    recargando: bool = False
    estado: str = "Disponible"
    combustible: list = field(default_factory=lambda: [0, 0])
    atmosfera: tuple = (0.0, 0.0)

    def oferta(self, destino, obstaculos):
        if self.objetivo or any(self.carga) or self.averia or self.recargando:
            return None
        ida = len(ruta(self.pos, destino, obstaculos))
        regreso = len(ruta(destino, self.base, obstaculos))
        if self.bateria < ida + regreso + 4:
            return None
        return ida + 0.5 * self.desgaste, self.nombre


@dataclass
class Baliza:
    emisor: str
    confianza: float
    expira: int


class Mision:
    def __init__(self, semilla=7, politica="pomdp", ruido=0.18, gamma=0.9):
        if politica not in POLITICAS or not 0 < ruido < 0.5 or not 0 <= gamma <= 1:
            raise ValueError("Política, ruido o gamma fuera de dominio")
        self.semilla, self.politica, self.ruido, self.gamma = semilla, politica, ruido, gamma
        mapa = random.Random(semilla)
        todas = [(x, y) for x in range(LADO) for y in range(LADO)]
        rocas = [(5, y) for y in (0, 1, 2, 4, 5, 7, 8, 10, 11)] + [(8, 3), (9, 3)]
        self.obstaculos = frozenset(rocas)
        self.candidatas = tuple(sorted(mapa.sample(
            [p for p in todas if p not in self.obstaculos and p not in ESTACIONES], 32)))
        self.depositos = {p: (mapa.randint(2, 4), mapa.randint(2, 4))
                          for p in self.candidatas if mapa.random() < PRIOR}
        self.clima = random.Random(semilla + 10_000)
        self.ciclos = 0
        self.tormenta = False
        self.radiacion = False
        self.balizas = {}
        self.reservas = {}
        self.resueltas = set()
        self.pendientes = set()
        self.agentes = {}
        self.eventos = deque(maxlen=18)
        self.metricas = dict(lecturas=0, perforaciones=0, exitos=0, fallos=0, gas=0,
                             ciclos_tormenta=0, balizas=0, mensajes=0, energia=0,
                             entropia_total=0.0, utilidad=0.0)
        for i, p in enumerate(ESTACIONES, 1):
            for prefijo, rol in (("R", "rover"), ("E", "extractor"),
                                 ("D", "dron"), ("P", "planta")):
                self.ingresar(f"{prefijo}{i}", rol, p)

    def ingresar(self, nombre, rol, base):
        if nombre in self.agentes or base not in ESTACIONES or rol not in {
                "rover", "extractor", "dron", "planta"}:
            raise ValueError("Registro inválido de agente")
        self.agentes[nombre] = Agente(nombre, rol, base, base)

    def salir(self, nombre):
        agente = self.agentes.pop(nombre)
        self.reservas = {p: n for p, n in self.reservas.items() if n != nombre}
        self.balizas = {p: b for p, b in self.balizas.items() if b.emisor != nombre}
        if agente.rol == "extractor" and agente.objetivo is not None:
            self.publicar(agente, agente.objetivo, 0.70)
        self.anotar(f"{nombre} salió del enjambre")

    def anotar(self, mensaje):
        self.eventos.appendleft(f"{self.ciclos:03}  {mensaje}")

    @property
    def precision(self):
        return 1 - min(0.48, self.ruido + 0.13 * self.tormenta)

    @property
    def temperatura(self):
        return round(0.025 * self.metricas["gas"], 3)

    @property
    def presion(self):
        return round(0.08 * self.metricas["gas"], 2)

    def sorteo(self, a, evento):
        return random.Random(f"{self.semilla}/{self.ciclos}/{a.nombre}/{evento}").random()

    def gastar(self, a, cantidad):
        a.bateria -= cantidad
        self.metricas["energia"] += cantidad
        self.metricas["utilidad"] -= 0.08 * cantidad

    def mover(self, a, destino):
        if a.pos != destino:
            if a.rol == "dron":
                a.pos = min((p for p in vecinos(a.pos) if distancia(p, destino)
                             < distancia(a.pos, destino)), key=lambda p: distancia(p, a.base))
            else:
                a.pos = ruta(a.pos, destino, self.obstaculos)[0]
            self.gastar(a, 1)

    def recargar(self, a, margen=0):
        distancia_base = (distancia(a.pos, a.base) if a.rol == "dron"
                          else len(ruta(a.pos, a.base, self.obstaculos)))
        if not a.recargando and a.bateria > distancia_base + margen:
            return False
        a.recargando = True
        a.estado = "Regresa a recargar"
        if a.pos != a.base:
            self.mover(a, a.base)
        else:
            a.bateria = MAX_BATERIA
            a.desgaste = max(0, a.desgaste - 2)
            a.recargando = False
            a.estado = "Recarga y mantenimiento"
        return True

    def publicar(self, a, p, confianza):
        self.balizas[p] = Baliza(a.nombre, confianza, self.ciclos + 12)
        self.metricas["balizas"] += 1
        self.anotar(f"{a.nombre} publica baliza en {p} (p={confianza:.2f})")

    def medir(self, a, p):
        positivo = (p in self.depositos) == (self.sorteo(a, "sensor") < self.precision)
        prob = posterior(a.creencia.get(p, PRIOR), positivo, self.precision)
        a.creencia[p] = prob
        a.lecturas += 1
        self.gastar(a, 1)
        self.metricas["lecturas"] += 1
        self.metricas["utilidad"] -= 0.65
        self.metricas["entropia_total"] += entropia(prob)
        a.estado = f"Lectura {'+' if positivo else '−'} · p={prob:.2f}"
        return positivo

    def explorar(self, a):
        if self.recargar(a, 2):
            return
        p = a.objetivo
        if p is None or p in self.resueltas or p in self.reservas or p in self.balizas:
            disponibles = [q for q in self.candidatas if q not in self.resueltas
                           and q not in self.reservas and q not in self.balizas
                           and q not in self.pendientes
                           and len(ruta(a.pos, q, self.obstaculos))
                           + len(ruta(q, a.base, self.obstaculos)) + 3 <= a.bateria]
            if not disponibles:
                if a.bateria < MAX_BATERIA:
                    a.recargando = True
                a.estado = "Sin candidato alcanzable"
                return
            p = min(disponibles, key=lambda q: (len(ruta(a.pos, q, self.obstaculos)), q))
            a.objetivo, a.lecturas = p, 0
            self.pendientes.add(p)
        if a.pos != p:
            a.estado = f"Explora {p}"
            self.mover(a, p)
            return
        if self.politica == "oraculo":
            accion = "solicitar" if p in self.depositos else "descartar"
        elif self.politica == "reactiva":
            accion = "solicitar" if self.medir(a, p) else "descartar"
        else:
            energia = min(3, a.bateria - len(ruta(a.pos, a.base, self.obstaculos)) - 2)
            costo = 1.5 + 0.2 * min(distancia(p, b) for b in ESTACIONES)
            _, accion = decidir(round(a.creencia.get(p, PRIOR), 7), self.precision,
                                self.gamma, energia, max(1, 4 - a.lecturas), costo)
            if accion == "medir":
                self.medir(a, p)
                return
            if accion == "recargar":
                a.recargando = True
                self.recargar(a)
                return
        if accion == "solicitar":
            self.publicar(a, p, 1.0 if self.politica == "oraculo" else a.creencia[p])
            a.estado = "Solicita extracción"
        else:
            self.resueltas.add(p)
            a.estado = "Descarta candidato"
        self.pendientes.discard(p)
        a.objetivo = None

    def negociar(self, p, baliza):
        drones = [a for a in self.agentes.values() if a.rol == "dron"
                  and distancia(a.pos, p) <= (5 if self.tormenta else 8)]
        if not drones:
            return
        relé = min(drones, key=lambda a: (distancia(a.pos, p), a.nombre))
        ofertas = []
        for a in self.agentes.values():
            if a.rol != "extractor" or distancia(a.pos, relé.pos) > 9:
                continue
            self.metricas["mensajes"] += 1  # CFP
            oferta = a.oferta(p, self.obstaculos)
            if oferta is not None:
                ofertas.append(oferta)
                self.metricas["mensajes"] += 1  # PROPONE
        if ofertas:
            _, ganador = min(ofertas)
            self.agentes[ganador].objetivo = p
            self.reservas[p] = ganador
            self.balizas.pop(p)
            self.metricas["mensajes"] += len(ofertas)  # ACEPTA / RECHAZA
            self.anotar(f"{relé.nombre} adjudica {p} a {ganador} ({len(ofertas)} oferta/s)")

    def volar(self, a):
        # Muestreo relativo en la celda sobrevolada. El gradiente por fila
        # representa una variación espacial sintética de la temperatura.
        a.atmosfera = (round(self.temperatura - 0.03 * a.pos[1], 2), self.presion)
        if self.recargar(a, 1):
            return
        if self.balizas:
            def gradiente(p):
                baliza = self.balizas[p]
                vida = (baliza.expira - self.ciclos) / 12
                return baliza.confianza * vida / (1 + distancia(a.pos, p))

            objetivo = max(self.balizas, key=gradiente)
            self.mover(a, objetivo)
            a.estado = f"Relé hacia {objetivo}"
        else:
            a.estado = "Vigila el sector"

    def extraer(self, a):
        if a.averia:
            a.averia -= 1
            a.estado = "Reparación"
            return
        if any(a.carga):
            if a.pos != a.base:
                a.estado = "Transporta hielo y mineral"
                self.mover(a, a.base)
                return
            plantas = [b for b in self.agentes.values() if b.rol == "planta" and b.pos == a.pos]
            if plantas:
                planta = min(plantas, key=lambda b: sum(b.combustible))
                for i, cantidad in enumerate(a.carga):
                    planta.combustible[i] += cantidad
                a.carga = (0, 0)
            a.estado = "Entrega en planta" if plantas else "Espera una planta"
            return
        p = a.objetivo
        if p is None:
            if a.bateria < 24:
                a.recargando = True
            if not self.recargar(a, 2):
                a.estado = "Disponible para ofertar"
            return
        if a.pos != p:
            a.estado = f"Viaja a {p}"
            self.mover(a, p)
            return
        self.gastar(a, 4)
        a.desgaste += 1
        self.metricas["perforaciones"] += 1
        self.metricas["mensajes"] += 1  # INFORME o FALLO
        riesgo = min(0.70, 0.04 + 0.18 * self.tormenta + 0.15 * self.radiacion
                     + 0.025 * a.desgaste + 0.02 * (p[1] // 4))
        del self.reservas[p]
        a.objetivo = None
        if self.sorteo(a, "perforacion") < riesgo:
            a.averia = 3
            self.metricas["fallos"] += 1
            self.metricas["utilidad"] -= 7
            self.publicar(a, p, 0.70)
            self.anotar(f"{a.nombre} sufre una avería en {p}")
            return
        self.resueltas.add(p)
        a.carga = self.depositos.pop(p, (0, 0))
        if any(a.carga):
            self.metricas["exitos"] += 1
            self.anotar(f"{a.nombre} extrae {a.carga[0]} hielo y {a.carga[1]} mineral")
        else:
            self.metricas["utilidad"] -= 7
            self.anotar(f"{a.nombre} perfora una celda vacía")
        a.estado = "Perfora"

    def procesar(self, a):
        a.estado = "Espera recursos"
        if min(a.combustible) and (not self.tormenta or self.ciclos % 2 == 0):
            a.combustible[0] -= 1
            a.combustible[1] -= 1
            self.metricas["gas"] += 1
            self.metricas["utilidad"] += 6
            a.estado = "Procesa y libera gas"

    def paso(self):
        self.ciclos += 1
        self.tormenta = self.clima.random() < (0.68 if self.tormenta else 0.12)
        self.radiacion = self.clima.random() < (0.23 if self.tormenta else 0.08)
        self.metricas["ciclos_tormenta"] += self.tormenta
        self.balizas = {p: b for p, b in self.balizas.items() if b.expira > self.ciclos}
        self.pendientes = {a.objetivo for a in self.agentes.values() if a.rol == "rover"}
        acciones = {"rover": self.explorar, "dron": self.volar,
                    "extractor": self.extraer, "planta": self.procesar}
        for agente in self.agentes.values():
            acciones[agente.rol](agente)
        for p, baliza in sorted(self.balizas.items(), key=lambda par: -par[1].confianza):
            self.negociar(p, baliza)
