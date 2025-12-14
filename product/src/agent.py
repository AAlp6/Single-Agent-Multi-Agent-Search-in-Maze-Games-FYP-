import pygame
import heapq
import time
from collections import deque
from collectible import Collectible
from typing import Dict, Generator, List, Optional, Tuple, Set
from abc import ABC, abstractmethod


class AgentState(ABC):
    """Abstract base class used to represent agent states"""

    def __init__(self, agent: "Agent") -> None:
        self.agent = agent

    @abstractmethod
    def run(self, collectible: Collectible) -> None:
        pass


class SearchState(AgentState):
    """Shared functionality of graph search states"""

    def __init__(self, agent: "Agent"):
        super().__init__(agent)
        # Stores the parent nodes which discover (adjacent) child nodes
        self.parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {
            self.agent.pos: None
        }
        self.path: List[Tuple[int, int]] = []  # Stores the cells belonging to the path
        self.path_index: int = 0
        self.start_time = time.perf_counter()

    @abstractmethod
    def expand_node(self, goal: Tuple[int, int]) -> None:
        pass

    def run(self, collectible: Collectible) -> None:
        if self.agent.has_reached(collectible):
            collectible.collected = True
            return

        # Walk down existing path
        if self.path and self.path_index < len(self.path):
            self.step()
            return

        self.expand_node(collectible.pos)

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
        self.path_index += 1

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


class Agent:
    """Search agent which inhabits the maze"""

    def __init__(self, maze, start: Tuple[int, int]) -> None:
        self.maze = maze
        self.pos = start  # (row, col)
        self.state: AgentState = IdleState(self)

        self.step_delay = 3  # moves every n frames, higher n = slower movement
        self.frame_counter = 0

        # Visual settings
        self.size = maze.cell_size
        self.color = (50, 50, 200)
        self.radius = self.size // 2 - 2  # small padding inside the cell

    def set_state(self, new_state: AgentState):
        self.state = new_state

    def run(self):
        self.state.run()

    def get_neighbours(self, row: int, col: int) -> Generator:
        """Returns neighbours that are two cells away"""

        vectors: List[Tuple[int, int]] = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        for row_dir, col_dir in vectors:
            next_row, next_col = row + row_dir, col + col_dir

            if (
                1 <= next_row < self.maze.rows - 1
                and 1 <= next_col < self.maze.cols - 1
                and not self.maze.grid[next_row][next_col].is_wall
            ):
                yield (next_row, next_col)

    def has_reached(self, collectible: Collectible) -> bool:
        return self.pos == collectible.pos

    def draw(self, screen: pygame.Surface) -> None:
        r, c = self.pos

        center_x = c * self.size + self.size // 2
        center_y = r * self.size + self.size // 2

        pygame.draw.circle(screen, self.color, (center_x, center_y), self.radius)


class IdleState(AgentState):
    """Agent does nothing"""

    def run(self):
        pass


class DFSState(AgentState):
    """Depth-first search state"""

    def __init__(self, agent: Agent):
        super().__init__(agent)
        self.visited: Set[Tuple[int, int]] = {agent.pos}
        self.stack: List[Tuple[int, int]] = [agent.pos]

    def run(self, collectible: Collectible) -> None:
        self.step(collectible)

    def step(self, collectible: Collectible) -> None:
        """Performs one DFS step"""
        # Animation pacing
        self.agent.frame_counter += 1
        if self.agent.frame_counter < self.agent.step_delay:
            return
        self.agent.frame_counter = 0

        if self.agent.has_reached(collectible):
            collectible.collected = True
            return

        if not self.stack:
            return  # DFS finished

        row, col = self.agent.pos
        neighbours = [
            n for n in self.agent.get_neighbours(row, col) if n not in self.visited
        ]

        if neighbours:
            nxt = neighbours[0]
            self.stack.append(nxt)
            self.visited.add(nxt)
            self.agent.pos = nxt
        else:
            self.stack.pop()
            if self.stack:
                self.agent.pos = self.stack[-1]


class BFSState(SearchState):
    """Breadth-first graph search state"""

    def __init__(self, agent: Agent):
        super().__init__(agent)
        self.queue: deque[Tuple[int, int]] = deque([self.agent.pos])
        self.visited: Set[Tuple[int, int]] = set({self.agent.pos})

    def expand_node(self, goal: Tuple[int, int]) -> None:
        """Performs the node expansion step"""
        if not self.queue:
            return  # No path found

        current = self.queue.popleft()

        row, col = current
        self.agent.maze.grid[row][col].visited = True  # Mark visited for drawing

        for n in self.agent.get_neighbours(*current):
            if n in self.visited:
                continue

            self.visited.add(n)
            self.parent[n] = current
            self.queue.append(n)

            if n == goal:
                self.construct_path(n)
                return


class UCSState(SearchState):
    """Uniform-cost graph search state"""

    def __init__(self, agent: Agent):
        super().__init__(agent)
        # Priority queue for UCS: (total_cost, position)
        self.prio_queue: List[Tuple[int, Tuple[int, int]]] = []
        heapq.heappush(self.prio_queue, (0, self.agent.pos))

        # Maps each node to its cumulative path cost
        self.total_cost: Dict[Tuple[int, int], int] = {self.agent.pos: 0}

    def movement_cost(self, pos: Tuple[int, int]) -> int:
        """Return the cost associated with the cell"""
        row, col = pos
        return self.agent.maze.grid[row][col].cost

    def expand_node(self, goal: Tuple[int, int]) -> None:
        """Performs the node expansion step"""
        if not self.prio_queue:
            return  # No path found

        cost, current = heapq.heappop(self.prio_queue)

        r, c = current
        self.agent.maze.grid[r][c].visited = True  # Mark visited for drawing

        if current == goal:
            self.construct_path(current)
            return

        for n in self.agent.get_neighbours(*current):
            new_cost = cost + self.movement_cost(n)

            # Check if the path to the neighbor is better than any previously found
            if n not in self.total_cost or new_cost < self.total_cost[n]:
                self.total_cost[n] = new_cost
                self.parent[n] = current
                heapq.heappush(self.prio_queue, (new_cost, n))
