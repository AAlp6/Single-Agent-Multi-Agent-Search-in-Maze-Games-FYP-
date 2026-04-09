import pygame, random
from typing import List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class Cell:
    row: int
    col: int
    cost: int = 1  # Default cost
    is_wall: bool = True  # Default as a wall
    visited: bool = False
    in_final_path: bool = False
    contains_collectible: bool = False
    contains_agent: bool = False


def random_free_cell(maze) -> Tuple[int, int]:
    """Returns a random cell if the position is not a wall and does not have a collectible"""
    free_cells = [
        (row, col)
        for row in range(maze.rows)
        for col in range(maze.cols)
        if not maze.grid[row][col].is_wall
        and not maze.grid[row][col].contains_collectible
        and not maze.grid[row][col].contains_agent
    ]
    return random.choice(free_cells)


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
        self.min_cost: int = 1

        # Grid of Cell objects
        self.grid: List[List[Cell]] = [
            [Cell(r, c) for c in range(cols)] for r in range(rows)
        ]

        # Set seed if provided
        self.seed = seed
        random.seed(seed)

    def generate(self, row: int, col: int) -> None:
        """Generates a maze using DFS"""
        # Mark starting point as free
        self.grid[row][col].is_wall = False

        vectors: List[Tuple[int, int]] = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        random.shuffle(vectors)

        for row_dir, col_dir in vectors:
            # Jump two cells across in the direction
            next_row, next_col = (row + 2 * row_dir), (col + 2 * col_dir)

            # If the next cell is within bounds and is a wall
            if (
                (1 <= next_row < self.rows - 1)
                and (1 <= next_col < self.cols - 1)
                and self.grid[next_row][next_col].is_wall
            ):
                # Mark cell (between the current and next cell) as free and add to the path
                self.grid[row + row_dir][col + col_dir].is_wall = False
                self.generate(next_row, next_col)

    def remove_walls(self, n: int) -> None:
        """Randomly removes a number of walls to create more passages/loops"""
        walls = []
        for row in self.grid[1:-1]:
            for cell in row[1:-1]:
                if not cell.is_wall:
                    continue
                # Check for passages on opposite sides to create a new cycle
                row, col = cell.row, cell.col
                connects_horizontal = (
                    col - 1 >= 0
                    and col + 1 < self.cols
                    and not self.grid[row][col - 1].is_wall
                    and not self.grid[row][col + 1].is_wall
                )
                connects_vertical = (
                    row - 1 >= 0
                    and row + 1 < self.rows
                    and not self.grid[row - 1][col].is_wall
                    and not self.grid[row + 1][col].is_wall
                )

                if connects_horizontal or connects_vertical:
                    walls.append(cell)

        random.shuffle(walls)

        for cell in walls[:n]:
            cell.is_wall = False

    def add_cell_costs(
        self,
        slow_cells: int = 20,
        v_slow_cells: int = 10,
        slow_cost: int = 5,
        v_slow_cost: int = 15,
    ) -> None:
        """Assigns cell costs to random free cells."""
        free_cells = [cell for row in self.grid for cell in row if not cell.is_wall]

        random.shuffle(free_cells)

        for cell in free_cells[:slow_cells]:
            cell.cost = slow_cost

        for cell in free_cells[slow_cells : slow_cells + v_slow_cells]:
            cell.cost = v_slow_cost

        self.min_cost = min(
            cell.cost for row in self.grid for cell in row if not cell.is_wall
        )

    def tint_color(self, base, tint, alpha):
        """Tint the colour of the cell"""
        return (
            int(base[0] * (1 - alpha) + tint[0] * alpha),
            int(base[1] * (1 - alpha) + tint[1] * alpha),
            int(base[2] * (1 - alpha) + tint[2] * alpha),
        )

    def draw(self, surface: pygame.Surface):
        """Draws the maze: black squares = walls, white = empty/path"""
        for row in self.grid:
            for cell in row:
                # White for path/free cells, black for walls
                if cell.is_wall:
                    color = (0, 0, 0)
                else:
                    color = (255, 255, 255)

                # Shade cells based on cost, higher cost = more saturated colour
                if cell.cost > 1:
                    color = (
                        200,
                        200 - min(150, cell.cost * 10),
                        200,
                    )

                # Shade visited cells (expanded nodes)
                if cell.visited:
                    color = self.tint_color(color, (100, 150, 255), 0.6)

                # Shade final path
                if cell.in_final_path:
                    color = self.tint_color(color, (100, 255, 100), 0.6)

                rect = pygame.Rect(
                    cell.col * self.cell_size,
                    cell.row * self.cell_size,
                    self.cell_size,
                    self.cell_size,
                )

                pygame.draw.rect(surface, color, rect)

                # Outline only for free cells
                if not cell.is_wall:
                    pygame.draw.rect(surface, (210, 210, 210), rect, 1)
