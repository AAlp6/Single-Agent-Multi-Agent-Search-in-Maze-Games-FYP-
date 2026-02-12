import pygame
import heapq
import time
from collections import deque
from collectible import Collectible
from typing import Dict, Generator, List, Optional, Tuple, Set
from abc import ABC, abstractmethod
from util import random_free_cell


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

    def __init__(self, agent: "Agent", collectibles: list[Collectible]):
        super().__init__(agent)
        self.collectibles = collectibles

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

        # Clear visited flags for visualization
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

        # If standing on a collectible, collect it and restart search
        if self.collect_if_present():
            self.reset_search()
            return

        # Walk down existing path
        if self.path and self.path_index < len(self.path):
            self.step()
            return

        # Expand search toward current target
        self.expand_node()

    def step(self) -> None:
        """Move the agent one position down the path"""
        # Animation pacing
        self.agent.frame_counter += 1
        if self.agent.frame_counter < self.agent.step_delay:
            return
        self.agent.frame_counter = 0

        if self.path_index >= len(self.path):
            return

        self.agent.pos = self.path[self.path_index]
        self.agent.maze.grid[self.agent.pos[0]][
            self.agent.pos[1]
        ].contains_agent = False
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

    def get_neighbours(self, row: int, col: int) -> Generator:
        """Returns neighbours that are two cells away"""

        vectors: List[Tuple[int, int]] = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        for row_dir, col_dir in vectors:
            next_row, next_col = row + row_dir, col + col_dir

            if (
                1 <= next_row < self.agent.maze.rows - 1
                and 1 <= next_col < self.agent.maze.cols - 1
                and not self.agent.maze.grid[next_row][next_col].is_wall
            ):
                yield (next_row, next_col)

    def has_reached(self, collectible: Collectible) -> bool:
        return self.agent.pos == collectible.pos

    def movement_cost(self, pos: Tuple[int, int]) -> int:
        """Return the cost associated with the cell"""
        row, col = pos
        return self.agent.maze.grid[row][col].cost


class Agent(ABC):
    """Base class for an agent which inhabits the maze"""

    def __init__(self, maze, pos: Optional[Tuple[int, int]] = None) -> None:
        self.maze = maze

        if pos is None:
            pos = random_free_cell(maze)

        self.pos: Tuple[int, int] = pos

        self.maze.grid[self.pos[0]][self.pos[1]].contains_agent = True
        self.state: State = IdleState(self)
        self.step_delay = 3  # moves every n frames, higher n = slower movement
        self.frame_counter = 0

        # Visual settings
        self.size = maze.cell_size
        self.color = (255, 255, 0)
        self.radius = self.size // 2 - 2  # small padding inside the cell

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
    def __init__(self, maze, start=None):
        super().__init__(maze, start)
        self.color = (50, 50, 200)


class Enemy(Agent):
    def __init__(self, maze, start=None):
        super().__init__(maze, start)
        self.color = (200, 50, 50)


class IdleState(State):
    """Agent does nothing"""

    def run(self):
        pass


class DFSState(SearchState):
    """Depth-first graph search state"""

    def __init__(self, agent: Agent, collectibles: list[Collectible]):
        super().__init__(agent, collectibles)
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

        for n in self.get_neighbours(*current):
            if n in self.visited:
                continue
            self.visited.add(n)
            self.parent[n] = current
            self.stack.append(n)


class BFSState(SearchState):
    """Breadth-first graph search state"""

    def __init__(self, agent: Agent, collectibles: list[Collectible]):
        super().__init__(agent, collectibles)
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

        for n in self.get_neighbours(*current):
            if n in self.visited:
                continue

            self.visited.add(n)
            self.parent[n] = current
            self.queue.append(n)


class UCSState(SearchState):
    """Uniform-cost graph search state"""

    def __init__(self, agent: Agent, collectibles: list[Collectible]):
        super().__init__(agent, collectibles)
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

        for n in self.get_neighbours(*current):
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
        collectibles: list[Collectible],
        heuristic: str = "weighted_manhattan",
    ):
        super().__init__(agent, collectibles)
        self.prio_queue: list[tuple[int, tuple[int, int]]] = []
        self.total_cost: dict[tuple[int, int], int] = {}  # g_cost

        if heuristic == "manhattan":
            self.heuristic = self.manhattan
        elif heuristic == "weighted_manhattan":
            self.heuristic = self.weighted_manhattan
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

        for n in self.get_neighbours(*current):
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
        collectibles: list[Collectible],
        heuristic: str = "weighted_manhattan",
    ):
        super().__init__(agent, collectibles)
        self.prio_queue: list[tuple[int, tuple[int, int]]] = []
        heapq.heappush(self.prio_queue, (0, agent.pos))

        self.visited: Set[Tuple[int, int]] = {agent.pos}

        if heuristic == "manhattan":
            self.heuristic = self.manhattan
        elif heuristic == "weighted_manhattan":
            self.heuristic = self.weighted_manhattan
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

        for n in self.get_neighbours(*current):
            if n in self.visited:
                continue

            self.visited.add(n)
            self.parent[n] = current

            h = self.heuristic(n)
            heapq.heappush(self.prio_queue, (h, n))
