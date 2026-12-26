"""Regenerate the pattern-database tables embedded in main.py.

For each tile group, breadth-first search over placements of the group
tiles (four bits per tile position) from the home placement.  A group tile
may slide into any adjacent cell not holding another group tile; that is
the relaxation that makes the sum over a division of the board's tiles an
admissible heuristic.  The stored value is (group value - group Manhattan
sum) // 2, one byte per placement, LZMA-compressed and
base85-encoded.  Pure Python: the six-tile groups take a while, which is
why the tables ship precomputed in main.py instead of being built per run.
"""

import base64
import lzma
from collections import deque

GROUPS = [
    (1, 2, 3, 4, 5, 6),
    (7, 8, 9, 10, 11, 12),
    (13, 14, 15),
    (1, 5, 9, 13, 2, 6),
    (3, 7, 11, 15, 4, 8),
    (10, 12, 14),
]

NEIGH = []
for p in range(16):
    r, c = divmod(p, 4)
    NEIGH.append([nr * 4 + nc
                  for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
                  if 0 <= nr < 4 and 0 <= nc < 4])


def build_group(tiles):
    k = len(tiles)
    size = 1 << (4 * k)
    dist = bytearray(b"\xff" * size)
    start = 0
    for i, t in enumerate(tiles):
        start |= (t - 1) << (4 * i)
    dist[start] = 0
    queue = deque([start])
    while queue:
        code = queue.popleft()
        d = dist[code] + 1
        positions = [(code >> (4 * i)) & 15 for i in range(k)]
        occupied = set(positions)
        for i in range(k):
            for q in NEIGH[positions[i]]:
                if q in occupied:
                    continue
                ncode = code + ((q - positions[i]) << (4 * i))
                if dist[ncode] == 0xFF:
                    dist[ncode] = d
                    queue.append(ncode)
    packed = bytearray(size)
    for code in range(size):
        positions = [(code >> (4 * i)) & 15 for i in range(k)]
        if len(set(positions)) < k:
            continue
        manhattan = sum(
            abs(p // 4 - (t - 1) // 4) + abs(p % 4 - (t - 1) % 4)
            for p, t in zip(positions, tiles))
        packed[code] = (dist[code] - manhattan) // 2
    return base64.b85encode(
        lzma.compress(bytes(packed), preset=9 | lzma.PRESET_EXTREME)).decode()


if __name__ == "__main__":
    for tiles in GROUPS:
        print(tiles, build_group(tiles)[:60], "...")
