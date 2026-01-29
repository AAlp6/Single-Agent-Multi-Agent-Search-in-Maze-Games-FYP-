import random
import pygame
from typing import Optional, Tuple


class Collectible:
    def __init__(self, maze, pos: Optional[Tuple[int, int]] = None) -> None:
        self.maze = maze
        self.cell = maze.cell_size
        self.collected = False

        if pos is None:
            pos = self.random_free_cell()

        self.pos: Tuple[int, int] = pos
        self.maze.grid[self.pos[0]][self.pos[1]].contains_collectible = True
        self.color = (50, 200, 50)

    def random_free_cell(self) -> Tuple[int, int]:
        """Returns a random cell if the position is not a wall and does not have a collectible"""
        free_cells = [
            (row, col)
            for row in range(self.maze.rows)
            for col in range(self.maze.cols)
            if not self.maze.grid[row][col].is_wall
            and not self.maze.grid[row][col].contains_collectible
        ]
        return random.choice(free_cells)

    def draw(self, screen: pygame.Surface) -> None:
        row, col = self.pos
        pygame.draw.circle(
            screen,
            self.color,
            (col * self.cell + self.cell // 2, row * self.cell + self.cell // 2),
            self.cell // 3,
        )
