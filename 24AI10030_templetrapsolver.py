from typing import List, Tuple, Dict, Set
from collections import deque
import heapq
import copy

class CellType():
    def __init__(self, label, top_paths, ground_paths, has_hole, has_stairs):
        self.label = label
        self.top_paths = top_paths
        self.ground_paths = ground_paths
        self.has_hole = has_hole
        self.has_stairs = has_stairs


CELL_DEFS = {
    'A': CellType('A', {1, 2}, set(), False, False),
    'B': CellType('B', {1, 2}, set(), False, False),
    'C': CellType('C', {2, 4}, set(), False, False),
    'D': CellType('D', {4}, {2}, True, True),
    'E': CellType('E', {4}, {2}, True, True),
    'F': CellType('F', set(), {1, 2}, True, False),
    'G': CellType('G', set(), {1, 2}, True, False),
    'H': CellType('H', set(), {1, 2}, True, False),
}

GRID_R = 3
GRID_C = 3

ADJ_MAP = {
    0: {1: 2, 3: 3},
    1: {0: 4, 2: 2, 4: 3},
    2: {1: 4, 5: 3},
    3: {0: 1, 4: 2, 6: 3},
    4: {1: 1, 5: 2, 7: 3, 3: 4},
    5: {2: 1, 8: 3, 4: 4},
    6: {3: 1, 7: 2},
    7: {4: 1, 8: 2, 6: 4},
    8: {5: 1, 7: 4},
}


class PuzzleState():
    def __init__(self, grid, pawn_location, pawn_floor):
        self.grid = list(grid)
        self.pawn_location = pawn_location
        self.pawn_floor = pawn_floor

    def __lt__(self, other):
        return (self.pawn_location, self.pawn_floor, tuple(self.grid)) < \
               (other.pawn_location, other.pawn_floor, tuple(other.grid))

    def __eq__(self, other):
        return (
            isinstance(other, PuzzleState)
            and self.pawn_location == other.pawn_location
            and self.pawn_floor == other.pawn_floor
            and self.grid == other.grid
        )

    def __hash__(self):
        return hash((tuple(self.grid), self.pawn_location, self.pawn_floor))


class TrapSolver():
    def __init__(self, start_state, rot_config):
        self.start_state = start_state
        self.rot_config = rot_config
        self.local_cells = copy.deepcopy(CELL_DEFS)

        for idx, rotation in enumerate(self.rot_config):
            if rotation == 0:
                continue
            tile_label = self.start_state.grid[idx]
            if tile_label == ' ':
                continue
            tile = self.local_cells[tile_label]

            def rot_set(s):
                return {((v - rotation - 1) % 4) + 1 for v in s}

            self.local_cells[tile_label] = CellType(
                tile.label,
                rot_set(tile.top_paths),
                rot_set(tile.ground_paths),
                tile.has_hole,
                tile.has_stairs
            )

    def find_reachable(self, state: PuzzleState):
        visited = set()
        queue = deque()
        reachable_list = []

        start_pos, start_layer = state.pawn_location, state.pawn_floor

        queue.append((start_pos, start_layer, 0))
        visited.add((start_pos, start_layer))
        reachable_list.append((start_pos, start_layer, 0))

        while queue:
            pos, floor, steps = queue.popleft()

            if state.grid[pos] == ' ':
                continue

            cell_type = self.local_cells[state.grid[pos]]

            if cell_type.has_stairs:
                next_floor = 'top' if floor == 'ground' else 'ground'
                nxt = (pos, next_floor)
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append((pos, next_floor, steps + 1))
                    reachable_list.append((pos, next_floor, steps + 1))

            for nbr, side in ADJ_MAP[pos].items():

                if state.grid[nbr] == ' ':
                    continue

                next_cell = self.local_cells[state.grid[nbr]]

                if floor == 'top':
                    here_paths = cell_type.top_paths
                    there_paths = next_cell.top_paths
                else:
                    here_paths = cell_type.ground_paths
                    there_paths = next_cell.ground_paths

                opposite = {1: 3, 2: 4, 3: 1, 4: 2}

                if side in here_paths and opposite[side] in there_paths:
                    nxt = (nbr, floor)
                    if nxt not in visited:
                        visited.add(nxt)
                        queue.append((nbr, floor, steps + 1))
                        reachable_list.append((nbr, floor, steps + 1))

        return visited, reachable_list

    def can_exit(self, state: PuzzleState):
        if state.grid[0] == ' ':
            return False

        exit_cell = self.local_cells[state.grid[0]]
        visited, data = self.find_reachable(state)

        for cell, floor, dist in data:
            if cell != 0:
                continue

            openings = exit_cell.top_paths if floor == 'top' else exit_cell.ground_paths

            if 4 not in openings:
                continue

            return True, dist

        return False

    def expand_state(self, state: PuzzleState):
        successors = []
        empty_idx = state.grid.index(' ')
        _, reachable = self.find_reachable(state)

        pawn_pos = state.pawn_location
        pawn_floor = state.pawn_floor

        for c, f, d in reachable:
            if c == pawn_pos:
                continue

            if state.grid[c] == ' ':
                continue

            tile = self.local_cells[state.grid[c]]
            if not tile.has_hole:
                continue

            new_grid = list(state.grid)
            new_state = PuzzleState(new_grid, c, f)
            successors.append((new_state, d))

        for nbr, side in ADJ_MAP[empty_idx].items():
            if state.grid[nbr] == ' ':
                continue

            if nbr == pawn_pos:
                continue

            new_grid = list(state.grid)
            new_grid[empty_idx] = new_grid[nbr]
            new_grid[nbr] = ' '
            new_state = PuzzleState(new_grid, pawn_pos, pawn_floor)
            successors.append((new_state, 1))

        return successors

    def heuristic_cost(self, state: PuzzleState):

        can_goal = self.can_exit(state)
        if can_goal:
            return 0

        pawn = state.pawn_location
        r, c = divmod(pawn, 3)

        slide_est = abs(r - 0) + abs(c - 0)

        hole_positions = [
            i for i, t in enumerate(state.grid)
            if t != ' ' and self.local_cells[t].has_hole
        ]

        if not hole_positions:
            return slide_est

        nearest = min(
            abs((pawn // 3) - (h // 3)) + abs((pawn % 3) - (h % 3))
            for h in hole_positions
        )

        pawn_adj = 1 if nearest > 0 else 0

        return slide_est + pawn_adj

    def solve(self):
        pq = []
        start = self.start_state
        heapq.heappush(pq, (0, 0, start))
        cost_map = {start: 0}

        while pq:
            f, cost, state = heapq.heappop(pq)

            goal_check = self.can_exit(state)
            if goal_check:
                _, extra = goal_check
                return cost + extra

            for nxt, step_cost in self.expand_state(state):
                new_cost = cost + step_cost
                if nxt not in cost_map or new_cost < cost_map[nxt]:
                    cost_map[nxt] = new_cost
                    heapq.heappush(
                        pq,
                        (new_cost + self.heuristic_cost(nxt), new_cost, nxt)
                    )

        return None


# Test Cases
test_cases = [
    (['C', 'D', 'G', 'B', ' ', 'H', 'A', 'E', 'F'], [0, 0, 2, 3, 0, 1, 0, 0, 2], 8, 'ground'),
    (['A', 'E', 'G', 'B', ' ', 'D', 'H', 'C', 'F'], [2, 1, 0, 0, 0, 0, 0, 2, 2], 1, 'top'),
    (['G', 'E', 'B', 'D', 'H', 'F', 'A', ' ', 'C'], [2, 3, 1, 0, 1, 0, 0, 0, 3], 1, 'ground'),
    (['C', 'E', 'G', 'F', ' ', 'D', 'H', 'B', 'A'], [0, 0, 3, 0, 0, 2, 0, 1, 3], 5, 'top'),
    (['C', 'A', 'B', 'D', 'E', 'G', ' ', 'F', 'H'], [3, 0, 2, 2, 0, 2, 0, 2, 3], 3, 'top'),
    (['G', 'H', 'C', 'B', ' ', 'D', 'A', 'E', 'F'], [2, 0, 3, 3, 0, 0, 0, 0, 2], 7, 'top'),
    (['D', 'B', 'C', 'G', 'F', 'A', 'H', 'E', ' '], [3, 2, 3, 0, 2, 1, 1, 1, 0], 0, 'top'),
    (['B', 'A', 'D', 'C', 'F', 'G', ' ', 'H', 'E'], [2, 0, 3, 0, 2, 3, 0, 1, 1], 4, 'ground'),
    (['C', 'A', ' ', 'B', 'H', 'D', 'E', 'G', 'F'], [3, 2, 0, 0, 3, 2, 0, 0, 2], 5, 'ground'),
    (['B', 'D', 'F', 'A', 'E', 'G', 'H', 'C', ' '], [3, 0, 2, 0, 0, 2, 0, 3, 0], 5, 'ground'),
]
for i,(b,r,p,f) in enumerate(test_cases,1):
    s=PuzzleState(b,p,f)
    tt=TrapSolver(s,r)
    res=tt.solve()
    print(f"Test {i}: Optimal Cost = {res}")