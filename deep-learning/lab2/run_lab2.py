"""
КП2: скрипт-версія ноутбука DRL26_CW2_report.ipynb (код ячеек у тому ж порядку).
Запуск з IDE (PyCharm: Run) або:  python run_lab2.py
Маркери "# %%" дозволяють виконувати по ячейках у режимі Scientific/Jupyter-like.
Спільний код підтягується з ../utils.
"""
import os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))  # відносні шляхи (npz, png) від папки лабораторної

def display(*objs, **kw):  # заміна IPython.display.display для запуску поза Jupyter
    for o in objs:
        print(getattr(o, "data", o))


# %% [markdown]
# # Комп'ютерний практикум № 2
#
# **Виконали:** ІП-34 Скачков Іван, ІП-34 Приходько Роман
#
# **Тема роботи:** пошук оптимальної політики методами динамічного програмування та Монте-Карло.
#
# **Мета роботи:** опанувати методи оцінювання та покращення політик у дискретних MDP; знайти оптимальну політику за відомою моделлю (Policy Iteration, Value Iteration) і наближено оптимальну — за досвідом (First-Visit Monte Carlo); дослідити вплив $\gamma$, кількості навчальних епізодів і дослідження середовища ($\varepsilon$).
#
# **Середовища** — ті самі, що й у КП1:
#
# * *FrozenLake* $6\times6$ (5 ополонок, `is_slippery=True`);
# * власне MDP «Сходження на вершину» (3 нетермінальні + 2 термінальні стани, 3 дії).
#
# **Зміст**
#
# * **Частина 1.** FrozenLake, динамічне програмування — завдання 1–7 ($\gamma_1=0.8$, $\gamma_2=0.99$).
# * **Частина 2.** FrozenLake, Монте-Карло — завдання 8–14 ($\gamma=0.99$).
# * **Частина 3.** Власне MDP: DP ($\gamma_1=0.5$, $\gamma_2=0.95$) і MC.
# * Висновки та відповіді на контрольні запитання.
#
# Потрібні файли: `utils/fdrl26_rl.py`, `utils/fdrl26_fl.py` (з демо, спільні для КП1–КП3) та `utils/mdp26.py` (клас `MDP` з КП1).

# %%
import gymnasium as gym
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import sys; sys.path.append("..")
from utils import fdrl26_fl as fl
from utils import fdrl26_rl as rl
from utils.mdp26 import MDP

np.set_printoptions(precision=4, suppress=True, linewidth=130)
pd.set_option("display.precision", 4)
SEED = 2026
np.random.seed(SEED)          # rl.agent використовує глобальний генератор numpy

# %% [markdown]
# ## Допоміжні функції
#
# **Динамічне програмування.** `policy_iteration` чергує оцінювання (`rl.policy_evaluation`) і жадне покращення та зберігає історію кожного циклу. Під час покращення поточна дія залишається, якщо вона серед найкращих з точністю `tol`: так PI не «перемикається» між однаково цінними діями через похибки округлення. `value_iteration` — реалізація з демо, додатково зберігає $\max_s|V_{k+1}-V_k|$ на кожній ітерації.
#
# **Монте-Карло.** `compute_returns` рахує $G_t=R_{t+1}+\gamma G_{t+1}$ від кінця траєкторії, `first_visit_mask` позначає перші відвідування пар $(s,a)$. `mc_prediction` і `mc_control` працюють із будь-яким середовищем з інтерфейсом `reset/step` і **не звертаються до моделі `P`**.

# %%
# ---------------------------------------------------------------- DP
def greedy_from_q(Q, tol=1e-9, prev_actions=None):
    '''Жадна дія; при майже рівних Q залишає попередню дію (якщо вона серед найкращих) або бере меншу за номером.'''
    best = np.argmax(Q, axis=1)
    if prev_actions is not None:
        keep = Q[np.arange(len(Q)), prev_actions] >= Q.max(axis=1) - tol
        best = np.where(keep, prev_actions, best)
    return best

def policy_iteration(P, gamma, nonterminal, theta=1e-12, tol=1e-9, max_cycles=100):
    nS, nA = len(P), len(P[0])
    policy = np.full((nS, nA), 1 / nA)               # початкова рівномірна політика
    prev_actions, history = None, []
    for cycle in range(1, max_cycles + 1):
        V, n_eval = rl.policy_evaluation(P, policy, gamma, theta=theta, max_iter=1_000_000)
        Q = rl.compute_q_from_v(P, V, gamma)
        actions = greedy_from_q(Q, tol, prev_actions)
        actions[~nonterminal] = 0                    # у термінальних станах дія не має значення
        if prev_actions is None:
            changed = np.flatnonzero(nonterminal).tolist()    # перехід від стохастичної до детермінованої політики
        else:
            changed = np.flatnonzero((actions != prev_actions) & nonterminal).tolist()
        history.append(dict(cycle=cycle, V=V, Q=Q, actions=actions.copy(), changed=changed, n_eval=n_eval))
        policy, prev_actions = np.eye(nA)[actions], actions
        if cycle > 1 and len(changed) == 0:
            break
    # остаточні V і Q стабільної політики
    V, _ = rl.policy_evaluation(P, policy, gamma, theta=theta, max_iter=1_000_000)
    Q = rl.compute_q_from_v(P, V, gamma)
    return dict(policy=policy, actions=prev_actions, V=V, Q=Q, history=history)

def value_iteration(P, gamma=0.99, theta=1e-12, max_iter=1_000_000):
    nS, nA = len(P), len(P[0])
    V = np.zeros(nS); deltas = []
    for n_iter in range(1, max_iter + 1):
        Q = rl.compute_q_from_v(P, V, gamma)
        V_new = Q.max(axis=1)
        deltas.append(np.max(np.abs(V_new - V)))
        V = V_new
        if deltas[-1] < theta:
            break
    Q = rl.compute_q_from_v(P, V, gamma)            # Q за остаточними цінностями
    return V, Q, n_iter, np.array(deltas)

def exact_value(P, policy, gamma):
    '''Точна v_π (матрично) — використовується лише для контролю/порівняння.'''
    T = rl.compute_transition_matrix(P, policy)
    r = rl.compute_policy_reward_vector(P, policy)
    return np.linalg.solve(np.eye(len(P)) - gamma * T, r)

# ---------------------------------------------------------------- MC
def compute_returns(trajectory, gamma):
    G, returns = 0.0, np.zeros(len(trajectory))
    for t in reversed(range(len(trajectory))):
        G = trajectory[t][2] + gamma * G
        returns[t] = G
    return returns

def first_visit_mask(trajectory):
    seen, mask = set(), np.zeros(len(trajectory), dtype=bool)
    for t, (s, a, *_) in enumerate(trajectory):
        if (s, a) not in seen:
            seen.add((s, a)); mask[t] = True
    return mask

def fv_update(Q, N, trajectory, gamma):
    '''Оновлення Q, N за першими відвідуваннями; повертає множину відвіданих станів.'''
    returns, mask = compute_returns(trajectory, gamma), first_visit_mask(trajectory)
    visited = set()
    for t in np.flatnonzero(mask):
        s, a = trajectory[t][0], trajectory[t][1]
        N[s, a] += 1
        Q[s, a] += (returns[t] - Q[s, a]) / N[s, a]
        visited.add(s)
    return visited

def mc_prediction(env, policy, gamma, n_episodes, checkpoints=()):
    nS, nA = policy.shape
    Q, N = np.zeros((nS, nA)), np.zeros((nS, nA), dtype=int)
    G0_hist, snaps = [], {}
    for k in range(1, n_episodes + 1):
        G0, steps, traj = rl.run_episode(env, policy, gamma)
        G0_hist.append(G0)
        fv_update(Q, N, traj, gamma)
        if k in checkpoints:
            snaps[k] = (Q.copy(), N.copy())
    return Q, N, np.array(G0_hist), snaps

def epsilon_greedy_row(q_row, epsilon):
    nA = len(q_row)
    best = np.flatnonzero(q_row == q_row.max())
    row = np.full(nA, epsilon / nA)
    row[best] += (1 - epsilon) / len(best)
    return row

def mc_control(env, nS, nA, gamma, epsilon, n_episodes, success_fn, block=1000):
    policy = np.full((nS, nA), 1 / nA)
    Q, N = np.zeros((nS, nA)), np.zeros((nS, nA), dtype=int)
    hist, snaps = [], {}
    for k in range(1, n_episodes + 1):
        G0, steps, traj = rl.run_episode(env, policy, gamma)          # 1. епізод за поточною політикою
        visited = fv_update(Q, N, traj, gamma)                         # 2. оцінювання Q
        for s in visited:                                              # 3. ε-жадне покращення
            policy[s] = epsilon_greedy_row(Q[s], epsilon)
        hist.append((G0, steps, success_fn(traj), traj[-1][5]))
        if k % block == 0:
            snaps[k] = Q.argmax(axis=1)
    hist = pd.DataFrame(hist, columns=["G0", "steps", "success", "truncated"])
    return dict(Q=Q, N=N, policy=policy, hist=hist, snaps=snaps)

def test_policy(env, policy, gamma, n_episodes, success_fn):
    '''Перевірка політики: без дослідження та без оновлення оцінок.'''
    res = []
    for _ in range(n_episodes):
        G0, steps, traj = rl.run_episode(env, policy, gamma)
        res.append((G0, steps, success_fn(traj), traj[-1][5]))
    return pd.DataFrame(res, columns=["G0", "steps", "success", "truncated"])

def summarize(df, name):
    n = len(df); se = 1.96 * df.G0.std(ddof=1) / np.sqrt(n)
    return {"політика": name, "епізодів": n, "успішність": df.success.mean(),
            "± (95%)": 1.96 * np.sqrt(df.success.mean() * (1 - df.success.mean()) / n),
            "сер. G0": df.G0.mean(), "± G0 (95%)": se,
            "сер. довжина": df.steps.mean(), "обірвано": df.truncated.mean()}

# ---------------------------------------------------------------- графіки
def plot_expected_G0(G0_values, reference=None, ref_label="модельне значення", title="Доходи епізодів та їх накопичувальне середнє"):
    G0_values = np.asarray(G0_values, dtype=float)
    k = np.arange(1, len(G0_values) + 1)
    G0_mean = np.cumsum(G0_values) / k
    fig, axes = plt.subplots(2, 1, figsize=(10, 5.5), sharex=True)
    step = max(1, len(G0_values) // 20000)               # проріджуємо точки для швидкості
    axes[0].scatter(k[::step], G0_values[::step], s=4, alpha=0.25, label=r"$G_0(k)$")
    axes[0].plot(k, G0_mean, color="darkorange", lw=2, label=r"накопичувальне середнє")
    axes[0].set_ylabel("$G_0$"); axes[0].set_title(title); axes[0].legend(loc="upper right")
    axes[1].plot(k, G0_mean, color="darkorange")
    if reference is not None:
        axes[1].axhline(reference, color="k", ls="--", lw=1, label=ref_label); axes[1].legend()
    axes[1].set_ylabel("накопичувальне середнє $G_0$"); axes[1].set_xlabel("номер епізоду k")
    for ax in axes: ax.grid(alpha=0.3)
    plt.tight_layout(); plt.show()

ARROWS = {0: '←', 1: '↓', 2: '→', 3: '↑'}
TILE_COLORS = {'S': '#90EE90', 'F': '#ADD8E6', 'H': '#FFB6C1', 'G': '#FFD700'}

def draw_policy(ax, actions, desc, title="", highlight=(), values=None):
    n = len(desc)
    for i in range(n):
        for j in range(n):
            s, ch = i * n + j, desc[i][j]
            ax.add_patch(plt.Rectangle((j, n - 1 - i), 1, 1, facecolor=TILE_COLORS[ch],
                                       edgecolor='k', lw=1))
            if s in highlight:
                ax.add_patch(plt.Rectangle((j + 0.05, n - 1 - i + 0.05), 0.9, 0.9, fill=False,
                                           edgecolor='orange', lw=3))
            if ch in 'HG':
                ax.text(j + .5, n - 1 - i + .5, ch, ha='center', va='center', fontsize=11, fontweight='bold')
            else:
                ax.text(j + .5, n - 1 - i + .55, ARROWS[actions[s]], ha='center', va='center',
                        fontsize=17, color='red', fontweight='bold')
                if values is not None:
                    ax.text(j + .5, n - 1 - i + .15, f"{values[s]:.3f}", ha='center', va='center', fontsize=6.5)
    ax.set_xlim(0, n); ax.set_ylim(0, n); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(title, fontsize=10)

def plot_value_heatmap(ax, V, desc, title, fmt="{:.3f}", cmap="viridis", light_low=False):
    '''light_low=True — для палітр, де малі значення світлі (напр. Blues): білий текст лише на темних клітинках.'''
    n = len(desc); M = V.reshape(n, n)
    im = ax.imshow(M, cmap=cmap)
    for i in range(n):
        for j in range(n):
            dark_cell = (M[i, j] > 0.6 * M.max()) if light_low else (M[i, j] < 0.6 * M.max())
            ax.text(j, i, f"{desc[i][j]}\n" + fmt.format(M[i, j]), ha='center', va='center', fontsize=7,
                    color='white' if dark_cell else 'k')
    ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title, fontsize=10)
    return im

def plot_visits(ax, N, desc, title):
    n = len(desc); counts = N.sum(axis=1).reshape(n, n)
    im = ax.imshow(counts, cmap="Blues")
    for i in range(n):
        for j in range(n):
            c = counts[i, j]
            ax.text(j, i, f"{desc[i][j]}\n{c}", ha='center', va='center', fontsize=7,
                    color='white' if c > counts.max() / 2 else 'k')
    ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title, fontsize=10)
    return im

# %% [markdown]
# ---
# # Частина 1. FrozenLake: динамічне програмування
#
# ## Завдання 1. Середовище, модель $P$, початкова політика
#
# Карта з КП1: $6\times6$, старт 0, ціль 35, ополонки 7, 10, 20, 24, 29. Для DP використовуємо модель `P = env.unwrapped.P`. Початкова політика — рівномірна $\pi_0(a\mid s)=1/4$.

# %%
FL_map = ['SFFFFF',
          'FHFFHF',
          'FFFFFF',
          'FFHFFF',
          'HFFFFH',
          'FFFFFG']

env_dp = gym.make("FrozenLake-v1", is_slippery=True, desc=FL_map, render_mode="rgb_array")
P  = env_dp.unwrapped.P                       # модель переходів (тільки для частини 1)
N  = len(FL_map)
nS, nA = env_dp.observation_space.n, env_dp.action_space.n
flat  = ''.join(FL_map)
holes = [s for s, ch in enumerate(flat) if ch == 'H']
goal, start = flat.index('G'), flat.index('S')
nonterminal = np.array([ch in 'SF' for ch in flat])

policy_uniform = np.full((nS, nA), 1 / nA)

fig, axes = plt.subplots(1, 2, figsize=(9, 4.3))
env_dp.reset(seed=SEED); axes[0].imshow(env_dp.render()); axes[0].axis('off'); axes[0].set_title("FrozenLake 6×6")
n_ = N
for i in range(n_):
    for j in range(n_):
        s = i * n_ + j
        axes[1].add_patch(plt.Rectangle((j, n_ - 1 - i), 1, 1, facecolor=TILE_COLORS[flat[s]], edgecolor='k'))
        axes[1].text(j + .5, n_ - 1 - i + .6, flat[s], ha='center', va='center', fontweight='bold')
        axes[1].text(j + .5, n_ - 1 - i + .28, s, ha='center', va='center', fontsize=9)
axes[1].set_xlim(0, n_); axes[1].set_ylim(0, n_); axes[1].set_aspect('equal'); axes[1].axis('off')
axes[1].set_title("Номери станів")
plt.tight_layout(); plt.show()
print(f"nS={nS}, nA={nA}, ополонки={holes}, ціль={goal}")

# %% [markdown]
# ## Завдання 2. Коефіцієнти дисконтування
#
# Беремо $\gamma_1=0.8$ (короткий «горизонт» — далекі винагороди сильно знецінюються) і $\gamma_2=0.99$ (майже недисконтована задача). Усі розрахунки частини 1 виконуємо для обох значень. Поріг точності для оцінювання й VI — $\theta=10^{-12}$.

# %%
GAMMAS = [0.8, 0.99]
THETA = 1e-12

# %% [markdown]
# ## Завдання 3. Policy Iteration
#
# Кожен цикл: (1) оцінювання поточної політики, $V_{k+1}(s)=\sum_a\pi(a|s)\sum_{s'}p(s'|s,a)[r+\gamma V_k(s')]$, до $\max_s|V_{k+1}-V_k|<\theta$; (2) $Q(s,a)=\sum_{s'}p(s'|s,a)[r+\gamma V(s')]$; (3) покращення $\pi'(s)=\arg\max_aQ(s,a)$. Алгоритм зупиняється, коли політика не змінюється. У таблиці — кількість станів зі зміненою дією та цінність старту $V(s_0)$ політики **до** покращення в цьому циклі.

# %%
PI = {}
for g in GAMMAS:
    PI[g] = policy_iteration(P, g, nonterminal, theta=THETA)
    rows = [{"цикл": h["cycle"], "ітерацій оцінювання": h["n_eval"], "V(s0) до покращення": h["V"][start],
             "змінено дій": len(h["changed"]),
             "стани зі зміною": ", ".join(map(str, h["changed"])) if 0 < len(h["changed"]) < 30 else
                                 ("всі нетермінальні (π0 рівномірна)" if len(h["changed"]) else "—")}
            for h in PI[g]["history"]]
    print(f"\nγ = {g}: стабілізація за {len(PI[g]['history'])} циклів "
          f"(останній цикл лише підтверджує стабільність); V*(s0) = {PI[g]['V'][start]:.6f}")
    display(pd.DataFrame(rows).style.hide(axis="index").format({"V(s0) до покращення": "{:.6f}"}))

# %%
for g in GAMMAS:
    hist = PI[g]["history"]
    k = len(hist)
    fig, axes = plt.subplots(1, k, figsize=(3.0 * k, 3.3))
    axes = np.atleast_1d(axes)
    for ax, h in zip(axes, hist):
        draw_policy(ax, h["actions"], FL_map, title=f"цикл {h['cycle']}: змін {len(h['changed'])}",
                    highlight=set(h["changed"]) if h["cycle"] > 1 else ())
    plt.suptitle(f"Policy Iteration, γ = {g} (рамка — стани, де змінилася дія)", fontweight='bold')
    plt.tight_layout(); plt.show()

# %%
np.savez("CW2_FL_DP_results.npz",
         **{f"PI_g{g}_policy": PI[g]["policy"] for g in GAMMAS},
         **{f"PI_g{g}_V": PI[g]["V"] for g in GAMMAS},
         **{f"PI_g{g}_Q": PI[g]["Q"] for g in GAMMAS})
print("Політики, V та Q PI збережено у CW2_FL_DP_results.npz")

# %% [markdown]
# ## Завдання 4. Value Iteration
#
# $V_{k+1}(s)=\max_a\sum_{s'}p(s'|s,a)[r+\gamma V_k(s')]$, зупинка при $\max_s|V_{k+1}-V_k|<\theta$. Після зупинки обчислюємо $Q$ за остаточним $V$ і визначаємо жадну політику.

# %%
VI = {}
fig, ax = plt.subplots(figsize=(7, 3.2))
for g in GAMMAS:
    V, Q, n_iter, deltas = value_iteration(P, g, theta=THETA)
    actions = greedy_from_q(Q); actions[~nonterminal] = 0
    VI[g] = dict(V=V, Q=Q, n_iter=n_iter, actions=actions, policy=np.eye(nA)[actions])
    ax.semilogy(deltas, label=f"γ = {g}: {n_iter} ітерацій")
    print(f"γ = {g}: VI зупинилася за {n_iter} ітерацій, V*(s0) = {V[start]:.6f}")
ax.axhline(THETA, color='k', ls=':', lw=1); ax.set_xlabel("ітерація k"); ax.set_ylabel(r"$\max_s|V_{k+1}-V_k|$")
ax.set_title("Збіжність Value Iteration"); ax.legend(); ax.grid(alpha=0.3); plt.tight_layout(); plt.show()

# %% [markdown]
# Для $\gamma=0.99$ VI потрібно приблизно в 6.7 раза більше ітерацій, ніж для $\gamma=0.8$ (673 проти 101). Оцінка $\|V_k-V^*\|\le\gamma^k\|V_0-V^*\|$ дала б для $\gamma=0.99$ ще більше. Фактично похибка спадає швидше, бо щокроку частина ймовірності поглинається термінальними станами, і ефективний коефіцієнт стиснення менший за $\gamma$. PI натомість робить лише 2–3 «дорогі» цикли, кожен з яких — повне оцінювання політики (сотні ітерацій).
#
# ## Завдання 5. Порівняння PI і VI

# %%
def compare_pi_vi(PI_res, VI_res, nonterminal, tol=1e-9):
    dV = np.max(np.abs(PI_res["V"] - VI_res["V"]))
    dQ = np.max(np.abs(PI_res["Q"] - VI_res["Q"]))
    diff = np.flatnonzero((PI_res["actions"] != VI_res["actions"]) & nonterminal).tolist()
    Qs = VI_res["Q"]
    ties = {s: np.flatnonzero(Qs[s] >= Qs[s].max() - tol).tolist() for s in np.flatnonzero(nonterminal)}
    multi = {s: a for s, a in ties.items() if len(a) > 1}
    return dV, dQ, diff, multi

for g in GAMMAS:
    dV, dQ, diff, multi = compare_pi_vi(PI[g], VI[g], nonterminal)
    print(f"γ = {g}: max|V_PI − V_VI| = {dV:.2e}, max|Q_PI − Q_VI| = {dQ:.2e}; "
          f"станів з різними діями: {len(diff)} {list(diff)}")
    print(f"        стани з кількома однаково цінними діями (|ΔQ| < 1e-9): "
          + (", ".join(f"{s}: {[ARROWS[a] for a in acts]}" for s, acts in multi.items()) or "немає"))
    for s in diff:
        print(f"        s={s}: PI {ARROWS[PI[g]['actions'][s]]}, VI {ARROWS[VI[g]['actions'][s]]}, "
              f"Q = {np.round(VI[g]['Q'][s], 10)}")

# %% [markdown]
# ## Завдання 6. Вплив коефіцієнта дисконтування

# %%
fig, axes = plt.subplots(1, 4, figsize=(17, 4.4))
dg = np.flatnonzero((VI[0.8]["actions"] != VI[0.99]["actions"]) & nonterminal)
for ax, g in zip(axes[:2], GAMMAS):
    draw_policy(ax, VI[g]["actions"], FL_map, title=f"π* при γ = {g} (рамка — відмінності)", highlight=set(dg))
for ax, g in zip(axes[2:], GAMMAS):
    im = plot_value_heatmap(ax, VI[g]["V"], FL_map, f"V* при γ = {g}")
    plt.colorbar(im, ax=ax, fraction=0.046)
plt.tight_layout(); plt.show()

# %%
print("Стани, де оптимальна дія залежить від γ:", dg.tolist())
for s in dg:
    for g in GAMMAS:
        q = VI[g]["Q"][s]
        print(f"  s={s}, γ={g}: Q* = " + ", ".join(f"{ARROWS[a]} {q[a]:.5f}" for a in range(nA))
              + f"  → {ARROWS[VI[g]['actions'][s]]}")

print("\nПерехресна перевірка: цінність старту кожної оптимальної політики при обох γ")
print(f"{'політика':>12} | " + " | ".join(f"v(s0), γ={g}" for g in GAMMAS))
for g_pol in GAMMAS:
    vals = [exact_value(P, VI[g_pol]["policy"], g)[start] for g in GAMMAS]
    print(f"{'π*(γ=' + str(g_pol) + ')':>12} | " + " | ".join(f"{v:.6f}" for v in vals))

print("\nV*(s0):", {g: round(VI[g]["V"][start], 6) for g in GAMMAS},
      "| відношення V*(s)·(γ2) / V*(s)·(γ1) у старті:", round(VI[0.99]["V"][start] / VI[0.8]["V"][start], 1))

# %% [markdown]
# **Пояснення.** Цінності при $\gamma=0.99$ значно більші за всією картою, бо винагорода за ціль, отримана через десятки кроків, майже не знецінюється. При $\gamma=0.8$ цінність швидко згасає з відстанню до цілі ($0.8^{40}\approx10^{-4}$), тому далекі від цілі стани мають майже нульові $V^*$.
#
# Оптимальні політики при цьому майже однакові: на цій карті кожна ополонка забирає всю майбутню винагороду, а «безпечні» дії існують у кожному нетермінальному стані. Тому за обох $\gamma$ оптимально повністю уникати ризику. Відмінності є лише в кількох станах (див. вище), де різниця $Q^*$ між діями мала. Обидві політики досягають цілі з імовірністю 1 (завдання 7), тож відрізняються лише розподілом часу до цілі: при $\gamma=0.99$ оптимальна політика має менший середній час (63.7 проти 66.0 кроку), а при $\gamma=0.8$ пізні успіхи сильно знецінюються, тому важливіша ймовірність дійти швидко. Перехресна перевірка показує, що втрата від використання «чужої» політики мізерна.
#
# ## Завдання 7. Розподіли станів за оптимальними політиками

# %%
mu0 = np.zeros(nS); mu0[start] = 1.0
fig, ax = plt.subplots(figsize=(8, 3.4))
for g in GAMMAS:
    T = rl.compute_transition_matrix(P, VI[g]["policy"])
    assert rl.validate_transition_matrix(T)
    mus = [mu0]
    for t in range(300):
        mus.append(mus[-1] @ T)
    mus = np.array(mus)
    mu_lim, n_it = rl.evolve_distribution(mu0, T, theta=1e-12, max_iter=50_000)
    transient = [s for s in range(nS) if nonterminal[s]]
    Qm = T[np.ix_(transient, transient)]
    tau = np.linalg.solve(np.eye(len(transient)) - Qm, np.ones(len(transient)))[transient.index(start)]
    print(f"γ = {g}: T коректна; граничний розподіл за {n_it} ітерацій; "
          f"‖μ∞T − μ∞‖ = {np.abs(mu_lim @ T - mu_lim).max():.1e}")
    print(f"        P(ціль) = {mu_lim[goal]:.6f}, P(ополонки) = {mu_lim[holes].sum():.6f} "
          f"{ {h: round(float(mu_lim[h]), 6) for h in holes} }")
    print(f"        P(ціль за 60/100/200 кроків) = {mus[60, goal]:.3f} / {mus[100, goal]:.3f} / {mus[200, goal]:.3f};"
          f" E[кроків до цілі] = {tau:.1f}")
    ax.plot(mus[:, goal], label=f"π*(γ={g})")
ax.set_xlabel("крок t"); ax.set_ylabel("P(ціль до кроку t)"); ax.grid(alpha=0.3); ax.legend()
ax.set_title("Еволюція ймовірності досягнення цілі"); plt.tight_layout(); plt.show()

# %%
g = 0.99
T = rl.compute_transition_matrix(P, VI[g]["policy"])
fig, axes = plt.subplots(1, 5, figsize=(17, 3.6))
mu = mu0.copy(); shown = [1, 5, 20, 50, 100]; t = 0
for ax, k in zip(axes, shown):
    while t < k:
        mu = mu @ T; t += 1
    plot_value_heatmap(ax, mu, FL_map, f"$\\mu_{{{k}}}$, π*(γ={g})", fmt="{:.2f}", cmap="Blues", light_low=True)
plt.tight_layout(); plt.show()

# %% [markdown]
# Оптимальні політики для обох $\gamma$ ніколи не потрапляють в ополонку: імовірність досягнення цілі в границі дорівнює 1. Граничний розподіл зосереджений у стані $G$. Він задовольняє $\mu_\infty T=\mu_\infty$, але не є єдиним стаціонарним розподілом (кожен термінальний стан — окремий поглинальний клас); з іншого старту чи іншої політики граничний розподіл був би іншим. Ціна безпеки — тривалість: у середньому близько 64–66 кроків до цілі, тому для частини 2 ліміт епізоду збільшено до 250 кроків (за 60 кроків, як у КП1, майже половина епізодів обривалася б).

# %% [markdown]
# ---
# # Частина 2. FrozenLake: методи Монте-Карло
#
# ## Завдання 8. Експеримент без моделі
#
# Нове середовище з тією самою картою; агент взаємодіє з ним лише через `reset/step`, **модель `P` не використовується** (результати DP з частини 1 потрібні тільки для порівняння). $\gamma=0.99$ (досліджене в частині 1). Ліміт епізоду $H=250$ кроків. Початкова політика — рівномірна.

# %%
GAMMA_MC = 0.99
H_MC = 250
env_mc = gym.make("FrozenLake-v1", is_slippery=True, desc=FL_map, max_episode_steps=H_MC)
env_mc.reset(seed=SEED)
fl_success = lambda traj: traj[-1][2] > 0

# %% [markdown]
# ## Завдання 9. Аналіз одного успішного епізоду
#
# Генеруємо епізоди за рівномірною політикою до першого успіху (лише для демонстрації; у навчанні враховуються всі епізоди). $G_t$ обчислюємо від кінця: $G_t=R_{t+1}+\gamma G_{t+1}$, $G_T=0$.

# %%
skipped = 0
while True:
    G0, steps, trajectory = rl.run_episode(env_mc, policy_uniform, GAMMA_MC)
    if fl_success(trajectory):
        break
    skipped += 1
returns = compute_returns(trajectory, GAMMA_MC)
fv = first_visit_mask(trajectory)

df_ep = pd.DataFrame(trajectory, columns=["s", "a", "r", "s_next", "terminated", "truncated"])
df_ep.insert(0, "t", np.arange(len(trajectory)))
df_ep["дія"] = df_ep["a"].map(ARROWS)
df_ep["G_t"] = returns
df_ep["перше відвідування (s,a)"] = fv
print(f"Пропущено неуспішних епізодів: {skipped}; довжина успішного епізоду: {steps}")
display(df_ep[["t", "s", "a", "дія", "r", "s_next", "terminated", "G_t", "перше відвідування (s,a)"]]
        .style.hide(axis="index").format({"G_t": "{:.4f}", "r": "{:g}"})
        .apply(lambda r: ['background-color: #fff3b0' if not r["перше відвідування (s,a)"] else '' for _ in r], axis=1))
print(f"G0 (від кінця) = {returns[0]:.6f}; run_episode повернув {G0:.6f}; збіг: {np.isclose(returns[0], G0)};"
      f" γ^(T−1) = {GAMMA_MC ** (steps - 1):.6f}")
print(f"Перших відвідувань пар (s,a): {fv.sum()} з {len(fv)} кроків (жовтим — повторні, для оновлення не використовуються)")

# %% [markdown]
# ## Завдання 10. First-Visit MC Prediction для рівномірної політики
#
# Політику не змінюємо. Для кожного епізоду обчислюємо $G_t$, для першого відвідування $(s,a)$ оновлюємо $N(s,a)\leftarrow N+1$, $Q(s,a)\leftarrow Q+\frac{G_t-Q}{N}$; $V(s)=\sum_a\pi(a|s)Q(s,a)$. Пари з $N(s,a)=0$ мають $Q=0$ як **початкове значення**, а не оцінку. Проміжні оцінки зберігаємо, щоб у завданні 11 простежити збіжність.

# %%
N_PRED = 200_000
CHECKS = [100, 300, 1_000, 3_000, 10_000, 30_000, 100_000, 200_000]
Q_mcp, N_mcp, G0_pred, snaps_pred = mc_prediction(env_mc, policy_uniform, GAMMA_MC, N_PRED, set(CHECKS))
V_mcp = np.sum(policy_uniform * Q_mcp, axis=1)
print(f"Епізодів: {N_PRED}; успішних: {np.sum(G0_pred > 0)} ({np.mean(G0_pred > 0):.4%})")

df_q = pd.DataFrame({"s": np.arange(nS), "клітинка": list(flat)})
for a in range(nA):
    df_q[f"Q_{ARROWS[a]}"] = Q_mcp[:, a]
for a in range(nA):
    df_q[f"N_{ARROWS[a]}"] = N_mcp[:, a]
df_q["V_mc"] = V_mcp
display(df_q.style.hide(axis="index").format({c: "{:.5f}" for c in df_q.columns if c.startswith(("Q_", "V_"))}))

# %%
fig, axes = plt.subplots(1, 2, figsize=(10, 4.3))
im = plot_visits(axes[0], N_mcp, FL_map, "MC Prediction: враховані (перші) відвідування")
plt.colorbar(im, ax=axes[0], fraction=0.046)
im = plot_value_heatmap(axes[1], V_mcp, FL_map, "$V_{mc}(s)$ рівномірної політики", fmt="{:.4f}")
plt.colorbar(im, ax=axes[1], fraction=0.046)
plt.tight_layout(); plt.show()

V_unif_true = exact_value(P, policy_uniform, GAMMA_MC)       # модельне оцінювання — лише для порівняння
plot_expected_G0(G0_pred, reference=V_unif_true[start], ref_label=r"$v_\pi(s_0)$ (модельне оцінювання)",
                 title="MC Prediction (рівномірна політика): доходи епізодів")

# %% [markdown]
# Накопичувальне середнє $G_0$ — це MC-оцінка $v_\pi(s_0)$, бо всі епізоди починаються зі стану 0. Через рідкісні успіхи (≈0.3 % епізодів) воно «стрибає» після кожного успіху й повільно стабілізується.
#
# ## Завдання 11. Якість оцінювання фіксованої політики
#
# Порівнюємо з модельним оцінюванням тієї самої рівномірної політики ($v_\pi=(I-\gamma T^\pi)^{-1}r_\pi$, $q_\pi(s,a)=\sum_{s'}p(s'|s,a)[r+\gamma v_\pi(s')]$). Порівняння коректне, бо політика однакова, епізоди за рівномірною політикою короткі (ліміт $H=250$ практично не спрацьовує) і $Q$ порівнюємо лише для пар з $N>0$.

# %%
Q_unif_true = rl.compute_q_from_v(P, V_unif_true, GAMMA_MC)
rows = []
for k in CHECKS:
    Qk, Nk = snaps_pred[k]
    Vk = np.sum(policy_uniform * Qk, axis=1)
    mask = Nk > 0
    rows.append({"епізодів": k, "пар з N>0": int(mask.sum()),
                 "|V(s0) − v(s0)|": abs(Vk[start] - V_unif_true[start]),
                 "max|V − v| (нетерм.)": np.abs(Vk - V_unif_true)[nonterminal].max(),
                 "сер.|Q − q| (N>0)": np.abs(Qk - Q_unif_true)[mask].mean(),
                 "max|Q − q| (N>0)": np.abs(Qk - Q_unif_true)[mask].max()})
df_conv = pd.DataFrame(rows)
display(df_conv.style.hide(axis="index").format({c: "{:.2e}" for c in df_conv.columns if "|" in c}))

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
axes[0].loglog(df_conv["епізодів"], df_conv["сер.|Q − q| (N>0)"], 'o-', label="сер.|Q − q|")
axes[0].loglog(df_conv["епізодів"], df_conv["max|V − v| (нетерм.)"], 's-', label="max|V − v|")
ref = df_conv["сер.|Q − q| (N>0)"].iloc[2] * np.sqrt(df_conv["епізодів"].iloc[2] / df_conv["епізодів"])
axes[0].loglog(df_conv["епізодів"], ref, 'k:', label=r"$\propto 1/\sqrt{n}$")
axes[0].set_xlabel("кількість епізодів"); axes[0].set_title("Похибка MC Prediction"); axes[0].legend(); axes[0].grid(alpha=.3)
m = N_mcp > 0
sc = axes[1].scatter(Q_unif_true[m], Q_mcp[m], c=np.log10(N_mcp[m]), s=14, cmap="viridis")
lim = [0, max(Q_unif_true[m].max(), Q_mcp[m].max()) * 1.05]
axes[1].plot(lim, lim, 'k--', lw=1); axes[1].set_xlabel("$q_\\pi(s,a)$ модельне"); axes[1].set_ylabel("$Q_{mc}(s,a)$")
axes[1].set_title(f"Q після {N_PRED} епізодів"); plt.colorbar(sc, ax=axes[1], label="log10 N(s,a)")
plt.tight_layout(); plt.show()
print(f"v_π(s0) модельне = {V_unif_true[start]:.6f}, MC = {V_mcp[start]:.6f}")

# %% [markdown]
# Похибка зменшується приблизно як $1/\sqrt n$. Найбільші відхилення мають пари з малими $N(s,a)$ — далекі від старту стани, куди рівномірна політика рідко доходить (правий нижній кут поруч із ціллю): там $q$ найбільші, а спостережень найменше.
#
# ## Завдання 12. First-Visit MC Control
#
# Чергуємо оцінювання $Q$ (перші відвідування, усі епізоди — і успішні, і неуспішні) з $\varepsilon$-жадним покращенням у відвіданих станах: $\pi(a|s)=\varepsilon/|A|+(1-\varepsilon)/|A_{\max}(s)|$ для найкращих дій і $\varepsilon/|A|$ для решти. Основний експеримент: $\varepsilon=0.1$, $100\,000$ навчальних епізодів.

# %%
EPS = 0.1
N_CTRL = 100_000
BLOCK = 2_000
env_mc.reset(seed=SEED + 1)
ctrl = mc_control(env_mc, nS, nA, GAMMA_MC, EPS, N_CTRL, fl_success, block=BLOCK)
h = ctrl["hist"]
last = h.tail(10_000)
print(f"Останні 10 000 навчальних епізодів (ε-жадна політика): успішність {last.success.mean():.2%}, "
      f"сер. G0 {last.G0.mean():.4f}, сер. довжина {last.steps.mean():.1f}, обірвано {last.truncated.mean():.2%}")

# %%
blocks = h.groupby(h.index // BLOCK).agg(success=("success", "mean"), G0=("G0", "mean"), steps=("steps", "mean"))
ks = sorted(ctrl["snaps"])
changes = [np.nan] + [int(np.sum((ctrl["snaps"][b] != ctrl["snaps"][a]) & nonterminal)) for a, b in zip(ks[:-1], ks[1:])]
agree = [int(np.sum((ctrl["snaps"][k] == VI[GAMMA_MC]["actions"]) & nonterminal)) for k in ks]
v_greedy_hist = [exact_value(P, np.eye(nA)[ctrl["snaps"][k]], GAMMA_MC)[start] for k in ks]   # контроль, у навчанні не використовується

fig, axes = plt.subplots(2, 2, figsize=(13, 7))
x = (blocks.index + 1) * BLOCK
axes[0, 0].plot(x, blocks.success); axes[0, 0].set_title(f"Успішність навчальних епізодів (блоки по {BLOCK})")
axes[0, 1].plot(x, blocks.G0, color="darkorange"); axes[0, 1].set_title("Середній $G_0$ навчальних епізодів")
axes[1, 0].plot(ks, changes, 'o-', ms=3, label="змінилось жадних дій за блок")
axes[1, 0].plot(ks, agree, 's-', ms=3, label=f"збіг з π* DP (з {nonterminal.sum()})")
axes[1, 0].set_title("Вибір дій у процесі навчання"); axes[1, 0].legend()
axes[1, 1].plot(ks, v_greedy_hist, label="v(s0) жадної політики (точно, контроль)")
axes[1, 1].axhline(VI[GAMMA_MC]["V"][start], color='k', ls='--', label="$v_*(s_0)$")
axes[1, 1].set_title("Якість жадної політики"); axes[1, 1].legend()
for ax in axes.ravel(): ax.grid(alpha=.3); ax.set_xlabel("навчальних епізодів")
plt.tight_layout(); plt.show()

# %%
fig, axes = plt.subplots(1, 4, figsize=(16, 4))
for ax, k in zip(axes[:3], [2_000, 20_000, N_CTRL]):
    acts = ctrl["snaps"][k]
    draw_policy(ax, acts, FL_map, title=f"жадна за Q після {k} епізодів",
                highlight=set(np.flatnonzero((acts != VI[GAMMA_MC]["actions"]) & nonterminal)))
im = plot_visits(axes[3], ctrl["N"], FL_map, "MC Control: враховані відвідування")
plt.suptitle("Рамка — відмінність від оптимальної політики DP", fontweight='bold')
plt.tight_layout(); plt.show()
plot_expected_G0(h.G0.values, title="MC Control: доходи навчальних епізодів")

# %% [markdown]
# ## Завдання 13. Перевірка жадної політики
#
# Після навчання беремо жадну політику $\pi(s)=\arg\max_aQ(s,a)$ і запускаємо $20\,000$ окремих епізодів **без дослідження ($\varepsilon=0$) і без оновлення $Q$**.

# %%
N_TEST = 20_000
greedy_mc = greedy_from_q(ctrl["Q"]); greedy_mc[~nonterminal] = 0
policy_mc_greedy = np.eye(nA)[greedy_mc]
env_mc.reset(seed=SEED + 2); np.random.seed(SEED + 2)
test_mc = test_policy(env_mc, policy_mc_greedy, GAMMA_MC, N_TEST, fl_success)
display(pd.DataFrame([summarize(test_mc, "MC жадна")]).style.hide(axis="index").format(precision=4))
plot_expected_G0(test_mc.G0.values, title="Перевірка жадної політики MC: доходи епізодів")

# %% [markdown]
# ## Завдання 14. Порівняння MC Control і DP
#
# Оптимальну політику DP ($\gamma=0.99$) перевіряємо в **тих самих умовах**: те саме середовище, $H=250$, $20\,000$ епізодів, без дослідження. Для довідки додаємо рівномірну політику та точні модельні цінності $v(s_0)$.

# %%
env_mc.reset(seed=SEED + 2); np.random.seed(SEED + 2)
test_dp = test_policy(env_mc, VI[GAMMA_MC]["policy"], GAMMA_MC, N_TEST, fl_success)
env_mc.reset(seed=SEED + 2); np.random.seed(SEED + 2)
test_un = test_policy(env_mc, policy_uniform, GAMMA_MC, N_TEST, fl_success)
tab = pd.DataFrame([summarize(test_dp, "DP оптимальна π*"), summarize(test_mc, "MC жадна"),
                    summarize(test_un, "рівномірна")])
tab["v(s0) модельне"] = [VI[GAMMA_MC]["V"][start], exact_value(P, policy_mc_greedy, GAMMA_MC)[start], V_unif_true[start]]
display(tab.style.hide(axis="index").format(precision=4))

diff_states = np.flatnonzero((greedy_mc != VI[GAMMA_MC]["actions"]) & nonterminal)
print(f"Дії MC і DP збігаються в {nonterminal.sum() - len(diff_states)} з {nonterminal.sum()} нетермінальних станів.")
Qs = VI[GAMMA_MC]["Q"]
for s in diff_states:
    print(f"  s={s:2d}: MC {ARROWS[greedy_mc[s]]}, DP {ARROWS[VI[GAMMA_MC]['actions'][s]]}; "
          f"q*(s,MC) − q*(s,DP) = {Qs[s, greedy_mc[s]] - Qs[s].max():+.4f}; N(s,·) = {ctrl['N'][s]}")

fig, axes = plt.subplots(1, 2, figsize=(9, 4.3))
draw_policy(axes[0], VI[GAMMA_MC]["actions"], FL_map, title="DP: π* (γ = 0.99)")
draw_policy(axes[1], greedy_mc, FL_map, title="MC Control: жадна політика", highlight=set(diff_states))
plt.tight_layout(); plt.show()

# %% [markdown]
# ### Вплив кількості навчальних епізодів і дослідження ($\varepsilon$)
#
# Повторюємо MC Control для $\varepsilon\in\{0.05,\,0.1,\,0.3\}$, кожного разу по $100\,000$ епізодів. Після 6 000, 20 000 і 100 000 епізодів фіксуємо жадну політику й оцінюємо її точно за моделлю (лише для аналізу; агент моделі не бачить).

# %%
exp_rows = []
for eps in [0.05, 0.1, 0.3]:
    env_mc.reset(seed=SEED + 10); np.random.seed(SEED + 10)
    res = ctrl if eps == EPS else mc_control(env_mc, nS, nA, GAMMA_MC, eps, N_CTRL, fl_success, block=BLOCK)
    for k in [6_000, 20_000, 100_000]:
        acts = res["snaps"][k]
        exp_rows.append({"ε": eps, "епізодів": k,
                         "v(s0) жадної": exact_value(P, np.eye(nA)[acts], GAMMA_MC)[start],
                         "частка від v*": exact_value(P, np.eye(nA)[acts], GAMMA_MC)[start] / VI[GAMMA_MC]["V"][start],
                         "збіг дій з π*": int(np.sum((acts == VI[GAMMA_MC]["actions"]) & nonterminal)),
                         "успішність навч. (ост. 5000)": res["hist"].success.iloc[k - 5000:k].mean()})
df_exp = pd.DataFrame(exp_rows)
display(df_exp.style.hide(axis="index").format({"ε": "{:.2f}", "v(s0) жадної": "{:.4f}", "частка від v*": "{:.1%}",
                                                 "успішність навч. (ост. 5000)": "{:.1%}"}))

# %% [markdown]
# ### Висновки для FrozenLake
#
# * **DP.** Policy Iteration з рівномірної політики стабілізується дуже швидко. При $\gamma=0.8$ досить одного покращення, другий цикл лише підтверджує стабільність. При $\gamma=0.99$ — двох (у другому циклі змінилися дії в станах 3 і 31), третій цикл підтверджує. Value Iteration до $\theta=10^{-12}$ потребує 101 і 673 ітерацій. Цінності $V^*$ і $Q^*$, знайдені PI та VI, збігаються до $\sim10^{-13}$. Політики відрізняються лише в стані 0, де дії ↓ і → мають однакову $Q^*$, тож обидві оптимальні.
# * **Вплив $\gamma$.** $V^*(s_0)=0.0021$ при $\gamma=0.8$ проти $0.568$ при $\gamma=0.99$: за малого $\gamma$ далека винагорода майже повністю знецінюється. Оптимальні політики відрізняються лише у станах 3 і 31, де $Q^*$ дій дуже близькі. Обидві повністю уникають ополонок ($P(\text{ціль})=1$) і доходять до цілі в середньому за 64–66 кроків. Використання «чужої» оптимальної політики коштує менше 2 % цінності. Отже, на цій карті $\gamma$ змінює насамперед масштаб цінностей, а не стратегію.
# * **MC Prediction.** Похибка оцінок рівномірної політики спадає як $\sim1/\sqrt n$. Після 200 000 епізодів $\max|V-v_\pi|\approx0.013$, середня $|Q-q_\pi|\approx0.003$. Найгірше оцінені пари поблизу цілі: їх рідко відвідують, а $q$ там найбільші.
# * **MC Control** ($\varepsilon=0.1$, 100 000 епізодів) без моделі знайшов політику, що збігається з $\pi^*$ у 27 з 30 станів. Відмінні дії мають $q^*$ менше за оптимальне лише на 0.001–0.008. В однакових умовах перевірки (20 000 епізодів, $H=250$, без дослідження) жадна політика MC має успішність 99.5 % і середній $G_0=0.550\pm0.003$, а $\pi^*$ DP — 99.7 % і $0.568\pm0.002$. Точна цінність MC-політики становить 97 % від $v_*(s_0)$.
# * **Кількість епізодів і дослідження.** Якість жадної політики зростає з кількістю епізодів для всіх $\varepsilon$. Замале дослідження ($\varepsilon=0.05$) уповільнює навчання: після 100 000 епізодів лише 56 % від $v^*$, бо далекі стани рідко відвідуються. Велике $\varepsilon=0.3$ швидко знаходить добру політику (91 % після 20 000 епізодів), але сама навчальна політика рідко досягає цілі (≈14 %), а при сталому $\varepsilon$ точність $Q$ далі зростає повільно. Для кожного $\varepsilon$ виконано лише один запуск (для $\varepsilon=0.1$ взято основний запуск, навчений з іншим seed), тому порядок варіантів орієнтовний: для надійного порівняння потрібні кілька незалежних запусків. У цьому запуску найкращий компроміс між якістю жадної політики й успішністю навчання дав $\varepsilon=0.1$. За сталого $\varepsilon>0$ MC оцінює $\varepsilon$-жадну, а не оптимальну політику, тому точного збігу з $Q^*$ не слід очікувати.

# %% [markdown]
# ---
# # Частина 3. Власне MDP «Сходження на вершину»
#
# Нагадування (КП1): стани 0 — базовий табір (старт), 1 — перевал, 2 — штурмовий табір, 3 — вершина (термінальний, $+100$), 4 — евакуація (термінальний, $-50$); дії $a_0$ — обережний підйом, $a_1$ — ривок, $a_2$ — перечекати.
#
# ![MDP](MDP_climb.png)
#
# Для DP беремо $\gamma_1=0.5$ і $\gamma_2=0.95$ (0.95 — значення з КП1). На відміну від FrozenLake, тут $\gamma$ змінює оптимальну політику: ривок з перевалу дає шанс одразу вийти на вершину, а обережний шлях довший.

# %%
state_names  = {0: 'Базовий табір', 1: 'Перевал', 2: 'Штурмовий табір', 3: 'Вершина', 4: 'Евакуація'}
action_names = {0: 'обережно', 1: 'ривок', 2: 'перечекати'}
P_climb = {
    0: {0: [(0.8, 1,  -2, False), (0.2, 0,  -2, False)],
        1: [(0.4, 2,  -4, False), (0.4, 1,  -4, False), (0.2, 4, -50, True)],
        2: [(1.0, 0,  -1, False)]},
    1: {0: [(0.7, 2,  -2, False), (0.2, 1,  -2, False), (0.1, 0, -2, False)],
        1: [(0.35, 3, 100, True), (0.35, 2, -4, False), (0.3, 4, -50, True)],
        2: [(0.7, 1,  -1, False), (0.3, 0,  -1, False)]},
    2: {0: [(0.6, 3, 100, True), (0.25, 2, -2, False), (0.1, 1, -2, False), (0.05, 4, -50, True)],
        1: [(0.75, 3, 100, True), (0.25, 4, -50, True)],
        2: [(0.8, 2,  -1, False), (0.2, 1,  -1, False)]},
    3: {a: [(1.0, 3, 0, True)] for a in range(3)},
    4: {a: [(1.0, 4, 0, True)] for a in range(3)},
}
nS_c, nA_c = 5, 3
nonterm_c = np.array([True, True, True, False, False])
GAMMAS_C = [0.5, 0.95]

def policy_table(actions):
    return ", ".join(f"{state_names[s]} → {action_names[actions[s]]}" for s in range(3))

# %% [markdown]
# ### DP: Policy Iteration, Value Iteration, порівняння

# %%
PI_c, VI_c = {}, {}
for g in GAMMAS_C:
    PI_c[g] = policy_iteration(P_climb, g, nonterm_c, theta=THETA)
    V, Q, n_iter, _ = value_iteration(P_climb, g, theta=THETA)
    acts = greedy_from_q(Q); acts[~nonterm_c] = 0
    VI_c[g] = dict(V=V, Q=Q, n_iter=n_iter, actions=acts, policy=np.eye(nA_c)[acts])
    print(f"=== γ = {g} ===")
    for hh in PI_c[g]["history"]:
        print(f"  PI цикл {hh['cycle']}: V до покращення = {hh['V'][:3].round(3)}, нова політика: "
              f"{[action_names[a] for a in hh['actions'][:3]]}, змінено станів: {list(hh['changed'])}")
    print(f"  PI: {len(PI_c[g]['history'])} циклів; VI: {n_iter} ітерацій")
    print(f"  max|V_PI − V_VI| = {np.abs(PI_c[g]['V'] - V).max():.1e}, max|Q_PI − Q_VI| = {np.abs(PI_c[g]['Q'] - Q).max():.1e},"
          f" політики збігаються: {np.array_equal(PI_c[g]['actions'][:3], acts[:3])}")
    print(f"  π*: {policy_table(acts)}")
    print(f"  V* = {V[:3].round(3)}")
    display(pd.DataFrame(Q[:3], index=[state_names[s] for s in range(3)],
                         columns=[f"Q*(s, {action_names[a]})" for a in range(3)]).round(3))

# %%
# Як оптимальна дія на перевалі та в штурмовому таборі залежить від γ
gs = np.linspace(0.05, 0.99, 95)
qs1, qs2 = [], []
for g in gs:
    V, Q, *_ = value_iteration(P_climb, g, theta=1e-10)
    qs1.append(Q[1]); qs2.append(Q[2])
qs1, qs2 = np.array(qs1), np.array(qs2)
fig, axes = plt.subplots(1, 2, figsize=(12, 3.6))
for ax, qq, s in [(axes[0], qs1, 1), (axes[1], qs2, 2)]:
    for a in range(3):
        ax.plot(gs, qq[:, a], label=f"Q*({state_names[s]}, {action_names[a]})")
    sw = gs[np.flatnonzero(np.diff(qq.argmax(1)))]
    for x in sw:
        ax.axvline(x, color='k', ls=':', lw=1)
    ax.set_xlabel("γ"); ax.legend(fontsize=8); ax.grid(alpha=.3)
    ax.set_title(f"{state_names[s]}: перемикання оптимальної дії при γ ≈ {', '.join(f'{x:.2f}' for x in sw)}")
for g in GAMMAS_C:
    for ax in axes: ax.axvline(g, color='r', lw=0.8, alpha=0.5)
plt.tight_layout(); plt.show()

# %%
mu0_c = np.eye(nS_c)[0]
for g in GAMMAS_C:
    T = rl.compute_transition_matrix(P_climb, VI_c[g]["policy"])
    mu_lim, n_it = rl.evolve_distribution(mu0_c, T, theta=1e-12, max_iter=10_000)
    Qm = T[:3, :3]; tau = np.linalg.solve(np.eye(3) - Qm, np.ones(3))[0]
    mus = [mu0_c]
    for t in range(5): mus.append(mus[-1] @ T)
    print(f"γ = {g}: π* = {policy_table(VI_c[g]['actions'])}")
    print(f"   T^π* =\n{T}")
    print(f"   μ_1..μ_3: {[m.round(3).tolist() for m in mus[1:4]]}")
    print(f"   граничний розподіл: {mu_lim.round(4)} → P(вершина) = {mu_lim[3]:.4f}, P(евакуація) = {mu_lim[4]:.4f};"
          f" E[тривалість] = {tau:.2f} кроків; ‖μ∞T − μ∞‖ = {np.abs(mu_lim @ T - mu_lim).max():.0e}\n")

# %% [markdown]
# **Вплив $\gamma$ на MDP.** При $\gamma=0.5$ майбутнє знецінюється вдвічі за кожен день, тому з перевалу вигідніше ризикнути ривком ($0.35$ шансу на $+100$ одразу), ніж іти через штурмовий табір ще щонайменше 2 дні. При $\gamma=0.95$ оптимально скрізь іти обережно: ймовірність вершини суттєво вища, а затримка майже не знецінює $+100$. Перемикання на перевалі відбувається при $\gamma\approx0.63$ (на графіку — найближчий вузол сітки 0.62); у штурмовому таборі ривок був би оптимальним лише при $\gamma<0.31$ (графік вище). Отже, тут $\gamma$ змінює і цінності, і оптимальну політику, а на карті FrozenLake — переважно лише цінності.
#
# ### MC: Prediction для рівномірної політики ($\gamma=0.95$)

# %%
GAMMA_C_MC = 0.95
H_C = 100
env_c = MDP(P_climb, initial_state=0, max_steps=H_C)
env_c.reset(seed=SEED)
climb_success = lambda traj: traj[-1][3] == 3

pol_unif_c = np.full((nS_c, nA_c), 1 / nA_c)
CH_C = [100, 1_000, 10_000, 50_000]
Qp_c, Np_c, G0p_c, snaps_c = mc_prediction(env_c, pol_unif_c, GAMMA_C_MC, 50_000, set(CH_C))
v_true_c = exact_value(P_climb, pol_unif_c, GAMMA_C_MC)
q_true_c = rl.compute_q_from_v(P_climb, v_true_c, GAMMA_C_MC)

print("Q_mc (рядки — стани 0..2, стовпці — дії):\n", Qp_c[:3].round(3), "\nN:\n", Np_c[:3])
print("q_π модельне:\n", q_true_c[:3].round(3))
rows = []
for k in CH_C:
    Qk, Nk = snaps_c[k]; Vk = (pol_unif_c * Qk).sum(1)
    rows.append({"епізодів": k, "V_mc(s0)": Vk[0], "v_π(s0)": v_true_c[0],
                 "max|V − v|": np.abs(Vk - v_true_c)[:3].max(), "max|Q − q|": np.abs(Qk - q_true_c)[:3].max()})
display(pd.DataFrame(rows).style.hide(axis="index").format(precision=4))
plot_expected_G0(G0p_c, reference=v_true_c[0], ref_label=r"$v_\pi(s_0)$ модельне",
                 title="MDP, рівномірна політика: доходи епізодів")

# %% [markdown]
# ### MC Control для обох $\gamma$ і перевірка
#
# Навчаємо $\varepsilon$-жадну політику ($\varepsilon=0.1$, $30\,000$ епізодів) окремо для $\gamma=0.5$ і $\gamma=0.95$ і перевіряємо, чи знайде MC без моделі ту саму залежність політики від $\gamma$, що й DP. Перевірка — $20\,000$ епізодів без дослідження та оновлень, для жадної політики MC і для $\pi^*$ DP в однакових умовах.

# %%
ctrl_c, rows = {}, []
for g in GAMMAS_C:
    env_c.reset(seed=SEED + 20); np.random.seed(SEED + 20)
    ctrl_c[g] = mc_control(env_c, nS_c, nA_c, g, 0.1, 30_000, climb_success, block=1_000)
    acts = greedy_from_q(ctrl_c[g]["Q"]); acts[~nonterm_c] = 0
    ctrl_c[g]["greedy"] = acts
    print(f"γ = {g}: MC жадна: {policy_table(acts)}")
    print(f"         DP π*:     {policy_table(VI_c[g]['actions'])}  → збіг: {np.array_equal(acts[:3], VI_c[g]['actions'][:3])}")
    print(f"         Q_mc =\n{ctrl_c[g]['Q'][:3].round(2)}\n         Q*   =\n{VI_c[g]['Q'][:3].round(2)}\n         N = {ctrl_c[g]['N'][:3].tolist()}")
    for name, pol in [("DP π*", VI_c[g]["policy"]), ("MC жадна", np.eye(nA_c)[acts])]:
        env_c.reset(seed=SEED + 30); np.random.seed(SEED + 30)
        r = summarize(test_policy(env_c, pol, g, 20_000, climb_success), f"{name}, γ={g}")
        r["v(s0) модельне"] = exact_value(P_climb, pol, g)[0]
        rows.append(r)
df_c = pd.DataFrame(rows).rename(columns={"успішність": "P(вершина)"})
display(df_c.style.hide(axis="index").format(precision=4))

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 3.5))
for ax, g in zip(axes, GAMMAS_C):
    hh = ctrl_c[g]["hist"]
    b = hh.groupby(hh.index // 1000).agg(success=("success", "mean"), G0=("G0", "mean"))
    ax.plot((b.index + 1) * 1000, b.G0, label="сер. G0 (блоки по 1000)")
    ax.axhline(VI_c[g]["V"][0], color='k', ls='--', label="$v_*(s_0)$ DP")
    ax2 = ax.twinx(); ax2.plot((b.index + 1) * 1000, b.success, color='tab:green', alpha=.6)
    ax2.set_ylabel("P(вершина) у навчанні", color='tab:green')
    ax.set_title(f"MC Control, γ = {g}"); ax.set_xlabel("навчальних епізодів"); ax.legend(loc='lower right'); ax.grid(alpha=.3)
plt.tight_layout(); plt.show()

# %% [markdown]
# ### Висновки для власного MDP
#
# * PI для обох $\gamma$ стабілізується за одне покращення (другий цикл підтверджує); VI потребує 20 ($\gamma=0.5$) і 59 ($\gamma=0.95$) ітерацій; $V$ і $Q$ PI та VI збігаються до $\sim10^{-13}$, політики однакові.
# * **Тут $\gamma$ змінює оптимальну політику.** При $\gamma=0.5$ з перевалу оптимальний ривок: $P(\text{вершина})=0.661$, середня тривалість 2.8 дня. При $\gamma=0.95$ оптимально скрізь іти обережно: $P(\text{вершина})=0.923$, тривалість 4.6 дня. Короткий горизонт виправдовує ризик заради швидкої винагороди, довгий — ні.
# * MC Prediction рівномірної політики збігається до модельних $v_\pi,q_\pi$: після 50 000 епізодів $\max|V-v|\approx0.76$ при $v_\pi(s_0)=31.0$.
# * MC Control ($\varepsilon=0.1$, 30 000 епізодів) **без моделі відтворив залежність політики від $\gamma$**: для обох $\gamma$ жадна політика збігається з $\pi^*$ DP. Тому результати перевірки однакові (та сама політика, той самий seed). Середній $G_0$ перевірки ($11.29\pm0.40$ і $66.74\pm0.49$) узгоджується з $v_*(s_0)$ ($11.23$ і $67.09$). Таблиця $Q_{mc}$ трохи нижча за $Q^*$ (наприклад $63.9$ проти $67.1$ у базовому таборі при $\gamma=0.95$), бо оцінює $\varepsilon$-жадну політику з випадковими ризикованими діями. На вибір дій це не вплинуло, бо розриви між $Q$ тут великі.
# * Порівняно з FrozenLake власне MDP маленьке, епізоди короткі й винагорода частa, тому MC навчається на порядок швидше. На FrozenLake успіх рідкісний і далекий, тому MC потребує десятків тисяч епізодів і достатнього дослідження.

# %% [markdown]
# ---
# # Контрольні запитання (коротко)
#
# 1. DP використовує повну модель $p(s',r\mid s,a)$. MC оцінює $q_\pi$ як середнє спостережених доходів, тому достатньо епізодів взаємодії.
# 2. PI = оцінювання політики (знайти $v_\pi$) + покращення (жадна політика за $q_\pi$); повторюється до стабілізації.
# 3. VI замість повного оцінювання робить одне оновлення за рівнянням оптимальності $V\leftarrow\max_a\sum p[r+\gamma V]$; політика неявно «вшита» в $\max$.
# 4. PI — коли політика не змінюється; VI — коли $\max_s|V_{k+1}-V_k|<\theta$. Менший $\theta$ — точніші $V$, більше ітерацій; завеликий $\theta$ може дати неточну жадну політику при близьких $Q$.
# 5. Більший $\gamma$ збільшує цінності й робить вигіднішими довші, але надійніші шляхи. Зміна $\gamma$ не обов'язково змінює політику (FrozenLake), але може (власне MDP).
# 6. $V_\pi(s)=\sum_a\pi(a\mid s)Q_\pi(s,a)$.
# 7. $\pi(s)=\arg\max_aQ(s,a)$. При рівних максимальних $Q$ будь-який вибір оптимальний, тому методи можуть давати різні, але однаково цінні політики.
# 8. Винагорода $+1$ нараховується на переході в ціль; після завершення епізоду винагород немає, тому $v(G)=0$.
# 9. $T^\pi_{ss'}=\sum_a\pi(a\mid s)p(s'\mid s,a)$. Кожен поглинальний стан — замкнений клас, будь-яка їх суміш стаціонарна.
# 10. $G_t=R_{t+1}+\gamma G_{t+1}$, $G_T=0$; від кінця — один прохід без повторних сум.
# 11. Перше відвідування — перший момент $t$, коли в епізоді трапилась пара $(s,a)$. First-Visit бере лише його, Every-Visit — усі появи.
# 12. $N(s,a)$ — кількість врахованих перших відвідувань. $Q=0$ при $N=0$ — це початкове значення без даних; $Q=0$ при $N>0$ — оцінка (наприклад, усі доходи були нульові).
# 13. $Q\leftarrow Q+(G-Q)/N$ — інкрементне середнє, зберігати попередні доходи не потрібно.
# 14. Prediction оцінює фіксовану політику; Control після кожного епізоду змінює політику на $\varepsilon$-жадну за поточною $Q$.
# 15. Неуспішні епізоди несуть інформацію про низькі доходи ризикованих дій; лише успішні траєкторії дали б завищені, зміщені оцінки (survivorship bias).
# 16. $\varepsilon/|A|$ кожній дії + $(1-\varepsilon)$ найкращим. $\varepsilon=0$ — жадна, $\varepsilon=1$ — рівномірна.
# 17. Оцінку $v_\pi(s_0)$.
# 18. Коли політика однакова і фіксована, оцінки мають достатньо спостережень, а обрізання епізодів не впливає. За $\varepsilon>0$ MC оцінює $\varepsilon$-жадну політику, а не оптимальну, тому $Q\neq Q^*$.
# 19. Окрема серія епізодів жадною політикою; без дослідження й оновлень, щоб оцінити саме знайдену політику, а не процес навчання.
# 20. Обрізати траєкторії на $H$ кроках і рахувати $G_0^{(H)}$; зміщення не перевищує $\gamma^H R_{\max}/(1-\gamma)$, тож $H$ слід брати так, щоб $\gamma^H$ було мале.
