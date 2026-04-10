# Final Year Project: Single-Agent and Multi-Agent Search in Maze Games

This project implements a 2D maze simulation in which a player AI agent navigates a grid environment, collecting objectives while avoiding enemy agents. The player can be controlled by a range of search algorithms (DFS, BFS, UCS, A*, Greedy) and adversarial search algorithms (Minimax, Alpha-Beta Pruning, Expectimax). All configuration is done through an in-application menu, so no source code editing is required.

## Requirements

- Python 3.13
- Pygame
- pytest (for running tests)

## Installation

```bash
pip install pygame pytest
```

## Directory structure

```
product/
    src/
        main.py             Entry point. Contains the GUI (Menu, Simulator,
                            ResultScreen), scene management, and the HUD overlay.
        agent.py            Agent base class, Player and Enemy subclasses,
                            the State and SearchState abstract classes,
                            and the Percept dataclass.
        states.py           All concrete state classes: search algorithms
                            (DFSState, BFSState, UCSState, AStarState,
                            GreedyState), adversarial algorithms (MinimaxState,
                            AlphaBetaState, ExpectimaxState), and behaviour
                            states (IdleState, WanderState, ChaseState,
                            AvoidState).
        maze.py             Cell dataclass, Maze class (generation, wall
                            removal, cell costs, drawing), and the
                            random_free_cell function.
        collectible.py      Collectible/objective class (placement and drawing).
        util.py             Utility functions: get_neighbours, line_of_sight,
                            bfs_distance_map.
    tests/
        conftest.py         Shared test fixtures and the maze_from_layout
                            helper for building deterministic test mazes.
        test_util.py        Tests for get_neighbours, line_of_sight, and
                            bfs_distance_map.
        test_maze.py        Tests for maze generation, wall removal, cell
                            costs, and random_free_cell.
        test_search.py      Tests for DFS, BFS, UCS, A*, and Greedy search
                            correctness.
        test_minimax.py     Tests for the MinimaxState evaluation function,
                            minimax decision-making, and Alpha-Beta.
        test_game_mechanics.py
                            Tests for collision detection, collectible
                            collection, Agent.move(), ChaseState, and
                            WanderState.
    pyproject.toml          Project configuration which sets src/ as the Python
                            path for pytest.
```

## How to run

From the `product/src/` directory:

```bash
python main.py
```

This opens the simulation window on the menu screen. All configuration is done through the menu interface.

<img src= "https://gitlab.cim.rhul.ac.uk/zlac205/PROJECT/-/raw/main/documents/screenshots/Menu.png?ref_type=heads" alt="Menu">

## How to run the unit tests

From the `product/` directory:

```bash
python -m pytest tests/ -v
```

This runs all tests (utility functions, maze generation, search algorithms, adversarial search, and game mechanics).

## Using the menu

The menu is divided into the following sections, from top to bottom:

### Maze Size

Three buttons select the maze dimensions. Each generates a maze using recursive DFS with a number of walls removed to create loops:

| Button         | Grid Size | Cell Size (px) | Walls Removed |
|----------------|-----------|-----------------|---------------|
| Small 15x15    | 15 x 15   | 30              | 13            |
| Medium 25x25   | 25 x 25   | 25              | 15            |
| Large 35x35    | 35 x 35   | 20              | 20            |

### Algorithm

Eight buttons select the player's search algorithm. The selected button is highlighted blue. The enemy behaviour is paired automatically:

| Algorithm   | Enemy Behaviour | Description                              |
|-------------|-----------------|------------------------------------------|
| DFS         | Wander          | Depth-first search                       |
| BFS         | Wander          | Breadth-first search                     |
| UCS         | Wander          | Uniform-cost search                      |
| A*          | Wander          | A* search (heuristic selector appears)   |
| Greedy      | Wander          | Greedy best-first search (heuristic selector appears) |
| Minimax     | Chase           | Minimax adversarial search (depth 4)     |
| Alpha-Beta  | Chase           | Minimax with alpha-beta pruning (depth 4)|
| Expectimax  | Chase           | Minimax with chance nodes (depth 4)      |

When A* or Greedy is selected, a row of heuristic buttons appears: Manhattan, Weighted Manhattan, BFS map (default), and Zero. The Zero heuristic degrades A* to UCS behaviour.

### Simulation Parameters

- **Enemies** (0-10): the number of enemy agents. Set to 0 for pure pathfinding without adversaries.
- **Collectibles** (1+): the number of objectives when using the **random** layout preset.
- **Slow cells** (0-50): the number of cells with cost 5.
- **V. slow cells** (0-50): the number of cells with cost 15.
- **Seed**: enter a numeric seed for a reproducible maze,  leave blank for a random seed.

### Collectible Layout

There are three preset buttons control which determine where collectibles are placed (and how many):

- **Random**: distributes the number specified by the collectibles stepper at random free cells.
- **Corners**: places exactly 4 collectibles at the four corners of the maze.
- **All cells**: places a collectible on every free cell (except the player start and cells reserved for enemy spawning).

### Starting the Simulation

After configuring the settings, click one of the three maze size buttons to begin. During the simulation, a HUD bar at the bottom of the screen shows the algorithm name, enemy type, collectibles collected, turn count, and maze seed. Press **ESC** at any time to return to the menu.

<img src = "https://gitlab.cim.rhul.ac.uk/zlac205/PROJECT/-/raw/main/documents/screenshots/Medium%20maze%20example.png?ref_type=heads" alt="Simulation">

When the simulation ends (all objectives collected or player caught), a result screen displays the outcome, algorithm, collection count, turns survived, and seed. Press **SPACE** to return to the menu.

<img src = "https://gitlab.cim.rhul.ac.uk/zlac205/PROJECT/-/raw/main/documents/screenshots/Results.png?ref_type=heads" alt = "results">

## Deliverable Configurations

The following instructions describe how to reproduce each deliverable using the menu (early deliverable 1 is non-applicable).

### Early Deliverable 2: Basic Pathfinding (DFS)

1. Select **DFS** as the algorithm.
2. Set **Enemies** to **0**.
3. Set **Collectibles** to **1**.
4. Leave the layout as **Random**.
5. Click **Small 15x15**.
6. Repeat with medium and large

The player agent should navigate to the single collectible using depth-first search with no enemies present. 

### Early Deliverable 2 & 3: Uninformed Search Comparison (BFS, UCS)

1. Enter a **Seed** (e.g. **100**) so you can replay the same maze for each algorithm.
2. Set **Enemies** to **0**.
3. Set **Collectibles** to **1** with the **Random** layout.
4. Select **BFS**, then click **Small 15x15**. Note the path cost and turn count.
5. Return to menu. Select **UCS** and click **Small 15x15** again. Repeat for the medium and large.
6. Compare the path costs: UCS should find a cheaper path than BFS on mazes with varied cell costs.

### Final Deliverable 1 & 2: Informed Search (A*, Greedy)

1. Select **A*** as the algorithm. The heuristic selector will appear.
2. Choose **Manhattan** as the heuristic.
3. Set **Enemies** to **0**.
4. Use the **Corners** layout to place 4 collectibles at the maze corners.
5. Click **a maze size**.
6. Repeat with the **BFS map** heuristic and the **Zero** heuristic to compare node expansion counts and path costs.
7. Repeat with **Greedy** to observe how it finds paths quickly but not optimally.

### Final Deliverable 3: Reflex player vs opponents

1. Select any uninformed or informed algorithm (Choose a heuristic if applicable).
3. Set **Enemies** to **1**.
4. Use the **All cells** layout to collectibles in all cells.
5. Click **a maze size**.
6. Repeat and increment the number of enemies to compare how many cells it can visit.

### Final Deliverable 4 & 5: Adversarial Search (Minimax and Alpha-Beta)

1. Select **Minimax** as the algorithm. Enemies are automatically set to **Chase**.
2. Set **Enemies** to **1**.
3. Use the **Corners** layout.
4. Click **Small 15x15**. Observe the player planning evasive moves against actively pursuing enemies.
5. Return to menu and select **Alpha-Beta**. Enter the same seed and click the same maze size. The player should make the same moves as Minimax but with faster computation (fewer nodes expanded). Increment the number of enemies and repeat on medium and large.

### Final Deliverable 6 Adversarial Search: Expectimax

1. Select **Expectimax** as the algorithm. Enemies are automatically set to **Wander**.
2. Set **Enemies** to **1**.
3. Use the **Random** layout with **3** collectibles.
4. Click **Small 15x15**. The player uses expected-value reasoning against randomly moving enemies rather than worst-case planning.  Increment the number of enemies and repeat on medium and large.

## Deliverable Tags

The deliverables have been tagged in Git at the stage of their completion:

- **ed.1** = Early Deliverable 1
- **ed.2** = Early Deliverable 2 (old, ke)
- **ed.2.1** = Early Deliverable 2 (second version)
- **ed.3** = Early Deliverable 3
- **fd.1** = Final Deliverable 1
- **fd.2** = Final Deliverable 2
- **fd.3** = Final Deliverable 3
- **fd.4** = Final Deliverable 4
- **fd.5** = Final Deliverable 5
- **fd.6** = Final Deliverable 6
- **fd.1** = Final Deliverable 1
- **final-submission** = Configurable to run for _all_ deliverables 