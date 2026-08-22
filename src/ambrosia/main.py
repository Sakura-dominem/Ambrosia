from .settings import WIDTH, HEIGHT, WATER_COLOR, FPS
import pygame
import sys
from .level import Level

class Game:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption('Ambrosia')
        self.clock = pygame.time.Clock()
        self.level = Level()

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN and event.key == pygame.K_c:
                    self.level.toggle_menu()
                if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                    self.level.toggle_map()
            self.screen.fill(WATER_COLOR)
            self.level.display_surface = self.screen
            self.level.run()
            pygame.display.update()
            self.clock.tick(FPS)

def main():
    Game().run()
    
    
if __name__ == '__main__':
    main()