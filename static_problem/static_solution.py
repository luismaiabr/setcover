"""
Cobertura de Conjuntos (Set Cover) — instâncias estáticas.

Executa a heurística gulosa passo a passo sobre duas instâncias pequenas e
compara o resultado com o ótimo exato (força bruta):

  * Exemplo 1 — a instância do enunciado (static_problem.md), em que o guloso
    encontra a cobertura ótima.
  * Exemplo 2 — um contraexemplo clássico, em que o guloso é enganado pelo
    maior subconjunto e devolve uma cobertura maior que a ótima.

Uso:
    python static_problem/static_solution.py
"""

from __future__ import annotations

import sys
from itertools import combinations


# ---------------------------------------------------------------------------
# Instâncias
# ---------------------------------------------------------------------------

# Exemplo 1 — instância do enunciado (static_problem.md)
EXAMPLE_U: set[int] = {1, 2, 3, 4, 5, 6}
EXAMPLE_F: dict[str, set[int]] = {
    "S1": {1, 2, 3},
    "S2": {2, 4},
    "S3": {3, 4, 5},
    "S4": {4, 5, 6},
    "S5": {1, 6},
}

# Exemplo 2 — contraexemplo: o guloso escolhe S3 (4 elementos) e depois
# precisa de S1 e S2 para cobrir 3 e 6, mas {S1, S2} sozinhos já bastam.
COUNTER_U: set[int] = {1, 2, 3, 4, 5, 6}
COUNTER_F: dict[str, set[int]] = {
    "S1": {1, 2, 3},
    "S2": {4, 5, 6},
    "S3": {1, 2, 4, 5},
}


# ---------------------------------------------------------------------------
# Algoritmos
# ---------------------------------------------------------------------------

def greedy_set_cover(
    universe: set[int],
    subsets: dict[str, set[int]],
) -> tuple[list[str], list[dict]]:
    """
    Heurística gulosa: a cada passo escolhe o subconjunto que cobre a maior
    quantidade de elementos ainda não cobertos (empates: o primeiro na ordem de F).

    Complexidade: O(|F| · |U| · min(|U|, |F|)) — no máximo min(|U|, |F|) passos,
    cada um avaliando |F| interseções de custo O(|U|).
    Garantia: |C_guloso| <= H(max |S|) · OPT, com H(k) = 1 + 1/2 + ... + 1/k <= ln k + 1.

    Retorna:
        - chosen: nomes dos subconjuntos escolhidos (na ordem de escolha).
        - history: um dicionário por passo, com os ganhos de todos os candidatos.
    """
    uncovered = set(universe)
    chosen: list[str] = []
    history: list[dict] = []

    while uncovered:
        gains = {name: len(s & uncovered) for name, s in subsets.items()}
        best_name = max(gains, key=gains.get)  # max() devolve o primeiro em caso de empate
        newly_covered = subsets[best_name] & uncovered

        if not newly_covered:
            raise ValueError(
                f"Impossível cobrir todo o universo. Elementos sem cobertura: {sorted(uncovered)}"
            )

        chosen.append(best_name)
        uncovered -= newly_covered
        history.append(
            {
                "step": len(chosen),
                "gains": gains,
                "chosen_name": best_name,
                "chosen_set": subsets[best_name],
                "newly_covered": newly_covered,
                "remaining": set(uncovered),
            }
        )

    return chosen, history


def exact_set_cover(universe: set[int], subsets: dict[str, set[int]]) -> list[str]:
    """
    Cobertura ótima por força bruta: testa as combinações de F em ordem crescente
    de tamanho e devolve a primeira que cobre U. Custo O(2^|F| · |U|) — viável
    apenas para |F| pequeno, e serve de referência para avaliar o guloso.
    """
    names = list(subsets)
    for k in range(1, len(names) + 1):
        for combo in combinations(names, k):
            if set().union(*(subsets[n] for n in combo)) >= universe:
                return list(combo)
    raise ValueError("A família F não cobre o universo U.")


# ---------------------------------------------------------------------------
# Apresentação no console
# ---------------------------------------------------------------------------

class Style:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    RED = "\033[91m"


def fmt_set(s: set[int]) -> str:
    return "{" + ", ".join(map(str, sorted(s))) + "}" if s else "∅"


def fmt_names(names: list[str]) -> str:
    return "{ " + ", ".join(names) + " }"


def render_solution(
    title: str,
    universe: set[int],
    subsets: dict[str, set[int]],
    chosen: list[str],
    history: list[dict],
    optimal: list[str],
) -> None:
    line = "─" * 62

    print(f"\n{Style.BOLD}{Style.CYAN}╭{line}╮{Style.RESET}")
    print(f"{Style.BOLD}{Style.CYAN}│{title:^62}│{Style.RESET}")
    print(f"{Style.BOLD}{Style.CYAN}╰{line}╯{Style.RESET}")

    # 1. Entrada
    print(f"\n{Style.BOLD}1. ENTRADA{Style.RESET}")
    print(f"   {Style.BOLD}Universo U{Style.RESET} (|U| = {len(universe)}): {Style.BLUE}{fmt_set(universe)}{Style.RESET}")
    print(f"   {Style.BOLD}Família  F{Style.RESET} (|F| = {len(subsets)}):")
    for name, s in subsets.items():
        print(f"     • {Style.BOLD}{name:<3}{Style.RESET} = {fmt_set(s)}")

    # 2. Passo a passo
    print(f"\n{Style.BOLD}2. EXECUÇÃO DO ALGORITMO GULOSO{Style.RESET}")
    for info in history:
        gains = "  ".join(
            f"{Style.BOLD if n == info['chosen_name'] else Style.DIM}{n}:{g}{Style.RESET}"
            for n, g in info["gains"].items()
        )
        print(f"   {Style.YELLOW}[Passo {info['step']}]{Style.RESET} ganhos |S ∩ R| → {gains}")
        print(
            f"            ├─ Escolhido          : {Style.BOLD}{info['chosen_name']}{Style.RESET}"
            f" = {fmt_set(info['chosen_set'])}"
        )
        print(
            f"            ├─ Novos cobertos (+{len(info['newly_covered'])}): "
            f"{Style.GREEN}{fmt_set(info['newly_covered'])}{Style.RESET}"
        )
        print(
            f"            ╰─ Restantes R    ({len(info['remaining'])}) : "
            f"{Style.DIM}{fmt_set(info['remaining'])}{Style.RESET}"
        )

    # 3. Resultado, verificação e comparação com o ótimo
    union_covered = set().union(*(subsets[name] for name in chosen))
    is_valid = union_covered == universe
    status = (
        f"{Style.GREEN}✔ VÁLIDA (U coberto){Style.RESET}"
        if is_valid
        else f"{Style.RED}✘ INVÁLIDA{Style.RESET}"
    )
    is_optimal = len(chosen) == len(optimal)
    verdict = (
        f"{Style.GREEN}✔ guloso = ótimo{Style.RESET}"
        if is_optimal
        else f"{Style.RED}✘ guloso usa {len(chosen) - len(optimal)} conjunto(s) a mais{Style.RESET}"
    )

    print(f"\n{Style.BOLD}3. RESULTADO{Style.RESET}")
    print(f"   {Style.DIM}{line}{Style.RESET}")
    print(f"   • Cobertura gulosa C : {Style.BOLD}{Style.GREEN}{fmt_names(chosen)}{Style.RESET}  (|C| = {len(chosen)})")
    print(f"   • União              : {fmt_set(union_covered)}")
    print(f"   • Verificação        : {status}")
    print(f"   • Ótimo exato C*     : {Style.BOLD}{fmt_names(optimal)}{Style.RESET}  (|C*| = {len(optimal)})")
    print(f"   • Comparação         : {verdict}")
    print(f"   {Style.DIM}{line}{Style.RESET}")


def solve_and_render(title: str, universe: set[int], subsets: dict[str, set[int]]) -> None:
    chosen, history = greedy_set_cover(universe, subsets)
    optimal = exact_set_cover(universe, subsets)
    render_solution(title, universe, subsets, chosen, history, optimal)


def main() -> None:
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")

    solve_and_render("EXEMPLO 1 — INSTÂNCIA DO ENUNCIADO", EXAMPLE_U, EXAMPLE_F)
    solve_and_render("EXEMPLO 2 — CONTRAEXEMPLO DO GULOSO", COUNTER_U, COUNTER_F)
    print()


if __name__ == "__main__":
    main()
