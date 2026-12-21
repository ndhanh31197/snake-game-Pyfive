"""Lớp Board: quản lý kích thước lưới, chướng ngại vật và sinh mồi ngẫu nhiên."""

import random
from typing import Iterable


class Board:
    """Biểu diễn bàn cờ hình vuông grid_size x grid_size."""

    def __init__(
        self,
        grid_size: int = 20,
        obstacles: Iterable[Iterable[int]] | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.grid_size: int = grid_size
        self.rng: random.Random = rng if rng is not None else random.Random()
        self.obstacles: set[tuple[int, int]] = set()
        if obstacles:
            for item in obstacles:
                coords = list(item)
                if len(coords) == 2:
                    x, y = int(coords[0]), int(coords[1])
                    if not self.is_out_of_bounds((x, y)):
                        self.obstacles.add((x, y))
        self.food: tuple[int, int] | None = None

    def is_out_of_bounds(self, pos: tuple[int, int]) -> bool:
        x, y = pos
        return x < 0 or y < 0 or x >= self.grid_size or y >= self.grid_size

    def wrap_position(self, pos: tuple[int, int]) -> tuple[int, int]:
        """Dùng cho chế độ Xuyên tường (WRAP): đi ra mép này sẽ xuất hiện ở mép đối diện."""
        x, y = pos
        return (x % self.grid_size, y % self.grid_size)

    def is_obstacle(self, pos: tuple[int, int]) -> bool:
        return pos in self.obstacles

    def spawn_food(
        self, occupied_cells: set[tuple[int, int]]
    ) -> tuple[int, int] | None:
        """Sinh mồi đỏ tại 1 ô trống bất kỳ (không đè thân rắn và không đè vật cản)."""
        blocked = occupied_cells | self.obstacles
        free_cells = [
            (x, y)
            for x in range(self.grid_size)
            for y in range(self.grid_size)
            if (x, y) not in blocked
        ]
        if not free_cells:
            self.food = None
            return None
        self.food = self.rng.choice(free_cells)
        return self.food

    def food_to_list(self) -> list[int] | None:
        if self.food is None:
            return None
        return [self.food[0], self.food[1]]

    def obstacles_to_list(self) -> list[list[int]]:
        return [[x, y] for x, y in sorted(self.obstacles)]
