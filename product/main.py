import pygame 
from maze import *

def main():
    # Generate and draw maze
    generate_maze(1, 1)
    draw_maze()

    # Keep window open
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        clock.tick(30)

    pygame.quit()

if __name__ == "__main__":
    main()
