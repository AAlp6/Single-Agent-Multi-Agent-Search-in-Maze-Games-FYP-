import pygame, heapq, time, random
from collections import deque
from itertools import product
from collectible import Collectible
from typing import Dict, List, Optional, Tuple, Set, Callable
from abc import ABC, abstractmethod
from util import random_free_cell, get_neighbours, line_of_sight, bfs_distance_map
from dataclasses import dataclass


@dataclass
class Percept:
    enemies: List[Tuple[int, int]]
    collectibles: List[Tuple[int, int]]


class State(ABC):
    """Abstract base class used to represent agent states"""

    def __init__(self, agent: "Agent") -> None:
        self.agent = agent
        self.finished = False

    @abstractmethod
    def run(self) -> None:
        """Performs the actions of the state"""
        pass


class SearchState(State):
    """Shared functionality of graph search states"""

    def __init__(self, agent: "Agent"):
        super().__init__(agent)
        self.collectibles = agent.collectibles

        # Stores the parent nodes which discover (adjacent) child nodes
        self.parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {
            self.agent.pos: None
        }
        self.path: List[Tuple[int, int]] = []  # Stores the cells belonging to the path
        self.path_index: int = 0
        self.start_time = time.perf_counter()

        self.finished = False

    @abstractmethod
    def expand_node(self) -> None:
        """Performs the node expansion step"""
        pass

    def remaining_positions(self) -> list[Collectible]:
        return [c.pos for c in self.collectibles if not c.collected]

    def all_collected(self) -> bool:
        return all(c.collected for c in self.collectibles)

    def reset_search(self):
        self.parent = {self.agent.pos: None}
        self.path = []
        self.path_index = 0
        self.start_time = time.perf_counter()
        self.visited = {self.agent.pos}

        # Clear previous visited flags for visualisation
        for row in self.agent.maze.grid:
            for cell in row:
                cell.visited = False
                cell.in_final_path = False

        # Reset algorithm-specific frontier
        if hasattr(self, "queue"):
            self.queue.clear()
            self.queue.append(self.agent.pos)

        if hasattr(self, "stack"):
            self.stack.clear()
            self.stack.append(self.agent.pos)

        if hasattr(self, "prio_queue"):
            self.prio_queue.clear()
            heapq.heappush(self.prio_queue, (0, self.agent.pos))
            self.total_cost = {self.agent.pos: 0}

            if hasattr(self, "heuristic") and self.heuristic == self.bfs_heuristic:
                self.distance_map = bfs_distance_map(
                    self.agent.maze, self.remaining_positions()
                )

        self.finished = False

    def collect_if_present(self):
        row, col = self.agent.pos
        cell = self.agent.maze.grid[row][col]

        if cell.contains_collectible:
            cell.contains_collectible = False

            for c in self.collectibles:
                if c.pos == (row, col) and not c.collected:
                    c.collected = True
                    break

            return True

        return False

    def run(self) -> None:
        # End condition
        if self.all_collected():
            self.finished = True
            return

        # If standing on collectible, collect & restart search
        if self.collect_if_present():
            self.reset_search()
            return

        # Expand search toward current target
        while not self.finished and not self.path:
            self.expand_node()

        # Otherwise, walk (animate) agent down existing path
        if self.path_index < len(self.path):
            self.follow_path()

    def follow_path(self) -> None:
        """Move the agent one position down the path"""
        new_cell = self.path[self.path_index]
        self.agent.move(new_cell)
        self.path_index += 1

    def zero_heuristic(self, pos: tuple[int, int]) -> int:
        return 0

    def manhattan(self, pos: tuple[int, int]) -> int:
        remaining = self.remaining()
        if not remaining:
            return 0

        row, col = pos
        return min(
            abs(row - goal_row) + abs(col - goal_col)
            for goal_row, goal_col in (c.pos for c in remaining)
        )

    def weighted_manhattan(self, pos: tuple[int, int]) -> int:
        remaining = self.remaining()
        if not remaining:
            return 0

        row, col = pos
        min_cost = self.agent.maze.min_cost  # computed once

        return min(
            (abs(row - goal_row) + abs(col - goal_col)) * min_cost
            for goal_row, goal_col in (c.pos for c in remaining)
        )

    def bfs_heuristic(self, pos: tuple[int, int]) -> int:
        return self.distance_map.get(pos, float("inf"))

    def construct_path(self, end: Tuple[int, int]) -> None:
        """Creates the most optimal path which was found"""
        path: List[Tuple[int, int]] = []
        current: Optional[Tuple[int, int]] = end

        while current is not None:
            path.append(current)
            current = self.parent.get(current)

        path.reverse()  # Reverse the path created so it starts from the agent's location
        self.path = path
        self.path_index = 0

        # Set final path for drawing
        for r, c in path:
            self.agent.maze.grid[r][c].in_final_path = True

        elapsed = time.perf_counter() - self.start_time

        num_visited = sum(
            1 for row in self.agent.maze.grid for cell in row if cell.visited
        )

        total_cost = sum(self.agent.maze.grid[r][c].cost for r, c in self.path)

        print(
            f"Search state: {self.__class__.__name__}\n"
            f"Path length = {len(self.path)}\n"
            f"Total path cost = {total_cost}\n"
            f"Number of visited nodes = {num_visited}\n"
            f"Time taken to find path = {elapsed:.4f}s"
        )

    def has_reached(self, collectible: Collectible) -> bool:
        return self.agent.pos == collectible.pos

    def movement_cost(self, pos: Tuple[int, int]) -> int:
        """Return the cost associated with the cell"""
        row, col = pos
        return self.agent.maze.grid[row][col].cost


class Agent(ABC):
    """Base class for an agent which inhabits the maze"""

    def __init__(
        self,
        maze,
        pos: Optional[Tuple[int, int]] = None,
        collectibles: Optional[List[Collectible]] = None,
    ) -> None:
        self.maze = maze

        if pos is None:
            pos = random_free_cell(maze)

        self.pos: Tuple[int, int] = pos
        self.collectibles = collectibles if collectibles is not None else []
        self.maze.grid[self.pos[0]][self.pos[1]].contains_agent = True
        self.state: State = IdleState(self)

        # Visual settings
        self.size = maze.cell_size
        self.color = (255, 255, 0)
        self.radius = self.size // 2 - 2  # small padding inside the cell

    def move(self, new_cell: Tuple[int, int]):
        row, col = self.pos
        self.maze.grid[row][col].contains_agent = False

        # Move to chosen cell
        self.pos = new_cell
        self.maze.grid[self.pos[0]][self.pos[1]].contains_agent = True

    def set_state(self, new_state: State):
        self.state = new_state

    def run(self):
        self.state.run()

    def draw(self, screen: pygame.Surface) -> None:
        r, c = self.pos
        center_x = c * self.size + self.size // 2
        center_y = r * self.size + self.size // 2
        pygame.draw.circle(screen, self.color, (center_x, center_y), self.radius)


class Player(Agent):
    def __init__(
        self,
        maze,
        search_algo,
        start=None,
        collectibles=None,
    ):
        super().__init__(maze, start, collectibles)
        self.color = (50, 50, 200)
        self.last_percept = None
        self.search_algo = search_algo
        self.enemies_ref: List = []  # Reference to enemy list for MinimaxState
        self.set_state(self.search_algo(self))

    def perceive(self, enemies, collectibles, sight_range: int = 5) -> Percept:
        """Detect enemies using line-of-sight."""
        visible_cells = line_of_sight(self.maze, self.pos, sight_range)

        visible_enemies = []
        if enemies:
            visible_enemies = [e.pos for e in enemies if e.pos in visible_cells]

        remaining_collectibles = [c.pos for c in collectibles if not c.collected]
        self.last_percept = Percept(visible_enemies, remaining_collectibles)
        return self.last_percept

    def decide(self, percept):
        # If enemies are nearby, switch to avoid state for evasion
        if percept.enemies:
            if not isinstance(self.state, AvoidState):
                self.set_state(AvoidState(self))
            return

        # Otherwise search for collectibles
        if not isinstance(self.state, SearchState):
            self.set_state(self.search_algo(self))

    def run(self, enemies, collectibles):
        self.enemies_ref = enemies  # Keep reference for MinimaxState
        curr_percept = self.perceive(enemies, collectibles)
        self.decide(curr_percept)
        self.state.run()


class Enemy(Agent):
    def __init__(self, maze, start=None):
        super().__init__(maze, start)
        self.color = (200, 50, 50)


class IdleState(State):
    """Agent does nothing"""

    def run(self):
        pass


class WanderState(State):
    """Patrol enemy through maze. Generate a short random path, follow it, idle, repeat."""

    path_length = 10  # steps in each generated path
    idle_time = 1.0  # seconds to pause after completing a path

    def __init__(self, agent):
        super().__init__(agent)
        self._path: List[Tuple[int, int]] = []
        self._path_index: int = 0
        self._idling: bool = False
        self._idle_until: float = 0.0
        self._generate_path()

    def _generate_path(self) -> None:
        """Build a random walk of up to path_length steps from current position."""
        path = []
        pos = self.agent.pos
        visited = {pos}
        for _ in range(self.path_length):
            neighbours = [
                n for n in get_neighbours(self.agent.maze, *pos) if n not in visited
            ]
            if not neighbours:
                neighbours = list(
                    get_neighbours(self.agent.maze, *pos)
                )  # allow revisit if stuck

            pos = random.choice(neighbours)
            visited.add(pos)
            path.append(pos)
        self._path = path
        self._path_index = 0
        self._idling = False

    def run(self) -> None:
        if self._idling:
            if time.perf_counter() >= self._idle_until:
                self._generate_path()
            return

        if self._path_index >= len(self._path):
            self._idling = True
            self._idle_until = time.perf_counter() + self.idle_time
            return

        self.agent.move(self._path[self._path_index])
        self._path_index += 1


class AvoidState(State):
    """Move player agent to evade nearby enemies"""

    def __init__(self, agent):
        super().__init__(agent)

    def run(self):
        neighbours = list(get_neighbours(self.agent.maze, *self.agent.pos))
        if not neighbours:
            return

        enemies = self.agent.last_percept.enemies

        def safety_score(pos):
            # Return the safest cell according to Manhattan distance (furthest manhattan distance from enemy)
            return min(abs(pos[0] - row) + abs(pos[1] - col) for row, col in enemies)

        # Move the agent to the safest neigbouring cell
        best_cell = max(neighbours, key=safety_score)
        self.agent.move(best_cell)


class MinimaxState(SearchState):
    """Adversarial decision-making algorithm.
    Player agent (maximiser) tries to move towards collectibles while staying
    alive. Enemies (minimisers) are assumed to play optimally against the
    player. The game tree is explored to a certain depth and leaf nodes
    are scored with a heuristic evaluation function.

    Each turn, the full game tree is expanded to find the best immediate move.
    Line-of-sight filtering is applied once at the root (best_move); inside
    the tree all known enemies persist for the full search depth.
    """

    # Evaluation constants
    COLLECTIBLE_DIST_WEIGHT: float = 3.0
    COLLECTIBLE_UNREACHABLE_PENALTY: float = -200.0
    COLLECTION_BONUS: float = 100.0
    DEATH_PENALTY: float = -1000.0
    DANGER_PENALTY: float = -50.0
    DANGER_RADIUS: int = 2
    ENEMY_DIST_WEIGHT: float = 3.0
    COLLECTION_PROGRESS_WEIGHT: float = 50.0

    def __init__(
        self,
        agent: "Agent",
        max_depth: int = 4,
    ) -> None:
        super().__init__(agent)

        # BFS distance maps recomputed after collection / each turn
        self.collectible_map: Dict[Tuple[int, int], int] = {}
        self.enemy_map: Dict[Tuple[int, int], int] = {}
        self.collected_count: int = 0
        self.expanded: Set[Tuple[int, int]] = set()
        self.update_map()
        self.max_depth: int = max_depth

    def update_map(self) -> None:
        """Recompute BFS distance map from all uncollected collectibles."""
        remaining_collectibles = self.remaining_positions()

        self.collectible_map = (
            bfs_distance_map(self.agent.maze, remaining_collectibles)
            if remaining_collectibles
            else {}
        )

    def reset_search(self) -> None:
        self.path = []
        self.path_index = 0
        self.finished = False
        for row in self.agent.maze.grid:
            for cell in row:
                cell.visited = False
                cell.in_final_path = False
        self.update_map()

    def expand_node(self) -> None:
        """Expand the game tree and move a single-step (single cell choice)."""
        # Clear previous visited flags for visualisation
        for row in self.agent.maze.grid:
            for cell in row:
                cell.visited = False
                cell.in_final_path = False

        self.expanded = set()
        move: Tuple[int, int] = self.best_move()

        # Visualise all choices the maximiser explored
        for row, col in self.expanded:
            self.agent.maze.grid[row][col].visited = True

        # Mark the chosen move as the "final path"
        row, col = move
        self.agent.maze.grid[row][col].in_final_path = True
        self.path = [move]
        self.path_index = 0

    def run(self) -> None:
        """Collect if a collectible is present, expand tree, and move (minimax cycle)."""
        if self.all_collected():
            self.finished = True
            return

        if self.collect_if_present():
            self.reset_search()
            return

        # Minimax picks one move per turn
        self.path = []
        self.path_index = 0
        self.expand_node()

        if self.path_index < len(self.path):
            self.follow_path()

    # Game tree
    def evaluate(
        self,
        player_pos: Tuple[int, int],
        enemy_pos_list: List[Tuple[int, int]],
    ) -> float:
        """Heuristic score for a leaf node (state) of the game tree.

        Positive values favour the player, negative values
        favour the enemies.

        1. Distance to nearest uncollected collectible using BFS look-up (lower = better)
        2. Immediate collection bonus (on a collectible = large bonus)
        3. Distance from nearest enemy using BFS distance from root positions (higher = better)
        4. Number of collectibles already collected (higher = better)
        """
        score: float = 0.0

        # 1. Collectible proximity (wall-aware BFS distance)
        if self.collectible_map:
            dist: Optional[int] = self.collectible_map.get(player_pos)
            if dist is not None:
                score -= dist * self.COLLECTIBLE_DIST_WEIGHT
            else:
                score += self.COLLECTIBLE_UNREACHABLE_PENALTY

        # 2. Collection bonus
        if self.agent.maze.grid[player_pos[0]][player_pos[1]].contains_collectible:
            score += self.COLLECTION_BONUS

        # 3. Enemy proximity (BFS from root enemy positions) closer enemies are (disproportionately) worse.
        if enemy_pos_list:
            if self.enemy_map:
                min_enemy_dist = self.enemy_map.get(player_pos, 999)
            else:
                # Fallback to Manhattan if no map (no visible enemies at root)
                min_enemy_dist = min(
                    abs(player_pos[0] - r) + abs(player_pos[1] - c)
                    for r, c in enemy_pos_list
                )

            if min_enemy_dist == 0:
                score += self.DEATH_PENALTY
            elif min_enemy_dist <= self.DANGER_RADIUS:
                score += self.DANGER_PENALTY
            else:
                score += min_enemy_dist * self.ENEMY_DIST_WEIGHT

        # 4. Collection progress (precomputed at root — constant during search)
        score += self.collected_count * self.COLLECTION_PROGRESS_WEIGHT

        return score

    def minimax(
        self,
        player_pos: Tuple[int, int],
        enemy_positions: List[Tuple[int, int]],
        depth: int,
        is_maximising: bool,
    ) -> float:
        """Recursively expand the game tree.
        Maximising plies correspond to the player's turn; minimising plies
        correspond to the enemies' combined turn.
        """
        # Stop expanding when player reaches a collectible
        if self.agent.maze.grid[player_pos[0]][player_pos[1]].contains_collectible:
            return self.evaluate(player_pos, enemy_positions)

        if depth == 0:
            return self.evaluate(player_pos, enemy_positions)

        maze = self.agent.maze

        if is_maximising:
            # Track this player position as an expanded node
            self.expanded.add(player_pos)

            player_moves: List[Tuple[int, int]] = list(
                get_neighbours(maze, *player_pos)
            )

            if not player_moves:
                return self.evaluate(player_pos, enemy_positions)

            max_eval: float = float("-inf")
            for move in player_moves:
                eval_score: float = self.minimax(
                    move, enemy_positions, depth - 1, False
                )
                max_eval = max(max_eval, eval_score)
            return max_eval

        else:
            # Enemies' turn (minimise, but only visible enemies act)
            if not enemy_positions:
                return self.minimax(player_pos, [], depth - 1, True)

            enemy_move_sets: List[List[Tuple[int, int]]] = [
                list(get_neighbours(maze, *epos)) or [epos] for epos in enemy_positions
            ]

            min_eval: float = float("inf")
            for combo in product(*enemy_move_sets):
                new_enemy_positions: List[Tuple[int, int]] = list(combo)
                eval_score = self.minimax(
                    player_pos, new_enemy_positions, depth - 1, True
                )
                min_eval = min(min_eval, eval_score)
            return min_eval

    def best_move(self) -> Tuple[int, int]:
        """Expand the game tree and return the best immediate move.

        Line-of-sight is applied once at the root. In the tree, all known enemies persist for the full
        search depth (so the player plans around them even if a
        simulated move would lose sight).
        """
        maze = self.agent.maze
        player_pos: Tuple[int, int] = self.agent.pos

        all_enemies: List[Tuple[int, int]] = (
            [e.pos for e in self.agent.enemies_ref] if self.agent.enemies_ref else []
        )

        # Discover visible enemies at root
        visible_enemies: List[Tuple[int, int]] = []
        if all_enemies:
            visible_cells: Set[Tuple[int, int]] = line_of_sight(maze, player_pos, 5)
            visible_enemies = [epos for epos in all_enemies if epos in visible_cells]

        # Precompute enemy distances
        self.enemy_map = (
            bfs_distance_map(maze, visible_enemies) if visible_enemies else {}
        )
        self.collected_count = sum(1 for c in self.collectibles if c.collected)

        best_score: float = float("-inf")
        best_move: Tuple[int, int] = player_pos  # stay in place (fallback)

        for move in get_neighbours(maze, *player_pos):
            score: float = self.minimax(
                move, visible_enemies, self.max_depth - 1, False
            )
            if score > best_score:
                best_score = score
                best_move = move

        return best_move


class DFSState(SearchState):
    """Depth-first graph search state"""

    def __init__(self, agent: Agent):
        super().__init__(agent)
        self.stack: List[Tuple[int, int]] = [agent.pos]
        self.visited: Set[Tuple[int, int]] = {agent.pos}

    def expand_node(self) -> None:
        if not self.stack:
            return

        current = self.stack.pop()
        row, col = current
        self.agent.maze.grid[row][col].visited = True  # Mark visited for drawing

        if self.agent.maze.grid[row][col].contains_collectible == True:
            self.construct_path(current)
            return

        for n in get_neighbours(self.agent.maze, *current):
            if n in self.visited:
                continue
            self.visited.add(n)
            self.parent[n] = current
            self.stack.append(n)


class BFSState(SearchState):
    """Breadth-first graph search state"""

    def __init__(self, agent: Agent):
        super().__init__(agent)
        self.queue: deque[Tuple[int, int]] = deque([self.agent.pos])
        self.visited: Set[Tuple[int, int]] = {self.agent.pos}

    def expand_node(self) -> None:
        if not self.queue:
            return

        current = self.queue.popleft()

        row, col = current
        self.agent.maze.grid[row][col].visited = True  # Mark visited for drawing

        if self.agent.maze.grid[row][col].contains_collectible:
            self.construct_path(current)
            return

        for n in get_neighbours(self.agent.maze, *current):
            if n in self.visited:
                continue

            self.visited.add(n)
            self.parent[n] = current
            self.queue.append(n)


class UCSState(SearchState):
    """Uniform-cost graph search state"""

    def __init__(self, agent: Agent):
        super().__init__(agent)
        # Priority queue for UCS: (total_cost, position)
        self.prio_queue: List[Tuple[int, Tuple[int, int]]] = []
        heapq.heappush(self.prio_queue, (0, self.agent.pos))

        # Maps each node to its cumulative path cost
        self.total_cost: Dict[Tuple[int, int], int] = {self.agent.pos: 0}

    def expand_node(self) -> None:
        if not self.prio_queue:
            return

        cost, current = heapq.heappop(self.prio_queue)

        row, col = current
        self.agent.maze.grid[row][col].visited = True  # Mark visited for drawing

        if self.agent.maze.grid[row][col].contains_collectible:
            self.construct_path(current)
            return

        for n in get_neighbours(self.agent.maze, *current):
            new_cost = cost + self.movement_cost(n)

            # Check if the path to the neighbor is better than any previously found
            if n not in self.total_cost or new_cost < self.total_cost[n]:
                self.total_cost[n] = new_cost
                self.parent[n] = current
                heapq.heappush(self.prio_queue, (new_cost, n))


class AStarState(SearchState):
    """A* graph search state"""

    def __init__(
        self,
        agent: Agent,
        heuristic: str = "bfs_heuristic",
    ):
        super().__init__(agent)
        self.prio_queue: list[tuple[int, tuple[int, int]]] = []
        heapq.heappush(self.prio_queue, (0, self.agent.pos))

        self.total_cost: dict[tuple[int, int], int] = {self.agent.pos: 0}  # g_cost
        self.heuristic: Callable[[tuple[int, int]], int] = self.zero_heuristic

        if heuristic == "manhattan":
            self.heuristic = self.manhattan
        elif heuristic == "weighted_manhattan":
            self.heuristic = self.weighted_manhattan
        elif heuristic == "bfs_heuristic":
            self.heuristic = self.bfs_heuristic
            self.distance_map = bfs_distance_map(
                self.agent.maze, self.remaining_positions()
            )
        elif heuristic == "zero":
            self.heuristic = self.zero_heuristic
        else:
            raise ValueError(f"Unknown heuristic: {heuristic}")

    def expand_node(self) -> None:
        if not self.prio_queue:
            return

        _, current = heapq.heappop(self.prio_queue)

        row, col = current
        self.agent.maze.grid[row][col].visited = True

        if self.agent.maze.grid[row][col].contains_collectible:
            self.construct_path(current)
            return

        for n in get_neighbours(self.agent.maze, *current):
            new_g = self.total_cost[current] + self.movement_cost(n)

            if n not in self.total_cost or new_g < self.total_cost[n]:
                self.total_cost[n] = new_g
                self.parent[n] = current

                f = new_g + self.heuristic(n)
                heapq.heappush(self.prio_queue, (f, n))


class GreedyState(SearchState):
    """Greedy (best-first) graph Search state"""

    def __init__(
        self,
        agent: Agent,
        heuristic: str = "bfs_heuristic",
    ):
        super().__init__(agent)
        self.prio_queue: list[tuple[int, tuple[int, int]]] = []
        heapq.heappush(self.prio_queue, (0, agent.pos))

        self.visited: Set[Tuple[int, int]] = {agent.pos}
        self.heuristic: Callable[[tuple[int, int]], int] = self.zero_heuristic

        if heuristic == "manhattan":
            self.heuristic = self.manhattan
        elif heuristic == "weighted_manhattan":
            self.heuristic = self.weighted_manhattan
        elif heuristic == "bfs_heuristic":
            self.heuristic = self.bfs_heuristic
            self.distance_map = bfs_distance_map(
                self.agent.maze, self.remaining_positions()
            )
        elif heuristic == "zero":
            self.heuristic = self.zero_heuristic
        else:
            raise ValueError(f"Unknown heuristic: {heuristic}")

    def expand_node(self) -> None:
        if not self.prio_queue:
            return

        _, current = heapq.heappop(self.prio_queue)
        row, col = current

        self.agent.maze.grid[row][col].visited = True

        if self.agent.maze.grid[row][col].contains_collectible:
            self.construct_path(current)
            return

        for n in get_neighbours(self.agent.maze, *current):
            if n in self.visited:
                continue

            self.visited.add(n)
            self.parent[n] = current

            h = self.heuristic(n)
            heapq.heappush(self.prio_queue, (h, n))
