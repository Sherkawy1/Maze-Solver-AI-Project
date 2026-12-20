import tkinter as tk
from tkinter import ttk
import time
import heapq
import random
from collections import deque

ROWS, COLS = 13, 13
CELL = 32
WALL_DENSITY = 0.3
SMA_MEMORY_LIMIT = 28

THEME = {
    "bg": "#0F172A",
    "panel": "#1E293B",
    "card": "#334155",
    "text": "#E2E8F0",
    "muted": "#94A3B8",
    "accent": "#6366F1",
    "accent_hover": "#818CF8",
    "danger": "#475569",
    "danger_hover": "#64748B",
    "success": "#10B981",
    "success_hover": "#34D399",
    "compare": "#D97706",
    "compare_hover": "#F59E0B",
}

COLORS = {
    "empty": "#1E293B",
    "wall": "#94A3B8",
    "start": "#22C55E",
    "goal": "#EF4444",
    "visited": "#2563EB",
    "path": "#FACC15",
    "agent": "#A855F7",
}

ALGOS = ["BFS", "A*", "SMA*", "Hill Climbing"]


class MazeSolverApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Maze Solver - BFS vs A* vs SMA* vs Hill Climbing")
        self.root.configure(bg=THEME["bg"])
        self.root.resizable(False, False)

        self.start = (1, 1)
        self.goal = (ROWS - 2, COLS - 2)
        self.grid = [[0] * COLS for _ in range(ROWS)]
        self.is_running = False
        self.comp_window = None

        self.recorded_results = {algo: None for algo in ALGOS}

        self.setup_style()
        self.setup_ui()
        self.generate_random_maze()

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Dark.TCombobox",
            fieldbackground=THEME["card"],
            background=THEME["card"],
            foreground=THEME["text"],
            arrowcolor=THEME["text"],
            bordercolor=THEME["card"],
            padding=6,
        )
        style.map("Dark.TCombobox", fieldbackground=[("readonly", THEME["card"])])
        self.root.option_add("*TCombobox*Listbox.background", THEME["card"])
        self.root.option_add("*TCombobox*Listbox.foreground", THEME["text"])

    def make_button(self, parent, text, color, hover, command):
        btn = tk.Button(
            parent, text=text, bg=color, fg="white", activebackground=hover,
            activeforeground="white", relief="flat", bd=0, cursor="hand2",
            font=("Segoe UI", 11, "bold"), pady=8, command=command,
        )
        btn.bind("<Enter>", lambda e: btn["state"] == "normal" and btn.config(bg=hover))
        btn.bind("<Leave>", lambda e: btn["state"] == "normal" and btn.config(bg=color))
        return btn

    def make_card(self, parent, title):
        card = tk.Frame(parent, bg=THEME["card"], padx=12, pady=8)
        card.pack(fill=tk.X, pady=4)
        tk.Label(card, text=title, bg=THEME["card"], fg=THEME["muted"],
                 font=("Segoe UI", 9)).pack(anchor="w")
        value = tk.Label(card, text="-", bg=THEME["card"], fg=THEME["text"],
                         font=("Consolas", 16, "bold"))
        value.pack(anchor="w")
        return value

    def setup_ui(self):
        side = tk.Frame(self.root, bg=THEME["panel"], padx=16, pady=16)
        side.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(side, text="Maze Solver", bg=THEME["panel"], fg=THEME["text"],
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(side, text="Pathfinding Algorithms Comparison", bg=THEME["panel"],
                 fg=THEME["muted"], font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 14))

        tk.Label(side, text="Algorithm", bg=THEME["panel"], fg=THEME["muted"],
                 font=("Segoe UI", 9)).pack(anchor="w")
        self.algo_var = tk.StringVar(value="A* (Informed)")
        self.algo_menu = ttk.Combobox(
            side, textvariable=self.algo_var, state="readonly",
            style="Dark.TCombobox", width=24, font=("Segoe UI", 10),
            values=[
                "BFS (Uninformed)",
                "A* (Informed)",
                f"SMA* (Memory={SMA_MEMORY_LIMIT})",
                "Hill Climbing (Local)",
            ],
        )
        self.algo_menu.pack(fill=tk.X, pady=(2, 10))

        tk.Label(side, text="Animation speed", bg=THEME["panel"], fg=THEME["muted"],
                 font=("Segoe UI", 9)).pack(anchor="w")
        self.speed_var = tk.IntVar(value=5)
        self.speed = tk.Scale(
            side, from_=1, to=10, orient=tk.HORIZONTAL, variable=self.speed_var,
            bg=THEME["panel"], fg=THEME["text"], troughcolor=THEME["card"],
            highlightthickness=0, bd=0, activebackground=THEME["accent"],
        )
        self.speed.pack(fill=tk.X, pady=(0, 10))

        self.run_btn = self.make_button(side, "▶  Run", THEME["accent"],
                                        THEME["accent_hover"], self.run_search)
        self.run_btn.pack(fill=tk.X, pady=3)

        self.compare_btn = self.make_button(side, "⚖  Compare Runs", THEME["compare"],
                                            THEME["compare_hover"], self.show_comparison_window)
        self.compare_btn.pack(fill=tk.X, pady=3)

        self.maze_btn = self.make_button(side, "🎲  New Maze", THEME["success"],
                                         THEME["success_hover"], self.generate_random_maze)
        self.maze_btn.pack(fill=tk.X, pady=3)

        self.reset_btn = self.make_button(side, "↺  Clear Path", THEME["danger"],
                                          THEME["danger_hover"], self.clear_path)
        self.reset_btn.pack(fill=tk.X, pady=3)

        self.recorded_label = tk.Label(
            side, text="Saved: None",
            bg=THEME["panel"], fg=THEME["muted"], font=("Segoe UI", 9, "bold"),
            justify="left"
        )
        self.recorded_label.pack(anchor="w", pady=(8, 0))

        tk.Label(side, text="Results", bg=THEME["panel"], fg=THEME["muted"],
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(10, 0))
        self.steps_val = self.make_card(side, "Steps")
        self.nodes_val = self.make_card(side, "Expanded nodes")
        self.time_val = self.make_card(side, "Execution time")

        legend = tk.Frame(side, bg=THEME["panel"])
        legend.pack(anchor="w", pady=(14, 0))
        for name, key in [("Start", "start"), ("Goal", "goal"), ("Visited", "visited"),
                          ("Path", "path"), ("Agent", "agent"), ("Wall", "wall")]:
            row = tk.Frame(legend, bg=THEME["panel"])
            row.pack(anchor="w", pady=1)
            tk.Frame(row, bg=COLORS[key], width=14, height=14).pack(side=tk.LEFT)
            tk.Label(row, text=name, bg=THEME["panel"], fg=THEME["text"],
                     font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=6)

        main = tk.Frame(self.root, bg=THEME["bg"], padx=16, pady=16)
        main.pack(side=tk.LEFT)

        self.status_label = tk.Label(
            main, text="Ready - click / drag to draw walls, right-click to erase",
            bg=THEME["bg"], fg=THEME["muted"], font=("Segoe UI", 10))
        self.status_label.pack(anchor="w", pady=(0, 8))

        self.canvas = tk.Canvas(main, width=COLS * CELL, height=ROWS * CELL,
                                bg=THEME["bg"], highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", lambda e: self.edit_wall(e, 1))
        self.canvas.bind("<B1-Motion>", lambda e: self.edit_wall(e, 1))
        self.canvas.bind("<Button-3>", lambda e: self.edit_wall(e, 0))
        self.canvas.bind("<B3-Motion>", lambda e: self.edit_wall(e, 0))

    def reset_recorded_results(self):
        self.recorded_results = {algo: None for algo in ALGOS}
        self.update_recorded_label()

    def update_recorded_label(self):
        saved = [algo for algo in ALGOS if self.recorded_results[algo] is not None]
        status_str = ", ".join(saved) if saved else "None"
        self.recorded_label.config(text=f"Saved ({len(saved)}/4): {status_str}")

    def cell_color(self, r, c):
        if (r, c) == self.start:
            return COLORS["start"]
        if (r, c) == self.goal:
            return COLORS["goal"]
        return COLORS["wall"] if self.grid[r][c] == 1 else COLORS["empty"]

    def draw_grid(self):
        self.canvas.delete("all")
        for r in range(ROWS):
            for c in range(COLS):
                self.draw_cell(r, c, self.cell_color(r, c))
        self.draw_start_icon()
        self.draw_goal_icon()

    def draw_start_icon(self):
        r, c = self.start
        x, y = c * CELL, r * CELL
        self.canvas.create_oval(x + 9, y + 9, x + CELL - 9, y + CELL - 9,
                                outline="white", width=3)

    def draw_goal_icon(self):
        r, c = self.goal
        x, y = c * CELL, r * CELL
        self.canvas.create_line(x + 11, y + 7, x + 11, y + CELL - 7, fill="white", width=3)
        self.canvas.create_polygon(x + 11, y + 7, x + CELL - 7, y + 13, x + 11, y + 19,
                                   fill="white", outline="")

    def draw_agent(self, r, c):
        self.canvas.delete("agent")
        x, y = c * CELL, r * CELL
        t = "agent"
        self.canvas.create_line(x + CELL / 2, y + 7, x + CELL / 2, y + 3, fill="#F5D0FE", width=2, tags=t)
        self.canvas.create_oval(x + CELL / 2 - 3, y + 1, x + CELL / 2 + 3, y + 7,
                                fill="#F43F5E", outline="", tags=t)
        self.canvas.create_rectangle(x + 6, y + 8, x + CELL - 6, y + CELL - 5,
                                     fill="#A855F7", outline="#F5D0FE", width=2, tags=t)
        for ex in (x + 11, x + CELL - 17):
            self.canvas.create_oval(ex, y + 13, ex + 7, y + 20, fill="white", outline="", tags=t)
            self.canvas.create_oval(ex + 2, y + 15, ex + 5, y + 18, fill="#1E1B4B", outline="", tags=t)
        self.canvas.create_line(x + 12, y + CELL - 10, x + CELL - 12, y + CELL - 10,
                                fill="#F5D0FE", width=2, tags=t)

    def draw_cell(self, r, c, color):
        x1, y1 = c * CELL, r * CELL
        self.canvas.create_rectangle(x1 + 1, y1 + 1, x1 + CELL - 1, y1 + CELL - 1,
                                     fill=color, outline="")

    def edit_wall(self, event, value):
        if self.is_running:
            return
        c, r = event.x // CELL, event.y // CELL
        if 0 <= r < ROWS and 0 <= c < COLS and (r, c) not in (self.start, self.goal):
            if self.grid[r][c] != value:
                self.grid[r][c] = value
                self.draw_cell(r, c, self.cell_color(r, c))
                self.reset_recorded_results()

    def reset_metrics(self):
        for lbl in (self.steps_val, self.nodes_val, self.time_val):
            lbl.config(text="-")

    def clear_path(self):
        if self.is_running:
            return
        self.draw_grid()
        self.status_label.config(text="Ready - click / drag to draw walls, right-click to erase")
        self.reset_metrics()

    def generate_random_maze(self):
        if self.is_running:
            return
        while True:
            for r in range(ROWS):
                for c in range(COLS):
                    if (r, c) in (self.start, self.goal):
                        self.grid[r][c] = 0
                    else:
                        self.grid[r][c] = 1 if random.random() < WALL_DENSITY else 0
            if self.bfs()[0] is not None:
                break
        self.reset_recorded_results()
        self.clear_path()

    def get_neighbors(self, pos):
        r, c = pos
        result = []
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < ROWS and 0 <= nc < COLS and self.grid[nr][nc] == 0:
                result.append((nr, nc))
        return result

    @staticmethod
    def heuristic(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def reconstruct_path(self, came_from):
        path, curr = [], self.goal
        while curr is not None:
            path.append(curr)
            curr = came_from[curr]
        return path[::-1]

    def bfs(self):
        queue = deque([self.start])
        came_from = {self.start: None}
        visited_order = []
        while queue:
            current = queue.popleft()
            visited_order.append(current)
            if current == self.goal:
                return self.reconstruct_path(came_from), visited_order
            for nxt in self.get_neighbors(current):
                if nxt not in came_from:
                    came_from[nxt] = current
                    queue.append(nxt)
        return None, visited_order

    def a_star(self):
        open_set = [(self.heuristic(self.start, self.goal), self.start)]
        came_from = {self.start: None}
        g_score = {self.start: 0}
        closed = set()
        visited_order = []
        while open_set:
            _, current = heapq.heappop(open_set)
            if current in closed:
                continue
            closed.add(current)
            visited_order.append(current)
            if current == self.goal:
                return self.reconstruct_path(came_from), visited_order
            for nxt in self.get_neighbors(current):
                tentative_g = g_score[current] + 1
                if nxt not in g_score or tentative_g < g_score[nxt]:
                    came_from[nxt] = current
                    g_score[nxt] = tentative_g
                    f = tentative_g + self.heuristic(nxt, self.goal)
                    heapq.heappush(open_set, (f, nxt))
        return None, visited_order

    def sma_star(self, max_memory=SMA_MEMORY_LIMIT):
        class Node:
            def __init__(self, state, parent=None, g=0, f=0):
                self.state = state
                self.parent = parent
                self.g = g
                self.f = f
                self.forgotten_f = float("inf")
                self.expanded_children = set()

        root = Node(self.start, None, 0, self.heuristic(self.start, self.goal))
        open_list = [root]
        visited_order = []
        max_steps = ROWS * COLS * 25
        steps = 0

        while open_list and steps < max_steps:
            steps += 1
            open_list.sort(key=lambda n: (n.f, -n.g))
            best = open_list[0]

            if best.f == float("inf"):
                return None, visited_order

            visited_order.append(best.state)

            if best.state == self.goal:
                path = []
                curr = best
                while curr is not None:
                    path.append(curr.state)
                    curr = curr.parent
                return path[::-1], visited_order

            ancestors = set()
            curr = best
            while curr:
                ancestors.add(curr.state)
                curr = curr.parent

            neighbors = [n for n in self.get_neighbors(best.state) if n not in ancestors]
            unexplored = [n for n in neighbors if n not in best.expanded_children]

            if not unexplored:
                best.f = best.forgotten_f
                best.forgotten_f = float("inf")
                best.expanded_children.clear()
                if best.f == float("inf"):
                    open_list.remove(best)
                continue

            nxt_state = unexplored[0]
            best.expanded_children.add(nxt_state)

            g_val = best.g + 1
            h_val = self.heuristic(nxt_state, self.goal)
            f_val = max(best.f, g_val + h_val)
            if nxt_state != self.goal and g_val + 1 >= max_memory:
                f_val = float("inf")

            child = Node(nxt_state, best, g_val, f_val)

            if len(open_list) >= max_memory:
                open_list.sort(key=lambda n: (n.f, -n.g))
                worst = open_list[-1]
                if worst is best and len(open_list) > 1:
                    worst = open_list[-2]
                open_list.remove(worst)
                if worst.parent is not None:
                    worst.parent.forgotten_f = min(worst.parent.forgotten_f, worst.f)
                    if worst.parent not in open_list:
                        open_list.append(worst.parent)

            open_list.append(child)

        return None, visited_order

    def hill_climbing(self):
        current = self.start
        path = [current]
        visited_order = [current]
        visited_set = {current}

        while current != self.goal:
            curr_h = self.heuristic(current, self.goal)
            neighbors = [n for n in self.get_neighbors(current) if n not in visited_set]
            if not neighbors:
                return None, visited_order

            best_neighbor = min(neighbors, key=lambda n: self.heuristic(n, self.goal))
            best_h = self.heuristic(best_neighbor, self.goal)

            if best_h >= curr_h:
                return None, visited_order

            current = best_neighbor
            visited_set.add(current)
            visited_order.append(current)
            path.append(current)

        return path, visited_order

    def show_comparison_window(self):
        if self.is_running:
            return

        if self.comp_window is not None and self.comp_window.winfo_exists():
            self.comp_window.destroy()

        win = tk.Toplevel(self.root)
        self.comp_window = win
        win.title("Actual Runs Comparison (All Algorithms)")
        win.configure(bg=THEME["bg"])
        win.resizable(False, False)

        tk.Label(
            win, text="Actual Runs Comparison", bg=THEME["bg"], fg=THEME["text"],
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w", padx=18, pady=(14, 2))

        tk.Label(
            win, text="Comparing recorded results from your actual runs on this maze",
            bg=THEME["bg"], fg=THEME["muted"], font=("Segoe UI", 9)
        ).pack(anchor="w", padx=18, pady=(0, 12))

        table = tk.Frame(win, bg=THEME["panel"], padx=12, pady=12)
        table.pack(padx=18, pady=(0, 12), fill=tk.X)

        headers = ["Metric"] + ALGOS
        for col_idx, h in enumerate(headers):
            tk.Label(
                table, text=h, bg=THEME["panel"], fg=THEME["muted"],
                font=("Segoe UI", 10, "bold"), padx=12, pady=6
            ).grid(row=0, column=col_idx, sticky="w")

        def fmt_steps(data):
            if data is None:
                return "Not Run"
            return str(data["steps"]) if data["found"] else "Stuck / No Path"

        def fmt_nodes(data):
            return "Not Run" if data is None else str(data["nodes"])

        def fmt_time(data):
            return "Not Run" if data is None else f"{data['time_ms']:.3f} ms"

        valid_found = [d for d in self.recorded_results.values() if d and d["found"]]
        valid_any = [d for d in self.recorded_results.values() if d is not None]

        best_steps = min((d["steps"] for d in valid_found), default=None)
        best_nodes = min((d["nodes"] for d in valid_found), default=None)
        best_time = min((d["time_ms"] for d in valid_any), default=None)

        metrics_rows = [
            ("Path Steps", fmt_steps, "steps", best_steps, True),
            ("Expanded Nodes", fmt_nodes, "nodes", best_nodes, True),
            ("Execution Time", fmt_time, "time_ms", best_time, False),
        ]

        for r_idx, (metric_name, formatter, key, best_val, require_found) in enumerate(metrics_rows, start=1):
            tk.Label(
                table, text=metric_name, bg=THEME["panel"], fg=THEME["text"],
                font=("Segoe UI", 10, "bold"), padx=12, pady=6
            ).grid(row=r_idx, column=0, sticky="w")

            for c_idx, algo in enumerate(ALGOS, start=1):
                data = self.recorded_results[algo]
                val_str = formatter(data)
                color = THEME["text"]

                if data is None:
                    color = THEME["muted"]
                elif metric_name == "Path Steps" and not data["found"]:
                    color = COLORS["goal"]
                elif best_val is not None and len(valid_any) > 1:
                    if (not require_found or data["found"]) and data[key] == best_val:
                        color = THEME["success"]

                tk.Label(
                    table, text=val_str, bg=THEME["panel"], fg=color,
                    font=("Consolas", 10, "bold"), padx=12, pady=6
                ).grid(row=r_idx, column=c_idx, sticky="w")

        summary_box = tk.Frame(win, bg=THEME["card"], padx=12, pady=10)
        summary_box.pack(padx=18, pady=(0, 14), fill=tk.X)

        if not valid_any:
            summary_text = "Run two or more algorithms on this maze to compare their actual performance."
        elif len(valid_any) == 1:
            done_algo = next(a for a, d in self.recorded_results.items() if d is not None)
            summary_text = f"Only {done_algo} has been run so far. Run other algorithms to compare."
        else:
            lines = []
            if valid_found:
                min_nodes_algos = [a for a, d in self.recorded_results.items()
                                   if d and d["found"] and d["nodes"] == best_nodes]
                lines.append(f"• Fewest expanded nodes (successful): {', '.join(min_nodes_algos)} ({best_nodes} nodes).")

            fastest_algos = [a for a, d in self.recorded_results.items()
                             if d and d["time_ms"] == best_time]
            lines.append(f"• Fastest execution: {', '.join(fastest_algos)} ({best_time:.3f} ms).")

            failed_algos = [a for a, d in self.recorded_results.items() if d and not d["found"]]
            if failed_algos:
                lines.append(f"• Failed / Stuck at local optimum: {', '.join(failed_algos)}.")

            summary_text = "\n".join(lines)

        tk.Label(
            summary_box, text=summary_text, bg=THEME["card"], fg=THEME["text"],
            font=("Segoe UI", 9), wraplength=520, justify="left"
        ).pack(anchor="w")

        tk.Button(
            win, text="Close", bg=THEME["accent"], fg="white",
            activebackground=THEME["accent_hover"], activeforeground="white",
            relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 10, "bold"),
            padx=16, pady=6, command=win.destroy
        ).pack(pady=(0, 14))

    def run_search(self):
        if self.is_running:
            return
        self.clear_path()
        self.is_running = True
        self.toggle_buttons(False)

        selected = self.algo_var.get()
        if selected.startswith("BFS"):
            algo_key = "BFS"
        elif selected.startswith("A*"):
            algo_key = "A*"
        elif selected.startswith("SMA*"):
            algo_key = "SMA*"
        else:
            algo_key = "Hill Climbing"

        start_time = time.perf_counter()
        if algo_key == "BFS":
            path, visited = self.bfs()
        elif algo_key == "A*":
            path, visited = self.a_star()
        elif algo_key == "SMA*":
            path, visited = self.sma_star()
        else:
            path, visited = self.hill_climbing()
        exec_ms = (time.perf_counter() - start_time) * 1000

        self.animate_search(algo_key, visited, path, exec_ms)

    def animate_search(self, algo_key, visited, path, exec_ms):
        visit_delay = max(2, 60 - self.speed_var.get() * 6)
        path_delay = max(10, 120 - self.speed_var.get() * 10)

        self.status_label.config(text=f"Exploring with {algo_key}...")

        def finish(success):
            steps_num = (len(path) - 1) if success else None
            self.steps_val.config(text=str(steps_num) if success else "N/A")
            self.nodes_val.config(text=str(len(visited)))
            self.time_val.config(text=f"{exec_ms:.3f} ms")

            self.recorded_results[algo_key] = {
                "steps": steps_num,
                "nodes": len(visited),
                "time_ms": exec_ms,
                "found": success,
            }
            self.update_recorded_label()

            if success:
                msg = f"{algo_key}: Goal reached!"
            elif algo_key == "Hill Climbing":
                msg = "Hill Climbing: Stuck at local optimum!"
            else:
                msg = f"{algo_key}: No path found!"

            self.status_label.config(text=msg)
            self.is_running = False
            self.toggle_buttons(True)

        def step_visited(i):
            if i < len(visited):
                if visited[i] not in (self.start, self.goal):
                    self.draw_cell(*visited[i], COLORS["visited"])
                self.root.after(visit_delay, step_visited, i + 1)
            elif path:
                self.status_label.config(text="Moving agent along the path...")
                step_agent(0)
            else:
                finish(False)

        def step_agent(i):
            if i < len(path):
                self.canvas.delete("agent")
                if i > 0 and path[i - 1] != self.start:
                    self.draw_cell(*path[i - 1], COLORS["path"])
                self.draw_agent(*path[i])
                self.root.after(path_delay, step_agent, i + 1)
            else:
                finish(True)

        step_visited(0)

    def toggle_buttons(self, enabled):
        st = tk.NORMAL if enabled else tk.DISABLED
        for b in (self.run_btn, self.compare_btn, self.reset_btn, self.maze_btn):
            b.config(state=st)
        self.algo_menu.config(state="readonly" if enabled else tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    MazeSolverApp(root)
    root.mainloop()