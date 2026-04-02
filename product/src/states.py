import heapq, time, random
from collections import deque
from itertools import product
from typing import Dict, List, Optional, Tuple, Set, Callable
from agent import State, SearchState, Agent
from util import get_neighbours, bfs_distance_map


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


class ChaseState(State):
    """Enemy actively pursues the player using BFS shortest-path. If no path
    exists, the enemy falls back to random wandering for that turn.
    """

    def __init__(self, agent: "Enemy") -> None:
        super().__init__(agent)

    @property
    def player_pos(self) -> Tuple[int, int]:
        return self.agent.player_ref.pos

    def bfs_next_step(self) -> Optional[Tuple[int, int]]:
        """BFS from the enemy to the player; return the first step on the
        shortest path, or None if unreachable."""
        maze = self.agent.maze
        start = self.agent.pos
        goal = self.player_pos

        if start == goal:
            return None

        queue: deque = deque([start])
        parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}

        while queue:
            current = queue.popleft()

            if current == goal:
                # Reconstruct first step
                step = current
                while parent[step] != start:
                    step = parent[step]
                return step

            for n in get_neighbours(maze, *current):
                if n not in parent:
                    parent[n] = current
                    queue.append(n)

        return None  # no path found

    def run(self) -> None:
        next_step = self.bfs_next_step()

        if next_step is None:
            # Wander randomly if path not found (fallback)
            neighbours = list(get_neighbours(self.agent.maze, *self.agent.pos))
            if not neighbours:
                return
            next_step = random.choice(neighbours)

        self.agent.move(next_step)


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
    ENEMY_DIST_WEIGHT: float = 3.0
    ENEMY_SAFE_DISTANCE: int = 5  # extra distance gives no benefit above this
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

        # Per-collectible maps are computed in best_move() with enemy awareness
        self.collectible_maps: Dict[Tuple[int, int], Dict[Tuple[int, int], int]] = {}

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
        if self.collect_if_present():
            self.reset_search()

        if self.all_collected():
            self.finished = True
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

        1. Collectible targeting — per-collectible distance with blocking awareness
        2. Immediate collection bonus (on a collectible = large bonus)
        3. Distance from nearest enemy (capped, higher = better)
        4. Number of collectibles already collected (higher = better)
        """
        score: float = 0.0

        # Collectible proximity (wall-aware BFS distance)
        # Pick the collectible with the shortest safe distance.
        if self.collectible_maps:
            best_dist: int = 999
            for cmap in self.collectible_maps.values():
                d = cmap.get(player_pos, 999)
                if d < best_dist:
                    best_dist = d
            if best_dist < 999:
                score -= best_dist * self.COLLECTIBLE_DIST_WEIGHT
            else:
                score += self.COLLECTIBLE_UNREACHABLE_PENALTY
        elif self.collectible_map:
            dist: Optional[int] = self.collectible_map.get(player_pos)
            if dist is not None:
                score -= dist * self.COLLECTIBLE_DIST_WEIGHT
            else:
                score += self.COLLECTIBLE_UNREACHABLE_PENALTY

        # 2. Collection bonus
        if self.agent.maze.grid[player_pos[0]][player_pos[1]].contains_collectible:
            score += self.COLLECTION_BONUS

        # 3. Enemy proximity (BFS from root enemy positions)
        if enemy_pos_list:
            if self.enemy_map:
                min_enemy_dist = self.enemy_map.get(player_pos, 999)
            else:
                min_enemy_dist = min(
                    abs(player_pos[0] - r) + abs(player_pos[1] - c)
                    for r, c in enemy_pos_list
                )

            if min_enemy_dist == 0:
                score += self.DEATH_PENALTY
            else:
                capped_dist = min(min_enemy_dist, self.ENEMY_SAFE_DISTANCE)
                score += capped_dist * self.ENEMY_DIST_WEIGHT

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

        All enemies participate in the tree
        regardless of line-of-sight, modelling worst-case in which enemies have
        full knowledge of the game state.
        """
        maze = self.agent.maze
        player_pos: Tuple[int, int] = self.agent.pos

        enemies: List[Tuple[int, int]] = (
            [e.pos for e in self.agent.enemies_ref] if self.agent.enemies_ref else []
        )

        # Precompute enemy distances
        self.enemy_map = bfs_distance_map(maze, enemies) if enemies else {}
        self.collected_count = sum(1 for c in self.collectibles if c.collected)

        # Prefer detouring paths over direct paths that pass through enemies.
        enemy_cells: Set[Tuple[int, int]] = set(enemies)
        remaining = [c.pos for c in self.collectibles if not c.collected]
        self.collectible_maps = {}
        for cpos in remaining:
            self.collectible_maps[cpos] = bfs_distance_map(
                maze, [cpos], blocked=enemy_cells
            )

        best_score: float = float("-inf")
        best_move: Tuple[int, int] = player_pos  # stay in place (fallback)

        for move in get_neighbours(maze, *player_pos):
            score: float = self.minimax(move, enemies, self.max_depth - 1, False)
            if score > best_score:
                best_score = score
                best_move = move

        return best_move


class AlphaBetaState(MinimaxState):
    """Minimax with alpha-beta pruning.
    Prunes branches that cannot influence the final decision,
    reducing the number of nodes evaluated without affecting the result.

    Alpha = best score the maximiser can guarantee (lower bound).
    Beta  = best score the minimiser can guarantee (upper bound).
    When alpha >= beta, the remaining branches are pruned.
    """

    def best_move(self) -> Tuple[int, int]:
        """Expand the game tree with alpha-beta pruning at the root.
        Perfect information: all enemies participate regardless of LOS.
        """
        maze = self.agent.maze
        player_pos: Tuple[int, int] = self.agent.pos

        # Perfect knowledge
        enemies: List[Tuple[int, int]] = (
            [e.pos for e in self.agent.enemies_ref] if self.agent.enemies_ref else []
        )

        # Precompute enemy distances
        self.enemy_map = bfs_distance_map(maze, enemies) if enemies else {}
        self.collected_count = sum(1 for c in self.collectibles if c.collected)

        # Per-collectible distance maps that route around enemy cells
        enemy_cells: Set[Tuple[int, int]] = set(enemies)
        remaining = [c.pos for c in self.collectibles if not c.collected]
        self.collectible_maps = {}
        for cpos in remaining:
            self.collectible_maps[cpos] = bfs_distance_map(
                maze, [cpos], blocked=enemy_cells
            )

        best_score: float = float("-inf")
        best: Tuple[int, int] = player_pos
        alpha: float = float("-inf")
        beta: float = float("inf")

        for move in get_neighbours(maze, *player_pos):
            score: float = self.minimax(
                move, enemies, self.max_depth - 1, False, alpha, beta
            )
            if score > best_score:
                best_score = score
                best = move
            alpha = max(alpha, best_score)

        return best

    def minimax(
        self,
        player_pos: Tuple[int, int],
        enemy_positions: List[Tuple[int, int]],
        depth: int,
        is_maximising: bool,
        alpha: float = float("-inf"),
        beta: float = float("inf"),
    ) -> float:
        """Minimax with alpha-beta pruning.
        Alpha and beta track the window of achievable scores.
        Branches outside this window are pruned (cannot influence the final outcome).
        """
        # Stop expanding when player reaches a collectible
        if self.agent.maze.grid[player_pos[0]][player_pos[1]].contains_collectible:
            return self.evaluate(player_pos, enemy_positions)

        if depth == 0:
            return self.evaluate(player_pos, enemy_positions)

        maze = self.agent.maze

        if is_maximising:
            self.expanded.add(player_pos)

            player_moves: List[Tuple[int, int]] = list(
                get_neighbours(maze, *player_pos)
            )

            if not player_moves:
                return self.evaluate(player_pos, enemy_positions)

            max_eval: float = float("-inf")
            for move in player_moves:
                eval_score: float = self.minimax(
                    move, enemy_positions, depth - 1, False, alpha, beta
                )
                max_eval = max(max_eval, eval_score)
                alpha = max(alpha, eval_score)
                if beta <= alpha:
                    break  # beta cutoff
            return max_eval

        else:
            if not enemy_positions:
                return self.minimax(player_pos, [], depth - 1, True, alpha, beta)

            enemy_move_sets: List[List[Tuple[int, int]]] = [
                list(get_neighbours(maze, *epos)) or [epos] for epos in enemy_positions
            ]

            min_eval: float = float("inf")
            for combo in product(*enemy_move_sets):
                new_enemy_positions: List[Tuple[int, int]] = list(combo)
                eval_score = self.minimax(
                    player_pos, new_enemy_positions, depth - 1, True, alpha, beta
                )
                min_eval = min(min_eval, eval_score)
                beta = min(beta, eval_score)
                if beta <= alpha:
                    break  # alpha cutoff
            return min_eval


class ExpectimaxState(MinimaxState):
    """Minimax with chance nodes.
    MIN is replaced by a chance node that computes the expected value (average) over all
    enemy move combinations. Enemies are assumed to move suboptimally (at random) rather than optimally.
    """

    def minimax(
        self,
        player_pos: Tuple[int, int],
        enemy_positions: List[Tuple[int, int]],
        depth: int,
        is_maximising: bool,
    ) -> float:
        """Recursively expand the game tree.
        Chance plies compute the average score over all enemy move
        combinations (uniform probability). MAX plies are identical to regular minimax
        """

        # Stop expanding when player reaches a collectible
        if self.agent.maze.grid[player_pos[0]][player_pos[1]].contains_collectible:
            return self.evaluate(player_pos, enemy_positions)

        if depth == 0:
            return self.evaluate(player_pos, enemy_positions)

        maze = self.agent.maze

        if is_maximising:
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
            # Chance node = expected value over enemy move combinations
            if not enemy_positions:
                return self.minimax(player_pos, [], depth - 1, True)

            enemy_move_sets: List[List[Tuple[int, int]]] = [
                list(get_neighbours(maze, *epos)) or [epos] for epos in enemy_positions
            ]

            total: float = 0.0
            count: int = 0
            for combo in product(*enemy_move_sets):
                new_enemy_positions: List[Tuple[int, int]] = list(combo)
                total += self.minimax(player_pos, new_enemy_positions, depth - 1, True)
                count += 1

            return total / count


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
