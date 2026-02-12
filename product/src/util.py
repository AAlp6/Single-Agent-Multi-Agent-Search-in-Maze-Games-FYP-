import random
from typing import Tuple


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
