"""Lớp Snake: quản lý đầu, thân rắn và hàng đợi phím chống lỗi quay đầu 180 độ."""

from collections import deque

from core.constants import (
    DIRECTION_VECTORS,
    Direction,
    INITIAL_SNAKE_LENGTH,
    MAX_INPUT_QUEUE_SIZE,
    OPPOSITE_DIRECTIONS,
)


class Snake:
    """Biểu diễn con rắn trên lưới 2D (tọa độ [x, y], góc trên-trái là [0, 0])."""

    def __init__(
        self,
        start_head: tuple[int, int] = (5, 3),
        length: int = INITIAL_SNAKE_LENGTH,
        direction: str = Direction.RIGHT.value,
    ) -> None:
        head_x, head_y = start_head
        # Khởi tạo thân rắn nằm ngang phía sau đầu để đi sang phải
        self.body: deque[tuple[int, int]] = deque(
            (head_x - i, head_y) for i in range(length)
        )
        self.direction: str = direction
        self.input_queue: deque[str] = deque(maxlen=MAX_INPUT_QUEUE_SIZE)

    @property
    def head(self) -> tuple[int, int]:
        return self.body[0]

    @property
    def tail(self) -> tuple[int, int]:
        return self.body[-1]

    @property
    def length(self) -> int:
        return len(self.body)

    def enqueue_direction(self, new_direction: str) -> bool:
        """Đưa hướng mới vào hàng đợi (tối đa 2 lệnh).

        So sánh với hướng cuối cùng trong hàng đợi (hoặc hướng hiện tại nếu hàng đợi rỗng)
        để chặn trường hợp quay đầu 180 độ hoặc lặp cùng một hướng.
        """
        normalized = str(new_direction).upper()
        if normalized not in DIRECTION_VECTORS:
            return False

        if len(self.input_queue) >= MAX_INPUT_QUEUE_SIZE:
            return False

        reference_direction = (
            self.input_queue[-1] if self.input_queue else self.direction
        )
        if normalized == reference_direction:
            return False
        if OPPOSITE_DIRECTIONS[reference_direction] == normalized:
            return False

        self.input_queue.append(normalized)
        return True

    def consume_next_direction(self) -> str:
        """Lấy 1 hướng kế tiếp từ hàng đợi (nếu có) để dùng cho bước hiện tại."""
        if self.input_queue:
            self.direction = self.input_queue.popleft()
        return self.direction

    def peek_next_head(self, direction: str) -> tuple[int, int]:
        dx, dy = DIRECTION_VECTORS[direction]
        head_x, head_y = self.head
        return (head_x + dx, head_y + dy)

    def move(self, next_head: tuple[int, int], grow: bool = False) -> None:
        """Di chuyển rắn tới ô đầu mới; giữ lại đuôi nếu vừa ăn mồi."""
        self.body.appendleft(next_head)
        if not grow:
            self.body.pop()

    def occupies(self, pos: tuple[int, int], include_tail: bool = True) -> bool:
        """Kiểm tra một tọa độ có đang trùng thân rắn hay không."""
        if include_tail:
            return pos in self.body
        # Khi không ăn mồi, ô đuôi sẽ rời đi trong cùng bước nên đi vào ô đuôi vẫn hợp lệ
        for index, cell in enumerate(self.body):
            if index == len(self.body) - 1:
                continue
            if cell == pos:
                return True
        return False

    def occupied_set(self) -> set[tuple[int, int]]:
        return set(self.body)

    def to_list(self) -> list[list[int]]:
        return [[x, y] for x, y in self.body]
