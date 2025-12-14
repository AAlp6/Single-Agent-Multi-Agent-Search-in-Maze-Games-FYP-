import pygame, random
from typing import List, Optional, Set, Tuple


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
        # Contains the cost of each (free) cell in the grid
        self.cell_costs: List[List[int]] = [
            [1 for _ in range(rows)] for _ in range(cols)
        ]
        self.seed = random.seed(seed)  # Set seed if provided
        self.visited: Set[Tuple[int, int]] = set()  # cells visited/expanded
        self.final_path: Set[Tuple[int, int]] = set()  # final path constructed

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
        walls = [
            (row, col)
            for row in range(1, self.rows - 2)
            for col in range(1, self.cols - 2)
            if self.grid[row][col] == 1
        ]

        random.shuffle(walls)

        for row, col in walls[:n]:
            self.grid[row][col] = 0

    def add_cell_costs(
        self,
        slow_cells: int = 20,
        v_slow_cells: int = 10,
        slow_cost: int = 5,
        v_slow_cost: int = 15,
    ) -> None:
        """Assigns cell costs to randomly chosen free cells."""
        free_cells = [
            (row, col)
            for row in range(1, self.rows - 1)
            for col in range(1, self.cols - 1)
            if self.grid[row][col] == 0
        ]

        random.shuffle(free_cells)

        for r, c in free_cells[:slow_cells]:
            self.cell_costs[r][c] = slow_cost

        for r, c in free_cells[slow_cells : slow_cells + v_slow_cells]:
            self.cell_costs[r][c] = v_slow_cost

    def tint_color(self, base, tint, alpha):
        """Tint the colour of the cell"""
        return (
            int(base[0] * (1 - alpha) + tint[0] * alpha),
            int(base[1] * (1 - alpha) + tint[1] * alpha),
            int(base[2] * (1 - alpha) + tint[2] * alpha),
        )

    def draw(self, surface):
        """Draws the maze: black squares = walls, white = empty/path"""
        for row in range(self.rows):
            for col in range(self.cols):
                # White for path/free cells, black for walls
                color = (0, 0, 0) if self.grid[row][col] == 1 else (255, 255, 255)

                # Shade cells based on cost, higher cost = more saturated colour
                if self.cell_costs[row][col] > 1:
                    color = (200, 200 - min(150, self.cell_costs[row][col] * 10), 200)

                # Shade visited cells (expanded nodes)
                if (row, col) in self.visited:
                    color = self.tint_color(color, (100, 150, 255), 0.6)

                # Shade final path
                if (row, col) in self.final_path:
                    color = self.tint_color(color, (100, 255, 100), 0.6)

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

                # Outline only for free cells
                if self.grid[row][col] == 0:
                    pygame.draw.rect(
                        surface,
                        (210, 210, 210),
                        pygame.Rect(
                            col * self.cell_size,
                            row * self.cell_size,
                            self.cell_size,
                            self.cell_size,
                        ),
                        1,
                    )
