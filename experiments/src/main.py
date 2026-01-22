import pygame, sys
from maze import Maze
from agent import Agent, BFSState, UCSState, DFSState
from collectible import Collectible
import tracemalloc

pygame.init()
pygame.display.set_mode((1, 1))  # dummy surface, no rendering


def run_experiment(search_cls, seed=42):

    maze = Maze(screen=None, rows=30, cols=30, cell_size=15, seed=seed)

    maze.generate(1, 1)
    maze.remove_walls(10)
    maze.add_cell_costs(slow_cells=30, v_slow_cells=15)

    agent = Agent(maze, start=(1, 1))
    agent.step_delay = 0
    agent.set_state(search_cls(agent))

    goal = Collectible(maze)

    tracemalloc.start()

    # Run search
    while not agent.state.finished:
        agent.state.run(goal)

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "algorithm": search_cls.__name__,
        "path_length": len(agent.state.path),
        "total_cost": agent.state.total_cost,
        "visited": agent.state.num_visited,
        "time (s)": agent.state.elapsed,
        "max memory allocated (kb)": peak / 1024,
        "max_frontier": agent.state.max_front_size,
    }


def compute_averages(results: list[dict]) -> dict:
    n = len(results)
    if n == 0:
        return {}

    averages = {}

    for key in results[0]:
        if key == "algorithm":
            averages[key] = results[0][key]
        else:
            averages[key] = float("%.4g" % (sum(float(r[key]) for r in results) / n))

    return averages


def run_trials(search_cls, trials=10):
    results = []
    for seed in range(trials):
        results.append(run_experiment(search_cls, seed))
    return results


def main():
    # for algo in (BFSState, UCSState):
    #     #results = run_experiment(algo)
    #     results = run_trials(algo)
    #     print(results)

    dfs_results = run_trials(DFSState, trials=300)
    dfs_avg = compute_averages(dfs_results)

    bfs_results = run_trials(BFSState, trials=300)
    bfs_avg = compute_averages(bfs_results)

    ucs_results = run_trials(UCSState, trials=300)
    ucs_avg = compute_averages(ucs_results)

    print(dfs_avg)
    print(bfs_avg)
    print(ucs_avg)


if __name__ == "__main__":
    main()
