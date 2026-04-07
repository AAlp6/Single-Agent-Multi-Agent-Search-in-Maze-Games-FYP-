import pytest
from util import get_neighbours, line_of_sight, bfs_distance_map


class TestGetNeighbours:
    """Tests for the get_neighbours function."""

    def test_centre_cell_returns_four_neighbours(self, open_maze):
        """A cell in the middle of an open maze should have 4 neighbours."""
        result = set(get_neighbours(open_maze, 3, 3))
        assert result == {(2, 3), (4, 3), (3, 2), (3, 4)}

    def test_corner_cell_returns_two_neighbours(self, open_maze):
        """Cell (1,1) borders the outer wall on two sides."""
        result = set(get_neighbours(open_maze, 1, 1))
        assert result == {(1, 2), (2, 1)}

    def test_wall_cell_excluded(self, corridor_maze):
        """Neighbours that are walls must not be returned."""
        # (1,3) is a wall in corridor_maze, (1,3) should not count as a neighbour of (1,2)
        result = set(get_neighbours(corridor_maze, 1, 2))
        assert (1, 3) not in result

    def test_returns_empty_when_surrounded_by_walls(self):
        """A free cell surrounded by walls on all sides has no neighbours."""
        from tests.conftest import maze_from_layout

        maze = maze_from_layout(
            [
                "WWWWW",
                "WW.WW",
                "WWWWW",
            ]
        )
        result = list(get_neighbours(maze, 1, 2))
        assert result == []


class TestLineOfSight:
    """Tests for the line_of_sight function."""

    def test_sees_down_open_corridor(self, open_maze):
        """In a fully open maze the player should see up to max_range cells
        in each cardinal direction."""
        visible = line_of_sight(open_maze, (3, 3), max_range=5)

        assert (3, 4) in visible  # right
        assert (3, 2) in visible  # left
        assert (2, 3) in visible  # up
        assert (4, 3) in visible  # down

    def test_wall_blocks_vision(self, corridor_maze):
        """A wall should block line of sight (cells beyond are not visible)."""
        # From (1,1), looking right: (1,2) is free, (1,3) is wall
        visible = line_of_sight(corridor_maze, (1, 1), max_range=5)

        assert (1, 2) in visible  # visible before the wall
        assert (1, 3) not in visible  # the wall itself
        assert (1, 4) not in visible  # beyond the wall

    def test_range_limit(self, open_maze):
        """Cells beyond max_range should not be visible."""
        visible = line_of_sight(open_maze, (3, 1), max_range=2)

        assert (3, 2) in visible  # within range
        assert (3, 3) in visible  # within range
        assert (3, 4) not in visible  # beyond range

    def test_origin_not_in_visible_set(self, open_maze):
        """origin cell itself should not be included in the visible set."""
        visible = line_of_sight(open_maze, (3, 3), max_range=5)
        assert (3, 3) not in visible

    def test_cannot_see_around_corners(self, corridor_maze):
        """Line of sight is cardinal only (diagonal cells are never visible)."""
        visible = line_of_sight(corridor_maze, (1, 1), max_range=5)
        assert (2, 2) not in visible


class TestBfsDistanceMap:
    """Tests for the bfs_distance_map function."""

    def test_adjacent_cell_distance_1(self, open_maze):
        """A cell one step away from the source should have distance 1."""
        result = bfs_distance_map(open_maze, [(3, 3)])
        assert result[(3, 4)] == 1

    def test_all_free_cells_reachable(self, open_maze):
        """In a fully open maze, every free cell should appear in the map."""
        result = bfs_distance_map(open_maze, [(1, 1)])
        free_cells = {
            (row, col)
            for row in range(open_maze.rows)
            for col in range(open_maze.cols)
            if not open_maze.grid[row][col].is_wall
        }
        assert free_cells == set(result.keys())

    def test_distance_increases_with_steps(self, open_maze):
        """Cells further away should have higher distances."""
        result = bfs_distance_map(open_maze, [(1, 1)])
        assert result[(1, 2)] < result[(1, 5)]

    def test_blocked_cells_routed_around(self, open_maze):
        """Blocking a cell should force BFS to take a longer path."""
        dist_direct = bfs_distance_map(open_maze, [(1, 1)])
        dist_blocked = bfs_distance_map(open_maze, [(1, 1)], blocked={(1, 2)})

        assert dist_blocked.get((1, 3), float("inf")) > dist_direct[(1, 3)]

    def test_source_has_distance_zero(self, open_maze):
        """The source cell should have distance of 0."""
        result = bfs_distance_map(open_maze, [(3, 3)])
        assert result[(3, 3)] == 0
