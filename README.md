# Temple Trap Puzzle Solver

A search-based solver for the **Temple Trap** board puzzle, implemented as part of the AIFA 2025 Mini Project. The solver models the puzzle as a state-space search problem and uses **A\*** search (with `heapq`) to find the minimum-cost sequence of Pawn walks and tile slides that lets the Pawn escape the temple.

---

## 1. Problem Overview

Temple Trap is a 3×3 sliding-tile puzzle played across two floors (**Ground** and **Top**). Eight distinct tiles (`A`–`H`) sit on a 3×3 grid with one blank cell. A Pawn walks along open tile edges, can climb/descend via staircase tiles, and can only rest on tiles that contain a hole. Sliding a tile into the blank moves it one step, at a cost of 1. The puzzle is solved when the Pawn can walk to cell `0` and exit through its open left-hand doorway.

### Grid layout (row-major indices)

```
0 1 2
3 4 5
6 7 8
```

### Tile sides

Each tile is oriented with its identifying symbol in the bottom-left corner. Sides are labeled clockwise from the top:

| Side | Position | Encoded as |
|------|----------|-----------|
| I    | Top      | 1 |
| II   | Right    | 2 |
| III  | Bottom   | 3 |
| IV   | Left     | 4 |

Two adjacent tiles connect on a given floor iff the touching sides are both open (e.g. left tile's Side II open + right tile's Side IV open).

### Tile catalogue

| Tile | Top opens | Ground opens | Hole | Stairs |
|------|-----------|--------------|------|--------|
| A | I, II | — | No | No |
| B | I, II | — | No | No |
| C | I, III | — | No | No |
| D | IV | II | Yes | Yes |
| E | IV | II | Yes | Yes |
| F | — | I, II | Yes | No |
| G | — | II, III | Yes | No |
| H | — | III, IV | Yes | No |

- **Stairs** (tiles D/E): Pawn may switch between Ground and Top floors while standing on the tile.
- **Exit**: fixed at cell `0`; the tile occupying cell `0` must have its left-facing side (Side IV) open on the Pawn's current floor to allow exit.

---

## 2. Formulation as a Search Problem

### State Space

A state is defined by:
- **Board layout** — the placement of tiles `A`–`H` and the blank `' '` across the 9 grid cells.
- **Pawn position** — the cell index (0–8) the Pawn currently occupies.
- **Pawn floor** — `'ground'` or `'top'`.

In code this is the `PuzzleState` class:
```python
class PuzzleState:
    grid: List[str]        # 9 entries, tiles 'A'-'H' or ' ' for blank
    pawn_location: int     # 0-8
    pawn_floor: str        # 'ground' or 'top'
```

### Action Space

Two categories of actions, unified into one `expand_state` transition function:

1. **Pawn walk (implicit, cost accounted via BFS distance):** The Pawn freely traverses all cells reachable from its current position via open, matching tile edges on its current floor, and may take stairs on tile D/E to change floors. This reachability is computed with a BFS (`find_reachable`) that returns every `(cell, floor, distance)` triple.
2. **Tile slide (cost 1):** Any tile adjacent to the blank cell may slide into the blank, **provided the Pawn is not currently standing on that tile** (Lock Rule). This shifts the blank to the tile's old position.
3. **Pawn relocation onto a reachable hole tile (cost = walk distance):** Among reachable cells, the Pawn may move to rest on any tile containing a hole, since only hole-tiles can be walked onto before/after a slide sequence.

Successor generation (`expand_state`) enumerates:
- All reachable hole-tile cells the Pawn could walk to (cost = BFS distance).
- All valid tile slides into the current blank cell (cost = 1), excluding the tile the Pawn currently stands on.

### Goal Test

`can_exit(state)`: Run BFS reachability from the Pawn's current position; the goal is satisfied if cell `0` appears in the reachable set on some floor where the tile at cell 0 has its **Side IV / left edge (encoded as `4`)** open on that floor.

### Cost Function

- Each tile slide costs **1**.
- Each unit of Pawn movement costs **1** (accounted for via the BFS step count when the Pawn walks to a new resting cell).
- Total path cost = sum of slide costs + walk costs along the solution.

### Rotations

Tiles may be pre-rotated (`rot_config`, one rotation value 0–3 per grid cell for the *initial* tile occupying that cell). `TrapSolver.__init__` derives a rotated copy of each tile's opening set:
```python
rot_set(s) = {((v - rotation - 1) % 4) + 1 for v in s}
```
This produces a local, rotation-adjusted version of the tile catalogue (`self.local_cells`) used throughout search.

### Heuristic Function

`heuristic_cost(state)` is an admissible-style estimate used to guide A\*:
- Returns `0` if the state already satisfies the goal test (`can_exit`).
- Otherwise, estimates:
  - **`slide_est`** — Manhattan distance from the Pawn's cell to cell 0 (row/col distance), as a lower bound on the walking/sliding needed to approach the exit.
  - **`nearest`** — Manhattan distance from the Pawn's current cell to the nearest hole-bearing tile, since the Pawn must be resting on a hole tile before any further slide can happen.
  - A small correction term `pawn_adj` (1 if the Pawn isn't already on a hole tile, else 0) is added.
- Final heuristic = `slide_est + pawn_adj`.

### Search Algorithm

**A\*** search (`solve`), implemented with a priority queue (`heapq`):
- Priority key: `(f = g + h, g, state)`.
- `cost_map` tracks the best known cost `g` to reach each visited state (states are hashable via tile layout + Pawn position + floor).
- On popping a state, if `can_exit` succeeds, returns `cost + extra_walk_distance` as the optimal total cost.
- Otherwise expands successors via `expand_state`, relaxing costs as usual.

---

## 3. Code Structure (`24AI10030_templetrapsolver.py`)

| Component | Purpose |
|-----------|---------|
| `CellType` | Data class holding a tile's top/ground openings, hole flag, stairs flag |
| `CELL_DEFS` | Base (unrotated) definitions for tiles A–H |
| `ADJ_MAP` | Grid adjacency: for each cell, its neighbors and the connecting side |
| `PuzzleState` | Immutable-ish state: board layout + Pawn location + Pawn floor |
| `TrapSolver` | Core solver: rotation handling, reachability BFS, goal test, successor generation, heuristic, A\* search |
| `test_cases` | 10 sample puzzle instances (board, rotation config, Pawn position, Pawn floor) with solver invoked and optimal cost printed |

---

## 4. Running the Solver

Requires Python 3.8+ (standard library only — no external dependencies).

```bash
python 24AI10030_templetrapsolver.py
```

This runs all bundled test cases and prints:
```
Test 1: Optimal Cost = <cost>
Test 2: Optimal Cost = <cost>
...
```

### Using the solver programmatically

```python
from templetrapsolver import PuzzleState, TrapSolver

board = ['C', 'D', 'G', 'B', ' ', 'H', 'A', 'E', 'F']
rotations = [0, 0, 2, 3, 0, 1, 0, 0, 2]   # per-cell rotation of initial tile
pawn_pos = 8
pawn_floor = 'ground'

state = PuzzleState(board, pawn_pos, pawn_floor)
solver = TrapSolver(state, rotations)
print(solver.solve())   # -> optimal cost, or None if unsolvable
```

---

## 5. Assignment Requirements Checklist

- [x] **State Space** — board layout + Pawn cell + Pawn floor (`PuzzleState`)
- [x] **Action Space** — Pawn walk/relocate to reachable hole tiles, and tile slides subject to the Lock Rule (`expand_state`)
- [x] **Heuristic function** — Manhattan-distance-based estimate to the exit and nearest hole tile (`heuristic_cost`)
- [x] **Search algorithm** — A\* search over the state graph (`solve`)
- [x] **Runnable code with test cases** — `test_cases` list drives the solver and prints results
