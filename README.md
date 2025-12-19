# Final Year Project
This project was built using Python3.13 and Pygame
## Structure

In the directory `product/src/`, The source code split up into four files, these being:
- **agent.py** (contains the agent models and behaviours)
- **collectible.py** (contains the objective)
- **maze.py **(contains the maze itself)
- **main.py** (is the entry point to the program, establishes the maze, agents (and behaviours) and collectibles)

## How to run
The file that needs to be run is **main.py**, this is the entry point to the program.
This can be done by using the command `python main.py`

In **main.py**, in the **simulator** class is where the collectibles, agents and behaviours are set.


```
class Simulator(Scene):
    """Scene which contains the maze and runs the simulation (i.e. Agent's search)"""
    def __init__(
        ...
    ):
        ...
        self.collectible = Collectible(maze, pos=collectible_pos)
        self.agent = Agent(self.maze, start=(1, 1))
        self.agent.set_state(UCSState(self.agent))
        ...
    def run(self) -> None:
        ...
        
```

In this example, the line `self.agent.set_state(UCSState(self.agent))` sets the current search that the agent uses as **UCS**

The other states are:
**DFSState,
BFSState,
IdleState**


If one wanted to run the same maze with a different algorithm, for example DFS, they would change this line to:
`self.agent.set_state(DFSState(self.agent))`

## Deliverables

The deliverables have been tagged at the stage of their completion:
- **ed.1** = Early Deliverable 1
- **ed.2** = Early Deliverable 2
- **ed.2.1** = Early Deliverable 2 (second version)
- **ed.3** = Early Deliverable 3

