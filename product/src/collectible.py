import random
import pygame
from typing import Optional, Tuple


class Collectible:
    def __init__(self, maze, pos: Optional[Tuple[int, int]] = None):
        self.maze = maze
        self.cell = maze.cell_size
        self.collected = False
        self.pos = pos

        if pos is None:
            self.pos = self.random_free_cell()
        else:
            raise ValueError(f"Invalid collectible position: {pos}")

        self.color = (0, 255, 0)

    def is_valid_position(self, pos: Tuple[int, int]) -> bool:
        row, col = pos
        if not (0 <= row < self.maze.rows and 0 <= col < self.maze.cols):
            return False
        return self.maze.grid[row][col] == 0

    def random_free_cell(self) -> Tuple[int, int]:
        free_cells = [
            (row, col)
            for row in range(self.maze.rows)
            for col in range(self.maze.cols)
            if self.maze.grid[row][col] == 0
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
