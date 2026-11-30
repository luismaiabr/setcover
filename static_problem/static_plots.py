"""
Figuras ilustrativas das instâncias estáticas (matrizes de incidência S × U).

Gera em static_problem/figures/:
  * greedy_steps.png    — Exemplo 1: o guloso passo a passo e a cobertura final.
  * counterexample.png  — Exemplo 2: o guloso escolhe 3 conjuntos, o ótimo usa 2.

Uso:
    python static_problem/static_plots.py
"""

from __future__ import annotations

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch

from static_solution import (
    COUNTER_F,
    COUNTER_U,
    EXAMPLE_F,
    EXAMPLE_U,
    exact_set_cover,
    greedy_set_cover,
)

# --- Paleta e tipografia (mesmos tokens das figuras do problema dinâmico) ---
TEXT = "#191919"
TEXT_2 = "#666666"
TEXT_3 = "#a6a6a6"
BLUE = "#257de0"     # coberto neste passo / na cobertura
GAIN = "#9a9a9a"     # ainda descoberto: conta para o ganho
DONE = "#e3e3e3"     # já coberto: não conta para o ganho
EMPTY = "#f6f6f6"    # elemento fora do subconjunto

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "text.color": TEXT,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
    }
)

FIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")


def draw_matrix(
    ax,
    universe: set[int],
    subsets: dict[str, set[int]],
    cell_color,
    right_labels: dict[str, str],
    bold_rows: set[str],
    dim_columns: set[int],
    title: str,
    subtitle: str,
    right_header: str,
) -> None:
    """Desenha a matriz de incidência: linhas = subconjuntos, colunas = elementos."""
    elements = sorted(universe)
    names = list(subsets)
    n_rows, n_cols = len(names), len(elements)

    for r, name in enumerate(names):
        y = n_rows - 1 - r
        for c, u in enumerate(elements):
            color = cell_color(name, u) if u in subsets[name] else EMPTY
            ax.add_patch(
                FancyBboxPatch(
                    (c + 0.11, y + 0.11), 0.78, 0.78,
                    boxstyle="round,pad=0,rounding_size=0.12",
                    facecolor=color, edgecolor="none",
                )
            )
        weight = "bold" if name in bold_rows else "normal"
        color = TEXT if name in bold_rows else TEXT_2
        ax.text(-0.25, y + 0.5, name, ha="right", va="center", fontsize=12, fontweight=weight, color=color)
        ax.text(n_cols + 0.3, y + 0.5, right_labels.get(name, ""), ha="left", va="center",
                fontsize=11, fontweight=weight, color=color)

    for c, u in enumerate(elements):
        ax.text(c + 0.5, n_rows + 0.25, str(u), ha="center", va="bottom", fontsize=11,
                color=TEXT_3 if u in dim_columns else TEXT)
    ax.text(n_cols + 0.3, n_rows + 0.25, right_header, ha="left", va="bottom", fontsize=9.5, color=TEXT_2)
    ax.text(-0.25, n_rows + 0.25, "U →", ha="right", va="bottom", fontsize=9.5, color=TEXT_2)

    ax.text(0, n_rows + 1.55, title, ha="left", va="bottom", fontsize=13, fontweight="bold")
    ax.text(0, n_rows + 1.0, subtitle, ha="left", va="bottom", fontsize=10.5, color=TEXT_2)

    ax.set_xlim(-1.3, n_cols + 2.6)
    ax.set_ylim(-0.2, n_rows + 2.3)
    ax.set_aspect("equal")
    ax.axis("off")


def fmt_set(s: set[int]) -> str:
    return "{" + ", ".join(map(str, sorted(s))) + "}" if s else "∅"


def draw_greedy_step(ax, universe, subsets, info, covered_before: set[int]) -> None:
    chosen = info["chosen_name"]

    def color(name, u):
        if u in covered_before:
            return DONE
        return BLUE if name == chosen else GAIN

    ties = [n for n, g in info["gains"].items() if g == info["gains"][chosen]]
    note = f" (empate com {', '.join(t for t in ties if t != chosen)}: vence o primeiro)" if len(ties) > 1 else ""
    draw_matrix(
        ax, universe, subsets, color,
        right_labels={n: str(g) for n, g in info["gains"].items()},
        bold_rows={chosen},
        dim_columns=covered_before,
        title=f"Passo {info['step']}: escolhe {chosen}",
        subtitle=f"maior ganho = {info['gains'][chosen]}{note}",
        right_header="ganho",
    )


def draw_cover(ax, universe, subsets, cover: list[str], title: str, subtitle: str, ordered: bool) -> None:
    def color(name, u):
        return BLUE if name in cover else DONE

    labels = {n: (f"passo {i}" if ordered else "✔") for i, n in enumerate(cover, start=1)}
    draw_matrix(
        ax, universe, subsets, color,
        right_labels=labels, bold_rows=set(cover), dim_columns=set(),
        title=title, subtitle=subtitle, right_header="",
    )


def add_legend(fig, items: list[tuple[str, str]]) -> None:
    handles = [Patch(facecolor=c, edgecolor="none", label=l) for c, l in items]
    fig.legend(handles=handles, loc="lower center", ncol=len(handles), frameon=False,
               fontsize=10.5, handlelength=1.2, handleheight=1.2, labelcolor=TEXT_2,
               bbox_to_anchor=(0.5, 0.01))


def plot_greedy_steps(path: str) -> None:
    chosen, history = greedy_set_cover(EXAMPLE_U, EXAMPLE_F)
    fig, axes = plt.subplots(1, len(history) + 1, figsize=(5.2 * (len(history) + 1), 5.0))

    covered: set[int] = set()
    for ax, info in zip(axes, history):
        draw_greedy_step(ax, EXAMPLE_U, EXAMPLE_F, info, covered)
        covered |= info["newly_covered"]

    union = set().union(*(EXAMPLE_F[n] for n in chosen))
    draw_cover(axes[-1], EXAMPLE_U, EXAMPLE_F, chosen,
               title=f"Cobertura final: |C| = {len(chosen)}",
               subtitle=f"{' ∪ '.join(chosen)} = {fmt_set(union)} = U", ordered=True)

    fig.suptitle("Exemplo 1 — heurística gulosa sobre U = {1, …, 6} e |F| = 5",
                 x=0.02, ha="left", fontsize=15, fontweight="bold", y=0.98)
    add_legend(fig, [
        (BLUE, "coberto neste passo / na cobertura"),
        (GAIN, "ainda descoberto (conta para o ganho)"),
        (DONE, "já coberto (não conta) / fora da cobertura"),
        (EMPTY, "elemento fora do subconjunto"),
    ])
    fig.subplots_adjust(left=0.02, right=0.99, top=0.88, bottom=0.1, wspace=0.05)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"[✔] {path}")


def plot_counterexample(path: str) -> None:
    chosen, history = greedy_set_cover(COUNTER_U, COUNTER_F)
    optimal = exact_set_cover(COUNTER_U, COUNTER_F)

    fig, axes = plt.subplots(1, 3, figsize=(15.6, 4.3))
    draw_greedy_step(axes[0], COUNTER_U, COUNTER_F, history[0], set())
    draw_cover(axes[1], COUNTER_U, COUNTER_F, chosen,
               title=f"Guloso: |C| = {len(chosen)}",
               subtitle=f"restam {fmt_set(history[0]['remaining'])}, que exigem {' e '.join(chosen[1:])}",
               ordered=True)
    draw_cover(axes[2], COUNTER_U, COUNTER_F, optimal,
               title=f"Ótimo: |C*| = {len(optimal)}",
               subtitle=f"{' ∪ '.join(optimal)} = U  →  razão guloso/ótimo = {len(chosen)}/{len(optimal)}",
               ordered=False)

    fig.suptitle("Exemplo 2 — o guloso nem sempre é ótimo",
                 x=0.02, ha="left", fontsize=15, fontweight="bold", y=0.98)
    add_legend(fig, [
        (BLUE, "coberto neste passo / na cobertura"),
        (GAIN, "ainda descoberto (conta para o ganho)"),
        (DONE, "fora da cobertura"),
        (EMPTY, "elemento fora do subconjunto"),
    ])
    fig.subplots_adjust(left=0.02, right=0.99, top=0.86, bottom=0.12, wspace=0.05)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"[✔] {path}")


def main() -> None:
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(FIG_DIR, exist_ok=True)
    plot_greedy_steps(os.path.join(FIG_DIR, "greedy_steps.png"))
    plot_counterexample(os.path.join(FIG_DIR, "counterexample.png"))


if __name__ == "__main__":
    main()
