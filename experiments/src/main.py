import pygame, sys
from maze import Maze
from agent import Agent, BFSState, UCSState, DFSState
from collectible import Collectible
import tracemalloc
import pandas as pd
import matplotlib.pyplot as plt

pygame.init()
pygame.display.set_mode((1, 1))  # dummy surface, no rendering


def run_experiment(search_cls, seed=300):

    maze = Maze(screen=None, rows=30, cols=30, cell_size=10, seed=seed)

    maze.generate(1, 1)
    maze.remove_walls(10)
    maze.add_cell_costs(slow_cells=10, v_slow_cells=15)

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
        "time": agent.state.elapsed,
        "memory_kb": peak / 1024,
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


def run_trials(search_cls, trials):
    results = []
    for seed in range(trials):
        results.append(run_experiment(search_cls, seed))
    return results


def results_to_dataframe(results: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(results)


def main():
    # for algo in (BFSState, UCSState):
    #     #results = run_experiment(algo)
    #     results = run_trials(algo)
    #     print(results)

    dfs_results = run_trials(DFSState, trials=300)
    bfs_results = run_trials(BFSState, trials=300)
    ucs_results = run_trials(UCSState, trials=300)

    dfs_df = results_to_dataframe(dfs_results)
    bfs_df = results_to_dataframe(bfs_results)
    ucs_df = results_to_dataframe(ucs_results)

    all_df = pd.concat([dfs_df, bfs_df, ucs_df])

    numeric_cols = ["path_length", "total_cost", "visited", "time", "memory_kb"]
    all_df[numeric_cols] = all_df[numeric_cols].apply(pd.to_numeric)

    # print(all_df.dtypes)
    
    summary = all_df.groupby("algorithm").agg(
        avg_path_length=("path_length", "mean"),
        avg_total_cost=("total_cost", "mean"),
        avg_visited=("visited", "mean"),
        avg_time=("time", "mean"),
        avg_memory_kb=("memory_kb", "mean"),
        avg_max_frontier=("max_frontier", "mean"),
        std_time=("time", "std"),
    )
    
    summary = summary.round({
    "avg_path_length": 1,
    "avg_total_cost": 1,
    "avg_visited": 1,
    "avg_time": 6,
    "std_time": 6,
    "avg_memory_kb": 2,
    "avg_max_frontier": 1
    })

    summary = summary.rename(columns={
        "avg_path_length": "Avg. Path Length",
        "avg_total_cost": "Avg. Path Cost",
        "avg_visited": "Avg. Visited Nodes",
        "avg_time": "Avg. Time (s)",
        "std_time": "Std. Time (s)",
        "avg_memory_kb": "Avg. Memory (KB)",
        "avg_max_frontier": "Avg. Max Frontier"

    })


    print(summary.round(5))


if __name__ == "__main__":
    main()
