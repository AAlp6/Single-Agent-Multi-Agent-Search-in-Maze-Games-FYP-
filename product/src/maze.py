import pygame, random
from typing import List, Optional, Tuple


class Maze:
    def __init__(
        self,
        screen: pygame.Surface,
        rows: int,
        cols: int,
        cell_size: int,
        seed: Optional[int] = None,
    ) -> None:
        self.screen: pygame.Surface = screen
        self.rows: int = rows
        self.cols: int = cols
        self.cell_size: int = cell_size
        # 1 = wall, 0 = empty/path
        self.grid: List[List[int]] = [[1 for _ in range(rows)] for _ in range(cols)]
        self.seed = random.seed(seed)  # Set seed if provided

    def generate(self, row: int, col: int) -> None:
        """Generates a maze using DFS"""
        # Mark starting point as free
        self.grid[row][col] = 0
        vectors: List[Tuple[int, int]] = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        random.shuffle(vectors)

        for x_dir, y_dir in vectors:
            # Jump two cells across in the direction
            next_row, next_col = (row + 2 * x_dir), (col + 2 * y_dir)

            # If the next cell is within bounds and is a wall
            if (
                (1 <= next_row < self.rows - 1)
                and (1 <= next_col < self.cols - 1)
                and self.grid[next_row][next_col] == 1
            ):
                # Mark cell (between the current and next cell) as free and add to the path
                self.grid[row + x_dir][col + y_dir] = 0
                self.generate(next_row, next_col)

    def remove_walls(self, n: int) -> None:
        """Randomly removes a number of walls to create more passages/loops"""
        attempts = 0
        removed = 0

        # Maximum number of attempts in case invalid positions are picked
        max_attempts = n * 10

        while removed < n and attempts < max_attempts:
            attempts += 1

            # Pick random cell inside the grid boundaries
            row = random.randint(1, self.rows - 2)  
            col = random.randint(1, self.cols - 2)

            if self.grid[row][col] == 1:
                self.grid[row][col] = 0
                removed += 1

    def draw(self, surface):
        """Draws the maze: black squares = walls, white = empty/path"""
        for row in range(self.rows):
            for col in range(self.cols):
                color = (0, 0, 0) if self.grid[row][col] == 1 else (255, 255, 255)
                pygame.draw.rect(
                    surface,
                    color,
                    pygame.Rect(
                        col * self.cell_size,
                        row * self.cell_size,
                        self.cell_size,
                        self.cell_size,
                    ),
                )
