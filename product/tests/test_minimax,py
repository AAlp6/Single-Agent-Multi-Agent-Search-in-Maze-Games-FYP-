import pytest
from collectible import Collectible
from agent import Player, Enemy
from states import MinimaxState, AlphaBetaState
from util import get_neighbours, bfs_distance_map
from tests.conftest import maze_from_layout


def make_minimax_player(
    maze,
    player_pos,
    enemy_positions,
    collectible_positions,
    state_class=MinimaxState,
    max_depth=4,
):
    """Create a minimax player and known configuration."""
    collectibles = [Collectible(maze, pos=pos) for pos in collectible_positions]

    player = Player(
        maze,
        lambda agent: state_class(agent, max_depth=max_depth),
        start=player_pos,
        collectibles=collectibles,
    )

    enemies = []
    for epos in enemy_positions:
        enemy = Enemy(maze, start=epos)
        enemy.player_ref = player
        enemies.append(enemy)

    player.enemies_ref = enemies
    state = player.state

    # Precompute the maps that best_move() normally sets up,
    # (so evaluate() works correctly in isolation)
    remaining = [c.pos for c in collectibles if not c.collected]
    state.collectible_map = bfs_distance_map(maze, remaining) if remaining else {}
    enemy_cells = set(epos for epos in enemy_positions)
    state.collectible_maps = {}
    for cpos in remaining:
        state.collectible_maps[cpos] = bfs_distance_map(
            maze, [cpos], blocked=enemy_cells
        )
    state.enemy_map = (
        bfs_distance_map(maze, list(enemy_positions)) if enemy_positions else {}
    )
    state.collected_count = sum(1 for c in collectibles if c.collected)

    return player, state, enemies, collectibles


class TestEvaluate:

    def test_death_lowers_score(self, open_maze):
        """Being on the same cell as an enemy should produce a very low score."""
        _, state, _, _ = make_minimax_player(open_maze, (3, 3), [(3, 3)], [(5, 5)])
        score = state.evaluate((3, 3), [(3, 3)])
        assert score <= -1000, "Player on enemy cell should score <= -1000"

    def test_closer_to_collectible_scores_higher(self, open_maze):
        """A position closer to the collectible should score higher than one
        further away (with the same enemy distance)."""
        _, state, _, _ = make_minimax_player(open_maze, (1, 1), [(5, 5)], [(3, 3)])
        score_close = state.evaluate((3, 2), [(5, 5)])  # 1 step from collectible
        score_far = state.evaluate((1, 1), [(5, 5)])  # 4 steps from collectible

        assert score_close > score_far

    def test_further_from_enemy_scores_higher(self, open_maze):
        """Being further from the enemy should produce a higher score."""
        _, state, _, _ = make_minimax_player(open_maze, (1, 1), [(5, 5)], [(3, 3)])
        score_safe = state.evaluate((1, 1), [(5, 5)])  # far from enemy
        score_danger = state.evaluate((4, 4), [(5, 5)])  # close to enemy

        assert score_safe > score_danger

    def test_collected_items_increases_score(self, open_maze):
        """Marking a collectible as collected should increase the score."""
        _, state, _, collectibles = make_minimax_player(
            open_maze, (1, 1), [(5, 5)], [(3, 3)]
        )
        score_before = state.evaluate((1, 1), [(5, 5)])

        collectibles[0].collected = True
        state.collected_count = 1
        # Recompute maps without the objective just collected
        state.collectible_map = {}
        state.collectible_maps = {}
        score_after = state.evaluate((1, 1), [(5, 5)])

        assert score_after > score_before

        # Clean up
        collectibles[0].collected = False
        state.collected_count = 0

    def test_on_collectible_gives_bonus(self, open_maze):
        """Standing on a collectible cell should add a bonus."""
        _, state, _, _ = make_minimax_player(open_maze, (3, 3), [(5, 5)], [(3, 3)])
        score_on = state.evaluate((3, 3), [(5, 5)])  # on the collectible
        score_off = state.evaluate((3, 2), [(5, 5)])  # one step away

        assert score_on > score_off


class TestMinimaxDecision:

    def test_depth_zero_returns_evaluate(self, open_maze):
        """At depth 0, minimax should return the static evaluation score."""
        _, state, _, _ = make_minimax_player(
            open_maze, (1, 1), [(5, 5)], [(3, 3)], max_depth=0
        )
        expected = state.evaluate((1, 1), [(5, 5)])
        result = state.minimax((1, 1), [(5, 5)], depth=0, is_maximising=True)

        assert result == expected

    def test_avoids_enemy_cell(self):
        """The player should move AWAY from the enemy."""
        maze = maze_from_layout(
            [
                "WWWWWWW",
                "W.....W",
                "W.....W",
                "WWWWWWW",
            ]
        )
        player, state, enemies, _ = make_minimax_player(
            maze, (1, 3), [(1, 4)], [(1, 1)], max_depth=2
        )
        best_move = state.best_move()
        assert best_move != (1, 4), "Minimax should avoiding the enemy"

    def test_maximiser_picks_highest_score(self, open_maze):
        """At depth 1 with is_maximising=True, minimax should return the
        maximum score across all player moves."""
        _, state, _, _ = make_minimax_player(
            open_maze, (3, 3), [(5, 5)], [(1, 1)], max_depth=1
        )
        player_moves = list(get_neighbours(open_maze, 3, 3))
        expected_max = max(state.evaluate(m, [(5, 5)]) for m in player_moves)
        result = state.minimax((3, 3), [(5, 5)], depth=1, is_maximising=True)

        assert result == expected_max


class TestAlphaBeta:

    def test_same_move_as_minimax(self, open_maze):
        """Alpha-Beta pruning must produce the same best move as plain Minimax."""
        _, mm_state, _, _ = make_minimax_player(
            open_maze, (3, 3), [(5, 5)], [(1, 1)], state_class=MinimaxState, max_depth=2
        )
        mm_move = mm_state.best_move()

        # Reset maze
        for row in open_maze.grid:
            for cell in row:
                cell.visited = False
                cell.in_final_path = False
                cell.contains_agent = False
                cell.contains_collectible = False

        _, ab_state, _, _ = make_minimax_player(
            open_maze,
            (3, 3),
            [(5, 5)],
            [(1, 1)],
            state_class=AlphaBetaState,
            max_depth=2,
        )
        ab_move = ab_state.best_move()

        assert mm_move == ab_move
