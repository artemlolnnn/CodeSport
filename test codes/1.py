n = int(input())
a = [input().split() for _ in range(n)]
r, c, k = map(int, input().split())
r -= 1; c -= 1

sub = [row[c:c+k] for row in a[r:r+k]]          # вырезали кусок
rot = list(zip(*sub[::-1]))                     # 90° по часовой: reverse + transpose
for i in range(k):
    a[r+i][c:c+k] = rot[i]                      # вставили обратно

print('\n'.join(' '.join(row) for row in a))