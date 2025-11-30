from collections import deque
import pygame
from collectible import Collectible
from typing import Generator, List, Tuple, Set
from abc import ABC, abstractmethod


class AgentState(ABC):
    """Abstract base class used to represent agent states"""

    def __init__(self, agent: "Agent") -> None:
        self.agent = agent

    @abstractmethod
    def run(self, collectible: "Collectible") -> None:
        pass


class Agent:
    """Search agent which inhabits the maze"""

    def __init__(self, maze, start: Tuple[int, int]) -> None:
        self.maze = maze
        self.pos = start  # (row, col)
        self.state: AgentState = IdleState(self)

        self.step_delay = 3  # moves every n frames, higher n = slower movement
        self.frame_counter = 0

        # Visual settings
        self.cell = maze.cell_size
        self.color = (255, 50, 50)
        self.radius = self.cell // 2 - 2  # small padding inside the cell

    def set_state(self, new_state: AgentState):
        self.state = new_state

    def run(self):
        self.state.run()

    def get_neighbours(self, row: int, col: int) -> Generator:
        """Returns neighbours that are two cells away"""

        vectors: List[Tuple[int, int]] = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        for x_dir, y_dir in vectors:
            next_row, next_col = row + x_dir, col + y_dir
            if (
                (1 <= next_row < self.maze.rows - 1)
                and (1 <= next_col < self.maze.cols - 1)
                and self.maze.grid[next_row][next_col] == 0
            ):
                yield (next_row, next_col)

    def has_reached(self, collectible: Collectible) -> bool:
        return self.pos == collectible.pos

    def draw(self, screen: pygame.Surface) -> None:
        r, c = self.pos

        center_x = c * self.cell + self.cell // 2
        center_y = r * self.cell + self.cell // 2

        pygame.draw.circle(screen, self.color, (center_x, center_y), self.radius)


class IdleState(AgentState):
    """Agent does nothing"""

    def run(self):
        pass


class DFSState(AgentState):
    """DFS search state"""

    def __init__(self, agent: "Agent"):
        super().__init__(agent)
        self.visited: Set[Tuple[int, int]] = {agent.pos}
        self.stack: List[Tuple[int, int]] = [agent.pos]

    def run(self, collectible) -> None:
        self.step(collectible)

    def step(self, collectible) -> None:
        """Performs one DFS step"""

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


# First attempt (in progress)
# class BFSState(AgentState):
#     def __init__(self, agent: "Agent"):
#         super().__init__(agent)
#         self.queue: deque[Tuple[int, int]] = deque([agent.pos])
#         self.visited: Set[Tuple[int, int]] = {agent.pos}

#         # self.parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {
#         #     agent.pos: None
#         # }

#     def run(self, collectible) -> None:
#         self.step(collectible)

#     def step(self, collectible) -> None:
#         """Perform one BFS step."""

#         self.agent.frame_counter += 1
#         if self.agent.frame_counter < self.agent.step_delay:
#             return
#         self.agent.frame_counter = 0

#         if self.agent.has_reached(collectible):
#             collectible.collected = True
#             return


#         row, col = self.agent.pos
#         neighbours = [
#             n for n in self.agent.get_neighbours(row, col) if n not in self.visited
#         ]

#         # Directions: up, down, left, right
#         directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

#         # BFS setup
#         queue = deque([(0, 0, [(0, 0)])])  # (row, col, path)
#         visited = {(0, 0)}

#         while queue:
#             row, col, path = queue.popleft()

#             # Try all four directions
#             for dr, dc in directions:
#                 new_row, new_col = row + dr, col + dc

#                 # Check if the new position is valid
#                 if (0 <= new_row < rows and 0 <= new_col < cols and
#                     (new_row, new_col) not in visited and maze[new_row][new_col] == 0):

#                     # Create new path
#                     new_path = path + [(new_row, new_col)]

#                     # Check if we reached the destination
#                     if new_row == rows - 1 and new_col == cols - 1:
#                         return True, new_path

#                     # Add to queue for further exploration
#                     queue.append((new_row, new_col, new_path))
#                     visited.add((new_row, new_col))

#         # No path found
#         return False, []


class BFSState(AgentState):
    def __init__(self, agent: "Agent"):
        super().__init__(agent)
        self.queue: deque[Tuple[int, int]] = deque([agent.pos])
        self.visited: Set[Tuple[int, int]] = {agent.pos}
        self.stack: list[Tuple[int, int]] = [agent.pos]   

    def run(self, collectible) -> None:
        self.step(collectible)

    def step(self, collectible) -> None:
        """Perform one BFS step."""

        self.agent.frame_counter += 1
        if self.agent.frame_counter < self.agent.step_delay:
            return
        self.agent.frame_counter = 0

        if self.agent.has_reached(collectible):
            collectible.collected = True
            return

        while self.queue:
            current = self.queue[0]     

            row, col = self.agent.pos
            neighbours = [
                n for n in self.agent.get_neighbours(row, col) if n not in self.visited
            ]

            if neighbours:
                nxt = neighbours[0]

                self.queue.append(nxt)
                self.visited.add(nxt)

                self.agent.pos = nxt
                self.stack.append(nxt)
                return
            else:
                self.queue.popleft()     
                self.stack.pop()
                if self.stack:
                    self.agent.pos = self.stack[-1]
                    return
            return