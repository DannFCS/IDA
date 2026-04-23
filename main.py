import tkinter as tk
import math

# Os dados das cidades estão guardados no outro arquivo
from dados import romania_map, h_sld


def heuristic(n): return h_sld[n]


# Implementação do IDA* como gerador de eventos
def ida_star_events(start, goal):
    # Inicializa o threshold com o valor da heurística do nó inicial
    threshold = heuristic(start)
    yield ('threshold', threshold)

    while True:
        # Guarda o caminho atual
        path = [start]
        # Chama a função recursiva para rodar a lógica do algoritmo
        res = yield from search_gen(path, 0, threshold, goal)
        # Se achou o caminho, retorna
        if isinstance(res, list):
            yield ('found', res)
            return
        # Não tem caminho
        if res == math.inf:
            yield ('no_path', None)
            return

        # Atualiza o threshold para o menor threshold que ultrapassou o valor anterior
        threshold = res
        yield ('threshold', threshold)


def search_gen(path, g, threshold, goal):
    # Pega o último nó do caminho
    cur = path[-1]
    h = heuristic(cur)
    f = g + h
    yield ('enter', cur, g, h, f)

    if f > threshold:
        yield ('threshold_exceeded', cur, f)
        return f

    if cur == goal:
        yield ('found', path.copy())
        return path.copy()

    min_t = math.inf

    # Ordena pelo valor da heurística
    for (nbr, cost) in sorted(romania_map[cur], key=lambda x: heuristic(x[0])):
        # Se estiver no caminho ignora para evitar repetições
        if nbr in path:
            continue

        yield ('push', nbr, g + cost)

        # Chama a função recursiva para esse nó
        res = yield from search_gen(path + [nbr], g + cost, threshold, goal)

        if isinstance(res, list):
            return res

        if res < min_t:
            min_t = res

        yield ('pop', nbr)

    return min_t


# Objeto que herda o módulo tkinter, usado para criar a interface gráfica
class IDAVisualizer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("IDA*")

        # Canvas para o grafo
        self.canvas = tk.Canvas(self, width=600, height=400, bg='white')
        self.canvas.pack(side=tk.LEFT, padx=10, pady=10)

        # Frame de controles à direita
        ctrl = tk.Frame(self)
        ctrl.pack(side=tk.RIGHT, fill=tk.Y, padx=10, pady=10)

        # Origem e destino
        cities = list(romania_map.keys())
        self.start_var = tk.StringVar(value='Arad')
        self.goal_var = tk.StringVar(value='Bucharest')
        tk.Label(ctrl, text="Origem:").pack()
        tk.OptionMenu(ctrl, self.start_var, *cities).pack()
        tk.Label(ctrl, text="Destino:").pack()
        tk.OptionMenu(ctrl, self.goal_var, *cities).pack()

        # Botões
        tk.Button(ctrl, text="Start", command=self.start_search).pack(fill=tk.X)
        tk.Button(ctrl, text="Pause", command=self.pause_search).pack(fill=tk.X)
        tk.Button(ctrl, text="Step", command=self.step_search).pack(fill=tk.X)
        tk.Button(ctrl, text="Reset", command=self.reset).pack(fill=tk.X)

        # Slider
        tk.Label(ctrl, text="Velocidade (ms):").pack()
        self.speed_scale = tk.Scale(ctrl, from_=50, to=1000, orient=tk.HORIZONTAL)
        self.speed_scale.set(200)
        self.speed_scale.pack(fill=tk.X)

        # Log
        tk.Label(ctrl, text="Log:").pack()
        self.log_text = tk.Text(ctrl, width=30, height=10, state=tk.DISABLED)
        self.log_text.pack()

        # Posições hardcoded
        self.positions = {
            'Oradea': (50, 50), 'Zerind': (100, 70), 'Arad': (150, 100),
            'Timisoara': (50, 150), 'Lugoj': (100, 170), 'Mehadia': (150, 200),
            'Drobeta': (100, 250), 'Craiova': (150, 300), 'Rimnicu Vilcea': (200, 200),
            'Sibiu': (250, 100), 'Fagaras': (300, 100),
            'Pitesti': (200, 300), 'Bucharest': (300, 250), 'Giurgiu': (250, 350),
            'Urziceni': (350, 200)
        }
        self.node_items = {}

        # Desenha nós e arestas estáticas
        for city, (x, y) in self.positions.items():
            oval = self.canvas.create_oval(x - 15, y - 15, x + 15, y + 15, fill='white', outline='black')
            text = self.canvas.create_text(x, y, text=city, font=("Arial", 9))
            self.node_items[city] = (oval, text)

        # Desenhar arestas com custo
        for city, (x, y) in self.positions.items():
            for (nbr, cost) in romania_map[city]:
                # Desenha linha uma vez por par
                if city < nbr:
                    x2, y2 = self.positions[nbr]
                    self.canvas.create_line(x, y, x2, y2)
                    mx, my = (x + x2) / 2, (y + y2) / 2
                    self.canvas.create_text(mx, my, text=str(cost), font=("Arial", 8), fill='gray')


        # Inicializações
        self.generator = None
        self.searching = False

    def log(self, msg):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def start_search(self):
        if self.searching:
            return
        self.reset_visual()
        start = self.start_var.get()
        goal = self.goal_var.get()
        self.log(f"Start: {start} -> Goal: {goal}")
        self.generator = ida_star_events(start, goal)
        self.searching = True
        self.step_search()

    def pause_search(self):
        self.searching = False

    def step_search(self):
        if not self.searching or self.generator is None:
            return
        try:
            evento = next(self.generator)
        except StopIteration:
            self.searching = False
            return
        self.handle_event(evento)
        # Agenda próximo passo
        delay = self.speed_scale.get()
        if self.searching:
            self.after(delay, self.step_search)

    def reset(self):
        self.searching = False
        self.generator = None
        self.reset_visual()
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def reset_visual(self):
        # Reseta cores de nós
        for (oval, _) in self.node_items.values():
            self.canvas.itemconfig(oval, fill='white')

    def handle_event(self, evento):
        et = evento[0]
        if et == 'threshold':
            t = evento[1]
            self.log(f"[Threshold] {t}")
        elif et == 'enter':
            _, city, g, h, f = evento
            oval, _ = self.node_items[city]
            self.canvas.itemconfig(oval, fill='orange')  # nó sendo expandido
            self.log(f"Entrando em {city} (g={g}, h={h}, f={f})")
        elif et == 'push':
            _, city, gnew = evento
            oval, _ = self.node_items[city]
            self.canvas.itemconfig(oval, fill='pink')  # vizinho na fronteira
            self.log(f"Push -> {city} (g={gnew})")
        elif et == 'pop':
            _, city = evento
            oval, _ = self.node_items[city]
            self.canvas.itemconfig(oval, fill='lightblue')  # nó visitado
            self.log(f"Pop <- {city}")
        elif et == 'threshold_exceeded':
            _, city, fval = evento
            self.log(f"{city} f={fval} > limiar (excedido)")
        elif et == 'found':
            _, path = evento
            self.log(f"Caminho encontrado: {' -> '.join(path)}")
            # Destacar caminho final
            for city in path:
                oval, _ = self.node_items[city]
                self.canvas.itemconfig(oval, fill='yellow')
            self.searching = False


# Criar e rodar a interface
app = IDAVisualizer()
app.mainloop()
