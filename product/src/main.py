import pygame, sys, random
from typing import Callable, List, Optional, Tuple
from abc import ABC, abstractmethod
from maze import Maze
from agent import Player, Enemy
from states import (
    DFSState,
    BFSState,
    UCSState,
    AStarState,
    GreedyState,
    IdleState,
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
FONT: pygame.font.Font = pygame.font.SysFont("Arial", 40)


class Scene(ABC):
    """Abstract base class for scenes"""

    @abstractmethod
    def run(self, deltaTime: float) -> None:
        """Process the scene's events"""
        pass


class SceneManager:
    """Used to switch between scenes and run their events"""

    def __init__(self, initial_scene: Scene) -> None:
        self.current_scene = initial_scene

    def set_scene(self, new_scene: Scene) -> None:
        """Switches the current scene to the new one"""
        self.current_scene = new_scene

    def run(self) -> None:
        # Keep window open
        while True:
            deltaTime = CLOCK.tick(FPS)  # milliseconds since last frame

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

            self.current_scene.run(deltaTime)
            pygame.display.flip()


class Button:
    """Clickable button which can run a given process"""

    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        text: str,
        onclick: Optional[Callable[[], None]] = None,
    ) -> None:
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.onclick = onclick
        self.hover = False
        self.already_pressed = False

    def process(self, screen: pygame.Surface) -> None:
        """Runs a process exactly once upon click"""

        mouse_pos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        color: Tuple[int, int, int] = (255, 255, 255)

        if self.rect.collidepoint(mouse_pos):
            color = (180, 180, 180)
            if click and not self.already_pressed:
                self.already_pressed = True
                if self.onclick:
                    self.onclick()
                self.already_pressed = False

        pygame.draw.rect(screen, color, self.rect)
        text_surf = FONT.render(self.text, True, (0, 0, 0))
        screen.blit(
            text_surf,
            (
                self.rect.x + (self.rect.width - text_surf.get_width()) // 2,
                self.rect.y + (self.rect.height - text_surf.get_height()) // 2,
            ),
        )


class Menu(Scene):
    """Scene which allows user to control simulation variables"""

    def __init__(self, screen: pygame.Surface, manager: SceneManager) -> None:
        self.screen = screen
        self.manager = manager
        self.buttons: List[Button] = [
            Button(
                50,
                50,
                200,
                60,
                "Small Maze",
                lambda: self.create_maze(15, 15, 30, 13, 5, 1),
            ),
            Button(
                300,
                50,
                200,
                60,
                "Medium Maze",
                lambda: self.create_maze(25, 25, 25, 15, 20, 15),
            ),
            Button(
                550,
                50,
                200,
                60,
                "Large Maze",
                lambda: self.create_maze(35, 35, 20, 20, 30, 25),
            ),
        ]

    def create_maze(
        self,
        rows: int,
        cols: int,
        cell_size: int,
        walls_to_remove: int,
        slow_cells: int,
        v_slow_cells: int,
    ) -> None:
        """Generates a maze and switches to the maze scene"""
        seed = random.randint(0, 999999)
        maze = Maze(self.screen, rows, cols, cell_size, seed)
        maze.generate(1, 1)
        maze.remove_walls(walls_to_remove)
        maze.add_cell_costs(slow_cells, v_slow_cells)
        self.manager.set_scene(Simulator(self.screen, self.manager, maze))

    def run(self, deltaTime=None) -> None:
        self.screen.fill((50, 50, 50))
        for button in self.buttons:
            button.process(self.screen)


class Simulator(Scene):
    """Scene which contains the maze and runs the simulation (i.e. Agent's search)"""

    def __init__(
        self,
        screen: pygame.Surface,
        manager: SceneManager,
        maze: Maze,
    ):
        self.screen = screen
        self.manager = manager
        self.maze = maze
        self.maze_surface = pygame.Surface(screen.get_size())
        self.maze_surface.fill((50, 50, 50))
        self.agent_index = 0  # 0 = player, 1..N = enemies

        self.turn_timer = 0
        self.turn_delay = 100  # ms per turn (controls speed of agent movement)

        self.enemy_count = 3
        self.collectible_count = 3
        self.player_alive = True

        self.collectibles: list[Collectible] = [
            Collectible(maze) for _ in range(self.collectible_count)
        ]

        self.player = Player(self.maze, AlphaBetaState, (1, 1), self.collectibles)

        self.enemies = []
        for _ in range(self.enemy_count):
            enemy = Enemy(self.maze)
            enemy.player_ref = self.player
            enemy.set_state(ChaseState(enemy))
            self.enemies.append(enemy)

        if self.enemy_count >= 1:
            self.turn_delay /= self.enemy_count

        print(f"Maze seed: {self.maze.seed}")
        print(f"Player start: {self.player.pos}")
        print(f"Enemies: {self.enemy_count}, Collectibles: {self.collectible_count}")
        print(f"Collectible positions: {[c.pos for c in self.collectibles]}")

    def check_collision(self) -> bool:
        """Returns True if an enemy occupies the same cell as the player."""
        for enemy in self.enemies:
            if enemy.pos == self.player.pos:
                return True
        return False

    def execute_turn(self):
        if not self.player_alive:
            return

        # If the player has already collected everything, finish
        if self.player.state.finished:
            return

        # Player turn
        if self.agent_index == 0:
            self.player.run(self.enemies, self.collectibles)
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

        # Move to next agent
        self.agent_index += 1

        # Loop back
        if self.agent_index > len(self.enemies):
            self.agent_index = 0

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

        # Exit when all collected
        if self.player.state.finished:
            print("All collectibles collected! Ending game.")
            pygame.time.wait(1000)
            self.manager.set_scene(Menu(self.screen, self.manager))
            return
            
        # Return to menu if player was caught
        if not self.player_alive:
            print("Player was caught by an enemy! Ending game.")
            pygame.display.flip()
            pygame.time.wait(1000)
            self.manager.set_scene(Menu(self.screen, self.manager))
            return

        # Keyboard events
        keys = pygame.key.get_pressed()
        if keys[pygame.K_ESCAPE]:
            # Return to menu
            self.manager.set_scene(Menu(self.screen, self.manager))


def main() -> None:
    """Entry Point"""

    class EmptyScene(Scene):
        """Dummy scene"""

        def run(self) -> None:
            pass

    manager = SceneManager(EmptyScene())
    menu = Menu(SCREEN, manager)
    manager.set_scene(menu)
    manager.run()


if __name__ == "__main__":
    main()
