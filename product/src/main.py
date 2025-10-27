import pygame, sys 
from maze import *

#random.seed(50)
pygame.init()
WIDTH, HEIGHT = 1000, 750
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
CLOCK = pygame.time.Clock()
FPS = 30
BUTTONS = []
FONT = pygame.font.SysFont('Arial', 40)

class Button():
    def __init__(self, x, y, width, height, text, onclickFunction=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.onclickFunction = onclickFunction
        self.hover = False

    def process(self):
        mouse_pos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        color = (255, 255, 255)
        if self.rect.collidepoint(mouse_pos):
            color = (180, 180, 180)
            if click:
                self.onclickFunction()

        pygame.draw.rect(SCREEN, color, self.rect)
        text_surf = FONT.render(self.text, True, (0, 0, 0))
        SCREEN.blit(
            text_surf,
            (self.rect.x + (self.rect.width - text_surf.get_width()) // 2,
             self.rect.y + (self.rect.height - text_surf.get_height()) // 2)
        )

def generate_maze(rows, cols, cell_size):
    # Helper function to generate a maze
    Maze(SCREEN, rows, cols, cell_size).generate(1,1)
    
def main():
    buttons = [
        Button(50, 50, 200, 60, "Small Maze", lambda: generate_maze(15, 15, 30)),
        Button(300, 50, 200, 60, "Medium Maze", lambda: generate_maze(25, 25, 25)),
        Button(550, 50, 200, 60, "Large Maze", lambda: generate_maze(35, 35, 20)),
    ]
    
    # Keep window open
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
                
        for button in buttons:
            button.process()
            
        pygame.display.flip()
        CLOCK.tick(FPS)
        
if __name__ == "__main__":
    main()
