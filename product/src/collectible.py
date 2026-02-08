import random
import pygame
from typing import Optional, Tuple
from util import random_free_cell


class Collectible:
    def __init__(self, maze, pos: Optional[Tuple[int, int]] = None) -> None:
        self.maze = maze
        self.cell = maze.cell_size
        self.collected = False

        if pos is None:
            pos = random_free_cell(maze)

        self.pos: Tuple[int, int] = pos
        self.maze.grid[self.pos[0]][self.pos[1]].contains_collectible = True
        self.color = (50, 200, 50)

    def draw(self, screen: pygame.Surface) -> None:
        row, col = self.pos
        pygame.draw.circle(
            screen,
            self.color,
            (col * self.cell + self.cell // 2, row * self.cell + self.cell // 2),
            self.cell // 3,
        )
