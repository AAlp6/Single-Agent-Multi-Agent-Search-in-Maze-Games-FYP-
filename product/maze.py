import pygame, random

random.seed(50)
CELL_SIZE = 25
ROWS, COLS = 35, 35
WIDTH, HEIGHT = COLS * CELL_SIZE, ROWS * CELL_SIZE

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# Initialises the grid. 1 = wall, 0 = empty/path
grid = [[1 for _ in range(COLS)] for _ in range(ROWS)]

def draw_maze():
    for row in range(ROWS):
        for col in range(COLS):
            colour = (0, 0, 0) if grid[row][col] == 1 else (255, 255, 255)
            pygame.draw.rect(screen, colour, (row * CELL_SIZE, col * CELL_SIZE, CELL_SIZE, CELL_SIZE))
    # Update screen once drawn
    pygame.display.flip()
    
def generate_maze(row, col):
    # Mark as free  
    grid[row][col] =  0
    vectors = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    random.shuffle(vectors)
    
    for x_dir, y_dir in vectors:
        # Jump two cells across in the direction
        next_row, next_col = (row + 2 * x_dir), (col + 2 * y_dir)
        
        # If the next cell is within bounds and is a wall
        if (1 <= next_row < ROWS - 1) and (1 <= next_col < COLS - 1) and grid[next_row][next_col] == 1:
            # Mark cell (between the current and next cell) as free and add to the path
            grid[row + x_dir][col + y_dir] = 0            
            generate_maze(next_row, next_col)

