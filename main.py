
"""종스크롤 슈팅 게임. 실행: python main.py"""
import sys

import pygame

from settings import (
    WIDTH, HEIGHT, FPS, TITLE, HIGHSCORE_FILE,
    ENEMY_SPAWN_MS, START_LIVES, SCORE_PER_ENEMY,
    WHITE, YELLOW, RED, HUD_SHADE, GAME_OVER_SHADE,
    INVINCIBLE_MS,  # 추가: 무적 지속 시간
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

        # 점수와 목숨 표시용 반투명 배경
        self.hud_shade = pygame.Surface(
            (WIDTH, 44), pygame.SRCALPHA
        )
        self.hud_shade.fill(HUD_SHADE)

        # 시작, 일시정지, 게임 오버 화면용 배경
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

        # 추가: 무적 상태 초기화
        self.invincible_until = 0

        self.game_over = False

        # 일시정지 상태 초기화
        self.paused = False
        self.pause_started_at = None

        # 적 생성 가능 시점 초기화
        self.next_spawn_time = 0

    def toggle_pause(self):
        """일시정지 및 재개 상태와 적 생성 타이머를 관리한다."""

        now = pygame.time.get_ticks()

        # 일시정지 상태 전환 및 무적 시간 보존
        if not self.paused:
            self.pause_started_at = now
            self.paused = True
        else:
            # 정지 시작 시 무적 상태였다면 정지한 시간만큼 종료 시점 연장
            if self.invincible_until > self.pause_started_at:
                self.invincible_until += now - self.pause_started_at

            self.pause_started_at = None
            self.paused = False

        # 기존 적 생성 타이머 중단
        pygame.time.set_timer(SPAWN_ENEMY, 0)

        # 대기 중인 적 생성 이벤트 제거
        pygame.event.clear(SPAWN_ENEMY)

        # 게임 재개 시 적 생성 타이머 다시 시작
        if not self.paused:

            # 재개 시점부터 일정 시간이 지난 후 적 생성 허용
            self.next_spawn_time = (
                now + ENEMY_SPAWN_MS
            )

            pygame.time.set_timer(
                SPAWN_ENEMY, ENEMY_SPAWN_MS
            )

    # ---------------- 입력 ----------------
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif self.on_title:
                self.handle_title_event(event)

            # 일시정지 중 적 생성 방지
            # 게임 재개 직후 이전 이벤트에 의한 적 생성 방지
            elif (
                event.type == SPAWN_ENEMY
                and not self.game_over
                and not self.paused
                and pygame.time.get_ticks() >= self.next_spawn_time
            ):
                enemy = Enemy()
                self.enemies.add(enemy)
                self.all_sprites.add(enemy)

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False

                # P 키로 일시정지 및 재개
                elif (
                    event.key == pygame.K_p
                    and not self.game_over
                ):
                    self.toggle_pause()

                # 일시정지 중 총알 발사 방지
                elif (
                    event.key == pygame.K_SPACE
                    and not self.game_over
                    and not self.paused
                ):
                    bullet = self.player.shoot()
                    self.bullets.add(bullet)
                    self.all_sprites.add(bullet)

                # 게임 오버 상태에서 R 키로 재시작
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

        # 게임 오버 또는 일시정지 시 갱신 중단
        if self.game_over or self.paused:
            return

        self.background.update()

        # 시작 화면에서는 배경만 움직임
        if self.on_title:
            return

        self.player.update(pygame.key.get_pressed())
        self.bullets.update()
        self.enemies.update()

        # 총알과 적의 충돌 처리
        hits = pygame.sprite.groupcollide(
            self.bullets, self.enemies, True, True
        )

        hit_count = 0

        for enemies in hits.values():
            hit_count += len(enemies)

        self.score += hit_count * SCORE_PER_ENEMY

        # 추가: 현재 게임 시간 확인
        now = pygame.time.get_ticks()

        # 수정: 플레이어와 적의 충돌 처리
        collided_enemies = pygame.sprite.spritecollide(
            self.player, self.enemies, True
        )

        # 무적 상태가 아닐 때만 목숨 감소
        if collided_enemies and now >= self.invincible_until:
            self.lives -= 1

            # 충돌 직후 2초간 무적 상태 적용
            self.invincible_until = now + INVINCIBLE_MS

        # 화면 아래로 지나간 적 제거
        # 기존 목숨 감소 규칙 유지
        for enemy in list(self.enemies):
            if enemy.rect.top > HEIGHT:
                enemy.kill()
                self.lives -= 1

        # 목숨이 모두 소진되면 게임 종료
        # 수정: 목숨이 음수가 되는 것을 방지
        if self.lives <= 0:
            self.lives = 0
            self.end_game()

    def end_game(self):
        self.game_over = True

        # 최고 점수 갱신 및 저장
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

        # 시작 화면 출력
        if self.on_title:
            self.draw_title()
            pygame.display.flip()
            return

        # 일시정지 중에는 무적 시간 표시와 깜빡임도 정지
        now = (
            self.pause_started_at if self.paused
            else pygame.time.get_ticks()
        )
        invincible = now < self.invincible_until

        # 수정: 무적 상태에서 플레이어 깜빡임 효과
        for sprite in self.all_sprites:
            if (
                sprite == self.player
                and invincible
                and not self.game_over
                and (now // 100) % 2 == 0
            ):
                continue

            self.screen.blit(sprite.image, sprite.rect)

        if self.game_over:
            self.screen.blit(self.dark_shade, (0, 0))

        # 점수와 목숨 표시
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

        # 추가: 남은 무적 시간 표시
        if invincible and not self.game_over:
            remaining = (self.invincible_until - now) / 1000

            self.draw_text(
                f"SHIELD: {remaining:.1f}s",
                self.font,
                YELLOW,
                midtop=(WIDTH // 2, 50)
            )

        # 게임 오버 또는 일시정지 화면은 한 번만 출력
        if self.game_over:
            self.draw_game_over()
        elif self.paused:
            self.draw_pause()

        pygame.display.flip()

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

        # P 키를 포함한 게임 조작 방법 안내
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

        # 0.5초마다 게임 시작 안내 문구 깜빡임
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
