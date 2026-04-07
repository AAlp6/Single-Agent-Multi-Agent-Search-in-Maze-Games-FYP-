import os, sys, pytest
import pygame
from maze import Maze

os.environ["SDL_VIDEODRIVER"] = "dummy"

pygame.init()
DUMMY_SCREEN = pygame.display.set_mode((1, 1))

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


# Build maze from a string map
def maze_from_layout(layout: list[str], cell_size: int = 20) -> Maze:
    """Build a Maze whose wall/cost pattern matches *layout*.

    Each character maps to:
        'W' -> wall
        '.' -> free, cost 1
        '$' -> free, cost 5
        '#' -> free, cost 15
    """
    rows = len(layout)
    cols = len(layout[0])

    maze = Maze(DUMMY_SCREEN, rows, cols, cell_size, seed=None)

    for r, row_str in enumerate(layout):
        for c, ch in enumerate(row_str):
            cell = maze.grid[r][c]
            if ch == "W":
                cell.is_wall = True
                cell.cost = 1
            elif ch == "$":
                cell.is_wall = False
                cell.cost = 5
            elif ch == "#":
                cell.is_wall = False
                cell.cost = 15
            else:  # '.'
                cell.is_wall = False
                cell.cost = 1

    maze.min_cost = min(
        cell.cost for row in maze.grid for cell in row if not cell.is_wall
    )
    return maze


@pytest.fixture
def open_maze():
    """7x7 maze with all interior cells free (cost 1).

    WWWWWWW
    W.....W
    W.....W
    W.....W
    W.....W
    W.....W
    WWWWWWW
    """
    return maze_from_layout(
        [
            "WWWWWWW",
            "W.....W",
            "W.....W",
            "W.....W",
            "W.....W",
            "W.....W",
            "WWWWWWW",
        ]
    )


@pytest.fixture
def corridor_maze():
    """7x7 maze with a wall dividing left and right halves.
    A single gap at (3,3) connects the two sides.

    WWWWWWW
    W..W..W
    W..W..W
    W.....W
    W..W..W
    W..W..W
    WWWWWWW
    """
    return maze_from_layout(
        [
            "WWWWWWW",
            "W..W..W",
            "W..W..W",
            "W.....W",
            "W..W..W",
            "W..W..W",
            "WWWWWWW",
        ]
    )


@pytest.fixture
def cost_maze():
    """7x7 maze with varied cell costs.
    Top path (row 1) goes through expensive cells, bottom path (row 3) is cheap.

    WWWWWWW
    W$#$#.W
    WWWWW.W
    W.....W
    W.WWWWW
    W.....W
    WWWWWWW
    """
    return maze_from_layout(
        [
            "WWWWWWW",
            "W$#$#.W",
            "WWWWW.W",
            "W.....W",
            "W.WWWWW",
            "W.....W",
            "WWWWWWW",
        ]
    )


@pytest.fixture
def screen():
    """Dummy for drawing tests."""
    return DUMMY_SCREEN
