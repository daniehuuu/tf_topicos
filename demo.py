"""Demostración gráfica interactiva del enjambre."""
import tkinter as tk
from tkinter import ttk

from simulador import LADO, Mision, POLITICAS

FONDO = "#141218"
PANEL = "#211c27"
TEXTO = "#f4e4dd"
COLORES = dict(rover="#74c9f4", extractor="#f4a653", dron="#d5a1f2", planta="#99d7a1")
CELDA = 43


class Demo:
    def __init__(self, root):
        self.root = root
        root.title("Enjambre marciano · Simulación multiagente")
        root.configure(bg=FONDO, padx=18, pady=13)
        self.mision = Mision()
        self.corriendo = False
        self.semilla = tk.StringVar(value="7")
        self.politica = tk.StringVar(value="pomdp")
        self.ruido = tk.StringVar(value="0.18")
        self.gamma = tk.StringVar(value="0.90")
        self.velocidad = tk.IntVar(value=110)
        self.revelar = tk.BooleanVar()
        titulo = tk.Label(root, text="Enjambre marciano", bg=FONDO, fg=TEXTO,
                          font=("Segoe UI", 23, "bold"))
        titulo.pack(anchor="w")
        controles = ttk.Frame(root, padding=7)
        controles.pack(fill="x", pady=(8, 10))
        for i, (etiqueta, var) in enumerate((("Semilla", self.semilla), ("Política", self.politica),
                                             ("Ruido", self.ruido), ("Gamma", self.gamma))):
            ttk.Label(controles, text=etiqueta).grid(row=0, column=i, sticky="w", padx=5)
            if var == self.politica:
                widget = ttk.Combobox(controles, textvariable=var, values=POLITICAS,
                                      state="readonly", width=10)
            else:
                widget = ttk.Entry(controles, textvariable=var, width=7)
            widget.grid(row=1, column=i, sticky="w", padx=5)
        for i, (label, cmd) in enumerate((("Reiniciar", self.reiniciar),
                                           ("Iniciar / Pausar", self.alternar), ("Un ciclo", self.un_paso),
                                           ("Retirar D1", self.retirar), ("Incorporar D1", self.incorporar)), 4):
            ttk.Button(controles, text=label, command=cmd).grid(row=1, column=i, padx=3)
        ttk.Checkbutton(controles, text="Mostrar depósitos al público", variable=self.revelar,
                        command=self.dibujar).grid(row=2, columnspan=5, sticky="w", padx=5, pady=4)
        ttk.Label(controles, text="Velocidad").grid(row=2, column=5)
        ttk.Scale(controles, from_=480, to=35, variable=self.velocidad,
                  length=100).grid(row=2, column=6, columnspan=2, sticky="w")
        self.info = tk.Label(root, bg=FONDO, fg="#efae8a", font=("Segoe UI", 11))
        self.info.pack(anchor="w", pady=(0, 8))
        centro = tk.Frame(root, bg=FONDO)
        centro.pack()
        self.mapa = tk.Canvas(centro, width=LADO * CELDA, height=LADO * CELDA,
                             bg=PANEL, highlightthickness=0)
        self.mapa.pack(side="left")
        self.panel = tk.Label(centro, width=50, height=31, bg=PANEL, fg=TEXTO,
                              anchor="nw", justify="left", padx=12, pady=9,
                              font=("Consolas", 10))
        self.panel.pack(side="left", padx=(12, 0), fill="y")
        tk.Label(root, text="R Rover     E Extractor     D Dron     P Planta     ◇ Baliza     □ Reserva",
                 bg=FONDO, fg=TEXTO, font=("Segoe UI", 10)).pack(anchor="w", pady=7)
        self.dibujar()
        self.root.after(100, self.latido)

    def reiniciar(self):
        try:
            self.mision = Mision(int(self.semilla.get()), self.politica.get(),
                                 float(self.ruido.get().replace(",", ".")),
                                 float(self.gamma.get().replace(",", ".")))
        except ValueError as error:
            self.info.config(text=str(error))
            return
        self.corriendo = False
        self.dibujar()

    def alternar(self):
        self.corriendo = not self.corriendo

    def un_paso(self):
        self.mision.paso()
        self.dibujar()

    def retirar(self):
        if "D1" in self.mision.agentes:
            self.mision.salir("D1")
            self.dibujar()

    def incorporar(self):
        if "D1" not in self.mision.agentes:
            self.mision.ingresar("D1", "dron", (0, 5))
            self.mision.anotar("D1 se incorporó al enjambre")
            self.dibujar()

    def latido(self):
        if self.corriendo:
            self.un_paso()
        self.root.after(max(30, self.velocidad.get()), self.latido)

    def dibujar(self):
        m = self.mision
        c = self.mapa
        c.delete("all")
        for x in range(LADO):
            for y in range(LADO):
                p = (x, y)
                x0, y0 = x * CELDA, y * CELDA
                color = "#483d47" if p in m.obstaculos else (
                    "#623f42" if m.tormenta else "#754b42")
                c.create_rectangle(x0, y0, x0 + CELDA, y0 + CELDA, fill=color, outline="#312630")
                if self.revelar.get() and p in m.depositos:
                    c.create_oval(x0 + 15, y0 + 15, x0 + 28, y0 + 28,
                                  fill="#75cace", outline="")
                elif p in m.candidatas and p not in m.resueltas:
                    c.create_oval(x0 + 20, y0 + 20, x0 + 23, y0 + 23,
                                  fill="#d8aa95", outline="")
                if p in m.balizas:
                    c.create_polygon(x0+21, y0+4, x0+39, y0+21, x0+21, y0+39, x0+4, y0+21,
                                     fill="", outline="#f7dd74", width=2)
                if p in m.reservas:
                    c.create_rectangle(x0+3, y0+3, x0+40, y0+40, outline="#ffbb67", width=2)
        ocupacion = {}
        for a in m.agentes.values():
            j = ocupacion.get(a.pos, 0)
            ocupacion[a.pos] = j + 1
            x, y = a.pos
            x0, y0 = x * CELDA + 11 + 21 * (j % 2), y * CELDA + 11 + 21 * ((j // 2) % 2)
            c.create_oval(x0 - 9, y0 - 9, x0 + 9, y0 + 9, fill=COLORES[a.rol], outline="")
            c.create_text(x0, y0, text=a.nombre, font=("Segoe UI", 8, "bold"), fill=FONDO)
        clima = "Tormenta de polvo" if m.tormenta else "Cielo despejado"
        self.info.config(text=f"Ciclo {m.ciclos}   ·   {clima}   ·   {m.politica.upper()}   ·   "
                              f"Gas {m.metricas['gas']} u   ·   ΔT {m.temperatura:+.2f} u   ·   "
                              f"ΔP {m.presion:+.2f} u")
        agentes = "\n".join(f"{a.nombre}  {a.bateria:02} batería   {a.estado}"
                             for a in sorted(m.agentes.values(), key=lambda a: (a.rol, a.nombre)))
        dron = m.agentes.get("D1") or m.agentes.get("D2")
        telemetria = (f"{dron.nombre} lee ΔT {dron.atmosfera[0]:+.2f}  ΔP {dron.atmosfera[1]:+.2f}"
                      if dron else "Sin telemetría de drones")
        eventos = "\n".join(list(m.eventos)[:11])
        met = m.metricas
        self.panel.config(text=f"AGENTES\n\n{agentes}\n{telemetria}\n\n"
                               f"Lecturas {met['lecturas']:>3}  Perforaciones {met['perforaciones']:>3}\n"
                               f"Éxitos   {met['exitos']:>3}  Averías       {met['fallos']:>3}\n"
                               f"Mensajes {met['mensajes']:>3}  Utilidad    {met['utilidad']:>6.1f}\n\n"
                               f"EVENTOS RECIENTES\n\n{eventos}")


if __name__ == "__main__":
    ventana = tk.Tk()
    Demo(ventana)
    ventana.mainloop()
