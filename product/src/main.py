import pygame, sys, random
from typing import Callable, List, Optional, Tuple
from abc import ABC, abstractmethod
from maze import Maze, random_free_cell
from agent import Player, Enemy
from states import (
    DFSState,
    BFSState,
    UCSState,
    AStarState,
    GreedyState,
    WanderState,
    ChaseState,
    MinimaxState,
    AlphaBetaState,
    ExpectimaxState,
)
from collectible import Collectible

pygame.init()
WIDTH, HEIGHT = 1000, 750
SCREEN: pygame.Surface = pygame.display.set_mode((WIDTH, HEIGHT))
CLOCK: pygame.time.Clock = pygame.time.Clock()
FPS: int = 60

# Fonts
FONT_LG: pygame.font.Font = pygame.font.SysFont("Arial", 40)
FONT_MD: pygame.font.Font = pygame.font.SysFont("Arial", 25)
FONT_SM: pygame.font.Font = pygame.font.SysFont("Arial", 20)
FONT_XS: pygame.font.Font = pygame.font.SysFont("Arial", 15)

# Colour palette
COL_BG = (50, 50, 50)
COL_BTN = (255, 255, 255)
COL_BTN_HOVER = (180, 180, 180)
COL_BTN_SELECTED = (100, 180, 255)
COL_TEXT_DARK = (0, 0, 0)
COL_TEXT_LIGHT = (220, 220, 220)
COL_HUD_BG = (20, 20, 25, 180)
COL_SUCCESS = (80, 200, 80)
COL_DANGER = (220, 60, 60)
COL_INPUT_BG = (70, 70, 75)
COL_INPUT_FOCUS = (100, 180, 255)
COL_INPUT_BORDER = (120, 120, 120)

ALGORITHMS = [
    {"name": "DFS", "class": DFSState, "enemy": WanderState},
    {"name": "BFS", "class": BFSState, "enemy": WanderState},
    {"name": "UCS", "class": UCSState, "enemy": WanderState},
    {"name": "A*", "class": AStarState, "enemy": WanderState},
    {"name": "Greedy", "class": GreedyState, "enemy": WanderState},
    {"name": "Minimax", "class": MinimaxState, "enemy": ChaseState},
    {"name": "Alpha-Beta", "class": AlphaBetaState, "enemy": ChaseState},
    {"name": "Expectimax", "class": ExpectimaxState, "enemy": WanderState},
]

# Collectible layout presets
LAYOUT_RANDOM = "Random"
LAYOUT_CORNERS = "Corners"
LAYOUT_ALL_CELLS = "All cells"


class Scene(ABC):
    """Abstract base class for scenes."""

    @abstractmethod
    def run(self, deltaTime: float) -> None:
        """Process the scene's events."""
        pass


class SceneManager:
    """Used to switch between scenes and run their events."""

    def __init__(self, initial_scene: Scene) -> None:
        self.current_scene = initial_scene
        # Stores the current Pygame events so that scenes can read
        # keyboard input (e.g. the seed text field) without consuming events
        # before other handlers see them.
        self.events: List[pygame.event.Event] = []

    def set_scene(self, new_scene: Scene) -> None:
        """Switches the current scene to the new one."""
        self.current_scene = new_scene

    def run(self) -> None:
        while True:
            deltaTime = CLOCK.tick(FPS)

            self.events = pygame.event.get()
            for event in self.events:
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

            self.current_scene.run(deltaTime)
            pygame.display.flip()


class Button:
    """Clickable button which can run a given process."""

    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        text: str,
        font: pygame.font.Font = FONT_MD,
        onclick: Optional[Callable[[], None]] = None,
        color: Tuple[int, int, int] = COL_BTN,
        hover_color: Tuple[int, int, int] = COL_BTN_HOVER,
        text_color: Tuple[int, int, int] = COL_TEXT_DARK,
        border_radius: int = 5,
    ) -> None:
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.onclick = onclick
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.border_radius = border_radius
        self.already_pressed = False

    def process(self, screen: pygame.Surface, selected: bool = False) -> None:
        """Draw the button and handle click events."""
        mouse_pos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        if selected:
            color = COL_BTN_SELECTED
        elif self.rect.collidepoint(mouse_pos):
            color = self.hover_color
        else:
            color = self.color

        pygame.draw.rect(screen, color, self.rect, border_radius=self.border_radius)

        if self.rect.collidepoint(mouse_pos):
            if click and not self.already_pressed:
                self.already_pressed = True
                if self.onclick:
                    self.onclick()
            if not click:
                self.already_pressed = False

        text_surf = self.font.render(self.text, True, self.text_color)
        screen.blit(
            text_surf,
            (
                self.rect.x + (self.rect.width - text_surf.get_width()) // 2,
                self.rect.y + (self.rect.height - text_surf.get_height()) // 2,
            ),
        )


def draw_stepper(
    screen: pygame.Surface,
    label: str,
    value: int,
    minus_button: Button,
    plus_button: Button,
    x: int,
    y: int,
) -> None:
    """Draw a labelled +/- stepper at the given position."""
    txt = FONT_SM.render(label, True, COL_TEXT_LIGHT)
    screen.blit(txt, (x, y + 5))

    label_end = x + txt.get_width() + 10
    minus_button.rect.x = label_end
    minus_button.rect.y = y
    minus_button.process(screen)

    val_surf = FONT_MD.render(str(value), True, COL_TEXT_LIGHT)
    val_x = label_end + 40 + (35 - val_surf.get_width()) // 2
    screen.blit(val_surf, (val_x, y + 2))

    plus_button.rect.x = label_end + 80
    plus_button.rect.y = y
    plus_button.process(screen)


class Menu(Scene):
    """Scene which allows user to control all simulation variables."""

    HEURISTICS = [
        {"name": "Manhattan", "key": "manhattan"},
        {"name": "BFS map", "key": "bfs_heuristic"},
        {"name": "Zero", "key": "zero"},
    ]

    def __init__(self, screen: pygame.Surface, manager: SceneManager) -> None:
        self.screen = screen
        self.manager = manager
        self.selected_algo_index: int = 0
        self.selected_heuristic_index: int = 0

        # Configurable parameters
        self.enemy_count: int = 1
        self.collectible_count: int = 1
        self.slow_count: int = 5
        self.v_slow_count: int = 1
        self.selected_layout: str = LAYOUT_RANDOM

        # Seed input
        self.seed_text: str = ""
        self.seed_focused: bool = False
        self.seed_rect = pygame.Rect(700, 300, 150, 30)

        # Maze size buttons
        self.maze_buttons: List[Button] = [
            Button(
                50,
                100,
                200,
                50,
                "Small 15 x 15",
                onclick=lambda: self.create_maze(15, 15, 30, 10),
            ),
            Button(
                275,
                100,
                200,
                50,
                "Medium 25 x 25",
                onclick=lambda: self.create_maze(25, 25, 25, 15),
            ),
            Button(
                500,
                100,
                200,
                50,
                "Large 35 x 35",
                onclick=lambda: self.create_maze(35, 35, 20, 20),
            ),
        ]

        # Algorithm selector buttons
        self.algo_buttons: List[Button] = []
        for i, algo in enumerate(ALGORITHMS):
            col = i % 4
            row = i // 4
            x = 50 + col * 150
            y = 185 + row * 50
            self.algo_buttons.append(
                Button(
                    x,
                    y,
                    138,
                    35,
                    algo["name"],
                    font=FONT_SM,
                    onclick=lambda index=i: self.select_algo(index),
                )
            )

        # Heuristic selector buttons (shown only for A*/Greedy)
        self.heuristic_buttons: List[Button] = []
        for i, h in enumerate(self.HEURISTICS):
            x = 130 + i * 125
            self.heuristic_buttons.append(
                Button(
                    x,
                    275,
                    115,
                    30,
                    h["name"],
                    font=FONT_XS,
                    onclick=lambda index=i: self.set_heuristic(index),
                )
            )

        # Stepper buttons
        def make_steppers():
            return (
                Button(0, 0, 30, 30, "-", font=FONT_MD),
                Button(0, 0, 30, 30, "+", font=FONT_MD),
            )

        self.enemy_minus, self.enemy_plus = make_steppers()
        self.enemy_minus.onclick = lambda: self.adjust("enemy_count", -1, 0, 10)
        self.enemy_plus.onclick = lambda: self.adjust("enemy_count", 1, 0, 10)

        self.coll_minus, self.coll_plus = make_steppers()
        self.coll_minus.onclick = lambda: self.adjust(
            "collectible_count", -1, 1, 600
        )  # 1225 total cells in the large maze (35 X 35), about half are walls
        self.coll_plus.onclick = lambda: self.adjust("collectible_count", 1, 1, 600)

        self.slow_minus, self.slow_plus = make_steppers()
        self.slow_minus.onclick = lambda: self.adjust("slow_count", -1, 0, 50)
        self.slow_plus.onclick = lambda: self.adjust("slow_count", 1, 0, 50)

        self.vslow_minus, self.vslow_plus = make_steppers()
        self.vslow_minus.onclick = lambda: self.adjust("v_slow_count", -1, 0, 50)
        self.vslow_plus.onclick = lambda: self.adjust("v_slow_count", 1, 0, 50)

        # Layout preset buttons
        self.layout_buttons: List[Tuple[str, Button]] = []
        for i, name in enumerate([LAYOUT_RANDOM, LAYOUT_CORNERS, LAYOUT_ALL_CELLS]):
            self.layout_buttons.append(
                (
                    name,
                    Button(
                        50 + i * 150,
                        500,
                        135,
                        35,
                        name,
                        font=FONT_SM,
                        onclick=lambda n=name: self.set_layout(n),
                    ),
                )
            )

    # Helpers
    def adjust(self, attr: str, delta: int, low: int, high: int) -> None:
        setattr(self, attr, max(low, min(high, getattr(self, attr) + delta)))

    def set_layout(self, name: str) -> None:
        self.selected_layout = name

    def set_heuristic(self, index: int) -> None:
        self.selected_heuristic_index = index

    def select_algo(self, index: int) -> None:
        self.selected_algo_index = index

    def algo_uses_heuristic(self) -> bool:
        """Return true if the selected algorithm accepts a heuristic parameter."""
        algo = ALGORITHMS[self.selected_algo_index]["class"]
        return algo in (AStarState, GreedyState)

    def handle_seed_input(self) -> None:
        """Process keyboard events for the seed text input field."""
        mouse_pos = pygame.mouse.get_pos()
        for event in self.manager.events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                self.seed_focused = self.seed_rect.collidepoint(mouse_pos)
            if event.type == pygame.KEYDOWN and self.seed_focused:
                if event.key == pygame.K_BACKSPACE:
                    self.seed_text = self.seed_text[:-1]
                elif event.unicode.isdigit() and len(self.seed_text) < 10:
                    self.seed_text += event.unicode

    def draw_seed_input(self, x: int, y: int) -> None:
        """Draw the seed text input field at the given position."""
        self.seed_rect.x = x + 50
        self.seed_rect.y = y

        label = FONT_SM.render("Seed:", True, COL_TEXT_LIGHT)
        self.screen.blit(label, (x, y + 5))

        border_col = COL_INPUT_FOCUS if self.seed_focused else COL_INPUT_BORDER
        pygame.draw.rect(self.screen, COL_INPUT_BG, self.seed_rect, border_radius=5)
        pygame.draw.rect(
            self.screen, border_col, self.seed_rect, width=2, border_radius=5
        )

        if self.seed_text:
            text_surf = FONT_SM.render(self.seed_text, True, COL_TEXT_LIGHT)
        else:
            text_surf = FONT_SM.render("Random", True, COL_TEXT_LIGHT)
        self.screen.blit(text_surf, (self.seed_rect.x + 10, self.seed_rect.y + 5))

    def resolve_seed(self) -> int:
        """Return the seed, user-entered value or random."""
        if self.seed_text.strip():
            return int(self.seed_text.strip())
        return random.randint(0, 999999)

    def resolve_collectible_positions(
        self, maze: Maze, reserved: int
    ) -> List[Tuple[int, int]]:
        """Compute collectible positions based on the selected layout preset.
        'reserved' is the number of free cells to keep open for agents
        (player + enemies) so they can spawn without error.
        """
        player_start = (1, 1)

        if self.selected_layout == LAYOUT_CORNERS:
            corners = [
                (1, 1),
                (1, maze.cols - 2),
                (maze.rows - 2, 1),
                (maze.rows - 2, maze.cols - 2),
            ]
            for row, col in corners:
                maze.grid[row][col].is_wall = False
            return corners

        if self.selected_layout == LAYOUT_ALL_CELLS:
            all_free = [
                (cell.row, cell.col)
                for row in maze.grid
                for cell in row
                if not cell.is_wall and (cell.row, cell.col) != player_start
            ]
            # Reserve cells for enemies
            if reserved > 0 and len(all_free) > reserved:
                return all_free[:-reserved]
            return all_free

        # Generate N random positions (if the layout is random)
        positions = []
        for _ in range(self.collectible_count):
            pos = random_free_cell(maze)
            maze.grid[pos[0]][pos[1]].contains_collectible = True
            positions.append(pos)
        for row, col in positions:
            maze.grid[row][col].contains_collectible = False
        return positions

    def create_maze(
        self,
        rows: int,
        cols: int,
        cell_size: int,
        walls_to_remove: int,
    ) -> None:
        """Generates a maze and switches to the simulation scene."""
        seed = self.resolve_seed()
        maze = Maze(self.screen, rows, cols, cell_size, seed)
        maze.generate(1, 1)
        maze.remove_walls(walls_to_remove)
        maze.add_cell_costs(self.slow_count, self.v_slow_count)

        # Reserve cells for the player plus each enemy
        reserved = 1 + self.enemy_count
        collectible_positions = self.resolve_collectible_positions(maze, reserved)

        algo_info = ALGORITHMS[self.selected_algo_index]
        algo_cls = algo_info["class"]

        # Build a factory that includes the heuristic for A*/Greedy
        if algo_cls in (AStarState, GreedyState):
            heuristic_key = self.HEURISTICS[self.selected_heuristic_index]["key"]
            algo_factory = lambda agent, h=heuristic_key: algo_cls(agent, heuristic=h)
        else:
            algo_factory = algo_cls

        self.manager.set_scene(
            Simulator(
                self.screen,
                self.manager,
                maze,
                algo_info,
                algo_factory=algo_factory,
                enemy_count=self.enemy_count,
                collectible_positions=collectible_positions,
            )
        )

    def run(self, deltaTime=None) -> None:
        self.screen.fill(COL_BG)
        self.handle_seed_input()

        self.screen.blit(
            FONT_LG.render("Single and Multi-Agent Search Game", True, COL_TEXT_LIGHT), (50, 25)
        )

        self.screen.blit(
            FONT_SM.render("Select maze size:", True, COL_TEXT_LIGHT), (50, 80)
        )
        for button in self.maze_buttons:
            button.process(self.screen)

        self.screen.blit(
            FONT_SM.render("Select algorithm:", True, COL_TEXT_LIGHT), (50, 160)
        )
        for i, button in enumerate(self.algo_buttons):
            button.process(self.screen, selected=(i == self.selected_algo_index))

        if self.algo_uses_heuristic():
            self.screen.blit(
                FONT_SM.render("Heuristic:", True, COL_TEXT_LIGHT), (50, 280)
            )
            for i, button in enumerate(self.heuristic_buttons):
                button.process(
                    self.screen, selected=(i == self.selected_heuristic_index)
                )
        else:
            algo_info = ALGORITHMS[self.selected_algo_index]
            enemy_desc = (
                "Chase (BFS pursuit)"
                if algo_info["enemy"] is ChaseState
                else "Wander (random patrol)"
            )
            self.screen.blit(
                FONT_XS.render(
                    f"Selected: {algo_info['name']} | Enemy behaviour: {enemy_desc}",
                    True,
                    COL_TEXT_LIGHT,
                ),
                (50, 280),
            )

        # Simulation parameters
        self.screen.blit(
            FONT_SM.render("Simulation parameters:", True, COL_TEXT_LIGHT), (50, 325)
        )
        self.draw_seed_input(x=500, y=325)

        draw_stepper(
            self.screen,
            "Enemies:",
            self.enemy_count,
            self.enemy_minus,
            self.enemy_plus,
            50,
            360,
        )
        draw_stepper(
            self.screen,
            "Collectibles:",
            self.collectible_count,
            self.coll_minus,
            self.coll_plus,
            50,
            400,
        )
        draw_stepper(
            self.screen,
            "Slow cells:",
            self.slow_count,
            self.slow_minus,
            self.slow_plus,
            500,
            360,
        )
        draw_stepper(
            self.screen,
            "Very slow cells:",
            self.v_slow_count,
            self.vslow_minus,
            self.vslow_plus,
            500,
            400,
        )

        note = "(note that the collectible count is ignored for 'Corners' and 'All cells' presets)"
        self.screen.blit(FONT_XS.render(note, True, (100, 100, 100)), (50, 440))

        # Collectible layout
        self.screen.blit(
            FONT_SM.render("Collectible layout:", True, COL_TEXT_LIGHT), (50, 470)
        )
        for name, button in self.layout_buttons:
            button.rect.y = 500
            button.process(self.screen, selected=(name == self.selected_layout))

        preset_info = {
            LAYOUT_RANDOM: f"{self.collectible_count} random",
            LAYOUT_CORNERS: "4 at corners",
            LAYOUT_ALL_CELLS: "every free cell",
        }
        self.screen.blit(
            FONT_XS.render(
                f"Placement: {preset_info[self.selected_layout]}", True, COL_TEXT_LIGHT
            ),
            (50, 535),
        )

        # Instructions
        self.screen.blit(
            FONT_XS.render(
                "Choose settings first, then click a maze size to begin."
                "Press ESC during simulation to return to the menu.",
                True,
                (120, 120, 120),
            ),
            (50, 565),
        )


class Simulator(Scene):
    """Scene which contains the maze and runs the simulation."""

    def __init__(
        self,
        screen: pygame.Surface,
        manager: SceneManager,
        maze: Maze,
        algo_info: dict,
        algo_factory: Callable = None,
        enemy_count: int = 1,
        collectible_positions: Optional[List[Tuple[int, int]]] = None,
    ):
        self.screen = screen
        self.manager = manager
        self.maze = maze
        self.algo_info = algo_info
        self.maze_surface = pygame.Surface(screen.get_size())
        self.maze_surface.fill(COL_BG)
        self.agent_index = 0

        self.turn_timer = 0
        self.turn_delay = 100
        self.turn_count = 0

        self.enemy_count = enemy_count
        self.player_alive = True

        # Create collectibles in specific positions
        if collectible_positions is None:
            collectible_positions = []
        self.collectibles: list[Collectible] = [
            Collectible(maze, pos=pos) for pos in collectible_positions
        ]
        self.collectible_count = len(self.collectibles)

        # Use the factory, or fall back to the class
        player_algo = algo_factory if algo_factory is not None else algo_info["class"]
        self.player = Player(self.maze, player_algo, (1, 1), self.collectibles)

        enemy_state_class = algo_info["enemy"]
        self.enemies: list[Enemy] = []
        for _ in range(self.enemy_count):
            enemy = Enemy(self.maze)
            enemy.player_ref = self.player
            enemy.set_state(enemy_state_class(enemy))
            self.enemies.append(enemy)

        if self.enemy_count > 0:
            self.turn_delay /= (1 + self.enemy_count)

        self.hud_surface = pygame.Surface((WIDTH, 45), pygame.SRCALPHA)

    def check_collision(self) -> bool:
        """Returns True if an enemy occupies the same cell as the player."""
        for enemy in self.enemies:
            if enemy.pos == self.player.pos:
                return True
        return False

    def execute_turn(self) -> None:
        """Execute one agent's turn in the cycle."""
        if not self.player_alive or self.player.state.finished:
            return

        # Player turn
        if self.agent_index == 0:
            self.player.run(self.enemies, self.collectibles)
            self.turn_count += 1
            if self.player.state.finished:
                return

        # Enemy turn(s)
        else:
            enemy = self.enemies[self.agent_index - 1]
            enemy.run()

        # Check for collision after every agent's move
        if self.check_collision():
            self.player_alive = False
            return

        # Next agent
        self.agent_index += 1
        if self.agent_index > len(self.enemies):
            self.agent_index = 0

    def draw_hud(self) -> None:
        """Draw the overlay at the bottom of the screen."""
        self.hud_surface.fill(COL_HUD_BG)

        collected = sum(1 for c in self.collectibles if c.collected)

        # Algorithm name and enemy type
        enemy_label = "Chasing" if self.algo_info["enemy"] is ChaseState else "Wandering"
        left_text = f"{self.algo_info['name']}  vs  {enemy_label} enemies"
        left_surf = FONT_SM.render(left_text, True, COL_TEXT_LIGHT)
        self.hud_surface.blit(left_surf, (12, 12))

        # Collectibles and turn count
        mid_text = (
            f"Collected: {collected}/{self.collectible_count} Turns: {self.turn_count}"
        )
        mid_surf = FONT_SM.render(mid_text, True, COL_TEXT_LIGHT)
        self.hud_surface.blit(mid_surf, ((WIDTH - mid_surf.get_width()) // 2, 12))

        # Seed
        seed_surf = FONT_SM.render(f"Seed: {self.maze.seed}", True, COL_TEXT_LIGHT)
        self.hud_surface.blit(seed_surf, (WIDTH - seed_surf.get_width() - 12, 12))

        self.screen.blit(self.hud_surface, (0, HEIGHT - 45))

    def run(self, deltaTime: float) -> None:
        self.screen.blit(self.maze_surface, (0, 0))
        self.maze.draw(self.maze_surface)

        # Turn logic
        self.turn_timer += deltaTime
        if self.turn_timer >= self.turn_delay:
            self.execute_turn()
            self.turn_timer -= self.turn_delay

        # Draw agents and collectibles
        for collectible in self.collectibles:
            if not collectible.collected:
                collectible.draw(self.screen)

        self.player.draw(self.screen)
        for enemy in self.enemies:
            enemy.draw(self.screen)

        self.draw_hud()

        if self.player.state.finished:
            self.manager.set_scene(
                ResultScreen(
                    self.screen,
                    self.manager,
                    outcome="success",
                    algo_name=self.algo_info["name"],
                    turn_count=self.turn_count,
                    seed=self.maze.seed,
                    collected=sum(1 for c in self.collectibles if c.collected),
                    total=self.collectible_count,
                )
            )
            return

        if not self.player_alive:
            self.manager.set_scene(
                ResultScreen(
                    self.screen,
                    self.manager,
                    outcome="death",
                    algo_name=self.algo_info["name"],
                    turn_count=self.turn_count,
                    seed=self.maze.seed,
                    collected=sum(1 for c in self.collectibles if c.collected),
                    total=self.collectible_count,
                )
            )
            return

        keys = pygame.key.get_pressed()
        if keys[pygame.K_ESCAPE]:
            self.manager.set_scene(Menu(self.screen, self.manager))


class ResultScreen(Scene):
    """Displays the outcome of a simulation."""

    def __init__(
        self,
        screen: pygame.Surface,
        manager: SceneManager,
        outcome: str,
        algo_name: str,
        turn_count: int,
        seed: int,
        collected: int,
        total: int,
    ) -> None:
        self.screen = screen
        self.manager = manager
        self.outcome = outcome
        self.algo_name = algo_name
        self.turn_count = turn_count
        self.seed = seed
        self.collected = collected
        self.total = total

    def run(self, deltaTime: float) -> None:
        self.screen.fill(COL_BG)

        if self.outcome == "success":
            headline = "All objectives collected!"
            headline_color = COL_SUCCESS
        else:
            headline = "Player was caught!"
            headline_color = COL_DANGER

        headline_surf = FONT_LG.render(headline, True, headline_color)
        self.screen.blit(headline_surf, ((WIDTH - headline_surf.get_width()) // 2, 200))

        details = [
            f"Algorithm: {self.algo_name}",
            f"Collected: {self.collected} / {self.total}",
            f"Turns survived: {self.turn_count}",
            f"Maze seed: {self.seed}",
        ]

        for i, line in enumerate(details):
            surf = FONT_MD.render(line, True, COL_TEXT_LIGHT)
            self.screen.blit(surf, ((WIDTH - surf.get_width()) // 2, 300 + i * 35))

        prompt = FONT_SM.render(
            "Press SPACE to return to the menu.", True, COL_TEXT_LIGHT
        )
        self.screen.blit(prompt, ((WIDTH - prompt.get_width()) // 2, 450))

        keys = pygame.key.get_pressed()
        if keys[pygame.K_SPACE]:
            self.manager.set_scene(Menu(self.screen, self.manager))


def main() -> None:
    """Entry Point."""

    class EmptyScene(Scene):
        """Dummy scene."""

        def run(self, deltaTime: float = 0) -> None:
            pass

    manager = SceneManager(EmptyScene())
    menu = Menu(SCREEN, manager)
    manager.set_scene(menu)
    manager.run()


if __name__ == "__main__":
    main()
