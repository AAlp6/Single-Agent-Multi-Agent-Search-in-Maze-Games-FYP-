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

        self.color = (50, 200, 50)

    def is_valid_position(self, pos: Tuple[int, int]) -> bool:
        """Returns true if the position is within the maze boundaries and is not a wall"""
        row, col = pos
        if not (1 <= row < self.maze.rows and 1 <= col < self.maze.cols):
            return False
        return not self.maze.grid[row][col].is_wall

    def random_free_cell(self) -> Tuple[int, int]:
        """Selects a random free cell (i.e not a wall)"""
        free_cells = [
            (row, col)
            for row in range(self.maze.rows)
            for col in range(self.maze.cols)
            if not self.maze.grid[row][col].is_wall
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
