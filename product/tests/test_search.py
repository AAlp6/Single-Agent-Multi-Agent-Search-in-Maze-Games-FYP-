import pytest
from util import get_neighbours
from collectible import Collectible
from agent import Player
from states import BFSState, DFSState, UCSState, AStarState, GreedyState
from tests.conftest import maze_from_layout


def build_player(maze, algo_class, start, collectible_pos, **algo_args):
    """Create a Player with one collectible and run its search to completion."""
    collectible = Collectible(maze, pos=collectible_pos)
    player = Player(
        maze,
        lambda agent: algo_class(agent, **algo_args),
        start=start,
        collectibles=[collectible],
    )
    state = player.state

    state.run()
    return player, state


def path_is_valid(maze, path):
    """Check that every cell in the path is free and each pair are neighbours."""
    for row, col in path:
        assert not maze.grid[row][col].is_wall, f"Path contains wall cell ({row},{col})"

    for i in range(len(path) - 1):
        neighbours = set(get_neighbours(maze, *path[i]))
        assert (
            path[i + 1] in neighbours
        ), f"Step {path[i]} -> {path[i+1]} are not neighbours"


class TestBFS:

    def test_finds_shortest_path_straight_line(self, open_maze):
        """In an open maze, BFS from (1,1) to (1,5) should take exactly 4 steps."""
        player, state = build_player(open_maze, BFSState, (1, 1), (1, 5))

        assert state.path is not None and len(state.path) > 0
        assert state.path[-1] == (1, 5)
        assert len(state.path) == 5  # includes start

    def test_path_is_valid(self, open_maze):
        """Every step in the BFS path must be a legal neighbour move."""
        player, state = build_player(open_maze, BFSState, (1, 1), (5, 5))
        path_is_valid(open_maze, state.path)

    def test_finds_path_through_gap(self, corridor_maze):
        """BFS must find the path through the single gap at (3,3)."""
        player, state = build_player(corridor_maze, BFSState, (1, 1), (1, 5))

        path_is_valid(corridor_maze, state.path)
        assert state.path[-1] == (1, 5)
        rows_in_path = [pos[0] for pos in state.path]
        assert 3 in rows_in_path, "Path should route through the gap at row 3"


class TestDFS:

    def test_finds_a_valid_path(self, open_maze):
        """DFS should find some path; every step must be legal."""
        player, state = build_player(open_maze, DFSState, (1, 1), (5, 5))

        assert state.path is not None and len(state.path) > 0
        assert state.path[-1] == (5, 5)
        path_is_valid(open_maze, state.path)

    def test_path_starts_at_agent(self, open_maze):
        """The first cell in the DFS path must be the agent's start position."""
        player, state = build_player(open_maze, DFSState, (1, 1), (3, 3))
        assert state.path[0] == (1, 1)


class TestUCS:

    def test_prefers_cheap_over_short_path(self):
        """Given a short expensive path and a long cheap path, UCS should
        choose the cheaper one."""
        maze = maze_from_layout(
            [
                "WWWWWWW",
                "W.#...W",
                "W.W.W.W",
                "W.....W",
                "W.W.W.W",
                "W.....W",
                "WWWWWWW",
            ]
        )
        player, state = build_player(maze, UCSState, (1, 1), (1, 5))

        total_cost = sum(maze.grid[row][col].cost for row, col in state.path)
        assert (
            total_cost < 19
        ), f"UCS found path with cost {total_cost}; expected < 19 (avoiding slow cell)"

    def test_path_is_valid(self, cost_maze):
        """UCS path must be a valid sequence of neighbour moves."""
        player, state = build_player(cost_maze, UCSState, (3, 1), (3, 5))
        path_is_valid(cost_maze, state.path)


class TestAStar:

    def test_path_is_valid(self, open_maze):
        """A* path must be a valid sequence of moves."""
        _, state = build_player(
            open_maze, AStarState, (1, 1), (5, 5), heuristic="manhattan"
        )
        path_is_valid(open_maze, state.path)

    def test_finds_collectible(self, corridor_maze):
        """A* should successfully reach the collectible."""
        _, state = build_player(
            corridor_maze, AStarState, (1, 1), (5, 5), heuristic="manhattan"
        )
        assert state.path[-1] == (5, 5)


class TestGreedy:

    def test_finds_a_path(self, open_maze):
        """Greedy should find some valid path to the collectible."""
        _, state = build_player(
            open_maze, GreedyState, (1, 1), (5, 5), heuristic="manhattan"
        )
        assert state.path[-1] == (5, 5)
        path_is_valid(open_maze, state.path)
