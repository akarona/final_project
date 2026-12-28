# 일정 시간 안의 시도 횟수를 제한한다. 로그인과 챗봇이 같이 쓴다
# 기록은 메모리에만 있어 서버를 다시 켜면 초기화되고, 서버를 여러 개 띄우면 각자 따로 센다

import time


class RateLimiter:
    def __init__(self, limit: int, window: float, clock=time.monotonic):
        self.limit, self.window, self.clock = limit, window, clock
        self.hits: dict[object, list[float]] = {}
        self.next_sweep = clock() + window

    # 한도 안이면 이번 시도를 기록하고 True, 넘었으면 기록하지 않고 False
    def hit(self, key: object) -> bool:
        now = self.clock()
        if now >= self.next_sweep:      # 오래된 기록이 계속 쌓이지 않게 가끔 비운다
            self.hits = {k: v for k, v in self.hits.items() if now - v[-1] < self.window}
            self.next_sweep = now + self.window
        recent = [t for t in self.hits.get(key, []) if now - t < self.window]
        allowed = len(recent) < self.limit
        if allowed:
            recent.append(now)
        if recent:
            self.hits[key] = recent
        return allowed

    # 마지막 시도 한 번을 취소한다
    def release(self, key: object) -> None:
        if self.hits.get(key):
            self.hits[key].pop()
            if not self.hits[key]:
                del self.hits[key]

    def reset(self, key: object) -> None:
        self.hits.pop(key, None)
