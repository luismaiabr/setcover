# Cobertura de Conjuntos (*Set Cover*) — Heurística Gulosa: Estudo Estático e Escalabilidade

Trabalho da disciplina de **Projeto e Análise de Algoritmos (PAA)**. Implementa a heurística gulosa para o problema de Cobertura de Conjuntos, ilustra seu funcionamento em instâncias pequenas e mede experimentalmente como seu custo cresce quando o universo passa de $`n = 10`$ para $`n = 1000`$ elementos, com a família fixa em $`m = 10`$ subconjuntos.

> **Resultados principais**
>
> * O custo do guloso cresce **linearmente** em $`n`$: $`\text{Custo}(n) \approx 17{,}06\,n - 165{,}6`$ operações, com $`R^2 = 0{,}9999`$. O tempo real acompanha a contagem de operações (correlação $`r = 0{,}983`$).
> * O número de passos **cresce e satura em $`m = 10`$**. A causa é que, com $`n`$ grande, quase todo subconjunto passa a ter um elemento exclusivo e se torna **indispensável**. Um modelo probabilístico simples prevê essa curva.
> * Comparado ao **ótimo exato** (força bruta), o guloso acertou em **61,9 %** das 9.910 instâncias. No pior caso usou **1,5×** o número ótimo de subconjuntos.

---

## Sumário

1. [O problema](#1-o-problema)
2. [O algoritmo guloso](#2-o-algoritmo-guloso)
3. [Problema estático: o guloso passo a passo](#3-problema-estático-o-guloso-passo-a-passo)
4. [Problema dinâmico: metodologia do experimento](#4-problema-dinâmico-metodologia-do-experimento)
5. [Resultados](#5-resultados)
6. [Conclusões](#6-conclusões)
7. [Como executar](#7-como-executar)
8. [Estrutura do repositório](#8-estrutura-do-repositório)

---

## 1. O problema

Dados um **universo** $`U = \{u_1, \dots, u_n\}`$ e uma **família** $`\mathcal{F} = \{S_1, \dots, S_m\}`$ de subconjuntos de $`U`$ cuja união é $`U`$, o objetivo é encontrar uma subcoleção $`\mathcal{C}^* \subseteq \mathcal{F}`$ de **tamanho mínimo** que ainda cubra todo o universo:

```math
\bigcup_{S \in \mathcal{C}^*} S = U, \qquad \lvert\mathcal{C}^*\rvert \text{ mínimo.}
```

A versão de decisão ("existe cobertura com $`\lvert\mathcal{C}\rvert \le k`$?") é **NP-completa**, um dos 21 problemas de Karp. Por isso a versão de otimização é **NP-difícil**, e para instâncias grandes usa-se uma heurística de aproximação. Os enunciados completos estão em [`static_problem/static_problem.md`](./static_problem/static_problem.md) e [`dynamic_problem/dynamic_problem.md`](./dynamic_problem/dynamic_problem.md).

**Notação usada no texto.** $`n = \lvert U\rvert`$, $`m = \lvert\mathcal{F}\rvert`$, $`R`$ = elementos ainda descobertos, $`\mathcal{C}`$ = cobertura devolvida pelo guloso, $`\mathcal{C}^*`$ = cobertura ótima.

---

## 2. O algoritmo guloso

A cada passo, o guloso escolhe o subconjunto que cobre **mais elementos ainda descobertos**. Esse valor é o **ganho** $`\lvert S \cap R\rvert`$.

```text
GULOSO(U, F):
    R ← U                              ▷ elementos ainda descobertos
    C ← ∅
    enquanto R ≠ ∅:
        S ← argmax_{S ∈ F} |S ∩ R|     ▷ empate: o primeiro na ordem de F
        se |S ∩ R| = 0: falha          ▷ F não cobre U
        C ← C ∪ {S}
        R ← R \ S
    devolve C
```

**Complexidade.** Cada passo avalia os $`m`$ subconjuntos com uma interseção de custo $`O(\min(\lvert S\rvert, \lvert R\rvert)) \subseteq O(n)`$. Cada passo também escolhe um subconjunto novo (um já escolhido tem ganho $`0`$) e cobre pelo menos um elemento, então há no máximo $`\min(m, n)`$ passos:

```math
T(n, m) = O\big(m \cdot n \cdot \min(m, n)\big).
```

Com $`m = 10`$ fixo, como no experimento, isso é **$`O(n)`$**.

**Qualidade.** O guloso não garante o ótimo, mas existe um limite para o quanto ele pode errar:

```math
\lvert\mathcal{C}\rvert \;\le\; H(\Delta)\cdot\lvert\mathcal{C}^*\rvert,
```

em que:

- $`\Delta = \max_{S \in \mathcal{F}} \lvert S\rvert`$ é o **tamanho do maior subconjunto** da família;
- $`H(k)`$ é o **$`k`$-ésimo número harmônico**, a soma dos inversos de $`1`$ a $`k`$:

```math
H(k) = 1 + \frac12 + \frac13 + \dots + \frac1k.
```

Os primeiros valores são $`H(1) = 1`$, $`H(2) = 1{,}5`$, $`H(3) \approx 1{,}83`$, $`H(4) \approx 2{,}08`$ e $`H(10) \approx 2{,}93`$. $`H(k)`$ cresce devagar, como um logaritmo: $`H(k) \le \ln k + 1`$.

Ou seja, $`H(\Delta)`$ é o **fator de aproximação**: no pior caso, o guloso usa até $`H(\Delta)`$ vezes mais subconjuntos que o ótimo. No Exemplo 1 (seção 3.1), o maior subconjunto tem 3 elementos, então $`\lvert\mathcal{C}\rvert \le 1{,}83 \cdot \lvert\mathcal{C}^*\rvert`$. Como o ótimo ali usa 2 subconjuntos, o guloso nunca usaria mais que $`\lfloor 3{,}67 \rfloor = 3`$.

*De onde vem a soma harmônica.* Quando o guloso escolhe um subconjunto que cobre $`g`$ elementos novos, cada um desses elementos "paga" $`1/g`$, de modo que o total pago é exatamente $`\lvert\mathcal{C}\rvert`$. Agora pegue um subconjunto $`S`$ da solução ótima, com $`k \le \Delta`$ elementos. Enquanto restam $`r`$ elementos de $`S`$ descobertos, o próprio $`S`$ teria ganho $`r`$, então o guloso escolhe algo com ganho $`g \ge r`$ e o elemento coberto paga no máximo $`1/r`$. Os elementos de $`S`$ pagam então, no máximo, $`\tfrac1k + \tfrac1{k-1} + \dots + 1 = H(k) \le H(\Delta)`$. Somando sobre os $`\lvert\mathcal{C}^*\rvert`$ subconjuntos ótimos, que cobrem todos os elementos, obtém-se o limite.

A seção 3.2 mostra uma instância em que o guloso de fato erra.

Implementação: [`static_problem/static_solution.py`](./static_problem/static_solution.py), função `greedy_set_cover`.

---

## 3. Problema estático: o guloso passo a passo

As figuras abaixo representam cada instância como uma **matriz de incidência**: as linhas são os subconjuntos, as colunas são os elementos de $`U`$, e um quadrado preenchido indica que o elemento pertence ao subconjunto. À direita de cada linha aparece o **ganho** daquele subconjunto no passo.

### 3.1 Exemplo 1 — a instância do enunciado

$`U = \{1,\dots,6\}`$ e $`\mathcal{F} = \{S_1=\{1,2,3\},\ S_2=\{2,4\},\ S_3=\{3,4,5\},\ S_4=\{4,5,6\},\ S_5=\{1,6\}\}`$.

![Exemplo 1: o guloso escolhe S1 e depois S4](./static_problem/figures/greedy_steps.png)

1. **Passo 1.** $`S_1`$, $`S_3`$ e $`S_4`$ empatam com ganho $`3`$. O desempate é a ordem em $`\mathcal{F}`$, então vence $`S_1`$. Restam $`\{4, 5, 6\}`$.
2. **Passo 2.** Os ganhos são recalculados só sobre os elementos restantes. $`S_4`$ cobre os três, $`S_3`$ cobre apenas dois.
3. **Resultado.** $`\mathcal{C} = \{S_1, S_4\}`$, com $`\lvert\mathcal{C}\rvert = 2`$. **Esta cobertura é ótima**: nenhum subconjunto tem $`6`$ elementos, logo nenhuma cobertura usa só um. A força bruta confirma.

### 3.2 Exemplo 2 — quando o guloso não é ótimo

$`U = \{1,\dots,6\}`$ e $`\mathcal{F} = \{S_1=\{1,2,3\},\ S_2=\{4,5,6\},\ S_3=\{1,2,4,5\}\}`$.

![Exemplo 2: o guloso usa 3 subconjuntos, o ótimo usa 2](./static_problem/figures/counterexample.png)

O guloso escolhe $`S_3`$ primeiro porque ele é o maior (ganho $`4`$). Isso deixa os elementos $`3`$ e $`6`$ isolados em subconjuntos diferentes, e são precisos mais dois passos. Resultado: $`\lvert\mathcal{C}\rvert = 3`$, enquanto $`\{S_1, S_2\}`$ já cobre $`U`$ com $`\lvert\mathcal{C}^*\rvert = 2`$. A escolha localmente melhor levou a uma solução **50 % maior** que a ótima.

<details>
<summary>Saída do programa no console (<code>python static_problem/static_solution.py</code>)</summary>

```text
EXEMPLO 1 — INSTÂNCIA DO ENUNCIADO
2. EXECUÇÃO DO ALGORITMO GULOSO
   [Passo 1] ganhos |S ∩ R| → S1:3  S2:2  S3:3  S4:3  S5:2
            ├─ Escolhido          : S1 = {1, 2, 3}
            ├─ Novos cobertos (+3): {1, 2, 3}
            ╰─ Restantes R    (3) : {4, 5, 6}
   [Passo 2] ganhos |S ∩ R| → S1:0  S2:1  S3:2  S4:3  S5:1
            ├─ Escolhido          : S4 = {4, 5, 6}
            ├─ Novos cobertos (+3): {4, 5, 6}
            ╰─ Restantes R    (0) : ∅
3. RESULTADO
   • Cobertura gulosa C : { S1, S4 }  (|C| = 2)
   • Verificação        : ✔ VÁLIDA (U coberto)
   • Ótimo exato C*     : { S1, S4 }  (|C*| = 2)
   • Comparação         : ✔ guloso = ótimo

EXEMPLO 2 — CONTRAEXEMPLO DO GULOSO
   ...
   • Cobertura gulosa C : { S3, S1, S2 }  (|C| = 3)
   • Ótimo exato C*     : { S1, S2 }  (|C*| = 2)
   • Comparação         : ✘ guloso usa 1 conjunto(s) a mais
```

</details>

---

## 4. Problema dinâmico: metodologia do experimento

O mesmo guloso é executado em instâncias aleatórias cada vez maiores. O objetivo é observar na prática como o custo escala com $`n`$.

| Parâmetro | Valor |
| --- | --- |
| Tamanho do universo $`n`$ | $`10, 11, \dots, 1000`$ ($`991`$ tamanhos) |
| Tamanho da família $`m`$ | $`10`$ (constante) |
| Instâncias por tamanho | $`10`$ (total de $`9.910`$), semente fixa por instância (`"42-n-rep"`) |
| Fração amostrada por subconjunto | $`35\,\%`$ de $`U`$ |

**Geração de cada instância** ([`generate_instance`](./dynamic_problem/dynamic_solution.py)):

1. **Viabilidade garantida.** Cada $`u \in U`$ é sorteado para um $`S_i`$ uniforme, então $`\bigcup_i S_i = U`$.
2. **Sobreposição.** Cada $`S_i`$ recebe ainda $`k = \lfloor 0{,}35\,n \rfloor`$ elementos de $`U`$ sorteados sem reposição. Assim, cada elemento está em um dado $`S_i`$ com probabilidade $`\approx 1 - 0{,}9 \cdot 0{,}65 \approx 41{,}5\,\%`$.

**Modelo de custo.** A versão instrumentada do guloso ([`greedy_set_cover_with_cost`](./dynamic_problem/dynamic_solution.py)) conta as operações elementares sobre elementos, separadas por componente:

| Componente | Operação no código | Custo contado |
| --- | --- | --- |
| Cópia inicial | `uncovered = set(U)` | $`n`$ |
| Interseções | `S & uncovered`, para cada $`S`$ em cada passo | $`\min(\lvert S\rvert, \lvert R\rvert)`$ consultas de hash (CPython percorre o menor conjunto) |
| Comparações | escolha do melhor candidato | $`1`$ por subconjunto avaliado |
| Remoções | `uncovered -= novos` | $`\lvert S \cap R\rvert`$. Como cada elemento sai de $`R`$ uma única vez, o total é exatamente $`n`$ |

**Medições complementares.** Elas servem para avaliar a **qualidade** do guloso e **validar** o modelo de custo:

* **Ótimo exato $`\lvert\mathcal{C}^*\rvert`$.** Programação dinâmica sobre as $`2^{10} = 1024`$ subfamílias, com os subconjuntos codificados como bitmasks: $`\text{união}[A] = \text{união}[A \setminus \{\text{menor bit}\}] \mid S_{\text{bit}}`$.
* **Subconjuntos indispensáveis.** São os que contêm algum elemento **exclusivo**. Eles aparecem obrigatoriamente em qualquer cobertura, o que dá um limite inferior para $`\lvert\mathcal{C}^*\rvert`$.
* **Tempo real.** Medido no guloso sem instrumentação, em uma fase separada. Cada uma das 5 rodadas percorre os tamanhos $`n`$ em **ordem aleatória**; vale o menor tempo de cada instância. Na primeira versão do experimento, os tamanhos eram medidos em ordem crescente e as variações de desempenho da máquina apareceram como "degraus" na curva, confundidas com o efeito de $`n`$. Embaralhar a ordem eliminou esse viés.

---

## 5. Resultados

Dados completos: [`dynamic_problem/results.json`](./dynamic_problem/results.json). As médias abaixo são sobre as 10 instâncias de cada $`n`$.

| $`n`$ | $`\lvert\mathcal{C}\rvert`$ guloso | $`\lvert\mathcal{C}^*\rvert`$ ótimo | Indispensáveis | Avaliações de $`\mathcal{F}`$ | Operações | Operações / $`n`$ | Tempo (µs) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 3,1 | 3,0 | 0,3 | 31 | 142 | 14,2 | 18 |
| 50 | 4,9 | 4,9 | 1,2 | 49 | 748 | 15,0 | 56 |
| 100 | 6,2 | 5,6 | 1,7 | 62 | 1.550 | 15,5 | 93 |
| 250 | 7,7 | 6,9 | 3,8 | 77 | 4.110 | 16,4 | 240 |
| 500 | 8,8 | 8,5 | 7,0 | 88 | 8.316 | 16,6 | 566 |
| 750 | 9,3 | 9,1 | 8,1 | 93 | 12.663 | 16,9 | 779 |
| 1000 | 9,6 | 9,5 | 8,9 | 96 | 16.860 | 16,9 | 1.064 |

### 5.1 O custo em operações é linear: $`\Theta(n)`$

![Custo em operações elementares vs. n, e custo por elemento decomposto](./dynamic_problem/figures/cost_curve.png)

* **(a)** A média das operações segue a reta $`\text{Custo}(n) \approx 17{,}06\,n - 165{,}6`$ com $`R^2 = 0{,}9999`$. A faixa entre o mínimo e o máximo das 10 instâncias é estreita: para um mesmo $`n`$, o custo varia pouco de instância para instância.
* **(b)** Dividindo o custo por $`n`$, a curva **estabiliza em $`\approx 17`$ operações por elemento**. Isso é exatamente o que se espera de $`\Theta(n)`$. As **interseções** respondem por $`\approx 87\,\%`$ do custo. Cópia e remoções valem exatamente $`n`$ cada, e as comparações ($`m`$ por passo) só pesam quando $`n`$ é muito pequeno.

**Por que é linear.** Somando as componentes da tabela de custo, com $`p \le m`$ passos e cada interseção custando no máximo $`n`$:

```math
2n \;\le\; T(n) \;=\; \underbrace{n}_{\text{cópia}} + \underbrace{n}_{\text{remoções}} + \sum_{t=1}^{p} \sum_{S \in \mathcal{F}} \big(\min(\lvert S\rvert, \lvert R_t\rvert) + 1\big) \;\le\; 2n + m^2 (n + 1) = 102\,n + 100.
```

O custo fica entre dois limites lineares, portanto $`T(n) = \Theta(n)`$ para $`m`$ constante. O valor observado ($`\approx 17n`$) fica bem abaixo do limite superior, porque $`R`$ encolhe a cada passo e as interseções ficam mais baratas.

### 5.2 O número de passos cresce até saturar em $`m`$

![Tamanho da cobertura (guloso, ótimo, indispensáveis) e frequência de subotimalidade](./dynamic_problem/figures/cover_size.png)

* **(a)** O número de passos do guloso (azul) e o tamanho da cobertura ótima (laranja) crescem rápido no início e depois se aproximam do teto $`m = 10`$. O número de avaliações de $`\mathcal{F}`$ é sempre $`m \cdot \lvert\mathcal{C}\rvert \le 100`$.
* **A saturação vem dos subconjuntos indispensáveis** (verde). Um elemento é exclusivo de $`S_i`$ quando foi sorteado para $`S_i`$ na etapa de viabilidade (probabilidade $`1/m`$) e não caiu na amostra de nenhum dos outros $`m - 1`$ subconjuntos. Daí:

  ```math
  q(n) = \frac{1}{m}\Big(1 - \frac{k}{n}\Big)^{m-1}, \qquad \mathbb{E}[\text{indispensáveis}] \approx m\,\big[1 - (1 - q)^n\big].
  ```

  Para $`n = 1000`$: $`q \approx 0{,}1 \cdot 0{,}65^9 \approx 0{,}0021`$, o que prevê $`\approx 8{,}7`$ indispensáveis. O valor observado é $`8{,}9`$. A curva tracejada (previsão) coincide com a observada em toda a faixa. Quanto maior $`n`$, mais elementos "raros" existem, e qualquer cobertura, inclusive a ótima, precisa de quase todos os $`m`$ subconjuntos.
* **(b)** No total, o guloso encontrou o ótimo em **61,9 %** das instâncias. Das 3.775 instâncias em que errou, 91 % foram por **um único subconjunto a mais** (346 por dois, 7 por três), e a pior razão foi $`\lvert\mathcal{C}\rvert / \lvert\mathcal{C}^*\rvert = 1{,}5`$, muito abaixo do limite teórico $`H(\Delta) \approx 6{,}7`$ para $`n = 1000`$. A subotimalidade cai para $`n`$ grande pelo mesmo motivo da saturação: quando quase todos os subconjuntos são indispensáveis, sobra pouca escolha para o guloso errar.

### 5.3 O tempo real confirma o modelo de custo

![Tempo real do guloso vs. n e vs. operações contadas](./dynamic_problem/figures/runtime.png)

* **(a)** O tempo do guloso sem instrumentação também cresce linearmente: $`\approx 1{,}12`$ µs por elemento, com $`R^2 = 0{,}965`$. A dispersão maior que a das operações é ruído normal de medição em microssegundos.
* **(b)** Tempo real e operações contadas têm **correlação de Pearson $`r = 0{,}983`$**. Logo, a contagem de operações da seção 4 é uma boa medida do custo real.

---

## 6. Conclusões

1. **Escalabilidade.** Com $`m`$ fixo, o guloso para *Set Cover* é **linear no tamanho do universo**. Isso vale em teoria ($`2n \le T(n) \le 102n + 100`$), na contagem de operações ($`R^2 = 0{,}9999`$) e no tempo real ($`r = 0{,}983`$ com as operações).
2. **Número de passos.** O crescimento inicial do número de passos não indica uma componente $`\log n`$ no custo. Ele é a **aproximação do teto $`m`$**, causada pelo surgimento de subconjuntos indispensáveis, e o modelo probabilístico da seção 5.2 descreve isso quantitativamente. Como o número de passos é limitado por uma constante, o custo total permanece linear.
3. **Qualidade.** O guloso é rápido mas **não é exato**. O contraexemplo da seção 3.2 mostra o mecanismo: o maior subconjunto pode "fragmentar" o que resta. Nas instâncias aleatórias ele errou em 38 % dos casos, e em 91 % desses erros por apenas um subconjunto.
4. **Limite do estudo.** Com $`m`$ variável, o termo $`\min(m, n)`$ da complexidade volta a importar, e o custo passa a ser $`O(m \cdot n \cdot \min(m,n))`$. O ótimo exato, que custa $`O(2^m \cdot n)`$, deixa de ser viável para $`m`$ grande, o que reflete a NP-dificuldade do problema.

---

## 7. Como executar

Requer Python 3.10+.

```bash
# 1. Ambiente virtual e dependências
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # Windows (PowerShell)
# source .venv/bin/activate           # Linux / macOS
pip install -r requirements.txt

# 2. Problema estático: execução passo a passo no console + figuras
python static_problem/static_solution.py
python static_problem/static_plots.py

# 3. Problema dinâmico: experimento completo (~2 min) → results.json + figuras
python dynamic_problem/dynamic_solution.py

#    Só regenerar as figuras a partir do results.json existente (segundos)
python dynamic_problem/dynamic_plots.py
```

---

## 8. Estrutura do repositório

```text
setcover/
├── README.md                      ← este relatório
├── requirements.txt
├── static_problem/
│   ├── static_problem.md          ← enunciado do problema base
│   ├── static_solution.py         ← guloso + ótimo por força bruta, saída no console
│   ├── static_plots.py            ← gera as figuras das matrizes de incidência
│   └── figures/
│       ├── greedy_steps.png
│       └── counterexample.png
└── dynamic_problem/
    ├── dynamic_problem.md         ← enunciado do experimento de escalabilidade
    ├── dynamic_solution.py        ← geração, guloso instrumentado, ótimo, tempos → results.json
    ├── dynamic_plots.py           ← gera as figuras a partir do results.json
    ├── results.json               ← parâmetros, resumo e agregados por n
    └── figures/
        ├── cost_curve.png
        ├── cover_size.png
        └── runtime.png
```
