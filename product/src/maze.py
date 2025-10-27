import pygame, random

class Maze:
    def __init__(self, screen, rows, cols, cell_size):        
        self.screen = screen
        self.rows = rows
        self.cols = cols
        self.cell_size = cell_size
        # 1 = wall, 0 = empty/path
        self.grid = [[1 for _ in range(rows)] for _ in range(cols)]
                        
    def draw(self):
        for row in range(self.rows):
            for col in range(self.cols):
                colour = (0, 0, 0) if self.grid[row][col] == 1 else (255, 255, 255)
                pygame.draw.rect(self.screen, colour, (row * self.cell_size, col * self.cell_size, self.cell_size, self.cell_size))
                        
    def generate(self, row, col):
        # Mark starting point as free  
        self.grid[row][col] =  0
        vectors = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        random.shuffle(vectors)
        
        for x_dir, y_dir in vectors:
            # Jump two cells across in the direction
            next_row, next_col = (row + 2 * x_dir), (col + 2 * y_dir)
            
            # If the next cell is within bounds and is a wall
            if (1 <= next_row < self.rows - 1) and (1 <= next_col < self.cols - 1) and self.grid[next_row][next_col] == 1:
                # Mark cell (between the current and next cell) as free and add to the path
                self.grid[row + x_dir][col + y_dir] = 0            
                self.generate(next_row, next_col)
        self.draw()