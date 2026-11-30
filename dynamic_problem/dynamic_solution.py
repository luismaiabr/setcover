"""
Set Cover guloso — experimento de escalabilidade (|U| = 10..1000, |F| = 10 fixo).

Para cada tamanho n do universo, gera REPS instâncias aleatórias e, em cada uma:
  1. executa o guloso instrumentado, contando operações elementares por componente;
  2. calcula o ótimo exato (bitmask sobre as 2^|F| subfamílias) para medir a
     qualidade do guloso;
  3. conta os subconjuntos indispensáveis (que possuem elemento exclusivo) —
     um limite inferior para qualquer cobertura;
  4. mede (em fase separada, com n em ordem aleatória) o tempo real do guloso
     sem instrumentação, para validar o modelo de custo.

Saídas (em dynamic_problem/):
  * results.json  — parâmetros, resumo estatístico e agregados por n;
  * figures/*.png — gerados por dynamic_plots.py (chamado ao final).

Uso:
    python dynamic_problem/dynamic_solution.py
"""

from __future__ import annotations

import gc
import json
import os
import random
import statistics
import sys
import time

import numpy as np

# --- Parâmetros do experimento ----------------------------------------------
MIN_U, MAX_U = 10, 1000
NUM_SUBSETS = 10        # m = |F|
SUBSET_PROB = 0.35      # fração de U amostrada a mais por subconjunto
REPS = 10               # instâncias por tamanho n
SEED = 42
TIMING_REPS = 3         # instâncias por n usadas na medição de tempo
TIMING_ROUNDS = 5       # rodadas, cada uma em ordem aleatória de n; vale o menor tempo


# ---------------------------------------------------------------------------
# Geração de instâncias
# ---------------------------------------------------------------------------

def generate_instance(
    universe_size: int,
    num_subsets: int = NUM_SUBSETS,
    subset_prob: float = SUBSET_PROB,
    rng: random.Random | None = None,
) -> tuple[set[int], dict[str, set[int]]]:
    """
    Gera U = {1, ..., n} e uma família F com `num_subsets` subconjuntos cuja
    união é U:
      1. Garantia de viabilidade: cada u ∈ U é sorteado para um S_i uniforme.
      2. Sobreposição: cada S_i recebe ainda uma amostra (sem reposição) de
         k = max(1, ⌊subset_prob · n⌋) elementos de U.
    """
    rng = rng or random.Random()
    universe = set(range(1, universe_size + 1))
    names = [f"S{i}" for i in range(1, num_subsets + 1)]
    subsets: dict[str, set[int]] = {name: set() for name in names}

    for u, name in zip(range(1, universe_size + 1), rng.choices(names, k=universe_size)):
        subsets[name].add(u)

    k = max(1, int(universe_size * subset_prob))
    population = range(1, universe_size + 1)
    for name in names:
        subsets[name].update(rng.sample(population, k=min(k, universe_size)))

    return universe, subsets


# ---------------------------------------------------------------------------
# Algoritmos
# ---------------------------------------------------------------------------

def greedy_set_cover(universe: set[int], subsets: dict[str, set[int]]) -> list[str]:
    """Guloso sem instrumentação (o mesmo de static_solution.py) — usado na medição de tempo."""
    uncovered = set(universe)
    chosen: list[str] = []
    while uncovered:
        best = max(subsets, key=lambda name: len(subsets[name] & uncovered))
        newly_covered = subsets[best] & uncovered
        if not newly_covered:
            raise ValueError("Impossível cobrir o universo U com a família F fornecida.")
        chosen.append(best)
        uncovered -= newly_covered
    return chosen


def greedy_set_cover_with_cost(
    universe: set[int],
    subsets: dict[str, set[int]],
) -> tuple[list[str], dict[str, int], int]:
    """
    Guloso instrumentado. Modelo de custo (operações elementares):
      * copy          — cópia inicial `uncovered = set(U)`: n operações;
      * intersections — cada `S & uncovered` percorre o menor dos dois conjuntos
                        (CPython): min(|S|, |uncovered|) consultas de hash;
      * comparisons   — 1 comparação com o melhor candidato por subconjunto avaliado;
      * removals      — `uncovered -= novos`: |novos| remoções. Como cada elemento
                        sai de `uncovered` exatamente uma vez, totaliza n.

    Retorna (escolhidos, custos por componente, avaliações de subconjuntos).
    """
    uncovered = set(universe)
    cost = {"copy": len(universe), "intersections": 0, "comparisons": 0, "removals": 0}
    subset_evals = 0
    chosen: list[str] = []

    while uncovered:
        best_name = ""
        best_newly_covered: set[int] = set()
        for name, s in subsets.items():
            subset_evals += 1
            cost["intersections"] += min(len(s), len(uncovered))
            cost["comparisons"] += 1
            candidate = s & uncovered
            if len(candidate) > len(best_newly_covered):  # empate: mantém o primeiro
                best_name, best_newly_covered = name, candidate

        if not best_newly_covered:
            raise ValueError("Impossível cobrir o universo U com a família F fornecida.")

        chosen.append(best_name)
        cost["removals"] += len(best_newly_covered)
        uncovered -= best_newly_covered

    return chosen, cost, subset_evals


def to_bitmasks(subsets: dict[str, set[int]]) -> list[int]:
    """Representa cada subconjunto como um inteiro: bit (u-1) ligado ⇔ u ∈ S."""
    masks = []
    for s in subsets.values():
        bits = bytearray((max(s) + 8) // 8)
        for u in s:
            bits[(u - 1) >> 3] |= 1 << ((u - 1) & 7)
        masks.append(int.from_bytes(bits, "little"))
    return masks


def exact_cover_size(masks: list[int], full: int) -> int:
    """
    Tamanho da cobertura ótima por enumeração das 2^m subfamílias com
    programação dinâmica sobre bitmasks: union[A] = union[A sem o menor bit] | S_bit.
    Custo O(2^m) operações OR sobre inteiros de n bits — viável para m = 10.
    """
    m = len(masks)
    union = [0] * (1 << m)
    best = m
    for family in range(1, 1 << m):
        low = family & -family
        union[family] = union[family ^ low] | masks[low.bit_length() - 1]
        if union[family] == full:
            best = min(best, family.bit_count())
    return best


def count_indispensable(masks: list[int]) -> int:
    """Nº de subconjuntos com algum elemento exclusivo (presentes em toda cobertura)."""
    m = len(masks)
    prefix, suffix = [0] * (m + 1), [0] * (m + 1)
    for i in range(m):
        prefix[i + 1] = prefix[i] | masks[i]
        suffix[m - 1 - i] = suffix[m - i] | masks[m - 1 - i]
    return sum(1 for i in range(m) if masks[i] & ~(prefix[i] | suffix[i + 1]))


def instance_rng(n: int, rep: int) -> random.Random:
    """Semente determinística por instância (n, rep): permite regenerá-la em qualquer ordem."""
    return random.Random(f"{SEED}-{n}-{rep}")


def measure_runtime() -> dict[int, float]:
    """
    Tempo real do guloso (sem instrumentação), em µs, por tamanho n.

    Para que oscilações da máquina (frequência da CPU, outros processos) não se
    confundam com o efeito de n, cada rodada percorre as instâncias em ORDEM
    ALEATÓRIA; o tempo de cada instância é o mínimo entre as rodadas, e o de
    cada n é a mediana entre as suas instâncias.
    """
    keys = [(n, rep) for n in range(MIN_U, MAX_U + 1) for rep in range(TIMING_REPS)]
    best = {key: float("inf") for key in keys}
    order_rng = random.Random(SEED)
    gc.disable()
    try:
        for rnd in range(1, TIMING_ROUNDS + 1):
            order_rng.shuffle(keys)
            for n, rep in keys:
                universe, subsets = generate_instance(n, rng=instance_rng(n, rep))
                t0 = time.perf_counter_ns()
                greedy_set_cover(universe, subsets)
                best[(n, rep)] = min(best[(n, rep)], time.perf_counter_ns() - t0)
            print(f"   … rodada de tempo {rnd}/{TIMING_ROUNDS} concluída", flush=True)
    finally:
        gc.enable()
    return {
        n: statistics.median(best[(n, rep)] for rep in range(TIMING_REPS)) / 1000.0
        for n in range(MIN_U, MAX_U + 1)
    }


# ---------------------------------------------------------------------------
# Experimento
# ---------------------------------------------------------------------------

def run_experiment() -> list[dict]:
    rows: list[dict] = []

    for n in range(MIN_U, MAX_U + 1):
        full = (1 << n) - 1
        ops, comps, evals, greedy, optimal, indisp = [], [], [], [], [], []

        for rep in range(REPS):
            universe, subsets = generate_instance(n, rng=instance_rng(n, rep))
            chosen, cost, n_evals = greedy_set_cover_with_cost(universe, subsets)
            assert cost["removals"] == n and set().union(*(subsets[c] for c in chosen)) == universe
            assert chosen == greedy_set_cover(universe, subsets)

            masks = to_bitmasks(subsets)
            ops.append(sum(cost.values()))
            comps.append(cost)
            evals.append(n_evals)
            greedy.append(len(chosen))
            optimal.append(exact_cover_size(masks, full))
            indisp.append(count_indispensable(masks))

        rows.append(
            {
                "universe_size": n,
                "element_ops": {
                    "mean": statistics.fmean(ops),
                    "std": statistics.pstdev(ops),
                    "min": min(ops),
                    "max": max(ops),
                },
                "ops_components_mean": {
                    key: statistics.fmean(c[key] for c in comps) for key in comps[0]
                },
                "subset_evals_mean": statistics.fmean(evals),
                "greedy_cover": {
                    "mean": statistics.fmean(greedy),
                    "min": min(greedy),
                    "max": max(greedy),
                },
                "optimal_cover_mean": statistics.fmean(optimal),
                "indispensable_mean": statistics.fmean(indisp),
                "greedy_suboptimal": sum(g > o for g, o in zip(greedy, optimal)),
                "max_ratio": max(g / o for g, o in zip(greedy, optimal)),
            }
        )

        if n % 100 == 0:
            print(f"   … n = {n:>4} concluído", flush=True)

    runtime = measure_runtime()
    for row in rows:
        row["time_us_median"] = runtime[row["universe_size"]]
    return rows


def linear_fit(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    slope, intercept = np.polyfit(x, y, 1)
    pred = slope * x + intercept
    r2 = 1.0 - np.sum((y - pred) ** 2) / np.sum((y - np.mean(y)) ** 2)
    return float(slope), float(intercept), float(r2)


def build_summary(rows: list[dict]) -> dict:
    n = np.array([r["universe_size"] for r in rows], dtype=float)
    ops = np.array([r["element_ops"]["mean"] for r in rows])
    t = np.array([r["time_us_median"] for r in rows])
    slope, intercept, r2 = linear_fit(n, ops)
    t_slope, t_intercept, t_r2 = linear_fit(n, t)
    total = REPS * len(rows)
    suboptimal = sum(r["greedy_suboptimal"] for r in rows)

    return {
        "ops_linear_fit": {"slope": round(slope, 4), "intercept": round(intercept, 4), "r_squared": round(r2, 6)},
        "ops_per_element_at_max_u": round(float(ops[-1] / n[-1]), 4),
        "time_linear_fit_us": {"slope": round(t_slope, 5), "intercept": round(t_intercept, 4), "r_squared": round(t_r2, 6)},
        "pearson_time_vs_ops": round(float(np.corrcoef(ops, t)[0, 1]), 6),
        "total_instances": total,
        "greedy_suboptimal_instances": suboptimal,
        "greedy_optimal_rate": round(1 - suboptimal / total, 6),
        "max_ratio_greedy_over_optimal": round(max(r["max_ratio"] for r in rows), 4),
        "avg_greedy_cover": round(float(np.mean([r["greedy_cover"]["mean"] for r in rows])), 4),
        "avg_optimal_cover": round(float(np.mean([r["optimal_cover_mean"] for r in rows])), 4),
    }


def print_summary(rows: list[dict], summary: dict) -> None:
    line = "─" * 92
    print(f"\n╭{line}╮")
    print(f"│{f'EXPERIMENTO DINÂMICO — SET COVER GULOSO (|U| = {MIN_U}..{MAX_U}, |F| = {NUM_SUBSETS}, {REPS} rep./n)':^92}│")
    print(f"╰{line}╯")

    print("\n1. AMOSTRA (médias sobre as repetições de cada n):")
    header = f"   {'n':>5} │ {'|C| guloso':>10} │ {'|C*| ótimo':>10} │ {'indisp.':>7} │ {'aval. F':>7} │ {'operações':>10} │ {'ops/n':>6} │ {'tempo (µs)':>10}"
    print(header)
    print("   " + "─" * (len(header) - 3))
    for target in (10, 50, 100, 250, 500, 750, 1000):
        r = rows[target - MIN_U]
        print(
            f"   {r['universe_size']:>5} │ {r['greedy_cover']['mean']:>10.1f} │ {r['optimal_cover_mean']:>10.1f} │ "
            f"{r['indispensable_mean']:>7.1f} │ {r['subset_evals_mean']:>7.0f} │ {r['element_ops']['mean']:>10,.0f} │ "
            f"{r['element_ops']['mean'] / r['universe_size']:>6.2f} │ {r['time_us_median']:>10.1f}"
        )

    fit = summary["ops_linear_fit"]
    print("\n2. ESCALABILIDADE:")
    print(f"   • Custo(n) ≈ {fit['slope']:.2f}·n {fit['intercept']:+.1f}   (R² = {fit['r_squared']:.4f})")
    print(f"   • Correlação tempo real × operações: r = {summary['pearson_time_vs_ops']:.4f}")
    print("\n3. QUALIDADE DO GULOSO (vs. ótimo exato):")
    print(
        f"   • Ótimo em {summary['greedy_optimal_rate']:.1%} das {summary['total_instances']:,} instâncias; "
        f"pior razão |C|/|C*| = {summary['max_ratio_greedy_over_optimal']:.3f}"
    )


def rounded(obj, digits: int = 4):
    if isinstance(obj, float):
        return round(obj, digits)
    if isinstance(obj, dict):
        return {k: rounded(v, digits) for k, v in obj.items()}
    if isinstance(obj, list):
        return [rounded(v, digits) for v in obj]
    return obj


def save_results_json(rows: list[dict], summary: dict, path: str) -> None:
    rows = rounded(rows)
    payload = {
        "experiment": {
            "min_u": MIN_U,
            "max_u": MAX_U,
            "num_subsets": NUM_SUBSETS,
            "subset_prob": SUBSET_PROB,
            "reps_per_size": REPS,
            "seed": SEED,
            "timing": (
                f"guloso sem instrumentação; {TIMING_REPS} instâncias por n; {TIMING_ROUNDS} rodadas em ordem "
                "aleatória de n; mínimo entre rodadas, mediana entre instâncias"
            ),
        },
        "summary": summary,
        "results": rows,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1, ensure_ascii=False)
    print(f"\n[✔] Resultados salvos em: {path}")


def main() -> None:
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_json = os.path.join(script_dir, "results.json")

    print(f"Executando {REPS * (MAX_U - MIN_U + 1):,} instâncias…")
    rows = run_experiment()
    summary = build_summary(rows)
    print_summary(rows, summary)
    save_results_json(rows, summary, output_json)

    import dynamic_plots  # gera as figuras a partir do JSON salvo

    dynamic_plots.main(output_json)


if __name__ == "__main__":
    main()
