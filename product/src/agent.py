import pygame
from collectible import Collectible
from typing import List, Tuple, Set


class Agent:
    def __init__(self, maze, start: Tuple[int, int]):
        self.maze = maze
        self.pos = start  # (row, col)

        self.visited: Set[Tuple[int, int]] = {start}
        self.stack: List[Tuple[int, int]] = [start]

        self.step_delay = 3  # moves every n frames, higher n = slower movement
        self.frame_counter = 0

        # Visual settings
        self.cell = maze.cell_size
        self.color = (255, 50, 50)
        self.radius = self.cell // 2 - 2  # small padding inside the cell

    def get_neighbours(self, row: int, col: int):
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

    def has_reached(self, collectible: Collectible):
        return self.pos == collectible.pos

    def dfs_step(self, collectible):
        """Performs one DFS step"""

        self.frame_counter += 1
        if self.frame_counter < self.step_delay:
            return
        self.frame_counter = 0

        if self.has_reached(collectible):
            collectible.collected = True
            return

        if not self.stack:
            return  # DFS finished

        row, col = self.pos
        neighbours = [n for n in self.get_neighbours(row, col) if n not in self.visited]

        if neighbours:
            nxt = neighbours[0]
            self.stack.append(nxt)
            self.visited.add(nxt)
            self.pos = nxt
        else:
            self.stack.pop()
            if self.stack:
                self.pos = self.stack[-1]

    def draw(self, screen: pygame.Surface):
        r, c = self.pos

        center_x = c * self.cell + self.cell // 2
        center_y = r * self.cell + self.cell // 2

        pygame.draw.circle(screen, self.color, (center_x, center_y), self.radius)
