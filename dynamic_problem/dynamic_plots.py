"""
Figuras do experimento dinâmico, geradas a partir de dynamic_problem/results.json.

Gera em dynamic_problem/figures/:
  * cost_curve.png   — operações elementares vs. n e custo por elemento decomposto;
  * cover_size.png   — tamanho da cobertura (guloso, ótimo, indispensáveis, teoria)
                       e frequência de instâncias em que o guloso não é ótimo;
  * runtime.png      — tempo real vs. n e tempo real vs. operações contadas.

Uso (não reexecuta o experimento):
    python dynamic_problem/dynamic_plots.py
"""

from __future__ import annotations

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter

# --- Tokens visuais (paleta categórica validada para daltonismo) ---
TEXT = "#191919"
TEXT_2 = "#666666"
AXIS = "#c8c8c8"
GRID = "#ececec"
BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
YELLOW = "#f2a600"
REF = "#8c8c8c"  # linhas de referência (teoria, tetos)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "text.color": TEXT,
        "axes.labelcolor": TEXT,
        "axes.edgecolor": AXIS,
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "grid.linestyle": "-",
        "xtick.color": TEXT_2,
        "ytick.color": TEXT_2,
        "xtick.labelsize": 9.5,
        "ytick.labelsize": 9.5,
        "legend.frameon": False,
        "legend.fontsize": 9.5,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
    }
)

THOUSANDS = FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", "."))
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def br(x: float, digits: int = 2) -> str:
    """Formata número no padrão brasileiro (vírgula decimal)."""
    return f"{x:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def load(path: str) -> tuple[dict, dict, list[dict]]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data["experiment"], data["summary"], data["results"]


def col(rows: list[dict], *keys: str) -> np.ndarray:
    out = []
    for r in rows:
        v = r
        for k in keys:
            v = v[k]
        out.append(v)
    return np.array(out, dtype=float)


def title(ax, text: str, sub: str) -> None:
    ax.set_title(text, loc="left", fontsize=12, fontweight="bold", pad=24)
    ax.text(0, 1.025, sub, transform=ax.transAxes, fontsize=9.5, color=TEXT_2, va="bottom")


def finish(fig, heading: str, path: str) -> None:
    fig.suptitle(heading, x=0.012, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95), w_pad=3)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"[✔] {path}")


# ---------------------------------------------------------------------------
# Figura 1 — custo em operações
# ---------------------------------------------------------------------------

def plot_cost_curve(exp: dict, summary: dict, rows: list[dict], path: str) -> None:
    n = col(rows, "universe_size")
    mean, lo, hi = col(rows, "element_ops", "mean"), col(rows, "element_ops", "min"), col(rows, "element_ops", "max")
    fit = summary["ops_linear_fit"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.4))

    # (a) custo total
    ax1.fill_between(n, lo, hi, color=BLUE, alpha=0.16, linewidth=0, label=f"mín–máx ({exp['reps_per_size']} instâncias por n)")
    ax1.plot(n, mean, color=BLUE, linewidth=1.4, label="média observada")
    ax1.plot(n, fit["slope"] * n + fit["intercept"], color=ORANGE, linewidth=1.8, label="ajuste linear")
    sign = "−" if fit["intercept"] < 0 else "+"
    ax1.text(
        0.03, 0.74,
        f"Custo(n) ≈ {br(fit['slope'])}·n {sign} {br(abs(fit['intercept']), 1)}\nR² = {br(fit['r_squared'], 4)}",
        transform=ax1.transAxes, fontsize=11, va="top", color=TEXT,
    )
    ax1.yaxis.set_major_formatter(THOUSANDS)
    ax1.set_xlim(0, n[-1] + 10)
    ax1.set_ylim(0, None)
    ax1.set_xlabel("Tamanho do universo  n = |U|")
    ax1.set_ylabel("Operações elementares")
    ax1.legend(loc="upper left")
    title(ax1, "(a) Custo total cresce em linha reta", "operações contadas pelo guloso instrumentado")

    # (b) custo por elemento decomposto
    comp = {k: col(rows, "ops_components_mean", k) / n for k in ("intersections", "removals", "copy", "comparisons")}
    labels = {
        "intersections": "interseções  S ∩ R",
        "removals": "remoções  R ← R ∖ S  (= n)",
        "copy": "cópia inicial  R ← U  (= n)",
        "comparisons": "comparações (1 por avaliação)",
    }
    colors = [BLUE, ORANGE, AQUA, YELLOW]
    ax2.stackplot(n, *comp.values(), colors=colors, labels=[labels[k] for k in comp],
                  edgecolor="white", linewidth=0.4)
    total = sum(comp.values())
    ax2.set_xlim(n[0], n[-1])
    ax2.set_ylim(0, 24)
    ax2.set_xlabel("Tamanho do universo  n = |U|")
    ax2.set_ylabel("Operações por elemento  (custo / n)")
    ax2.legend(loc="upper left", ncol=2, reverse=True)
    title(ax2, "(b) Custo por elemento estabiliza ⇒ Θ(n)",
          f"média das repetições, por tipo de operação; ≈ {br(total[-1], 1)} operações por elemento em n = {int(n[-1])}")

    finish(fig, f"Set Cover guloso — custo em operações, n = {exp['min_u']}…{exp['max_u']}, |F| = {exp['num_subsets']}", path)


# ---------------------------------------------------------------------------
# Figura 2 — tamanho da cobertura e qualidade do guloso
# ---------------------------------------------------------------------------

def expected_indispensable(n: np.ndarray, m: int, p: float) -> np.ndarray:
    """
    E[nº de subconjuntos com elemento exclusivo]. Um elemento é exclusivo de S_i
    se foi sorteado para S_i na etapa de garantia (prob. 1/m) e não caiu na
    amostra de nenhum dos outros m−1 subconjuntos (prob. (1 − k/n)^(m−1)):
        q = (1/m)·(1 − k/n)^(m−1),   E ≈ m·[1 − (1 − q)^n].
    """
    k = np.maximum(1, np.floor(n * p))
    q = (1 / m) * (1 - k / n) ** (m - 1)
    return m * (1 - (1 - q) ** n)


def smooth(y: np.ndarray, w: int = 15) -> np.ndarray:
    pad = w // 2
    ypad = np.pad(y, pad, mode="edge")
    return np.convolve(ypad, np.ones(w) / w, mode="valid")


def plot_cover_size(exp: dict, summary: dict, rows: list[dict], path: str) -> None:
    n = col(rows, "universe_size")
    m = exp["num_subsets"]
    greedy = col(rows, "greedy_cover", "mean")
    optimal = col(rows, "optimal_cover_mean")
    indisp = col(rows, "indispensable_mean")
    theory = expected_indispensable(n, m, exp["subset_prob"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.4), gridspec_kw={"width_ratios": [1.35, 1]})

    # (a) tamanhos de cobertura
    ax1.axhline(m, color=REF, linewidth=0.9)
    ax1.text(n[-1], m + 0.15, f"teto: |F| = {m}", ha="right", va="bottom", fontsize=9, color=TEXT_2)
    series = [
        (greedy, BLUE, "guloso  |C|"),
        (optimal, ORANGE, "ótimo exato  |C*|"),
        (indisp, AQUA, "subconjuntos indispensáveis"),
    ]
    for y, c, label in series:
        ax1.plot(n, y, color=c, linewidth=0.6, alpha=0.30)
        ax1.plot(n, smooth(y), color=c, linewidth=2.0, label=label)
    ax1.plot(n, theory, color=REF, linewidth=1.6, linestyle=(0, (4, 3)), label="indispensáveis — previsão teórica")
    ax1.set_xlim(0, n[-1] + 10)
    ax1.set_ylim(0, m + 1)
    ax1.set_yticks(range(0, m + 1, 2))
    ax1.set_xlabel("Tamanho do universo  n = |U|")
    ax1.set_ylabel("Nº de subconjuntos na cobertura")
    ax1.legend(loc="lower right")
    title(ax1, "(a) A cobertura cresce até saturar em |F|",
          f"média de {exp['reps_per_size']} instâncias por n (traço fino) e média móvel de 15 valores de n (traço grosso)")

    # (b) frequência de subotimalidade por faixa de n
    edges = list(range(0, exp["max_u"] + 1, 100))
    labels, pct = [], []
    for a in edges:
        sel = [r for r in rows if a <= r["universe_size"] < a + 100 or (a == edges[-1] and r["universe_size"] == a)]
        if not sel or a == edges[-1]:
            continue
        sub = sum(r["greedy_suboptimal"] for r in sel)
        pct.append(100 * sub / (len(sel) * exp["reps_per_size"]))
        labels.append(f"{max(a, exp['min_u'])}–{a + 99 if a + 100 < exp['max_u'] else exp['max_u']}")
    x = np.arange(len(pct))
    bars = ax2.bar(x, pct, width=0.72, color=BLUE)
    for b, v in zip(bars, pct):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.3, br(v, 1), ha="center", va="bottom", fontsize=8.5, color=TEXT_2)
    ax2.set_xticks(x, labels, rotation=35, ha="right")
    ax2.set_ylim(0, max(pct) * 1.25 + 1)
    ax2.grid(axis="x", visible=False)
    ax2.set_xlabel("Faixa de n")
    ax2.set_ylabel("% de instâncias com |C| > |C*|")
    title(
        ax2, "(b) Com que frequência o guloso não é ótimo",
        f"ótimo em {br(100 * summary['greedy_optimal_rate'], 1)}% das {br(summary['total_instances'], 0)} instâncias; "
        f"pior razão |C|/|C*| = {br(summary['max_ratio_greedy_over_optimal'], 3)}",
    )

    finish(fig, "Set Cover guloso — tamanho da cobertura e comparação com o ótimo exato", path)


# ---------------------------------------------------------------------------
# Figura 3 — tempo real
# ---------------------------------------------------------------------------

def plot_runtime(exp: dict, summary: dict, rows: list[dict], path: str) -> None:
    n = col(rows, "universe_size")
    t = col(rows, "time_us_median")
    ops = col(rows, "element_ops", "mean")
    tf = summary["time_linear_fit_us"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.2))

    ax1.scatter(n, t, s=9, color=BLUE, alpha=0.55, linewidths=0, label="mediana por n")
    ax1.plot(n, tf["slope"] * n + tf["intercept"], color=ORANGE, linewidth=1.8, label="ajuste linear")
    t_sign = "−" if tf["intercept"] < 0 else "+"
    ax1.text(0.03, 0.80, f"tempo(n) ≈ {br(tf['slope'], 2)} µs·n {t_sign} {br(abs(tf['intercept']), 1)} µs\nR² = {br(tf['r_squared'], 4)}",
             transform=ax1.transAxes, fontsize=11, va="top")
    ax1.set_xlim(0, n[-1] + 10)
    ax1.set_ylim(0, None)
    ax1.set_xlabel("Tamanho do universo  n = |U|")
    ax1.set_ylabel("Tempo do guloso (µs)")
    ax1.legend(loc="upper left")
    title(ax1, "(a) Tempo real também cresce linearmente", "guloso sem instrumentação; n medido em ordem aleatória, menor tempo de 5 rodadas")

    slope, intercept = np.polyfit(ops, t, 1)
    ax2.scatter(ops, t, s=9, color=BLUE, alpha=0.55, linewidths=0, label="um ponto por n")
    xs = np.array([0, ops.max()])
    ax2.plot(xs, slope * xs + intercept, color=ORANGE, linewidth=1.8, label="ajuste linear")
    ax2.text(0.03, 0.80, f"correlação de Pearson r = {br(summary['pearson_time_vs_ops'], 4)}",
             transform=ax2.transAxes, fontsize=11, va="top")
    ax2.xaxis.set_major_formatter(THOUSANDS)
    ax2.set_xlim(0, None)
    ax2.set_ylim(0, None)
    ax2.set_xlabel("Operações elementares contadas (média por n)")
    ax2.set_ylabel("Tempo do guloso (µs)")
    ax2.legend(loc="upper left")
    title(ax2, "(b) O modelo de custo prevê o tempo real", "cada ponto relaciona a contagem de operações e o tempo de um mesmo n")

    finish(fig, "Set Cover guloso — validação do modelo de custo com tempo de execução", path)


def main(json_path: str | None = None) -> None:
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
    json_path = json_path or os.path.join(SCRIPT_DIR, "results.json")
    exp, summary, rows = load(json_path)
    fig_dir = os.path.join(SCRIPT_DIR, "figures")
    os.makedirs(fig_dir, exist_ok=True)

    plot_cost_curve(exp, summary, rows, os.path.join(fig_dir, "cost_curve.png"))
    plot_cover_size(exp, summary, rows, os.path.join(fig_dir, "cover_size.png"))
    plot_runtime(exp, summary, rows, os.path.join(fig_dir, "runtime.png"))


if __name__ == "__main__":
    main()
