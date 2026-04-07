import pygame, heapq, time
from typing import Dict, List, Optional, Tuple
from abc import ABC, abstractmethod
from maze import random_free_cell
from collectible import Collectible
from util import bfs_distance_map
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
    
    def remaining(self) -> list[Collectible]:
        return [c for c in self.collectibles if not c.collected]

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


from states import IdleState, AvoidState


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
        from util import line_of_sight

        visible_cells = line_of_sight(self.maze, self.pos, sight_range)

        visible_enemies = []
        if enemies:
            visible_enemies = [e.pos for e in enemies if e.pos in visible_cells]

        remaining_collectibles = [c.pos for c in collectibles if not c.collected]
        self.last_percept = Percept(visible_enemies, remaining_collectibles)
        return self.last_percept

    def decide(self, percept):
        from states import MinimaxState

        # Adversarial search algorithms (Minimax, AlphaBeta, Expectimax)
        # use perfect knowledge qne they handle enemies via enemies_ref, so never switch away.
        if isinstance(self.state, MinimaxState):
            return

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
