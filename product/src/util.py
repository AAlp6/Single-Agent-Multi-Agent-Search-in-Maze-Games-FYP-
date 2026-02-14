import random
from typing import Tuple, Generator, List, Tuple, Set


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


def get_neighbours(maze, row: int, col: int) -> Generator:
    """Returns neighbours that are two cells away"""

    vectors: List[Tuple[int, int]] = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    for row_dir, col_dir in vectors:
        next_row, next_col = row + row_dir, col + col_dir

        if (
            1 <= next_row < maze.rows - 1
            and 1 <= next_col < maze.cols - 1
            and not maze.grid[next_row][next_col].is_wall
        ):
            yield (next_row, next_col)
