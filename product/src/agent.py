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
