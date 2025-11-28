import pygame, sys, random
from typing import Callable, List, Optional, Tuple
from abc import ABC, abstractmethod
from maze import Maze
from agent import Agent
from collectible import Collectible

# random.seed(50)
pygame.init()
WIDTH, HEIGHT = 1000, 750
SCREEN: pygame.Surface = pygame.display.set_mode((WIDTH, HEIGHT))
CLOCK: pygame.time.Clock = pygame.time.Clock()
FPS: int = 30
FONT: pygame.font.Font = pygame.font.SysFont("Arial", 40)


class Scene(ABC):
    """Base/parent class for scenes"""

    @abstractmethod
    def run(self) -> None:
        pass

    @abstractmethod
    def update(self) -> None:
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
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

            self.current_scene.run()
            self.current_scene.update()
            pygame.display.flip()
            CLOCK.tick(FPS)


class Button:
    """Clickable button which runs a given process"""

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

    def __init__(self, screen: pygame.Surface, manager: "SceneManager") -> None:
        self.screen = screen
        self.manager = manager
        self.buttons: List[Button] = [
            Button(50, 50, 200, 60, "Small Maze", lambda: self.create_maze(15, 15, 30)),
            Button(
                300, 50, 200, 60, "Medium Maze", lambda: self.create_maze(25, 25, 25)
            ),
            Button(
                550, 50, 200, 60, "Large Maze", lambda: self.create_maze(35, 35, 20)
            ),
        ]

    def create_maze(self, rows: int, cols: int, cell_size: int) -> None:
        """Generates a maze and switches to the maze scene"""
        maze = Maze(self.screen, rows, cols, cell_size)
        maze.generate(1, 1)
        self.manager.set_scene(Simulator(self.screen, self.manager, maze))

    def run(self) -> None:
        self.screen.fill((50, 50, 50))
        for button in self.buttons:
            button.process(self.screen)

    def update(self) -> None:
        pass


class Simulator(Scene):
    """Scene which contains the maze and runs the simulation (i.e. Agent's search)"""

    def __init__(
        self,
        screen: pygame.Surface,
        manager: SceneManager,
        maze: Maze,
        collectible_pos=None,
    ):
        self.screen = screen
        self.manager = manager
        self.maze = maze

        self.maze_surface = pygame.Surface(screen.get_size())
        self.maze_surface.fill((0, 0, 0))
        self.maze.draw(self.maze_surface)

        self.collectible = Collectible(maze, pos=collectible_pos)
        self.agent = Agent(self.maze, start=(1, 1))

    def run(self) -> None:
        self.screen.blit(self.maze_surface, (0, 0))
        self.collectible.draw(self.screen)
        self.agent.dfs_step(self.collectible)
        self.agent.draw(self.screen)

        # exit when collected
        if self.collectible.collected:
            print("Reached objective, ending simulation")
            pygame.time.wait(1000)
            self.manager.set_scene(Menu(self.screen, self.manager))

        keys = pygame.key.get_pressed()
        if keys[pygame.K_ESCAPE]:
            # Return to menu
            self.manager.set_scene(Menu(self.screen, self.manager))

    def update(self) -> None:
        pass


def main() -> None:
    """Entry Point"""

    class EmptyScene(Scene):
        """Dummy scene"""

        def run(self) -> None:
            pass

        def update(self) -> None:
            pass

    manager = SceneManager(EmptyScene())
    menu = Menu(SCREEN, manager)
    manager.set_scene(menu)
    manager.run()


if __name__ == "__main__":
    main()
