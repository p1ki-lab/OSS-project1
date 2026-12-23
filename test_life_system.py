import os
import unittest
from unittest.mock import patch

# 실제 게임 창 없이 테스트 실행
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
from main import Game, SPAWN_ENEMY


class TestLifeSystem(unittest.TestCase):
    def setUp(self):
        """각 테스트를 시작하기 전에 게임 상태 초기화."""
        self.game = Game()
        self.game.on_title = False
        pygame.time.set_timer(SPAWN_ENEMY, 0)
        pygame.event.clear()

    def tearDown(self):
        """테스트 종료 후 Pygame 정리."""
        pygame.quit()

    def collide_at(self, time_ms, enemy_count=1):
        """지정된 시간에 플레이어와 적의 충돌 발생."""
        for _ in range(enemy_count):
            enemy = pygame.sprite.Sprite()
            enemy.image = pygame.Surface((20, 20))
            enemy.rect = enemy.image.get_rect(center=self.game.player.rect.center)
            self.game.enemies.add(enemy)
            self.game.all_sprites.add(enemy)
        with patch('pygame.time.get_ticks', return_value=time_ms):
            self.game.update()

    def test_multiple_collisions(self):
        """같은 프레임에 여러 적과 충돌해도 목숨은 1개만 감소."""
        self.assertEqual(self.game.lives, 3)
        self.collide_at(1000, enemy_count=3)
        self.assertEqual(self.game.lives, 2)
        self.assertEqual(self.game.invincible_until, 3000)

    def test_invincibility_boundary(self):
        """무적 종료 직전과 종료 시점의 충돌 처리 확인."""
        self.collide_at(1000)
        self.assertEqual(self.game.lives, 2)
        self.assertEqual(self.game.invincible_until, 3000)
        self.collide_at(2999)
        self.assertEqual(self.game.lives, 2)
        self.assertEqual(self.game.invincible_until, 3000)
        self.collide_at(3000)
        self.assertEqual(self.game.lives, 1)
        self.assertEqual(self.game.invincible_until, 5000)

    def test_restart_resets_life_system(self):
        """게임 오버 후 R 키 입력 시 목숨과 무적 상태 초기화."""
        self.collide_at(1000)
        self.collide_at(3000)
        self.collide_at(5000)
        self.assertEqual(self.game.lives, 0)
        self.assertTrue(self.game.game_over)
        self.assertEqual(self.game.invincible_until, 7000)
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r))
        self.game.handle_events()
        self.assertEqual(self.game.lives, 3)
        self.assertEqual(self.game.invincible_until, 0)
        self.assertFalse(self.game.game_over)

    def test_pause_preserves_invincibility(self):
        """3.5초 정지 후에도 남은 무적 시간 1.5초 유지."""
        self.collide_at(1000)
        with patch('pygame.time.get_ticks', return_value=1500):
            self.game.toggle_pause()
        self.assertTrue(self.game.paused)
        with patch('pygame.time.get_ticks', return_value=5000):
            with patch.object(self.game, 'draw_text') as draw_text:
                self.game.draw()
                self.assertTrue(any(c.args[0] == 'SHIELD: 1.5s' for c in draw_text.call_args_list))
            self.game.toggle_pause()
        self.assertFalse(self.game.paused)
        self.assertEqual(self.game.invincible_until, 6500)
        self.collide_at(6499)
        self.assertEqual(self.game.lives, 2)
        self.collide_at(6500)
        self.assertEqual(self.game.lives, 1)

    def test_game_over_drawn_once(self):
        """게임 오버 화면이 한 프레임에 한 번만 출력되는지 확인."""
        self.game.game_over = True
        with patch.object(self.game, 'draw_game_over') as draw_game_over:
            self.game.draw()
            draw_game_over.assert_called_once()


if __name__ == '__main__':
    unittest.main()
