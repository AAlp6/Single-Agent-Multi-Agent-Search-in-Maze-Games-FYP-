import pytest
from collections import deque
from maze import Maze, Cell, random_free_cell
from util import get_neighbours
from tests.conftest import DUMMY_SCREEN


class TestCellDefaults:
    """Tests for the Cell dataclass defaults."""

    def test_default_cell_is_wall(self):
        cell = Cell(0, 0)
        assert cell.is_wall is True

    def test_default_cost_is_one(self):
        cell = Cell(0, 0)
        assert cell.cost == 1

    def test_default_flags_are_false(self):
        cell = Cell(0, 0)
        assert cell.visited is False
        assert cell.in_final_path is False
        assert cell.contains_collectible is False
        assert cell.contains_agent is False


class TestMazeGeneration:
    """Tests for the DFS maze generator."""

    def test_start_cell_is_free(self):
        """The cell passed to generate() must be opened."""
        maze = Maze(DUMMY_SCREEN, 15, 15, 20, seed=50)
        maze.generate(1, 1)
        assert maze.grid[1][1].is_wall is False

    def test_boundary_walls_intact(self):
        """The outermost cells must remain walls after generation."""
        maze = Maze(DUMMY_SCREEN, 15, 15, 20, seed=50)
        maze.generate(1, 1)

        for col in range(maze.cols):
            assert maze.grid[0][col].is_wall is True
            assert maze.grid[maze.rows - 1][col].is_wall is True

        for row in range(maze.rows):
            assert maze.grid[row][0].is_wall is True
            assert maze.grid[row][maze.cols - 1].is_wall is True

    def test_maze_is_connected(self):
        """Every free cell must be reachable from the start cell (via BFS)."""
        maze = Maze(DUMMY_SCREEN, 15, 15, 20, seed=50)
        maze.generate(1, 1)

        free_cells = {
            (row, col)
            for row in range(maze.rows)
            for col in range(maze.cols)
            if not maze.grid[row][col].is_wall
        }

        visited = set()
        queue = deque([(1, 1)])
        visited.add((1, 1))

        while queue:
            current = queue.popleft()
            for n in get_neighbours(maze, *current):
                if n not in visited:
                    visited.add(n)
                    queue.append(n)

        assert (
            visited == free_cells
        ), f"{len(free_cells - visited)} free cells are unreachable from (1, 1)"

    def test_different_seeds_produce_different_mazes(self):
        """Two mazes with different seeds SHOULD be different."""
        maze_a = Maze(DUMMY_SCREEN, 15, 15, 20, seed=0)
        maze_a.generate(1, 1)

        maze_b = Maze(DUMMY_SCREEN, 15, 15, 20, seed=100)
        maze_b.generate(1, 1)

        walls_a = {
            (row, col)
            for row in range(15)
            for col in range(15)
            if maze_a.grid[row][col].is_wall
        }
        walls_b = {
            (row, col)
            for row in range(15)
            for col in range(15)
            if maze_b.grid[row][col].is_wall
        }
        assert walls_a != walls_b


class TestRemoveWalls:
    """Tests for the remove_walls method."""

    def test_wall_count_decreases(self):
        """Removing walls should reduce the total number of wall cells."""
        maze = Maze(DUMMY_SCREEN, 15, 15, 20, seed=50)
        maze.generate(1, 1)

        walls_before = sum(
            1
            for row in range(maze.rows)
            for col in range(maze.cols)
            if maze.grid[row][col].is_wall
        )
        maze.remove_walls(10)
        walls_after = sum(
            1
            for row in range(maze.rows)
            for col in range(maze.cols)
            if maze.grid[row][col].is_wall
        )
        assert walls_after < walls_before

    def test_remove_zero_walls_changes_nothing(self):
        """Removing no walls should leave the maze unchanged."""
        maze = Maze(DUMMY_SCREEN, 15, 15, 20, seed=50)
        maze.generate(1, 1)

        sample = [
            [maze.grid[row][col].is_wall for col in range(maze.cols)]
            for row in range(maze.rows)
        ]
        maze.remove_walls(0)

        for row in range(maze.rows):
            for col in range(maze.cols):
                assert maze.grid[row][col].is_wall == sample[row][col]


class TestAddCellCosts:
    """Tests for the add_cell_costs method."""

    def test_correct_number_of_cost_cells(self):
        """This should assign the number of slow and very slow cells."""
        maze = Maze(DUMMY_SCREEN, 15, 15, 20, seed=50)
        maze.generate(1, 1)
        maze.add_cell_costs(slow_cells=5, v_slow_cells=3, slow_cost=5, v_slow_cost=15)

        slow = sum(
            1
            for row in maze.grid
            for cell in row
            if not cell.is_wall and cell.cost == 5
        )
        v_slow = sum(
            1
            for row in maze.grid
            for cell in row
            if not cell.is_wall and cell.cost == 15
        )
        assert slow == 5
        assert v_slow == 3

    def test_min_cost_updated(self):
        """min_cost should reflect the lowest cost among all free cells."""
        maze = Maze(DUMMY_SCREEN, 15, 15, 20, seed=50)
        maze.generate(1, 1)
        maze.add_cell_costs(slow_cells=5, v_slow_cells=3)
        assert maze.min_cost == 1

    def test_wall_cells_never_get_costs(self):
        """Only free cells should have their costs modified."""
        maze = Maze(DUMMY_SCREEN, 15, 15, 20, seed=50)
        maze.generate(1, 1)
        maze.add_cell_costs(slow_cells=20, v_slow_cells=10)

        for row in maze.grid:
            for cell in row:
                if cell.is_wall:
                    assert cell.cost == 1, "Wall cells must keep default cost."


class TestRandomFreeCell:
    """Tests for the random_free_cell method."""

    def test_returns_free_cell(self, open_maze):
        """The returned cell must not be a wall."""
        pos = random_free_cell(open_maze)
        row, col = pos
        assert not open_maze.grid[row][col].is_wall

    def test_avoids_occupied_cells(self, open_maze):
        """The returned cell must not already contain an agent or collectible."""
        open_maze.grid[1][1].contains_agent = True
        open_maze.grid[2][2].contains_collectible = True

        for _ in range(50):
            pos = random_free_cell(open_maze)
            assert pos != (1, 1)
            assert pos != (2, 2)

        # Clean up
        open_maze.grid[1][1].contains_agent = False
        open_maze.grid[2][2].contains_collectible = False
