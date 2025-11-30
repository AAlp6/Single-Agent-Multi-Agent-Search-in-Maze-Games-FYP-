# Week 10 (Beginning 24/11/2025)
- Finished DFS for second early deliverable
- Refactored Agent to use states (state design pattern) for each type of search
- Wrote code for the BFS search, needed to consider how to implement it:
    - Should the agent discover multiple paths at once (i.e. move down multiple branches)? - For now I've chosen that it can only discover one path. 
    - Should the agent compute the path before moving, or should it discover the path as it navigates? - For now I've chosen the latter.
    - Should the agent's vision be dependant on orientation (e.g. can only see the wall in front of it)? - For now, I've left the agent operating without orientation.
- Although working, the BFS currently searches the maze like a DFS search.

# Week 9 (Beginning 17/11/2025)
- Finishing with second early deliverable:
    - Fixing problem where the agent was passing through walls and appeared to be following a different maze structure to the one drawn
    

# Week 8 (Beginning 10/11/2025)
- Continued working on second early deliverable:
    - Wrote class and functionality for an agent
    - Wrote class and functionality for a collectible
    - Wrote functionality to implement a DFS search to a collectible

# Week 7 (Beginning 03/11/2025)
- Wrote code for second early deliverable (implementing single agent and simple navigation)   

# Week 6 (Beginning 27/10/2025)
- Finished first early deliverable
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