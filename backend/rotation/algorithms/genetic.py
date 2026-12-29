"""Constrained genetic search benchmarked against exhaustive heap ranking."""

import random
from statistics import mean

SEED = 314
POPULATION = 40
GENERATIONS = 50
MUTATION = .15
CROSSOVER = .8
TOURNAMENT = 3
ELITES = 2


def refine(scores, ranked):
    """Evolve slot-ordered chromosomes with the same objective and feasible set as BFS."""
    parameters = {"seed": SEED, "population": POPULATION, "generations": GENERATIONS,
                  "crossover_probability": CROSSOVER, "mutation_probability": MUTATION,
                  "tournament_size": TOURNAMENT, "elites": ELITES}
    trace = {"parameters": parameters, "feasible_count": len(scores), "curve": [],
             "explanation": "Elites and feasible crossover/mutation evolve a population. The exhaustive heap is the benchmark."}
    if not scores:
        return {**trace, "status": "unavailable", "reason": "no_scored_candidates"}
    rng = random.Random(SEED)
    genomes = sorted(scores)
    size = min(POPULATION, len(genomes))
    top = [tuple(row["crops"]) for row in ranked[:min(8, size)]]
    pool = sorted(set(genomes) - set(top))
    population = top + rng.sample(pool, size - len(top))
    alternatives = [sorted({item[index] for item in genomes}) for index in range(len(genomes[0]))]

    def order(items):
        return sorted(items, key=lambda item: (-scores[item], item))

    def tournament():
        return order(rng.sample(population, min(TOURNAMENT, len(population))))[0]

    rejected = crossover_events = mutation_events = 0
    for generation in range(GENERATIONS + 1 if size > 1 else 1):
        population = order(population)
        trace["curve"].append({"generation": generation, "best": scores[population[0]],
                               "mean": mean(scores[item] for item in population),
                               "distinct": len(set(population))})
        if generation == GENERATIONS or size == 1:
            break
        offspring = population[:ELITES]
        while len(offspring) < size:
            first, second = tournament(), tournament()
            child = first
            if len(child) > 1 and rng.random() < CROSSOVER:
                split = rng.randrange(1, len(child))
                child = first[:split] + second[split:]
                crossover_events += 1
            if rng.random() < MUTATION:
                index = rng.randrange(len(child))
                child = child[:index] + (rng.choice(alternatives[index]),) + child[index + 1:]
                mutation_events += 1
            if child not in scores:
                rejected += 1
                child = first
            offspring.append(child)
        population = offspring
    best = population[0]
    exact = float(ranked[0]["score"])
    return {**trace, "status": "degenerate" if size == 1 else "ready", "effective_population": size,
            "winner": {"crops": best, "score": scores[best]}, "exhaustive_best": exact,
            "gap_to_exhaustive": max(0., exact - scores[best]), "rejected_offspring": rejected,
            "crossover_events": crossover_events, "mutation_events": mutation_events}
