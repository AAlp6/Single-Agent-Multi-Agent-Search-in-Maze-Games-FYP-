import random
from collections import deque
from typing import Tuple, Generator, List, Set, Dict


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


def line_of_sight(
    maze, origin: Tuple[int, int], max_range: int = 5
) -> Set[Tuple[int, int]]:
    """Look in the 4 cardinal directions from origin, returning every
    free cell that is visible (unobstructed by walls) within max_range steps.

    The player has a corridor-based field of view; it can see down
    straight passages, but not around corners.
    """
    visible: Set[Tuple[int, int]] = set()
    row, col = origin
    directions: List[Tuple[int, int]] = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    for row_dir, col_dir in directions:
        for step in range(1, max_range + 1):
            next_row, next_col = row + row_dir * step, col + col_dir * step

            # Stop at grid boundaries
            if not (0 <= next_row < maze.rows and 0 <= next_col < maze.cols):
                break

            # Stop if the ray hits a wall
            if maze.grid[next_row][next_col].is_wall:
                break

            visible.add((next_row, next_col))

    return visible


def bfs_distance_map(
    maze, sources: List[Tuple[int, int]]
) -> Dict[Tuple[int, int], int]:
    """Returns a dictionary mapping every reachable cell
    to the distance from the nearest source."""
    queue: deque[Tuple[int, int]] = deque()
    dist: Dict[Tuple[int, int], int] = {}

    # Start BFS from all remaining sources
    for src in sources:
        queue.append(src)
        dist[src] = 0

    while queue:
        current = queue.popleft()
        for n in get_neighbours(maze, *current):
            if n not in dist:
                dist[n] = dist[current] + 1
                queue.append(n)

    return dist
