"""Regenerate the pattern-database tables embedded in main.py.

For each tile group, 0-1 BFS over placements of the group tiles together
with the blank (four bits per position, blank in the low four bits),
starting from the home placement with the blank in its home cell.
Sliding a group tile into the blank costs 1; sliding any other tile
costs 0, because in this group's abstraction the blank simply moves
through it.  The stored value is min(3, (group value - group Manhattan
sum) // 2), two bits per placement, LZMA-compressed and base85-encoded.
Pure Python: the five-tile groups take a while, which is why the tables
ship precomputed in main.py instead of being built per run.
"""

import base64
import lzma
from collections import deque

DIVISIONS = (
    ((1, 2, 3, 4, 5), (6, 7, 8, 9, 10), (11, 12, 13, 14, 15)),
    ((1, 5, 9, 13), (2, 6, 10, 14), (3, 7, 11, 15), (4, 8, 12)),
    ((1, 2, 5, 6), (3, 4, 7, 8), (9, 10, 13, 14), (11, 12, 15)),
)
GROUPS = [group for division in DIVISIONS for group in division]

NEIGH = []
for p in range(16):
    r, c = divmod(p, 4)
    NEIGH.append([nr * 4 + nc
                  for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
                  if 0 <= nr < 4 and 0 <= nc < 4])


def build_group(tiles):
    k = len(tiles)
    size = 1 << (4 * (k + 1))
    dist = bytearray(b"\xff" * size)
    start = 15  # blank home cell, low four bits
    for i, t in enumerate(tiles):
        start |= (t - 1) << (4 * (i + 1))
    dist[start] = 0
    queue = deque([start])
    while queue:
        code = queue.popleft()
        d = dist[code]
        blank = code & 15
        positions = [(code >> (4 * (i + 1))) & 15 for i in range(k)]
        for nb in NEIGH[blank]:
            if nb in positions:
                i = positions.index(nb)
                ncode = code + (nb - blank) + ((blank - nb) << (4 * (i + 1)))
                w = 1
            else:
                ncode = code + (nb - blank)
                w = 0
            if dist[ncode] > d + w:
                dist[ncode] = d + w
                if w:
                    queue.append(ncode)
                else:
                    queue.appendleft(ncode)
    packed = bytearray(size // 4)
    for code in range(size):
        blank = code & 15
        positions = [(code >> (4 * (i + 1))) & 15 for i in range(k)]
        if len(set(positions + [blank])) < k + 1:
            continue
        manhattan = sum(
            abs(p // 4 - (t - 1) // 4) + abs(p % 4 - (t - 1) % 4)
            for p, t in zip(positions, tiles))
        residual = min(3, (dist[code] - manhattan) // 2)
        packed[code >> 2] |= residual << (6 - 2 * (code & 3))
    return base64.b85encode(
        lzma.compress(bytes(packed), preset=9 | lzma.PRESET_EXTREME)).decode()


if __name__ == "__main__":
    for tiles in GROUPS:
        print(tiles, build_group(tiles)[:60], "...")
