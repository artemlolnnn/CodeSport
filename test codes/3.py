import sys
from collections import deque


def solve_maze(grid):
    if not grid:
        return -1

    # Приводим все строки к списку символов — работает и для str, и для list
    grid = [list(row) if isinstance(row, str) else list(row) for row in grid]

    n = len(grid)
    m = max((len(row) for row in grid), default=0)
    if n == 0 or m == 0:
        return -1

    # Выравниваем «рваные» строки
    grid = [row + ['.'] * (m - len(row)) for row in grid]

    start = end = None
    portals = {}
    for i in range(n):
        for j in range(m):
            ch = grid[i][j]
            if ch == 'S':
                start = (i, j)
            elif ch == 'E':
                end = (i, j)
            elif 'A' <= ch <= 'Z':
                portals.setdefault(ch, []).append((i, j))

    if start is None or end is None:
        return -1

    pair = {}
    for cells in portals.values():
        if len(cells) == 2:
            a, b = cells
            pair[a] = b
            pair[b] = a

    dist = [[-1] * m for _ in range(n)]
    sr, sc = start
    dist[sr][sc] = 0
    dq = deque([(sr, sc)])

    while dq:
        r, c = dq.popleft()
        if (r, c) == end:
            return dist[r][c]
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if not (0 <= nr < n and 0 <= nc < m):
                continue
            if grid[nr][nc] == '#':
                continue
            if (nr, nc) in pair:
                nr, nc = pair[(nr, nc)]
            if dist[nr][nc] == -1:
                dist[nr][nc] = dist[r][c] + 1
                dq.append((nr, nc))

    return -1


def main():
    data = sys.stdin.read().split('\n')

    # Пропускаем ведущие пустые строки
    idx = 0
    while idx < len(data) and not data[idx].strip():
        idx += 1
    if idx >= len(data):
        print(-1)
        return

    tokens = data[idx].split()

    # Пытаемся прочитать «n m»
    has_dims = False
    if len(tokens) == 2:
        try:
            n, m = int(tokens[0]), int(tokens[1])
            has_dims = True
        except ValueError:
            pass

    grid = []
    if has_dims:
        idx += 1
        while len(grid) < n:
            row = data[idx].strip() if idx < len(data) else ''
            idx += 1
            if row:
                grid.append(row)
    else:
        # Размеров нет — читаем всё подряд как строки сетки
        while idx < len(data):
            row = data[idx].strip()
            idx += 1
            if row:
                grid.append(row)

    print(solve_maze(grid))


if __name__ == '__main__':
    main()