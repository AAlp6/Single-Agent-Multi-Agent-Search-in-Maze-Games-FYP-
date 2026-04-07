import pytest
from collectible import Collectible
from agent import Player, Enemy
from states import GreedyState, ChaseState, WanderState
from util import get_neighbours
from tests.conftest import maze_from_layout


def manhattan(a, b):
    """Manhattan distance between two cells."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class TestCollision:

    @staticmethod
    def check_collision(player, enemies) -> bool:
        for enemy in enemies:
            if enemy.pos == player.pos:
                return True
        return False

    def test_collision_detected_same_cell(self, open_maze):
        """Collision should be true when player and enemy share a cell."""
        collectible = Collectible(open_maze, pos=(5, 5))
        player = Player(
            open_maze, GreedyState, start=(3, 3), collectibles=[collectible]
        )
        enemy = Enemy(open_maze, start=(3, 3))

        assert self.check_collision(player, [enemy]) is True

    def test_no_collision_different_cells(self, open_maze):
        """Collision should be false when agents are on different cells."""
        collectible = Collectible(open_maze, pos=(5, 5))
        player = Player(
            open_maze, GreedyState, start=(1, 1), collectibles=[collectible]
        )
        enemy = Enemy(open_maze, start=(5, 5))

        assert self.check_collision(player, [enemy]) is False

    def test_collision_any_of_multiple_enemies(self, open_maze):
        """Collision should trigger if an enemy shares the player's cell."""
        collectible = Collectible(open_maze, pos=(5, 5))
        player = Player(
            open_maze, GreedyState, start=(3, 3), collectibles=[collectible]
        )
        enemy_far = Enemy(open_maze, start=(1, 1))
        enemy_same = Enemy(open_maze, start=(3, 3))

        assert self.check_collision(player, [enemy_far, enemy_same]) is True

    def test_no_collision_with_empty_enemy_list(self, open_maze):
        """Ensure there is collision if no enemies exist."""
        collectible = Collectible(open_maze, pos=(5, 5))
        player = Player(
            open_maze, GreedyState, start=(3, 3), collectibles=[collectible]
        )

        assert self.check_collision(player, []) is False


class TestCollection:

    def test_collectible_marks_grid(self, open_maze):
        """Creating a Collectible should set contains_collectible on its cell."""
        collectible = Collectible(open_maze, pos=(3, 3))
        assert open_maze.grid[3][3].contains_collectible is True

    def test_collect_marks_collected_flag(self, open_maze):
        """After collecting, the collected flag should be true and the grid
        cell should be cleared."""
        collectible = Collectible(open_maze, pos=(3, 3))
        player = Player(
            open_maze, GreedyState, start=(3, 3), collectibles=[collectible]
        )

        # Trigger collection via the search state
        collected = player.state.collect_if_present()
        assert collected is True
        assert collectible.collected is True
        assert open_maze.grid[3][3].contains_collectible is False

    def test_no_collection_on_empty_cell(self, open_maze):
        """Standing on a cell without a collectible should return false."""
        collectible = Collectible(open_maze, pos=(5, 5))
        player = Player(
            open_maze, GreedyState, start=(1, 1), collectibles=[collectible]
        )

        collected = player.state.collect_if_present()
        assert collected is False
        assert collectible.collected is False

    def test_all_collected_detected(self, open_maze):
        """The all_collected flag should be true when every collectible is collected."""
        a = Collectible(open_maze, pos=(3, 3))
        b = Collectible(open_maze, pos=(5, 5))
        player = Player(open_maze, GreedyState, start=(1, 1), collectibles=[a, b])

        a.collected = True
        b.collected = True

        assert player.state.all_collected() is True


class TestAgentMove:

    def test_move_updates_position(self, open_maze):
        """Agent.move() should update the agent's pos attribute."""
        enemy = Enemy(open_maze, start=(3, 3))
        enemy.move((3, 4))
        assert enemy.pos == (3, 4)

    def test_move_clears_old_cell(self, open_maze):
        """The old cell should no longer have contains_agent set."""
        enemy = Enemy(open_maze, start=(3, 3))
        enemy.move((3, 4))
        assert open_maze.grid[3][3].contains_agent is False

    def test_move_marks_new_cell(self, open_maze):
        """The new cell should have contains_agent set."""
        enemy = Enemy(open_maze, start=(3, 3))
        enemy.move((3, 4))
        assert open_maze.grid[3][4].contains_agent is True


class TestChaseState:

    def test_enemy_moves_closer_to_player(self, open_maze):
        """After one step, the enemy should be closer to the player."""
        collectible = Collectible(open_maze, pos=(5, 5))
        player = Player(
            open_maze, GreedyState, start=(1, 1), collectibles=[collectible]
        )
        enemy = Enemy(open_maze, start=(5, 5))
        enemy.player_ref = player
        enemy.set_state(ChaseState(enemy))

        dist_before = manhattan(enemy.pos, player.pos)
        enemy.run()
        dist_after = manhattan(enemy.pos, player.pos)

        assert dist_after < dist_before

    def test_enemy_reaches_player_position(self):
        """The enemy should eventually reach the player in a straight line."""
        maze = maze_from_layout(
            [
                "WWWWWWWWW",
                "W.......W",
                "WWWWWWWWW",
            ]
        )
        collectible = Collectible(maze, pos=(1, 7))
        player = Player(maze, GreedyState, start=(1, 7), collectibles=[collectible])
        enemy = Enemy(maze, start=(1, 1))
        enemy.player_ref = player
        enemy.set_state(ChaseState(enemy))

        for _ in range(10):
            if enemy.pos == player.pos:
                break
            enemy.run()

        assert enemy.pos == player.pos

    def test_chase_takes_shortest_route(self, corridor_maze):
        """The enemy must route through the gap at row 3."""
        collectible = Collectible(corridor_maze, pos=(1, 5))
        player = Player(
            corridor_maze, GreedyState, start=(1, 5), collectibles=[collectible]
        )
        enemy = Enemy(corridor_maze, start=(1, 1))
        enemy.player_ref = player
        enemy.set_state(ChaseState(enemy))

        enemy.run()
        new_pos = enemy.pos

        assert not corridor_maze.grid[new_pos[0]][new_pos[1]].is_wall
        assert new_pos in set(get_neighbours(corridor_maze, 1, 1))

    def test_already_on_player_does_not_crash(self, open_maze):
        """If the enemy is already on the player's cell, bfs_next_step
        returns none and the enemy wanders randomly (no crash)."""
        collectible = Collectible(open_maze, pos=(5, 5))
        player = Player(
            open_maze, GreedyState, start=(3, 3), collectibles=[collectible]
        )
        enemy = Enemy(open_maze, start=(3, 3))
        enemy.player_ref = player
        enemy.set_state(ChaseState(enemy))

        enemy.run()
        assert not open_maze.grid[enemy.pos[0]][enemy.pos[1]].is_wall


class TestWanderState:

    def test_wander_moves_to_valid_cell(self, open_maze):
        """After one step, the enemy should be on a valid free cell."""
        enemy = Enemy(open_maze, start=(3, 3))
        enemy.set_state(WanderState(enemy))

        enemy.run()

        row, col = enemy.pos
        assert not open_maze.grid[row][col].is_wall

    def test_wander_generates_a_path(self, open_maze):
        """WanderState should generate a path to follow on creation."""
        enemy = Enemy(open_maze, start=(3, 3))
        state = WanderState(enemy)

        assert len(state._path) > 0
        # Every cell in the path generated should be free
        for row, col in state._path:
            assert not open_maze.grid[row][col].is_wall
