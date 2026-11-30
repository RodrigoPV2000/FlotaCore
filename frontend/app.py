"""FlotaCore 4.0 Corporate Edition — interfaz Tkinter, motor C++ sin cambios.

Este archivo reemplaza exclusivamente a frontend/app.py de FlotaCore R1.
Los datos permanecen en la carpeta data/ del proyecto existente.
"""
from datetime import date
import tkinter as tk
from tkinter import ttk, messagebox

from motor_flota import MotorFlotaPy, ErrorMotor

# Paleta y tipografia (sin dependencias externas)
NAVY = "#0E1A32"
NAVY_LIGHT = "#1A2C4D"
BLUE = "#3269EA"
BLUE_DARK = "#1E55D6"
BG = "#F3F6FB"
WHITE = "#FFFFFF"
INK = "#172640"
MUTED = "#75839B"
LINE = "#DDE5F0"
GREEN = "#14886A"
AMBER = "#B97718"
RED = "#B94747"
FONT = "DejaVu Sans"


class Aplicacion(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("FlotaCore | Gestión de flotas")
        self.geometry("1320x830")
        self.minsize(1060, 700)
        self.configure(bg=BG)
        self.protocol("WM_DELETE_WINDOW", self.al_cerrar)
        self._estilos()
        self.motor = MotorFlotaPy()
        self.vehiculos = []
        self.conductores = []
        self.viajes = []
        self.mantenimientos = []
        self.paginas = {}
        self.nav_botones = {}
        self.pagina_actual = "inicio"
        self.estado = tk.StringVar(value="Sistema listo")
        self._estructura()
        self._crear_inicio()
        self._crear_vehiculos()
        self._crear_conductores()
        self._crear_viajes()
        self._crear_reportes()
        self.actualizar_todo()
        self.mostrar("inicio")
        if self.motor.advertencia_carga:
            self.after(300, lambda: messagebox.showwarning(
                "Aviso sobre los datos",
                "Algunos registros no pudieron cargarse. Revisa data/errores_carga.log."))

    def _estilos(self):
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("FC.Treeview", background=WHITE, foreground=INK,
                     fieldbackground=WHITE, rowheight=37, borderwidth=0,
                     font=(FONT, 10))
        st.map("FC.Treeview", background=[("selected", "#DCE8FF")],
               foreground=[("selected", INK)])
        st.configure("FC.Treeview.Heading", background="#EDF2F9", foreground="#465672",
                     relief="flat", font=(FONT, 9, "bold"), padding=(10, 13))
        st.map("FC.Treeview.Heading", background=[("active", "#E3EBF6")])
        st.configure("FC.TCombobox", padding=(8, 7), font=(FONT, 10))
        st.map("FC.TCombobox", fieldbackground=[("readonly", WHITE)],
               selectbackground=[("readonly", WHITE)],
               selectforeground=[("readonly", INK)])
        st.configure("FC.Vertical.TScrollbar", background="#D2DCEB", troughcolor=WHITE)

    @staticmethod
    def _text(parent, label, size=10, bold=False, color=INK, bg=WHITE, **kwargs):
        return tk.Label(parent, text=label, font=(FONT, size, "bold" if bold else "normal"),
                        fg=color, bg=bg, **kwargs)

    def _button(self, parent, text, command, primary=True, danger=False, compact=False):
        bg = RED if danger else (BLUE if primary else "#EEF2F8")
        fg = WHITE if (primary or danger) else INK
        active = "#A33B3B" if danger else (BLUE_DARK if primary else "#DEE7F2")
        return tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                         activebackground=active, activeforeground=fg,
                         font=(FONT, 9, "bold"), relief="flat", bd=0,
                         cursor="hand2", padx=12 if compact else 17,
                         pady=8 if compact else 11, highlightthickness=0)

    def _panel(self, parent, **kwargs):
        return tk.Frame(parent, bg=WHITE, highlightbackground=LINE,
                        highlightthickness=1, bd=0, **kwargs)

    def _entry(self, parent, variable, width=18):
        return tk.Entry(parent, textvariable=variable, bg=WHITE, fg=INK,
                        insertbackground=INK, relief="solid", bd=1,
                        highlightbackground="#D7DFEC", highlightcolor=BLUE,
                        highlightthickness=1, font=(FONT, 10), width=width)

    def _combo(self, parent, variable, values=(), width=20):
        return ttk.Combobox(parent, textvariable=variable, values=values,
                            state="readonly", style="FC.TCombobox", width=width,
                            font=(FONT, 10))

    def _field(self, parent, title, var=None, combo=False, values=(), width=18):
        box = tk.Frame(parent, bg=WHITE)
        self._text(box, title, 9, True, MUTED).pack(anchor="w", pady=(0, 6))
        widget = self._combo(box, var, values, width) if combo else self._entry(box, var, width)
        widget.pack(fill="x", ipady=6 if not combo else 0)
        return box, widget

    def _table(self, parent, cols, height=10):
        frame = tk.Frame(parent, bg=WHITE)
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)
        tv = ttk.Treeview(frame, show="headings", selectmode="browse", height=height,
                          style="FC.Treeview", columns=[c[0] for c in cols])
        for key, title, width in cols:
            tv.heading(key, text=title)
            tv.column(key, width=width, minwidth=65, stretch=True, anchor="w")
        tv.tag_configure("alternate", background="#F8FAFD")
        tv.tag_configure("warning", foreground=AMBER)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=scroll.set)
        tv.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        return frame, tv

    @staticmethod
    def _fill_table(tv, rows):
        current = tv.get_children()
        if current:
            tv.delete(*current)
        for i, row in enumerate(rows):
            tv.insert("", "end", values=row, tags=("alternate",) if i % 2 else ())

    def _structure_page(self, name, title, subtitle):
        page = tk.Frame(self.pages_holder, bg=BG, padx=24, pady=20)
        page.grid(row=0, column=0, sticky="nsew")
        page.columnconfigure(0, weight=1)
        header = tk.Frame(page, bg=BG)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        self._text(header, title, 21, True, INK, BG).pack(anchor="w")
        self._text(header, subtitle, 9, False, MUTED, BG).pack(anchor="w", pady=(5, 0))
        self.paginas[name] = page
        return page

    def _estructura(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        sidebar = tk.Frame(self, bg=NAVY, width=226)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)
        brand = tk.Frame(sidebar, bg=NAVY)
        brand.pack(fill="x", padx=19, pady=(29, 28))
        tk.Frame(brand, bg=BLUE, width=5, height=48).pack(side="left", padx=(0, 13))
        logos = tk.Frame(brand, bg=NAVY)
        logos.pack(side="left", fill="x")
        self._text(logos, "FLOTACORE", 17, True, WHITE, NAVY).pack(anchor="w")
        self._text(logos, "GESTIÓN DE FLOTAS", 8, True, "#9DB1D0", NAVY).pack(anchor="w", pady=(3, 0))
        tk.Frame(sidebar, bg="#2D3E5D", height=1).pack(fill="x", padx=18, pady=(0, 23))
        self._text(sidebar, "MÓDULOS", 8, True, "#849AB9", NAVY).pack(anchor="w", padx=23, pady=(0, 10))
        items = [("inicio", "Inicio", "01"), ("vehiculos", "Vehículos", "02"),
                 ("conductores", "Conductores", "03"), ("viajes", "Viajes", "04"),
                 ("reportes", "Reportes y servicios", "05")]
        for key, title, number in items:
            wrapper = tk.Frame(sidebar, bg=NAVY)
            wrapper.pack(fill="x", padx=10, pady=3)
            marker = tk.Frame(wrapper, bg=NAVY, width=4)
            marker.pack(side="left", fill="y")
            button = tk.Button(wrapper, text=f"{number}     {title}", anchor="w",
                               font=(FONT, 10, "bold"), fg="#BDD0E8", bg=NAVY,
                               activebackground=NAVY_LIGHT, activeforeground=WHITE,
                               relief="flat", bd=0, padx=14, pady=13,
                               cursor="hand2", command=lambda name=key: self.mostrar(name))
            button.pack(side="left", fill="x", expand=True)
            self.nav_botones[key] = (button, marker)
        tk.Frame(sidebar, bg=NAVY).pack(expand=True, fill="both")
        version = tk.Frame(sidebar, bg="#172944", padx=13, pady=13)
        version.pack(fill="x", padx=12, pady=(0, 15))
        self._text(version, "●  MOTOR CONECTADO", 8, True, "#5DE0AE", "#172944").pack(anchor="w")
        self._text(version, "C++  +  Python  ·  v3.0", 8, False, "#9BAFCC", "#172944").pack(anchor="w", pady=(6, 0))
        right = tk.Frame(self, bg=BG)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)
        top = tk.Frame(right, bg=WHITE, height=74, highlightbackground=LINE, highlightthickness=1)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_propagate(False)
        self._text(top, "Centro de operaciones", 12, True, INK).pack(side="left", padx=(26, 0), pady=20)
        self._button(top, "Guardar datos", self.guardar, compact=True).pack(side="right", padx=(0, 25), pady=14)
        self._text(top, "LOCAL  /  SIN CONEXIÓN", 8, True, MUTED).pack(side="right", padx=(8, 20))
        self.pages_holder = tk.Frame(right, bg=BG)
        self.pages_holder.grid(row=1, column=0, sticky="nsew")
        self.pages_holder.rowconfigure(0, weight=1)
        self.pages_holder.columnconfigure(0, weight=1)
        bottom = tk.Frame(right, bg=WHITE, height=36, highlightbackground=LINE, highlightthickness=1)
        bottom.grid(row=2, column=0, sticky="ew")
        self._text(bottom, "●", 9, True, GREEN).pack(side="left", padx=(25, 6))
        tk.Label(bottom, textvariable=self.estado, bg=WHITE, fg=MUTED, font=(FONT, 9)).pack(side="left", pady=6)
        self._text(bottom, "FlotaCore 3.0", 8, False, MUTED).pack(side="right", padx=24)

    def mostrar(self, page):
        self.pagina_actual = page
        self.paginas[page].tkraise()
        for name, (button, marker) in self.nav_botones.items():
            active = name == page
            button.configure(bg=NAVY_LIGHT if active else NAVY,
                             fg=WHITE if active else "#BDD0E8")
            marker.configure(bg=BLUE if active else NAVY)

    def _section_title(self, parent, title, subtitle=None):
        h = tk.Frame(parent, bg=WHITE)
        self._text(h, title, 12, True).pack(side="left")
        if subtitle:
            self._text(h, subtitle, 9, False, MUTED).pack(side="right")
        return h

    def _crear_inicio(self):
        page = self._structure_page("inicio", "Panel de operaciones", "Una vista clara de tus vehículos, viajes y mantenimientos.")
        page.rowconfigure(3, weight=1)
        kpis = tk.Frame(page, bg=BG)
        kpis.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        for i in range(4):
            kpis.columnconfigure(i, weight=1, uniform="kpis")
        self.kpis = {}
        cards = [("vehiculos", "TOTAL VEHÍCULOS", BLUE, "Unidades registradas"),
                 ("conductores", "CONDUCTORES", NAVY_LIGHT, "Personal registrado"),
                 ("activos", "VIAJES ACTIVOS", GREEN, "En ruta actualmente"),
                 ("alertas", "ALERTAS DE SERVICIO", AMBER, "Mantenimiento preventivo")]
        for i, (key, title, accent, subtitle) in enumerate(cards):
            card = self._panel(kpis, padx=16, pady=15)
            card.grid(row=0, column=i, sticky="nsew", padx=(0, 10 if i < 3 else 0))
            tk.Frame(card, bg=accent, width=32, height=4).pack(anchor="w", pady=(0, 11))
            self._text(card, title, 8, True, MUTED).pack(anchor="w")
            self.kpis[key] = tk.StringVar(value="0")
            tk.Label(card, textvariable=self.kpis[key], font=(FONT, 27, "bold"),
                     fg=INK, bg=WHITE).pack(anchor="w", pady=(4, 0))
            self._text(card, subtitle, 8, False, MUTED).pack(anchor="w", pady=(2, 0))
        bar = tk.Frame(page, bg="#E8F0FF", padx=17, pady=10)
        bar.grid(row=2, column=0, sticky="ew", pady=(0, 13))
        self._text(bar, "COSTO TOTAL ESTIMADO DE MANTENIMIENTO", 9, True, "#496693", "#E8F0FF").pack(side="left")
        self.costo_resumen = tk.StringVar(value="$0.00 MXN")
        tk.Label(bar, textvariable=self.costo_resumen, bg="#E8F0FF", fg=BLUE_DARK,
                 font=(FONT, 14, "bold")).pack(side="right")
        body = tk.Frame(page, bg=BG)
        body.grid(row=3, column=0, sticky="nsew")
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        activity = self._panel(body, padx=18, pady=18)
        activity.grid(row=0, column=0, sticky="nsew", padx=(0, 13))
        activity.columnconfigure(0, weight=1)
        activity.rowconfigure(2, weight=1)
        self._section_title(activity, "Viajes recientes", "Últimos movimientos").grid(row=0, column=0, sticky="ew")
        self._text(activity, "Historial de las rutas registradas en tu flota", 9, False, MUTED).grid(row=1, column=0, sticky="w", pady=(6, 13))
        box, self.trec = self._table(activity, [("id", "Viaje", 62), ("vehiculo", "Unidad", 67),
                                                ("ruta", "Ruta", 245), ("km", "Km", 100),
                                                ("estado", "Estado", 110)], height=8)
        box.grid(row=2, column=0, sticky="nsew")
        aside = tk.Frame(body, bg=BG)
        aside.grid(row=0, column=1, sticky="nsew")
        aside.columnconfigure(0, weight=1)
        status = self._panel(aside, padx=17, pady=11)
        status.grid(row=0, column=0, sticky="ew", pady=(0, 13))
        self._section_title(status, "Estado de las unidades").pack(fill="x", pady=(0, 7))
        self._text(status, "Disponibilidad de los vehículos", 9, False, MUTED).pack(anchor="w", pady=(0, 8))
        self.estado_barras = {}
        for label, key, color in [("Disponibles", "disponibles", GREEN),
                                  ("En viaje", "en_viaje", BLUE),
                                  ("En mantenimiento", "en_taller", AMBER)]:
            line = tk.Frame(status, bg=WHITE)
            line.pack(fill="x", pady=(0, 5))
            head = tk.Frame(line, bg=WHITE)
            head.pack(fill="x")
            self._text(head, label, 9, False, INK).pack(side="left")
            num = tk.StringVar(value="0")
            tk.Label(head, textvariable=num, font=(FONT, 9, "bold"), bg=WHITE, fg=INK).pack(side="right")
            track = tk.Frame(line, bg="#E8EEF7", height=7)
            track.pack(fill="x", pady=(5, 0))
            track.pack_propagate(False)
            fill = tk.Frame(track, bg=color)
            fill.place(x=0, y=0, relheight=1, relwidth=0)
            self.estado_barras[key] = (num, fill)
        quick = self._panel(aside, padx=17, pady=12)
        quick.grid(row=1, column=0, sticky="ew")
        self._section_title(quick, "Accesos rápidos").pack(fill="x", pady=(0, 5))
        self._text(quick, "Las tareas más frecuentes a un clic.", 9, False, MUTED).pack(anchor="w", pady=(0, 7))
        self._button(quick, "+ Registrar vehículo", lambda: self.mostrar("vehiculos"), compact=True).pack(fill="x", pady=(0, 5))
        self._button(quick, "Asignar un viaje", lambda: self.mostrar("viajes"), primary=False, compact=True).pack(fill="x", pady=(0, 5))
        self._button(quick, "Consultar reportes", lambda: self.mostrar("reportes"), primary=False, compact=True).pack(fill="x")

    def _crear_vehiculos(self):
        page = self._structure_page("vehiculos", "Vehículos", "Registra y consulta las unidades de tu flota.")
        page.rowconfigure(2, weight=1)
        form = self._panel(page, padx=18, pady=16)
        form.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        self._section_title(form, "Nuevo vehículo", "Camión, autobús o utilitario").pack(fill="x", pady=(0, 15))
        self.tipo = tk.StringVar(value="Camión")
        self.vdatos = {k: tk.StringVar(value=val) for k, val in [
            ("placa", ""), ("marca", ""), ("modelo", ""), ("extra1", "18000"), ("extra2", "3")]}
        fields = tk.Frame(form, bg=WHITE)
        fields.pack(fill="x")
        for col in range(5):
            fields.columnconfigure(col, weight=1, uniform="vf")
        entries = [("Tipo de vehículo", self.tipo, True), ("Placa", self.vdatos["placa"], False),
                   ("Marca", self.vdatos["marca"], False), ("Modelo", self.vdatos["modelo"], False)]
        for i, (label, var, combo) in enumerate(entries):
            cell, widget = self._field(fields, label, var, combo, ["Camión", "Autobús", "Utilitario"])
            cell.grid(row=0, column=i, sticky="ew", padx=(0, 12))
            if combo:
                widget.bind("<<ComboboxSelected>>", self._cambiar_tipo)
        self.extra1_label = tk.StringVar(value="Capacidad (kg)")
        self.extra2_label = tk.StringVar(value="Número de ejes")
        for i, (label, var) in enumerate([(self.extra1_label, self.vdatos["extra1"]),
                                          (self.extra2_label, self.vdatos["extra2"])], start=0):
            cell = tk.Frame(fields, bg=WHITE)
            cell.grid(row=1, column=i, sticky="ew", padx=(0, 12), pady=(13, 0))
            tk.Label(cell, textvariable=label, font=(FONT, 9, "bold"), fg=MUTED, bg=WHITE).pack(anchor="w", pady=(0, 6))
            self._entry(cell, var).pack(fill="x", ipady=6)
        self._button(form, "+ Registrar vehículo", self.registrar_vehiculo).pack(anchor="e", pady=(14, 0))
        inventory = self._panel(page, padx=16, pady=14)
        inventory.grid(row=2, column=0, sticky="nsew")
        inventory.rowconfigure(1, weight=1)
        inventory.columnconfigure(0, weight=1)
        head = tk.Frame(inventory, bg=WHITE)
        head.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self._text(head, "Inventario", 12, True).pack(side="left")
        self.buscar_placa = tk.StringVar()
        self.buscar_placa.trace_add("write", lambda *_: self._filtrar_vehiculos())
        self.filtro_estado = tk.StringVar(value="Todos")
        search = self._entry(head, self.buscar_placa, width=23)
        search.pack(side="right", ipady=5)
        self._text(head, "Buscar placa o marca", 9, False, MUTED).pack(side="right", padx=(8, 10))
        filter_widget = self._combo(head, self.filtro_estado,
                                    ["Todos", "Disponibles", "En viaje", "En mantenimiento"], width=17)
        filter_widget.pack(side="right", padx=(10, 0))
        filter_widget.bind("<<ComboboxSelected>>", lambda *_: self._filtrar_vehiculos())
        box, self.tv = self._table(inventory, [("id", "ID", 55), ("tipo", "Tipo", 115),
                                               ("placa", "Placa", 120), ("marca", "Marca", 150),
                                               ("modelo", "Modelo", 130), ("km", "Kilometraje", 120),
                                               ("estado", "Estado", 176)])
        box.grid(row=1, column=0, sticky="nsew")

    def _cambiar_tipo(self, _event=None):
        kind = self.tipo.get()
        labels = {"Camión": ("Capacidad (kg)", "Número de ejes", "18000", "3"),
                  "Autobús": ("Número de asientos", "Clima (1=sí, 0=no)", "42", "1"),
                  "Utilitario": ("Volumen (m³)", "Reservado (0)", "9.5", "0")}
        a, b, c, d = labels[kind]
        self.extra1_label.set(a)
        self.extra2_label.set(b)
        self.vdatos["extra1"].set(c)
        self.vdatos["extra2"].set(d)

    def _crear_conductores(self):
        page = self._structure_page("conductores", "Conductores", "Control de personal y disponibilidad para viajes.")
        page.rowconfigure(2, weight=1)
        form = self._panel(page, padx=18, pady=17)
        form.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        self._section_title(form, "Registrar conductor").pack(fill="x", pady=(0, 16))
        self.cdatos = {"nombre": tk.StringVar(), "licencia": tk.StringVar()}
        fields = tk.Frame(form, bg=WHITE)
        fields.pack(fill="x")
        fields.columnconfigure(0, weight=3)
        fields.columnconfigure(1, weight=2)
        cell, _ = self._field(fields, "Nombre completo", self.cdatos["nombre"])
        cell.grid(row=0, column=0, sticky="ew", padx=(0, 16))
        cell, _ = self._field(fields, "Número de licencia", self.cdatos["licencia"])
        cell.grid(row=0, column=1, sticky="ew")
        self._button(form, "+ Registrar conductor", self.registrar_conductor).pack(anchor="e", pady=(14, 0))
        panel = self._panel(page, padx=16, pady=14)
        panel.grid(row=2, column=0, sticky="nsew")
        panel.rowconfigure(1, weight=1)
        panel.columnconfigure(0, weight=1)
        self._section_title(panel, "Personal registrado").grid(row=0, column=0, sticky="ew", pady=(0, 12))
        box, self.tc = self._table(panel, [("id", "ID", 76), ("nombre", "Nombre", 350),
                                           ("licencia", "Licencia", 250), ("disponible", "Disponibilidad", 160)])
        box.grid(row=1, column=0, sticky="nsew")

    def _crear_viajes(self):
        page = self._structure_page("viajes", "Viajes", "Asigna rutas y finaliza los recorridos completados.")
        page.rowconfigure(3, weight=1)
        form = self._panel(page, padx=17, pady=14)
        form.grid(row=1, column=0, sticky="ew", pady=(0, 13))
        self._section_title(form, "Asignar nuevo viaje").pack(fill="x", pady=(0, 13))
        self.vveh, self.vcon = tk.StringVar(), tk.StringVar()
        self.vorigen, self.vdestino = tk.StringVar(value="Puebla"), tk.StringVar(value="Ciudad de México")
        fields = tk.Frame(form, bg=WHITE)
        fields.pack(fill="x")
        for i in range(4):
            fields.columnconfigure(i, weight=1, uniform="trip")
        trip_fields = [("Vehículo disponible", self.vveh, True),
                       ("Conductor disponible", self.vcon, True),
                       ("Origen", self.vorigen, False), ("Destino", self.vdestino, False)]
        for i, (label, var, combo) in enumerate(trip_fields):
            cell, w = self._field(fields, label, var, combo)
            cell.grid(row=0, column=i, sticky="ew", padx=(0, 12 if i < 3 else 0))
            if i == 0:
                self.lista_vehiculos = w
            if i == 1:
                self.lista_conductores = w
        self._button(form, "Asignar viaje", self.asignar_viaje).pack(anchor="e", pady=(12, 0))
        finish = self._panel(page, padx=17, pady=13)
        finish.grid(row=2, column=0, sticky="ew", pady=(0, 13))
        self._section_title(finish, "Finalizar viaje activo").pack(fill="x", pady=(0, 12))
        fields2 = tk.Frame(finish, bg=WHITE)
        fields2.pack(fill="x")
        fields2.columnconfigure(0, weight=3)
        fields2.columnconfigure(1, weight=1)
        self.vviaje = tk.StringVar()
        self.vkm = tk.StringVar(value="135")
        cell, self.lista_viajes = self._field(fields2, "Viaje en curso", self.vviaje, combo=True)
        cell.grid(row=0, column=0, sticky="ew", padx=(0, 15))
        cell, _ = self._field(fields2, "Kilómetros recorridos", self.vkm)
        cell.grid(row=0, column=1, sticky="ew")
        self._button(finish, "Finalizar viaje", self.finalizar_viaje, compact=True).pack(anchor="e", pady=(11, 0))
        panel = self._panel(page, padx=14, pady=12)
        panel.grid(row=3, column=0, sticky="nsew")
        panel.rowconfigure(1, weight=1)
        panel.columnconfigure(0, weight=1)
        self._section_title(panel, "Historial de viajes").grid(row=0, column=0, sticky="ew", pady=(0, 10))
        box, self.tvia = self._table(panel, [("id", "ID", 46), ("vehiculo", "Vehículo", 95),
                                             ("conductor", "Conductor", 100), ("origen", "Origen", 135),
                                             ("destino", "Destino", 145), ("km", "Km", 85),
                                             ("estado", "Estado", 120), ("consumo", "Litros estim.", 130)], height=8)
        box.grid(row=1, column=0, sticky="nsew")

    def _crear_reportes(self):
        page = self._structure_page("reportes", "Reportes y mantenimiento", "Costos, consumo y servicios de cada unidad.")
        page.rowconfigure(3, weight=1)
        report = self._panel(page, padx=16, pady=10)
        report.grid(row=1, column=0, sticky="ew", pady=(0, 13))
        self._section_title(report, "Consulta de vehículo").pack(fill="x", pady=(0, 7))
        row = tk.Frame(report, bg=WHITE)
        row.pack(fill="x")
        row.columnconfigure(0, weight=1)
        self.repv = tk.StringVar()
        cell, self.lista_reportes = self._field(row, "Seleccionar vehículo", self.repv, combo=True)
        cell.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self._button(row, "Consultar", self.consultar_reporte, compact=True).grid(row=0, column=1, sticky="se", pady=(0, 1))
        self.repv.trace_add("write", lambda *_: self._reporte_auto())
        detail = tk.Frame(report, bg="#F5F8FD", padx=13, pady=8)
        detail.pack(fill="x", pady=(10, 7))
        detail.columnconfigure(0, weight=1)
        detail.columnconfigure(1, weight=1)
        detail.columnconfigure(2, weight=1)
        self.reporte_titulo = tk.StringVar(value="Elige un vehículo para consultar su estado")
        tk.Label(detail, textvariable=self.reporte_titulo, bg="#F5F8FD", fg=INK,
                 font=(FONT, 10, "bold")).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))
        self.reporte_km = tk.StringVar(value="—")
        self.reporte_costo = tk.StringVar(value="—")
        self.reporte_consumo = tk.StringVar(value="—")
        for i, (title, var) in enumerate([("Kilometraje", self.reporte_km),
                                           ("Costo calculado", self.reporte_costo),
                                           ("Consumo / 100 km", self.reporte_consumo)]):
            cell = tk.Frame(detail, bg="#F5F8FD")
            cell.grid(row=1, column=i, sticky="w", padx=(0, 12))
            self._text(cell, title.upper(), 8, True, MUTED, "#F5F8FD").pack(anchor="w")
            tk.Label(cell, textvariable=var, bg="#F5F8FD", fg=INK,
                     font=(FONT, 14, "bold")).pack(anchor="w", pady=(3, 0))
        actions = tk.Frame(report, bg=WHITE)
        actions.pack(fill="x")
        self._button(actions, "Marcar en mantenimiento", lambda: self._cambiar_mantenimiento(True),
                     primary=False, compact=True).pack(side="left", padx=(0, 10))
        self._button(actions, "Marcar disponible", lambda: self._cambiar_mantenimiento(False),
                     primary=False, compact=True).pack(side="left")
        self.costo_total_rep = tk.StringVar(value="$0.00 MXN")
        tk.Label(actions, textvariable=self.costo_total_rep, fg=BLUE_DARK, bg=WHITE,
                 font=(FONT, 12, "bold")).pack(side="right")
        self._text(actions, "TOTAL FLOTA", 8, True, MUTED).pack(side="right", padx=(0, 10))

        service = self._panel(page, padx=16, pady=10)
        service.grid(row=2, column=0, sticky="ew", pady=(0, 13))
        self._section_title(service, "Registrar servicio").pack(fill="x", pady=(0, 7))
        fields = tk.Frame(service, bg=WHITE)
        fields.pack(fill="x")
        fields.columnconfigure(0, weight=1)
        fields.columnconfigure(1, weight=4)
        fields.columnconfigure(2, weight=1)
        self.rfecha = tk.StringVar(value=date.today().isoformat())
        self.rdescripcion = tk.StringVar(value="")
        self.rcosto = tk.StringVar(value="")
        for col, (title, var) in enumerate([("Fecha (AAAA-MM-DD)", self.rfecha),
                                             ("Descripción del servicio", self.rdescripcion),
                                             ("Costo (MXN)", self.rcosto)]):
            cell, _ = self._field(fields, title, var)
            cell.grid(row=0, column=col, sticky="ew", padx=(0, 12 if col < 2 else 0))
        self._button(service, "+ Registrar mantenimiento", self.registrar_mantenimiento, compact=True).pack(anchor="e", pady=(6, 0))
        hist = self._panel(page, padx=15, pady=10)
        hist.grid(row=3, column=0, sticky="nsew")
        hist.columnconfigure(0, weight=1)
        hist.rowconfigure(1, weight=1)
        self.hist_count = tk.StringVar(value="0 registros")
        history_header = tk.Frame(hist, bg=WHITE)
        history_header.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self._text(history_header, "Historial de servicios del vehículo", 12, True).pack(side="left")
        tk.Label(history_header, textvariable=self.hist_count, font=(FONT, 9),
                 fg=MUTED, bg=WHITE).pack(side="right")
        self._text(hist, "Se muestran únicamente los servicios del vehículo seleccionado.", 8, False, MUTED).grid(row=2, column=0, sticky="w", pady=(5, 0))
        box, self.tm = self._table(hist, [("veh", "Vehículo ID", 118), ("fecha", "Fecha", 155),
                                           ("desc", "Descripción", 290), ("costo", "Costo MXN", 135),
                                           ("km", "Km al servicio", 155)], height=6)
        box.grid(row=1, column=0, sticky="nsew")

    @staticmethod
    def _id_combo(variable):
        selection = variable.get()
        if not selection:
            raise ValueError("Selecciona una opción de la lista.")
        return int(selection.split(" — ")[0])

    def _accion(self, fn, text):
        try:
            result = fn()
            self.estado.set(text)
            self.actualizar_todo()
            return result
        except (ErrorMotor, ValueError, TypeError) as error:
            self.estado.set("No se completó la operación")
            messagebox.showerror("No se pudo completar", str(error), parent=self)
            return None
        except OSError as error:
            self.estado.set("Error de archivos")
            messagebox.showerror("Error de archivos", str(error), parent=self)
            return None

    def registrar_vehiculo(self):
        v = self.vdatos
        kind = {"Camión": 1, "Autobús": 2, "Utilitario": 3}[self.tipo.get()]
        self._accion(lambda: self.motor.registrar_vehiculo(
            kind, v["placa"].get(), v["marca"].get(), v["modelo"].get(),
            float(v["extra1"].get()), float(v["extra2"].get())), "Vehículo registrado correctamente")

    def registrar_conductor(self):
        self._accion(lambda: self.motor.registrar_conductor(
            self.cdatos["nombre"].get(), self.cdatos["licencia"].get()),
            "Conductor registrado correctamente")

    def asignar_viaje(self):
        self._accion(lambda: self.motor.asignar_viaje(self._id_combo(self.vveh),
                     self._id_combo(self.vcon), self.vorigen.get(), self.vdestino.get()),
                     "Viaje asignado correctamente")

    def finalizar_viaje(self):
        self._accion(lambda: self.motor.finalizar_viaje(self._id_combo(self.vviaje),
                     float(self.vkm.get())), "Viaje finalizado correctamente")

    def consultar_reporte(self):
        try:
            row = self.motor.reporte_vehiculo(self._id_combo(self.repv))
            self.reporte_titulo.set(f"{row[2]} · {row[1]}   |   {row[6].replace('_', ' ')}   |   Servicio preventivo: {row[5]}")
            self.reporte_km.set(f"{float(row[3]):,.2f} km")
            self.reporte_costo.set(f"${float(row[4]):,.2f} MXN")
            self.reporte_consumo.set(f"{float(row[7]):,.2f} litros")
        except (ErrorMotor, ValueError, IndexError) as error:
            messagebox.showerror("Reporte", str(error), parent=self)

    def _reporte_auto(self):
        if hasattr(self, "tm"):
            self._filtrar_mantenimientos()
        if self.repv.get():
            try:
                self.consultar_reporte()
            except Exception:
                pass

    def registrar_mantenimiento(self):
        self._accion(lambda: self.motor.registrar_mantenimiento(
            self._id_combo(self.repv), self.rfecha.get(), self.rdescripcion.get(),
            float(self.rcosto.get())), "Mantenimiento registrado correctamente")
        if self.repv.get():
            self.consultar_reporte()

    def _cambiar_mantenimiento(self, state):
        self._accion(lambda: self.motor.cambiar_estado_vehiculo(
            self._id_combo(self.repv), state), "Estado de mantenimiento actualizado")
        if self.repv.get():
            self.consultar_reporte()

    def _filtrar_vehiculos(self):
        search = self.buscar_placa.get().strip().casefold()
        wanted = self.filtro_estado.get()
        labels = {"Todos": None, "Disponibles": "DISPONIBLE", "En viaje": "EN_VIAJE",
                  "En mantenimiento": "EN_MANTENIMIENTO"}
        state = labels.get(wanted)
        self._fill_table(self.tv, [v for v in self.vehiculos
                                   if (not search or search in " ".join(v).casefold())
                                   and (state is None or v[6] == state)])

    def _filtrar_mantenimientos(self):
        selection = self.repv.get().split(" — ")[0].strip()
        rows = [row for row in self.mantenimientos if row and row[0] == selection]
        self._fill_table(self.tm, rows)
        self.hist_count.set(f"{len(rows)} servicio(s) del vehículo")

    @staticmethod
    def _set_combo_options(combo, variable, entries):
        before = variable.get()
        combo["values"] = entries
        variable.set(before if before in entries else (entries[0] if entries else ""))

    def actualizar_todo(self):
        self.vehiculos = self.motor.listar_vehiculos()
        self.conductores = self.motor.listar_conductores()
        self.viajes = self.motor.listar_viajes()
        self.mantenimientos = self.motor.listar_mantenimientos()
        self._filtrar_vehiculos()
        self._fill_table(self.tc, [[*c[:3], "Disponible" if c[3] == "1" else "En viaje"]
                                   for c in self.conductores])
        fuel = {}
        for trip in self.viajes:
            try:
                fuel[trip[0]] = f"{self.motor.consumo_viaje(int(trip[0])):,.2f}"
            except ErrorMotor:
                fuel[trip[0]] = "—"
        self._fill_table(self.tvia, [v + [fuel[v[0]]] for v in self.viajes])
        self._filtrar_mantenimientos()
        self._fill_table(self.trec, [[v[0], v[1], f"{v[3]}  →  {v[4]}", v[5],
                                           v[6].capitalize()] for v in reversed(self.viajes[-10:])])
        self._set_combo_options(self.lista_vehiculos, self.vveh,
                      [f"{v[0]} — {v[2]} ({v[1]})" for v in self.vehiculos if v[6] == "DISPONIBLE"])
        self._set_combo_options(self.lista_conductores, self.vcon,
                      [f"{c[0]} — {c[1]}" for c in self.conductores if c[3] == "1"])
        self._set_combo_options(self.lista_viajes, self.vviaje,
                      [f"{v[0]} — {v[3]} → {v[4]}" for v in self.viajes if v[6] == "ACTIVO"])
        self._set_combo_options(self.lista_reportes, self.repv,
                      [f"{v[0]} — {v[2]} ({v[1]})" for v in self.vehiculos])
        self.kpis["vehiculos"].set(str(len(self.vehiculos)))
        self.kpis["conductores"].set(str(len(self.conductores)))
        self.kpis["activos"].set(str(sum(v[6] == "ACTIVO" for v in self.viajes)))
        alerts = 0
        for vehicle in self.vehiculos:
            try:
                alerts += (self.motor.reporte_vehiculo(int(vehicle[0]))[5] == "SI")
            except (ErrorMotor, IndexError):
                pass
        self.kpis["alertas"].set(str(alerts))
        counts = {
            "disponibles": sum(v[6] == "DISPONIBLE" for v in self.vehiculos),
            "en_viaje": sum(v[6] == "EN_VIAJE" for v in self.vehiculos),
            "en_taller": sum(v[6] == "EN_MANTENIMIENTO" for v in self.vehiculos),
        }
        total_vehiculos = max(len(self.vehiculos), 1)
        for key, (variable, fill) in self.estado_barras.items():
            variable.set(str(counts[key]))
            fill.place_configure(relwidth=counts[key] / total_vehiculos)
        total = self.motor.costo_total()
        self.costo_resumen.set(f"${total:,.2f} MXN")
        self.costo_total_rep.set(f"${total:,.2f} MXN")

    def guardar(self):
        self._accion(self.motor.guardar, "Datos guardados en archivos .dat")

    def al_cerrar(self):
        try:
            self.motor.guardar()
        except (ErrorMotor, OSError) as error:
            if not messagebox.askyesno("No se pudieron guardar los datos",
                                       f"{error}\n¿Cerrar sin guardar?", parent=self):
                return
        self.motor.cerrar()
        self.destroy()



# ====================================================================
# FlotaCore 4.0 | Corporate Edition
# Capa visual independiente: conserva MotorFlotaPy, la API C y data/.
# Sin dependencias externas: Tkinter, ZIP y reportes nativos de Python.
# ====================================================================
import io
import math
import re
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from tkinter import filedialog
from xml.sax.saxutils import escape as xml_escape

MIDNIGHT = '#0B1630'
SIDEBAR = '#101D35'
SIDE_ACTIVE = '#213454'
SURFACE = '#F3F5F9'
NAV_TEXT = '#B2C4DF'
STEEL = '#65758D'
ACCENT = '#3869E9'
TEAL = '#0E937C'
GOLD = '#C48A32'
VIOLET = '#8062D1'
LIGHT_BORDER = '#E2E8F1'
CARD_BG = '#FFFFFF'


class CorporateChart(tk.Canvas):
    """Gráfica nativa, sin matplotlib ni conexión a internet."""
    def __init__(self, parent, chart_type='donut', **kwargs):
        super().__init__(parent, bg=CARD_BG, highlightthickness=0, bd=0, **kwargs)
        self.chart_type = chart_type
        self.data = []
        self.bind('<Configure>', lambda _e: self.render())

    def set_data(self, data):
        self.data = list(data)
        self.render()

    def render(self):
        self.delete('all')
        w, h = max(self.winfo_width(), 200), max(self.winfo_height(), 120)
        if self.chart_type == 'donut':
            radius = min(h - 32, w * .44, 180) / 2
            cx = min(w * .30, 170)
            cy = h / 2
            arc = [cx-radius,cy-radius,cx+radius,cy+radius]
            total = sum(max(0, v) for _,v,_ in self.data)
            self.create_oval(*arc, outline='#E7EDF5', width=19)
            a = 90
            for label, value, color in self.data:
                if value > 0 and total:
                    extent = -359.7 * value/total
                    self.create_arc(*arc, start=a, extent=extent, style='arc',
                                    outline=color, width=19)
                    a += extent
            self.create_text(cx,cy-7,text=str(int(total)),font=(FONT,23,'bold'),fill=MIDNIGHT)
            self.create_text(cx,cy+18,text='UNIDADES',font=(FONT,8,'bold'),fill=STEEL)
            lx = min(w * .58, 290)
            ly = max((h-26*len(self.data))/2,12)
            for i,(label,value,color) in enumerate(self.data):
                y = ly+i*26
                self.create_oval(lx,y+4,lx+10,y+14, fill=color,outline='')
                self.create_text(lx+17,y+9,text=label,anchor='w',font=(FONT,9),fill=STEEL)
                self.create_text(w-12,y+9,text=str(int(value)),anchor='e',font=(FONT,10,'bold'),fill=MIDNIGHT)
        else:
            entries = self.data[:6]
            if not entries:
                self.create_text(w/2,h/2,text='Aún no hay datos para mostrar',fill=STEEL,font=(FONT,10))
                return
            left, right = 18, 88
            top, bottom = 15, 19
            usable = w-left-right
            step = max(27,(h-top-bottom)/len(entries))
            maxval = max([v for _,v,_ in entries] + [1])
            for i,(label,value,color) in enumerate(entries):
                y = top+i*step
                self.create_text(left,y+8,text=str(label)[:22],anchor='w',font=(FONT,9),fill=STEEL)
                bx, by = min(150,w*.29), y+21
                bw = max(30,w-bx-right)
                self.create_rectangle(bx,by,bx+bw,by+11,fill='#E8EEF6',outline='')
                self.create_rectangle(bx,by,bx+bw*max(0,value)/maxval,by+11,fill=color,outline='')
                self.create_text(w-11,by+5,text=f'${value:,.0f}',anchor='e',font=(FONT,9,'bold'),fill=MIDNIGHT)


def _xlsx_bytes(sheets):
    """Genera Excel real (.xlsx) sin openpyxl. Cada hoja recibe encabezados y filas."""
    from xml.sax.saxutils import quoteattr
    def cell_content(value):
        if isinstance(value,(float,int)) and not isinstance(value,bool) and math.isfinite(float(value)):
            return f'<v>{value}</v>', ''
        txt=xml_escape(str(value if value is not None else ''))
        return f'<is><t xml:space="preserve">{txt}</t></is>', ' t="inlineStr"'
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>' + ''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1,len(sheets)+1))+'</Types>')
        z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/_rels/workbook.xml.rels','<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1,len(sheets)+1)) + f'<Relationship Id="rId{len(sheets)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr('xl/styles.xml','<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF182E52"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFill="1" applyFont="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
        wb='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
        for i,(name,head,rows) in enumerate(sheets,1):
            wb+=f'<sheet name={quoteattr(name[:31])} sheetId="{i}" r:id="rId{i}"/>'
            out=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"/></sheetViews><sheetFormatPr defaultRowHeight="16"/><sheetData>']
            for r_idx,items in enumerate([head]+rows,1):
                out.append(f'<row r="{r_idx}">')
                for c_idx,item in enumerate(items):
                    col=''; n=c_idx+1
                    while n:
                        n,rem=divmod(n-1,26);col=chr(65+rem)+col
                    value,ty=cell_content(item)
                    style=' s="1"' if r_idx==1 else ''
                    out.append(f'<c r="{col}{r_idx}"{ty}{style}>{value}</c>')
                out.append('</row>')
            out.append('</sheetData></worksheet>')
            z.writestr(f'xl/worksheets/sheet{i}.xml',''.join(out))
        z.writestr('xl/workbook.xml',wb+'</sheets></workbook>')
    return buffer.getvalue()


def _pdf_bytes(title, sections):
    """PDF multipágina sencillo generado con primitivas PDF de la biblioteca estándar."""
    W,H=595,842
    pages=[]
    lines=[]
    y=760
    def ascii_pdf(text):
        s=str(text).replace('→','->').replace('—','-').replace('●','*').replace('³','3')
        s=s.encode('latin-1','replace').decode('latin-1')
        return s.replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
    def t(x,yy,value,size=10,color=(.17,.24,.36),bold=False):
        r,g,b=color
        lines.append(f'BT /F{2 if bold else 1} {size} Tf {r:.3f} {g:.3f} {b:.3f} rg {x:.1f} {yy:.1f} Td ({ascii_pdf(value)}) Tj ET')
    def new_page():
        nonlocal y,lines
        if lines: pages.append('\n'.join(lines).encode('latin-1','replace'))
        lines=['0.06 0.11 0.20 rg 0 793 595 49 re f','0.22 0.42 0.92 rg 0 789 595 4 re f']
        t(36,811,'FLOTACORE  /  CORPORATE EDITION',11,(1,1,1),True)
        t(38,771,title,16,(.08,.17,.31),True)
        t(38,752,'Informe generado: '+datetime.now().strftime('%d/%m/%Y %H:%M'),8)
        y=724
    new_page()
    for heading,headers,rows in sections:
        if y<120: new_page()
        t(38,y,heading,12,(.08,.17,.31),True);y-=24
        header_text='  |  '.join(str(h) for h in headers)
        if len(header_text)>115:header_text=header_text[:112]+'...'
        t(38,y,header_text,7,(.20,.36,.64),True);y-=16
        for row in rows:
            if y<68:new_page()
            cell_text='  |  '.join(str(c) for c in row)
            if len(cell_text)>128: cell_text=cell_text[:125]+'...'
            t(38,y,cell_text,8)
            y-=14
        y-=19
    if lines:pages.append('\n'.join(lines).encode('latin-1','replace'))
    objs=[]
    def put(body):
        objs.append(body)
        return len(objs)
    font1=put(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>')
    font2=put(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>')
    pages_ref=put(b'')
    refs=[]
    for page in pages:
        stream=put(b'<< /Length '+str(len(page)).encode()+b' >>\nstream\n'+page+b'\nendstream')
        ref=put(f'<< /Type /Page /Parent {pages_ref} 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 {font1} 0 R /F2 {font2} 0 R >> >> /Contents {stream} 0 R >>'.encode())
        refs.append(ref)
    objs[pages_ref-1]=f'<< /Type /Pages /Count {len(refs)} /Kids ['+' '.join(f'{r} 0 R' for r in refs)+'] >>'
    objs[pages_ref-1]=objs[pages_ref-1].encode()
    catalog=put(f'<< /Type /Catalog /Pages {pages_ref} 0 R >>'.encode())
    result=bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n');offsets=[0]
    for i,body in enumerate(objs,1):
        offsets.append(len(result))
        result+=f'{i} 0 obj\n'.encode()+body+b'\nendobj\n'
    st=len(result)
    result+=f'xref\n0 {len(objs)+1}\n0000000000 65535 f \n'.encode()
    for pos in offsets[1:]:result+=f'{pos:010d} 00000 n \n'.encode()
    result+=f'trailer << /Size {len(objs)+1} /Root {catalog} 0 R >>\nstartxref\n{st}\n%%EOF'.encode()
    return bytes(result)

class FlotaCoreCorporate(Aplicacion):
    """Interfaz v4 que reutiliza íntegramente las operaciones validadas de v3."""

    def _estilos(self):
        st=ttk.Style(self)
        st.theme_use('clam')
        st.configure('FC.Treeview',background=WHITE,foreground=MIDNIGHT,
                     fieldbackground=WHITE,rowheight=36,borderwidth=0,font=(FONT,9))
        st.map('FC.Treeview',background=[('selected','#DDEAFE')],foreground=[('selected',MIDNIGHT)])
        st.configure('FC.Treeview.Heading',background='#EDF2F8',foreground='#4F6180',
                     relief='flat',font=(FONT,9,'bold'),padding=(13,12))
        st.configure('FC.TCombobox',padding=(9,7),font=(FONT,10))
        st.map('FC.TCombobox',fieldbackground=[('readonly',WHITE)],
               selectbackground=[('readonly',WHITE)],selectforeground=[('readonly',MIDNIGHT)])
        st.configure('FC.Vertical.TScrollbar',background='#D1DBE8',troughcolor=WHITE)

    def _button(self,parent,text,command,primary=True,danger=False,compact=False):
        bg = RED if danger else (ACCENT if primary else '#EFF3F9')
        fg = WHITE if (primary or danger) else MIDNIGHT
        active = '#B34145' if danger else ('#2855C7' if primary else '#E3EAF3')
        btn=tk.Button(parent,text=text,command=command,bg=bg,fg=fg,
                      activebackground=active,activeforeground=fg,
                      font=(FONT,9,'bold'),relief='flat',bd=0,cursor='hand2',
                      padx=13 if compact else 18,pady=9 if compact else 11,
                      highlightthickness=0)
        btn.bind('<Enter>',lambda _e:btn.config(bg=active))
        btn.bind('<Leave>',lambda _e:btn.config(bg=bg))
        return btn

    def _panel(self,parent,**kwargs):
        return tk.Frame(parent,bg=WHITE,highlightbackground=LIGHT_BORDER,
                        highlightthickness=1,bd=0,**kwargs)

    def _entry(self,parent,variable,width=18):
        return tk.Entry(parent,textvariable=variable,bg=WHITE,fg=MIDNIGHT,
                        insertbackground=MIDNIGHT,relief='solid',bd=1,
                        highlightbackground=LIGHT_BORDER,highlightcolor=ACCENT,
                        highlightthickness=1,font=(FONT,10),width=width)

    def _structure_page(self,name,title,subtitle):
        page=tk.Frame(self.pages_holder,bg=SURFACE,padx=23,pady=17)
        page.grid(row=0,column=0,sticky='nsew')
        page.columnconfigure(0,weight=1)
        h=tk.Frame(page,bg=SURFACE)
        h.grid(row=0,column=0,sticky='ew',pady=(0,15))
        self._text(h,title,21,True,MIDNIGHT,SURFACE).pack(anchor='w')
        self._text(h,subtitle,9,False,STEEL,SURFACE).pack(anchor='w',pady=(4,0))
        self.paginas[name]=page
        return page

    def _estructura(self):
        self.geometry('1370x850')
        self.minsize(1140,760)
        self.configure(bg=SURFACE)
        self.grid_rowconfigure(0,weight=1)
        self.grid_columnconfigure(1,weight=1)
        side=tk.Frame(self,bg=SIDEBAR,width=240)
        side.grid(row=0,column=0,sticky='ns')
        side.grid_propagate(False)
        logo=tk.Frame(side,bg=SIDEBAR)
        logo.pack(fill='x',padx=23,pady=(29,26))
        tk.Frame(logo,bg=ACCENT,width=4,height=43).pack(side='left',padx=(0,13))
        lc=tk.Frame(logo,bg=SIDEBAR);lc.pack(side='left')
        self._text(lc,'FLOTACORE',17,True,WHITE,SIDEBAR).pack(anchor='w')
        self._text(lc,'CORPORATE EDITION',8,True,'#829DBF',SIDEBAR).pack(anchor='w',pady=(4,0))
        tk.Frame(side,height=1,bg='#2B3A53').pack(fill='x',padx=22,pady=(0,23))
        self._text(side,'WORKSPACE  /  MÓDULOS',8,True,'#8196B6',SIDEBAR).pack(anchor='w',padx=25,pady=(0,10))
        self.nav_botones={}
        menus=[('inicio','Dashboard','▣'),('vehiculos','Vehículos','▤'),
               ('conductores','Conductores','♙'),('viajes','Viajes','⇢'),
               ('reportes','Mantenimiento','◇'),('analitica','Analítica','▥')]
        for key,label,symbol in menus:
            wr=tk.Frame(side,bg=SIDEBAR)
            wr.pack(fill='x',padx=11,pady=3)
            marker=tk.Frame(wr,bg=SIDEBAR,width=4)
            marker.pack(side='left',fill='y')
            btn=tk.Button(wr,text=f'{symbol}     {label}',anchor='w',
                          font=(FONT,10,'bold'),fg=NAV_TEXT,bg=SIDEBAR,
                          activebackground=SIDE_ACTIVE,activeforeground=WHITE,
                          relief='flat',bd=0,padx=16,pady=12,cursor='hand2',
                          command=lambda name=key:self.mostrar(name))
            btn.pack(side='left',fill='x',expand=True)
            self.nav_botones[key]=(btn,marker)
        tk.Frame(side,bg=SIDEBAR).pack(fill='both',expand=True)
        foot=tk.Frame(side,bg='#192B46',padx=15,pady=15)
        foot.pack(fill='x',padx=12,pady=(0,13))
        self._text(foot,'●  MOTOR CONECTADO',8,True,'#5BE4B6','#192B46').pack(anchor='w')
        self._text(foot,'C++ / Python    ·    v4.0',8,False,'#A3B7D0','#192B46').pack(anchor='w',pady=(7,0))
        self._text(foot,'Datos locales · Privado',8,False,'#8197B2','#192B46').pack(anchor='w',pady=(3,0))
        right=tk.Frame(self,bg=SURFACE)
        right.grid(row=0,column=1,sticky='nsew')
        right.columnconfigure(0,weight=1);right.rowconfigure(1,weight=1)
        top=tk.Frame(right,bg=WHITE,height=72,highlightbackground=LIGHT_BORDER,highlightthickness=1)
        top.grid(row=0,column=0,sticky='ew');top.grid_propagate(False)
        self._text(top,'Centro de operaciones',12,True,MIDNIGHT).pack(side='left',padx=25)
        self._button(top,'Guardar cambios',self.guardar,compact=True).pack(side='right',padx=(8,23),pady=14)
        self._button(top,'Exportar ▾',self._menu_export,primary=False,compact=True).pack(side='right',padx=(8,0),pady=14)
        self._button(top,'Respaldar',self.crear_respaldo,primary=False,compact=True).pack(side='right',padx=(8,0),pady=14)
        self._text(top,'●  LOCAL',8,True,TEAL).pack(side='right',padx=(0,13))
        self.pages_holder=tk.Frame(right,bg=SURFACE)
        self.pages_holder.grid(row=1,column=0,sticky='nsew')
        self.pages_holder.rowconfigure(0,weight=1)
        self.pages_holder.columnconfigure(0,weight=1)
        btm=tk.Frame(right,bg=WHITE,height=33,highlightbackground=LIGHT_BORDER,highlightthickness=1)
        btm.grid(row=2,column=0,sticky='ew')
        self._text(btm,'●',10,True,TEAL).pack(side='left',padx=(25,7))
        tk.Label(btm,textvariable=self.estado,bg=WHITE,fg=STEEL,font=(FONT,9)).pack(side='left')
        self._text(btm,'FLOTACORE  /  4.0 CORPORATE',8,True,STEEL).pack(side='right',padx=22)
        self._crear_analitica()  # Página extra, compatible con __init__ de v3

    def mostrar(self,page):
        self.pagina_actual=page
        self.paginas[page].tkraise()
        for name,(btn,marker) in self.nav_botones.items():
            active=(name==page)
            btn.config(bg=SIDE_ACTIVE if active else SIDEBAR,
                       fg=WHITE if active else NAV_TEXT)
            marker.config(bg=ACCENT if active else SIDEBAR)

    def _crear_inicio(self):
        page=self._structure_page('inicio','Executive dashboard',
                                  'Indicadores operativos y visibilidad de la flota en tiempo real local.')
        page.rowconfigure(3,weight=2)
        page.rowconfigure(4,weight=2)
        hero=tk.Frame(page,bg=MIDNIGHT,height=77,padx=21,pady=14)
        hero.grid(row=1,column=0,sticky='ew',pady=(0,13))
        hero.grid_propagate(False)
        left=tk.Frame(hero,bg=MIDNIGHT);left.pack(side='left',fill='both',expand=True)
        self._text(left,'CONTROL TOTAL DE TU OPERACIÓN',9,True,'#9BB8EA',MIDNIGHT).pack(anchor='w')
        self._text(left,'Decisiones claras. Unidades bajo control.',15,True,WHITE,MIDNIGHT).pack(anchor='w',pady=(5,0))
        self._button(hero,'Ver analítica  →',lambda:self.mostrar('analitica'),compact=True).pack(side='right',pady=3)
        self._button(hero,'Nuevo viaje',lambda:self.mostrar('viajes'),primary=False,compact=True).pack(side='right',padx=(0,9),pady=3)
        krow=tk.Frame(page,bg=SURFACE);krow.grid(row=2,column=0,sticky='ew',pady=(0,13))
        for i in range(4):krow.columnconfigure(i,weight=1,uniform='kpi')
        self.kpis={}
        for i,(key,title,color,desc) in enumerate([
            ('vehiculos','UNIDADES TOTALES',ACCENT,'Inventario activo'),
            ('conductores','PERSONAL',VIOLET,'Conductores registrados'),
            ('activos','VIAJES ACTIVOS',TEAL,'Operaciones en curso'),
            ('alertas','SERVICIOS PENDIENTES',GOLD,'Alertas preventivas')]):
            card=self._panel(krow,padx=15,pady=10)
            card.grid(row=0,column=i,sticky='nsew',padx=(0,11 if i<3 else 0))
            self._text(card,'━  '+title,8,True,color).pack(anchor='w')
            self.kpis[key]=tk.StringVar(value='0')
            tk.Label(card,textvariable=self.kpis[key],bg=WHITE,fg=MIDNIGHT,
                     font=(FONT,25,'bold')).pack(anchor='w',pady=(3,0))
            self._text(card,desc,8,False,STEEL).pack(anchor='w')
        charts=tk.Frame(page,bg=SURFACE)
        charts.grid(row=3,column=0,sticky='nsew',pady=(0,13))
        charts.columnconfigure(0,weight=1);charts.columnconfigure(1,weight=1)
        charts.rowconfigure(0,weight=1)
        comp=self._panel(charts,padx=17,pady=11)
        comp.grid(row=0,column=0,sticky='nsew',padx=(0,12))
        comp.columnconfigure(0,weight=1);comp.rowconfigure(1,weight=1)
        self._section_title(comp,'Composición de la flota','Por tipo de vehículo').grid(row=0,column=0,sticky='ew')
        self.chart_donut=CorporateChart(comp,'donut',height=170)
        self.chart_donut.grid(row=1,column=0,sticky='nsew',pady=(4,0))
        money=self._panel(charts,padx=17,pady=11)
        money.grid(row=0,column=1,sticky='nsew')
        money.columnconfigure(0,weight=1);money.rowconfigure(1,weight=1)
        self._section_title(money,'Costo de mantenimiento','Estimación por unidad').grid(row=0,column=0,sticky='ew')
        self.chart_money=CorporateChart(money,'bars',height=170)
        self.chart_money.grid(row=1,column=0,sticky='nsew')
        recent=tk.Frame(page,bg=SURFACE)
        recent.grid(row=4,column=0,sticky='nsew')
        recent.columnconfigure(0,weight=3);recent.columnconfigure(1,weight=2)
        recent.rowconfigure(0,weight=1)
        table=self._panel(recent,padx=15,pady=12)
        table.grid(row=0,column=0,sticky='nsew',padx=(0,12))
        table.columnconfigure(0,weight=1);table.rowconfigure(1,weight=1)
        self._section_title(table,'Actividad reciente','Últimos viajes registrados').grid(row=0,column=0,sticky='ew',pady=(0,8))
        box,self.trec=self._table(table,[('id','ID',46),('vehiculo','Unidad',67),('ruta','Ruta',180),
                                       ('km','Km',68),('estado','Estado',94)],height=4)
        box.grid(row=1,column=0,sticky='nsew')
        aside=self._panel(recent,padx=16,pady=11)
        aside.grid(row=0,column=1,sticky='nsew')
        self._section_title(aside,'Situación operativa','Estado actual').pack(fill='x')
        self.estado_barras={}
        for title,key,color in [('Disponibles','disponibles',TEAL),('En viaje','en_viaje',ACCENT),
                                ('En mantenimiento','en_taller',GOLD)]:
            group=tk.Frame(aside,bg=WHITE);group.pack(fill='x',pady=(7,0))
            head=tk.Frame(group,bg=WHITE);head.pack(fill='x')
            self._text(head,title,9,False,STEEL).pack(side='left')
            v=tk.StringVar(value='0')
            tk.Label(head,textvariable=v,font=(FONT,9,'bold'),fg=MIDNIGHT,bg=WHITE).pack(side='right')
            track=tk.Frame(group,bg='#E8EEF7',height=5);track.pack(fill='x',pady=(5,0))
            fill=tk.Frame(track,bg=color);fill.place(x=0,y=0,relheight=1,relwidth=0)
            self.estado_barras[key]=(v,fill)
        self.costo_resumen=tk.StringVar(value='$0.00 MXN')
        low=tk.Frame(aside,bg=WHITE);low.pack(fill='x',pady=(12,0))
        self._text(low,'COSTO ESTIMADO DE LA FLOTA',8,True,STEEL).pack(anchor='w')
        tk.Label(low,textvariable=self.costo_resumen,bg=WHITE,fg=ACCENT,
                 font=(FONT,14,'bold')).pack(anchor='w',pady=(3,0))

    def _crear_analitica(self):
        page=self._structure_page('analitica','Business intelligence',
                       'Gráficas de operación y costos calculadas con los registros locales.')
        page.rowconfigure(2,weight=1)
        top=tk.Frame(page,bg=SURFACE)
        top.grid(row=1,column=0,sticky='ew',pady=(0,14))
        top.columnconfigure(0,weight=1)
        card=self._panel(top,padx=20,pady=14)
        card.grid(row=0,column=0,sticky='ew')
        self._text(card,'RESUMEN FINANCIERO / OPERATIVO',9,True,STEEL).pack(anchor='w')
        metrics=tk.Frame(card,bg=WHITE);metrics.pack(fill='x',pady=(8,0))
        for i in range(4):metrics.columnconfigure(i,weight=1,uniform='x')
        self.analytics_vars={}
        for i,(key,title) in enumerate([('costos','Costo de mantenimiento'),('km','Km recorridos'),
                                        ('viajes','Viajes finalizados'),('servicios','Servicios registrados')]):
            cell=tk.Frame(metrics,bg=WHITE);cell.grid(row=0,column=i,sticky='ew',padx=(0,9))
            self._text(cell,title,9,False,STEEL).pack(anchor='w')
            var=tk.StringVar(value='—');self.analytics_vars[key]=var
            tk.Label(cell,textvariable=var,bg=WHITE,fg=MIDNIGHT,
                     font=(FONT,18,'bold')).pack(anchor='w',pady=(4,0))
        main=tk.Frame(page,bg=SURFACE)
        main.grid(row=2,column=0,sticky='nsew')
        main.columnconfigure(0,weight=1);main.columnconfigure(1,weight=1)
        main.rowconfigure(0,weight=1);main.rowconfigure(1,weight=1)
        blocks=[('Distribución de la flota','Por tipo','donut','analysis_types',0,0),
                ('Estados operativos','Disponibilidad','donut','analysis_status',0,1),
                ('Inversión de mantenimiento','Costo estimado por unidad','bars','analysis_cost',1,0),
                ('Servicios registrados','Costo registrado por unidad','bars','analysis_services',1,1)]
        for title,subtitle,mode,attr,r,c in blocks:
            pane=self._panel(main,padx=17,pady=12)
            pane.grid(row=r,column=c,sticky='nsew',padx=(0,12 if c==0 else 0),pady=(0,12 if r==0 else 0))
            pane.columnconfigure(0,weight=1);pane.rowconfigure(1,weight=1)
            self._section_title(pane,title,subtitle).grid(row=0,column=0,sticky='ew')
            chart=CorporateChart(pane,mode,height=180)
            chart.grid(row=1,column=0,sticky='nsew')
            setattr(self,attr,chart)

    def _crear_reportes(self):
        super()._crear_reportes()
        # La exportación está en la barra superior; reporte sigue siendo compatible
        # con el formulario, el historial y las reglas originales.

    def _filtrar_vehiculos(self):
        super()._filtrar_vehiculos()
        for item in self.tv.get_children():
            values=self.tv.item(item,'values')
            if len(values)>6:
                state=values[6]
                tag='free' if state=='DISPONIBLE' else 'busy' if state=='EN_VIAJE' else 'service'
                self.tv.item(item,tags=(tag,))
        self.tv.tag_configure('free',foreground='#126953')
        self.tv.tag_configure('busy',foreground='#3155A4')
        self.tv.tag_configure('service',foreground='#986317')

    def actualizar_todo(self):
        super().actualizar_todo()
        # Datos derivados exclusivamente del motor; nunca se escriben archivos aquí.
        types=Counter(v[1] for v in self.vehiculos)
        status=Counter(v[6] for v in self.vehiculos)
        type_data=[('Camiones',types['CAMION'],ACCENT),('Autobuses',types['AUTOBUS'],TEAL),
                   ('Utilitarios',types['UTILITARIO'],GOLD)]
        state_data=[('Disponibles',status['DISPONIBLE'],TEAL),('En viaje',status['EN_VIAJE'],ACCENT),
                    ('Mantenimiento',status['EN_MANTENIMIENTO'],GOLD)]
        breakdown=[]
        for v in self.vehiculos:
            try:
                cost=float(self.motor.reporte_vehiculo(int(v[0]))[4])
            except (ErrorMotor,ValueError,IndexError): cost=0
            breakdown.append((v[2],cost,ACCENT))
        breakdown.sort(key=lambda r:r[1],reverse=True)
        costs={}
        for m in self.mantenimientos:
            try:costs[m[0]]=costs.get(m[0],0)+float(m[3])
            except (IndexError,ValueError):pass
        registered=[(v[2],costs.get(v[0],0),GOLD) for v in self.vehiculos]
        registered.sort(key=lambda r:r[1],reverse=True)
        self.chart_donut.set_data(type_data)
        self.chart_money.set_data(breakdown)
        self.analysis_types.set_data(type_data)
        self.analysis_status.set_data(state_data)
        self.analysis_cost.set_data(breakdown)
        self.analysis_services.set_data(registered)
        self.analytics_vars['costos'].set(f'${self.motor.costo_total():,.2f}')
        self.analytics_vars['km'].set(f'{sum(float(v[5]) for v in self.vehiculos):,.1f} km')
        self.analytics_vars['viajes'].set(str(sum(v[6]=='FINALIZADO' for v in self.viajes)))
        self.analytics_vars['servicios'].set(str(len(self.mantenimientos)))

    @staticmethod
    def _carpeta_exportacion():
        # En WSL guarda por defecto en Downloads de Windows, no en /home.
        source=Path(__file__).resolve()
        parts=source.parts
        try:
            ix=parts.index('Users')
            win_downloads=Path(*parts[:ix+2])/'Downloads'
            if win_downloads.is_dir():
                return str(win_downloads)
        except ValueError:
            pass
        return str(Path.home())

    def _menu_export(self):
        menu=tk.Menu(self,tearoff=False,bg=WHITE,fg=MIDNIGHT,font=(FONT,10),
                     activebackground='#DCE7F9',activeforeground=MIDNIGHT)
        menu.add_command(label='Exportar Excel (.xlsx)',command=self.exportar_excel)
        menu.add_command(label='Exportar PDF (.pdf)',command=self.exportar_pdf)
        menu.add_separator()
        menu.add_command(label='Crear copia de seguridad (.zip)',command=self.crear_respaldo)
        menu.tk_popup(self.winfo_pointerx(),self.winfo_pointery())
        menu.grab_release()

    def _report_sections(self):
        return [('Vehículos',['ID','Tipo','Placa','Marca','Modelo','Km','Estado'],self.vehiculos),
                ('Conductores',['ID','Nombre','Licencia','Disponible'],self.conductores),
                ('Viajes',['ID','Vehiculo ID','Conductor ID','Origen','Destino','Km','Estado'],self.viajes),
                ('Mantenimientos',['Vehiculo ID','Fecha','Servicio','Costo MXN','Km'],self.mantenimientos)]

    def exportar_excel(self):
        path=filedialog.asksaveasfilename(parent=self,title='Exportar datos a Excel',
                      defaultextension='.xlsx',filetypes=[('Excel','*.xlsx')],
                      initialfile='FlotaCore_reporte_'+date.today().isoformat()+'.xlsx',
                      initialdir=self._carpeta_exportacion())
        if not path:return
        try:
            self.actualizar_todo()
            sheets=[('Resumen',['Indicador','Valor'],[
                ['Fecha',date.today().isoformat()],['Vehículos',len(self.vehiculos)],
                ['Conductores',len(self.conductores)],['Viajes',len(self.viajes)],
                ['Mantenimientos',len(self.mantenimientos)],
                ['Costo estimado MXN',round(self.motor.costo_total(),2)]])]
            numeric_cols={'Vehículos':(0,5),'Conductores':(0,3),
                          'Viajes':(0,1,2,5),'Mantenimientos':(0,3,4)}
            for name,header,rows in self._report_sections():
                prepared=[]
                for row in rows:
                    converted=list(row)
                    for col in numeric_cols.get(name,()):
                        if col < len(converted):
                            try:converted[col]=float(converted[col])
                            except (ValueError,TypeError):pass
                    prepared.append(converted)
                sheets.append((name,header,prepared))
            Path(path).write_bytes(_xlsx_bytes(sheets))
            self.estado.set('Reporte Excel exportado correctamente')
            messagebox.showinfo('Excel generado',f'Archivo guardado en:\n{path}',parent=self)
        except Exception as exc:
            messagebox.showerror('Error al exportar Excel',str(exc),parent=self)

    def exportar_pdf(self):
        path=filedialog.asksaveasfilename(parent=self,title='Exportar informe PDF',
                      defaultextension='.pdf',filetypes=[('Documento PDF','*.pdf')],
                      initialfile='FlotaCore_informe_'+date.today().isoformat()+'.pdf',
                      initialdir=self._carpeta_exportacion())
        if not path:return
        try:
            self.actualizar_todo()
            sections=[('Resumen de operación',['Indicador','Dato'],[
                ['Vehículos registrados',len(self.vehiculos)],
                ['Conductores registrados',len(self.conductores)],
                ['Viajes registrados',len(self.viajes)],
                ['Costo de mantenimiento MXN',f'${self.motor.costo_total():,.2f}']])]
            sections+=self._report_sections()
            Path(path).write_bytes(_pdf_bytes('Informe de operación',sections))
            self.estado.set('Informe PDF exportado correctamente')
            messagebox.showinfo('PDF generado',f'Archivo guardado en:\n{path}',parent=self)
        except Exception as exc:
            messagebox.showerror('Error al exportar PDF',str(exc),parent=self)

    def crear_respaldo(self):
        path=filedialog.asksaveasfilename(parent=self,title='Guardar copia de seguridad',
                   defaultextension='.zip',filetypes=[('Archivo comprimido','*.zip')],
                   initialfile='FlotaCore_respaldo_'+datetime.now().strftime('%Y%m%d_%H%M')+'.zip',
                   initialdir=self._carpeta_exportacion())
        if not path:return
        try:
            self.motor.guardar()
            data_dir=Path(__file__).resolve().parent.parent/'data'
            with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as bundle:
                for f in sorted(data_dir.glob('*')):
                    if f.is_file() and (f.suffix in ('.dat','.bak','.log') or f.name.endswith('.dat.bak')):
                        bundle.write(f,arcname='data/'+f.name)
            self.estado.set('Copia de seguridad guardada')
            messagebox.showinfo('Respaldo listo',f'Copia guardada en:\n{path}',parent=self)
        except Exception as exc:
            messagebox.showerror('Error en respaldo',str(exc),parent=self)


if __name__=='__main__':
    try:
        window=FlotaCoreCorporate()
        window.mainloop()
    except Exception as exc:
        try:messagebox.showerror('FlotaCore no pudo iniciar',str(exc))
        except Exception:print('FlotaCore no pudo iniciar:',exc)
        raise
