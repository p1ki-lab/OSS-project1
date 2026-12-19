
"""종스크롤 슈팅 게임. 실행: python main.py"""
import sys

import pygame

from settings import (
    WIDTH, HEIGHT, FPS, TITLE, HIGHSCORE_FILE,
    ENEMY_SPAWN_MS, START_LIVES, SCORE_PER_ENEMY,
    WHITE, YELLOW, RED, HUD_SHADE, GAME_OVER_SHADE,
)
from entities import Background, Player, Enemy

SPAWN_ENEMY = pygame.USEREVENT + 1


def load_high_score():
    try:
        with open(HIGHSCORE_FILE, "r", encoding="utf-8") as file:
            return int(file.read().strip())
    except (FileNotFoundError, ValueError):
        return 0


def save_high_score(score):
    with open(HIGHSCORE_FILE, "w", encoding="utf-8") as file:
        file.write(str(score))


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        self.big_font = pygame.font.Font(None, 72)

        pygame.time.set_timer(SPAWN_ENEMY, ENEMY_SPAWN_MS)
        self.background = Background()

        self.hud_shade = pygame.Surface(
            (WIDTH, 44), pygame.SRCALPHA
        )
        self.hud_shade.fill(HUD_SHADE)

        self.dark_shade = pygame.Surface(
            (WIDTH, HEIGHT), pygame.SRCALPHA
        )
        self.dark_shade.fill(GAME_OVER_SHADE)

        self.high_score = load_high_score()
        self.running = True
        self.on_title = True
        self.reset()

    def reset(self):
        """새 판을 시작한다."""
        self.all_sprites = pygame.sprite.Group()
        self.bullets = pygame.sprite.Group()
        self.enemies = pygame.sprite.Group()

        self.player = Player()
        self.all_sprites.add(self.player)

        self.score = 0
        self.lives = START_LIVES
        self.game_over = False

        # 추가: 일시정지 상태 초기화
        self.paused = False

    # ---------------- 입력 ----------------
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif self.on_title:
                self.handle_title_event(event)

            # 수정: 일시정지 중 적 생성 방지
            elif (
                event.type == SPAWN_ENEMY
                and not self.game_over
                and not self.paused
            ):
                enemy = Enemy()
                self.enemies.add(enemy)
                self.all_sprites.add(enemy)

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False

                # 추가: P 키로 일시정지 및 재개
                elif (
                    event.key == pygame.K_p
                    and not self.game_over
                ):
                    self.paused = not self.paused

                # 수정: 일시정지 중 총알 발사 방지
                elif (
                    event.key == pygame.K_SPACE
                    and not self.game_over
                    and not self.paused
                ):
                    bullet = self.player.shoot()
                    self.bullets.add(bullet)
                    self.all_sprites.add(bullet)

                elif (
                    event.key == pygame.K_r
                    and self.game_over
                ):
                    self.reset()

    def handle_title_event(self, event):
        """시작 화면 입력 처리."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.on_title = False
                self.reset()

            elif event.key == pygame.K_ESCAPE:
                self.running = False

    # ---------------- 갱신 ----------------
    def update(self):

        # 수정: 게임 오버 또는 일시정지 시 갱신 중단
        if self.game_over or self.paused:
            return

        self.background.update()

        if self.on_title:
            return

        self.player.update(pygame.key.get_pressed())
        self.bullets.update()
        self.enemies.update()

        hits = pygame.sprite.groupcollide(
            self.bullets, self.enemies, True, True
        )

        hit_count = 0

        for enemies in hits.values():
            hit_count += len(enemies)

        self.score += hit_count * SCORE_PER_ENEMY

        collided_enemies = pygame.sprite.spritecollide(
            self.player, self.enemies, True
        )
        self.lives -= len(collided_enemies)

        # 화면 아래로 지나간 적 제거
        for enemy in list(self.enemies):
            if enemy.rect.top > HEIGHT:
                enemy.kill()
                self.lives -= 1

        if self.lives <= 0:
            self.end_game()

    def end_game(self):
        self.game_over = True

        if self.score > self.high_score:
            self.high_score = self.score
            save_high_score(self.high_score)

    # ---------------- 그리기 ----------------
    def draw_text(self, text, font, color, **position):
        """글자를 화면에 그린다."""
        surface = font.render(text, True, color)
        self.screen.blit(
            surface,
            surface.get_rect(**position)
        )

    def draw(self):
        self.background.draw(self.screen)

        if self.on_title:
            self.draw_title()
            pygame.display.flip()
            return

        self.all_sprites.draw(self.screen)

        if self.game_over:
            self.screen.blit(self.dark_shade, (0, 0))

        self.screen.blit(self.hud_shade, (0, 0))

        self.draw_text(
            f"LIVES: {self.lives}",
            self.font,
            WHITE,
            topright=(WIDTH - 10, 10)
        )

        self.draw_text(
            f"SCORE: {self.score}",
            self.font,
            WHITE,
            topleft=(10, 10)
        )

        if self.game_over:
            self.draw_game_over()

        # 추가: 일시정지 화면 출력
        elif self.paused:
            self.draw_pause()

        pygame.display.flip()

    # 추가: 일시정지 화면
    def draw_pause(self):
        """일시정지 안내 화면을 표시한다."""

        # 기존 화면 위에 반투명 어두운 배경 표시
        self.screen.blit(self.dark_shade, (0, 0))

        self.draw_text(
            "PAUSED",
            self.big_font,
            YELLOW,
            center=(WIDTH // 2, HEIGHT // 2 - 30)
        )

        self.draw_text(
            "Press P to resume",
            self.font,
            WHITE,
            center=(WIDTH // 2, HEIGHT // 2 + 30)
        )

        self.draw_text(
            "Press ESC to quit",
            self.font,
            WHITE,
            center=(WIDTH // 2, HEIGHT // 2 + 65)
        )

    def draw_title(self):
        """시작 화면."""
        cx = WIDTH // 2

        self.screen.blit(self.dark_shade, (0, 0))

        self.draw_text(
            TITLE,
            self.big_font,
            YELLOW,
            center=(cx, 150)
        )

        self.screen.blit(
            self.player.image,
            self.player.image.get_rect(
                center=(cx, 270)
            )
        )

        # 수정: P 키 조작 방법 추가
        controls = (
            "LEFT / RIGHT : Move",
            "SPACE : Shoot",
            "P : Pause / Resume",
            "R : Restart",
            "ESC : Quit"
        )

        for i, line in enumerate(controls):
            self.draw_text(
                line,
                self.font,
                WHITE,
                center=(cx, 360 + i * 34)
            )

        if pygame.time.get_ticks() // 500 % 2 == 0:
            self.draw_text(
                "Press SPACE to start",
                self.font,
                YELLOW,
                center=(cx, 550)
            )

    def draw_game_over(self):
        """게임 오버 화면."""
        self.draw_text(
            "GAME OVER",
            self.big_font,
            RED,
            center=(WIDTH // 2, HEIGHT // 2)
        )

        self.draw_text(
            f"SCORE: {self.score}",
            self.font,
            WHITE,
            center=(WIDTH // 2, HEIGHT // 2 + 60)
        )

        self.draw_text(
            f"HIGH SCORE: {self.high_score}",
            self.font,
            YELLOW,
            center=(WIDTH // 2, HEIGHT // 2 + 100)
        )

        self.draw_text(
            "Press R to restart",
            self.font,
            WHITE,
            center=(WIDTH // 2, HEIGHT // 2 + 140)
        )

    # ---------------- 게임 루프 ----------------
    def step(self):
        self.handle_events()
        self.update()
        self.draw()

    def run(self):
        while self.running:
            self.clock.tick(FPS)
            self.step()

        pygame.quit()


if __name__ == "__main__":
    Game().run()
    sys.exit()
