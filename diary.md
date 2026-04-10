# Week 26, 27 & 28 (Beginning 16/03/2026)
- Concluded experiments for informed, uninformed and adversarial searches.
- Final code refinements:
    - Enemies in Minimax and Alphabeta chase the player directly and modification to bfs distance maps help with replanning if an enemy blocks the path to an objective. Modifcation to objective collection allows the objectives to be collected without having to stop for a turn.
    - Improved remove_walls functon to target removal of walls which would create more cycles.
    - Changed adversarial searches to use perfect information (from previously incorrect lineof-sight implementations)
    - Slight refactoring (e.g. removal of dead code).
- Wrote professional issues report.
- Produced project video.
- Updated UML diagram.
- Included the unit tests in the codebase.
- Refined the UI:
    - Simulation parameters can be configured without changing code (e.g. number of enemies, collectibles, search algorithm, seed)
    - Selection from presets (e.g. objective in four corners
    - Created an overlay at the bottom while the simulation is running (displaying turn number, objectives collected etc.) 
    - Created are results screen at the end, displaying stats (e.g. how many turns survived).  


# Week 25 (Beginning 09/03/2026)
- Completed fourth final deliverable:
    - Updated minimax to use BFS for distance of enemies as manhattan caused overestimation (since it doesn't take walls into account).
    - Takes visible enemies into account (LOS is applied once at the root and inside the tree all known enemies persist for the full search depth. 
    - Restructured minimax state to run as its own search (no state switching), now runs as a search algorithm like DFS etc.. 
    - Removed target caching as it was redundant.

- Completed fifth final deliverable:
 - Added AlphaBetaState, inherits from minimax state and prunes branches which cannot affect the final decision.   

- Completed sixth/last final deliverable:
    - Added expectimaxState.

- Restructured files, moved all states into their own file.


# Week 22, 23, & 24 (Beginning 16/02/2026)
- Worked on fourth final deliverable (Adversarial Minimax search):
    - Changed the way the simulation was run from concurrent (each agent moving at its own pace) to turn-based (player -> agent1 -> agent 2 -> player -> ...). 
    - Removed animation pacing from each agent and replaced it with delta time for each scene. 
        - Using delta time means that there is only one synchronished clock which is not dependant on frame rate/animation times, leading to improved system stability and more accurate search results.
    - More agents = lower turn frequency, which gives the visual appearance of the game running on lower FPS. 
        - Solved by scaling delay time between each frame with number of agents.
    - Instead of using each turn to expand nodes for search,  changed system implementation to execute an entire (complete) search in a single turn, meaning search times are no longer skewed by animation timing (and the player agent does not sit still as enemies approach).

    - Added the MinimaxState to model the adversarial decision making. Although functional, some factors were limiting it; some being: aimless enemy movement (although the algorithm plans assumes the best enemy moves), small detection radius vs line-of-sight, no consequence for being caught. Solved by adding:
        - Updated WanderState. Instead of random aimless movement, create a small path, follow, idle, repeat.

        - Adapted perceive in player agent to use line-of-sight to look for enemy agents, being able to see a number of cells forward in four cardinal directions. This means the agent no longer sees enemies through walls.
        - Added 'kill' functionality to end the game if the player is caught by an enemy (via collision).

- Updated WanderState, instead of random aimless movement, create a small path, follow, idle, repeat.



# Week 21 (Beginning 09/02/2026)
- Worked on third final deliverable (Reflex agent vs opponents:
    - Created two child classes of Agent: "Player" and "Enemy".
    - Created a state called 'WanderState' to implement some basic movement for the enemy agents:
        - First version chooses a random neighbouring cell to move to, though it is often that the cell it just came from is picked. 

    - Evolved the player agent to become a _reflex agent_, the agent now uses perceive -> decide -> execute and switches between states rather than _just_ searching.
    - Create a state called 'AvoidState' to move the player agent a cell away from an enemy agent to a safe position:
        - Problematic if the enemy agent is blocking a one-way path with an objective. 
        - Could be improved by using line-of-sight rather than a danger radius.
- Created a function to randomly place the agents in the maze.

# Week 20 (Beginning 02/02/2026)
- Completed first final deliverable (A* search with two heuristics):

    - Completed base A* algorithm (zero heuristic).
    - Completed the first heuristic, Manhattan.
    - Completed the second heuristic, BFS distance map.
    - Created a model where there is a collectible in all four corners of the maze.
- Created and finished second final deliverable (Greedy search):
    - Created a model where there is a collectible in every cell of the maze.
- Moved utility functions to a separate file.

# Week 19 (Beginning 26/01/2026)
- Fourth meeting with supervisor.
- Made changes throughout the codebase in order to support multi-objective searches.
    - Before, the simulator manually passed one collectible and checked whether it was collected.
    - Now the SearchState owns the list of collectibles.
    - Removed logic leakage for collectibles from main.py.
    - Only one objective can occupy a cell now.

- A problem encountered was when after collecting one objective, the agent continued to search from its original position instead of starting a search from its new position, which lead to an issue where the agent teleported to where the search reached (when it was effectively paused) when it finds a path to another collectible. 
    - Resolved by resetting the data structures to be empty after each search.

- Now Each search run finds exactly one collectible — the first one the algorithm reaches, now the algorithms are not aware of the objective's location in advance.

- Started working on the first heuristic for the A* algorithm.

# Week 18 (Beginning 19/01/2026)
- Created an experiment branch to conduct experiments e.g. between searches.

- One problem with experiments was the speed at which they would be run (as animating each run would spend more time executing and require more resources), this was solved by removing the GUI entirely.
- Wrote code to save results of runs for graphing.
- Added methods to support multi-collectible (objective) searches.


# Week 12 (Beginning 08/12/2025)
- Changed the DFSState to be a search rather than a traversal to make it consistent with the other graph searches.

- Problem with primitive obsession and tight coupling regarding cells. 
    - Solved by moving all cell attributes into their own class 'cell' and refactored all functions which use it.
- Moved 'get_neighbours' and 'has_reached' function into search state as other agent states may not need them.
- It was hard to discern individual path cells, added a small outline/stroke between free cells (for visual clarity). 

# Week 11 (Beginning 01/12/2025)
- Third meeting with supervisor.
- Changed BFS, originally planned for it to work spontaneously (the agent moves as it computes a path, no sitting). BFS now computes the shortest path _prior_ to movement.

- Completed third early deliverable (Uniform-cost search):
    - The problem with the 'perfect mazes' (mazes with no loops) was that since there were no rejoining branches, there would be only one solution to reach each collectible. 
        Because there were no alternative paths, each search would effectively result in the same paths. In UCS this would become a 
        problem because there wouldn't be any strategic movement arising from cost decisons as no alternative paths exist. 

        Since there were no loops, this would also affect multi-agent scenarios later on because behaviour is restricted by the maze (e.g. player agent attempting to avoid opponents (strategic avoidance) would be almost impossible since there are no alternative routes or loops to detour).
        - Solved the problem by creating a function to randomly remove walls to create more branches and loops in the maze.
    - Chose to use cells with different costs to implement UCS planning, e.g. some cells are 'slower' and have a higher cost:
        - Randomly assign different costs to free/path cells: slow, and very slow.
    - Added functionality to visualise the agents planning the path (shade the visited cells and the final path).     

# Week 10 (Beginning 24/11/2025)
- Finished DFS for second early deliverable.
- Refactored Agent to use states (state design pattern) for each type of search
- Wrote code for the BFS search, needed to consider how to implement it:


    - Should the agent discover multiple paths at once (i.e. move down multiple branches)? - For now I've chosen that it can only discover one path. 
    - Should the agent compute the path before moving, or should it discover the path as it navigates? - For now I've chosen the latter.
    - Should the agent's vision be dependant on orientation (e.g. can only see the wall in front of it)? - For now, I've left the agent operating without orientation.
- Although working, the BFS currently searches the maze like a DFS search.

# Week 9 (Beginning 17/11/2025)
- Continued working on second early deliverable:
    - Fixing problem where the agent was passing through walls and appeared to be following a different maze structure to the one drawn.
    - The error stemmed from the fact my code was drawing the maze every frame, this was fixed by moving it to the init so the maze is pre-rendered (and a small bug in the draw function)

# Week 7 & 8 (Beginning 03/11/2025)
- Working on second early deliverable (implementing single agent and simple navigation using DFS/BFS):
    - Wrote class and functionality for an agent.
    - Wrote class and functionality for a collectible.
    - Wrote functionality to implement a DFS search to a collectible.

# Week 6 (Beginning 27/10/2025)
- Second meeting with supervisor.
- Finished first early deliverable:
    - Added scenes to navigate between the menu and the maze itself.
    - Refactored the code to use OOP approach and added type hints.

# Week 5 (Beginning 20/10/2025)
- Continued writing code for first early deliverable:
    - Wrote a function to (procedurally) generate a maze using Depth-First-Search (DFS).

        - Was initially going to use a set of three predefined mazes (small, medium, and large)
        - Discovered that procedurally generated mazes (with the addition of seeds) would allow for much more varied results in my experiments.
    - Wrote a function to draw the generated maze in Pygame.
    - Refactored all maze functionality into an OOP approach.
    - Created three buttons which can generate mazes of different sizes (small, medium, large)
        - One **problem** was clicking a button (even for a split-second) continuously drew mazes on-top of each other until the button is let go of. 
        - Another **problem** was managing the scope/accessibility of the maze grid.

# Week 4 (Beginning 13/10/2025)
- Wrote code for first early deliverable (simple GUI for the maze environment).
    - Worked on function to create a simple maze.
- Researched which algorithms would work best with generation for mazes.

# Week 3 (Beginning 06/10/2025)
- Completed the project plan.
- Continued reading material about AI, agents, and algorithms.
- Researched technologies to use in the project, 

# Week 2 (Beginning 29/09/2025)
- Initial meeting with my supervisor, had a discussion about the project, expectations, requirements and asked questions.
- Started reading material about AI & algorithms to gain further insight into fundamental knowledge. 
- Began the project plan.