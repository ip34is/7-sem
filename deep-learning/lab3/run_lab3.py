"""
КП3: скрипт-версія ноутбука DRL26_CW3_report.ipynb (код ячеек у тому ж порядку).
Запуск з IDE (PyCharm: Run) або:  python run_lab3.py
Маркери "# %%" дозволяють виконувати по ячейках у режимі Scientific/Jupyter-like.
Спільний код підтягується з ../utils.
"""
import os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))  # відносні шляхи (npz, png) від папки лабораторної

def display(*objs, **kw):  # заміна IPython.display.display для запуску поза Jupyter
    for o in objs:
        print(getattr(o, "data", o))


# %% [markdown]
# # Комп'ютерний практикум № 3
#
# **Виконали:** ІП-34 Скачков Іван, ІП-34 Приходько Роман
#
# **Тема роботи:** пошук оптимальної політики методами SARSA та Q-learning.
#
# **Мета роботи:** опанувати методи керування на основі часових різниць SARSA та Q-learning, реалізувати їх і застосувати у FrozenLake та власному MDP; дослідити вплив кроку навчання $\alpha$ і параметра дослідження $\varepsilon$ на процес навчання та якість отриманих політик.
#
# **Середовища** — ті самі, що в КП1–КП2: FrozenLake $6\times6$ (5 ополонок, ковзання) і власне MDP «Сходження на вершину».
#
# **Зміст**
# * Частина 1. FrozenLake: завдання 1–7.
# * Частина 2. Власне MDP: ті самі етапи.
# * Контрольні запитання.
#
# Потрібні файли: `utils/fdrl26_rl.py`, `utils/fdrl26_fl.py`, `utils/mdp26.py`, а також `CW2_FL_DP_results.npz` (оптимальні політика, $V$ та $Q$ з КП2).

# %%
import gymnasium as gym
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import time

import sys; sys.path.append("..")
from utils import fdrl26_fl as fl
from utils import fdrl26_rl as rl
from utils.mdp26 import MDP

np.set_printoptions(precision=4, suppress=True, linewidth=130)
SEED = 2026

# %% [markdown]
# ---
# # Частина 1. FrozenLake
#
# ## Завдання 1. Середовище, параметри, допоміжні функції
#
# * Карта з КП1–КП2; $\gamma=0.99$ — те саме значення, для якого в КП2 знайдено оптимальну політику (порівняння в завданні 4).
# * Кількість епізодів навчання: **20 000** в кожному експерименті; ліміт епізоду $H=250$ кроків (як у КП2: оптимальна політика доходить до цілі в середньому за ≈64 кроки).
# * Кожен незалежний експеримент починається з **нової нульової таблиці $Q$** і власного seed.
# * Модель `P` агент не використовує. Вона потрібна лише для точної контрольної оцінки отриманих жадібних політик ($v(s_0)$ за матричним рівнянням Беллмана) — щоб порівнювати варіанти без статистичного шуму перевірки.

# %%
FL_map = ['SFFFFF',
          'FHFFHF',
          'FFFFFF',
          'FFHFFF',
          'HFFFFH',
          'FFFFFG']
GAMMA = 0.99
H_FL = 250
N_EPISODES = 20_000

env = gym.make("FrozenLake-v1", is_slippery=True, desc=FL_map, max_episode_steps=H_FL, render_mode="rgb_array")
N = len(FL_map); nS, nA = env.observation_space.n, env.action_space.n
flat = ''.join(FL_map)
start, goal = flat.index('S'), flat.index('G')
nonterminal = np.array([ch in 'SF' for ch in flat])
P_ctrl = env.unwrapped.P          # лише для контрольної оцінки політик, не для навчання

dp = np.load("CW2_FL_DP_results.npz")
pi_star = dp[f"PI_g{GAMMA}_policy"].argmax(axis=1)
V_star, Q_star = dp[f"PI_g{GAMMA}_V"], dp[f"PI_g{GAMMA}_Q"]
print(f"Оптимальна політика КП2 (γ={GAMMA}) завантажена: v*(s0) = {V_star[start]:.4f}")

# %%
ARROWS = {0: '←', 1: '↓', 2: '→', 3: '↑'}
TILE_COLORS = {'S': '#90EE90', 'F': '#ADD8E6', 'H': '#FFB6C1', 'G': '#FFD700'}

def moving_average(x, window):
    x = np.asarray(x, dtype=float); k = np.arange(1, len(x) + 1)
    c = np.r_[0.0, np.cumsum(x)]; left = np.maximum(k - window, 0)
    return (c[k] - c[left]) / (k - left)

def plot_filtered_G0(G0_values, window=500, title="Доходи епізодів та їх ковзне середнє"):
    G0_values = np.asarray(G0_values, dtype=float)
    k = np.arange(1, len(G0_values) + 1)
    f = moving_average(G0_values, window)
    fig, axes = plt.subplots(2, 1, figsize=(10, 5.2), sharex=True)
    axes[0].scatter(k, G0_values, s=4, alpha=0.2, label=r"$G_0(k)$")
    axes[0].plot(k, f, color="darkorange", lw=2, label=f"ковзне середнє (вікно {window})")
    axes[0].set_ylabel("$G_0$"); axes[0].set_title(title); axes[0].legend(loc="upper left")
    axes[1].plot(k, f, color="darkorange"); axes[1].set_ylabel("ковзне середнє $G_0$"); axes[1].set_xlabel("номер епізоду k")
    for ax in axes: ax.grid(alpha=0.3)
    plt.tight_layout(); plt.show()

def plot_learning_comparison(G0_sarsa, G0_qlearning, window_size=250):
    '''Функція з демо КП3: порівняння навчання SARSA та Q-learning за ковзним середнім доходів.'''
    series = {"SARSA": np.asarray(G0_sarsa, dtype=float), "Q-learning": np.asarray(G0_qlearning, dtype=float)}
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for name, values in series.items():
        ax.plot(np.arange(1, len(values) + 1), moving_average(values, window_size), lw=2, label=name)
    ax.set_title(f"Порівняння навчання SARSA та Q-learning (вікно {window_size})")
    ax.set_xlabel("Номер епізоду k"); ax.set_ylabel("Дисконтований дохід (ковзне середнє)")
    ax.grid(alpha=0.3); ax.legend(); plt.tight_layout(); plt.show()

def draw_policy(ax, actions, desc, title="", highlight=()):
    n = len(desc)
    for i in range(n):
        for j in range(n):
            s, ch = i * n + j, desc[i][j]
            ax.add_patch(plt.Rectangle((j, n - 1 - i), 1, 1, facecolor=TILE_COLORS[ch], edgecolor='k', lw=1))
            if s in highlight:
                ax.add_patch(plt.Rectangle((j + .05, n - 1 - i + .05), .9, .9, fill=False, edgecolor='orange', lw=3))
            if ch in 'HG':
                ax.text(j + .5, n - 1 - i + .5, ch, ha='center', va='center', fontsize=11, fontweight='bold')
            else:
                ax.text(j + .5, n - 1 - i + .5, ARROWS[actions[s]], ha='center', va='center', fontsize=16,
                        color='red', fontweight='bold')
    ax.set_xlim(0, n); ax.set_ylim(0, n); ax.set_aspect('equal'); ax.axis('off'); ax.set_title(title, fontsize=10)

def plot_state_visits(ax, visits, desc, title):
    n = len(desc); freq = (visits / visits.sum()).reshape(n, n)
    im = ax.imshow(freq, cmap="magma_r")
    for i in range(n):
        for j in range(n):
            ax.text(j, i, f"{desc[i][j]}\n{freq[i, j]:.3f}", ha='center', va='center', fontsize=7,
                    color='white' if freq[i, j] > freq.max() / 2 else 'k')
    ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title, fontsize=10)
    return im

def exact_value(P, actions, gamma, s0=0):
    pol = np.eye(len(P[0]))[actions]
    T = rl.compute_transition_matrix(P, pol); r = rl.compute_policy_reward_vector(P, pol)
    return np.linalg.solve(np.eye(len(P)) - gamma * T, r)[s0]

def greedy(Q, nonterminal):
    a = np.argmax(Q, axis=1); a[~nonterminal] = 0
    return a

# %% [markdown]
# ### Методи SARSA та Q-learning
#
# $$\text{SARSA:}\quad Q(s,a)\leftarrow Q(s,a)+\alpha\,[\,r+\gamma Q(s',a')-Q(s,a)\,],\qquad a'\sim\varepsilon\text{-greedy}(Q,s'),$$
# $$\text{Q-learning:}\quad Q(s,a)\leftarrow Q(s,a)+\alpha\,[\,r+\gamma\max_bQ(s',b)-Q(s,a)\,].$$
#
# SARSA — **on-policy**: ціль використовує дію $a'$, яку агент справді виконає на наступному кроці (з урахуванням дослідження), тому $Q$ оцінює саму $\varepsilon$-жадібну поведінку. Q-learning — **off-policy**: ціль відповідає жадібному продовженню незалежно від того, яку дію буде вибрано, тому $Q$ прямує до $Q^*$. При `terminated=True` ціль дорівнює $r$ (майбутнього немає). При `truncated=True` епізод обірвано штучно, тому ціль, як і для звичайного кроку, містить оцінку продовження $\gamma Q(s',\cdot)$.
#
# ### Модифікована функція `train_td_control` (завдання 5)
#
# Порівняно з демо-версією внесено зміни:
#
# 1. **Лінійна зміна $\varepsilon$ між епізодами**: новий параметр `epsilon_finish`; якщо він `None`, $\varepsilon$ стале (як раніше). Значення на епізод: `np.linspace(epsilon, epsilon_finish, num_episodes)`, аналогічно до $\alpha$.
# 2. **Лічильник відвідувань станів** `state_visits[nS]`: +1 для початкового стану при кожному `reset()` і для кожного стану, отриманого після `step()` (включно з термінальними).
# 3. Функція повертає трійку `(Q, G0_values, state_visits)`.
# 4. Додано параметр `seed` для відтворюваності незалежних запусків (за замовчуванням `None` — поведінка як раніше).
#
# Решта логіки (вибір $a'$ до оновлення й виконання тієї самої дії на наступному кроці в SARSA, обробка `terminated/truncated`, оновлення $Q$ на місці) — без змін.

# %%
def epsilon_greedy(Q, state, epsilon):
    if np.random.random() < epsilon:
        return int(np.random.randint(Q.shape[1]))
    best_actions = np.flatnonzero(Q[state] == np.max(Q[state]))
    return int(np.random.choice(best_actions))

def sarsa(Q, state, action, reward, next_state, next_action, terminated, *, alpha, gamma):
    td_target = reward if terminated else reward + gamma * Q[next_state, next_action]
    Q[state, action] += alpha * (td_target - Q[state, action])

def q_learning(Q, state, action, reward, next_state, next_action, terminated, *, alpha, gamma):
    td_target = reward if terminated else reward + gamma * np.max(Q[next_state])
    Q[state, action] += alpha * (td_target - Q[state, action])

def train_td_control(env, update_fn, num_episodes, *,
                     alpha_start=0.1, alpha_finish=None,
                     epsilon=0.1, epsilon_finish=None,          # НОВЕ: лінійна зміна ε
                     gamma=0.99, Q=None, seed=None):            # НОВЕ: seed для незалежних запусків
    if not isinstance(num_episodes, (int, np.integer)) or num_episodes < 1:
        raise ValueError("num_episodes має бути додатним цілим числом.")
    if alpha_finish is None:
        alpha_finish = alpha_start
    if epsilon_finish is None:                                  # НОВЕ: стале ε за замовчуванням
        epsilon_finish = epsilon
    for name, v in [("alpha_start", alpha_start), ("alpha_finish", alpha_finish),
                    ("epsilon", epsilon), ("epsilon_finish", epsilon_finish), ("gamma", gamma)]:
        if not 0 <= v <= 1:
            raise ValueError(f"{name} має належати [0, 1].")

    nS_, nA_ = env.observation_space.n, env.action_space.n
    if Q is None:
        Q = np.zeros((nS_, nA_), dtype=float)
    elif Q.shape != (nS_, nA_):
        raise ValueError(f"Q має бути numpy-масивом форми {(nS_, nA_)}.")
    if seed is not None:
        np.random.seed(seed); env.reset(seed=seed)

    G0_values = []
    state_visits = np.zeros(nS_, dtype=np.int64)                # НОВЕ: лічильник відвідувань станів

    schedule = zip(np.linspace(alpha_start, alpha_finish, num_episodes),
                   np.linspace(epsilon, epsilon_finish, num_episodes))
    for alpha, eps in schedule:
        state, _ = env.reset()
        state_visits[state] += 1                                # початковий стан після reset()
        action = epsilon_greedy(Q, state, eps)
        G0, discount = 0.0, 1.0
        while True:
            next_state, reward, terminated, truncated, _ = env.step(action)
            state_visits[next_state] += 1                       # кожен стан після step()
            next_action = None if terminated else epsilon_greedy(Q, next_state, eps)
            update_fn(Q, state, action, reward, next_state, next_action, terminated, alpha=alpha, gamma=gamma)
            G0 += discount * reward
            discount *= gamma
            if terminated or truncated:
                break
            state, action = next_state, next_action
        G0_values.append(float(G0))
    return Q, G0_values, state_visits

def test_greedy(env, actions, gamma, n_episodes, success_fn, seed=None):
    '''Перевірка жадібної політики: ε = 0, таблиця Q не оновлюється.'''
    if seed is not None:
        np.random.seed(seed); env.reset(seed=seed)
    policy = np.eye(env.action_space.n)[actions]
    res = []
    for _ in range(n_episodes):
        G0, steps, traj = rl.run_episode(env, policy, gamma)
        res.append((G0, steps, success_fn(traj), traj[-1][5]))
    return pd.DataFrame(res, columns=["G0", "steps", "success", "truncated"])

fl_success = lambda traj: traj[-1][2] > 0

# %% [markdown]
# ## Завдання 2. SARSA (сталі $\alpha=0.1$, $\varepsilon=0.1$)

# %%
ALPHA0, EPS0 = 0.1, 0.1
t0 = time.time()
Q_sarsa, G0_sarsa, vis_sarsa = train_td_control(env, sarsa, N_EPISODES, alpha_start=ALPHA0, epsilon=EPS0,
                                                gamma=GAMMA, seed=SEED)
print(f"SARSA: {N_EPISODES} епізодів за {time.time() - t0:.1f} с; "
      f"сер. G0 останніх 2000 епізодів = {np.mean(G0_sarsa[-2000:]):.4f}, успішність = {np.mean(np.array(G0_sarsa[-2000:]) > 0):.1%}")
plot_filtered_G0(G0_sarsa, window=500, title="SARSA (α = 0.1, ε = 0.1): доходи епізодів")
a_sarsa = greedy(Q_sarsa, nonterminal)
fig, ax = plt.subplots(figsize=(3.6, 3.6)); draw_policy(ax, a_sarsa, FL_map, "SARSA: жадібна політика"); plt.show()

# %% [markdown]
# ## Завдання 3. Q-learning (ті самі параметри та кількість епізодів)

# %%
t0 = time.time()
Q_ql, G0_ql, vis_ql = train_td_control(env, q_learning, N_EPISODES, alpha_start=ALPHA0, epsilon=EPS0,
                                       gamma=GAMMA, seed=SEED)
print(f"Q-learning: {N_EPISODES} епізодів за {time.time() - t0:.1f} с; "
      f"сер. G0 останніх 2000 епізодів = {np.mean(G0_ql[-2000:]):.4f}, успішність = {np.mean(np.array(G0_ql[-2000:]) > 0):.1%}")
plot_filtered_G0(G0_ql, window=500, title="Q-learning (α = 0.1, ε = 0.1): доходи епізодів")
a_ql = greedy(Q_ql, nonterminal)
fig, ax = plt.subplots(figsize=(3.6, 3.6)); draw_policy(ax, a_ql, FL_map, "Q-learning: жадібна політика"); plt.show()

# %% [markdown]
# ## Завдання 4. Перевірка жадібних політик і порівняння з оптимальною (КП2)
#
# Перевірка: 5 000 епізодів, $\varepsilon=0$, без оновлення $Q$, ті самі умови ($H=250$, однаковий seed) для всіх політик. Дію вважаємо **оптимальною**, якщо $Q^*(s,a)\ge\max_bQ^*(s,b)-10^{-9}$ (у стані 0 дві однаково оптимальні дії).

# %%
N_TEST = 5_000
opt_set = [set(np.flatnonzero(Q_star[s] >= Q_star[s].max() - 1e-9)) for s in range(nS)]
def n_optimal(actions):
    return sum(actions[s] in opt_set[s] for s in range(nS) if nonterminal[s])

rows = []
for name, acts, Qtab in [("SARSA", a_sarsa, Q_sarsa), ("Q-learning", a_ql, Q_ql), ("DP π* (КП2)", pi_star, Q_star)]:
    df = test_greedy(env, acts, GAMMA, N_TEST, fl_success, seed=SEED + 100)
    rows.append({"політика": name, "успішність": df.success.mean(), "сер. G0": df.G0.mean(),
                 "± G0 (95%)": 1.96 * df.G0.std(ddof=1) / np.sqrt(len(df)), "сер. довжина": df.steps.mean(),
                 "обірвано": df.truncated.mean(), "v(s0) точно": exact_value(P_ctrl, acts, GAMMA),
                 "оптимальних дій (з 30)": n_optimal(acts), "max_a Q(s0,a)": Qtab[start].max()})
tab4 = pd.DataFrame(rows)
display(tab4.style.hide(axis="index").format(precision=4))

# %%
fig, axes = plt.subplots(1, 3, figsize=(12, 4.2))
for ax, (name, acts) in zip(axes, [("DP π* (КП2)", pi_star), ("SARSA", a_sarsa), ("Q-learning", a_ql)]):
    bad = {s for s in range(nS) if nonterminal[s] and acts[s] not in opt_set[s]}
    draw_policy(ax, acts, FL_map, f"{name}: неоптимальних дій {len(bad)}", highlight=bad)
plt.suptitle("Рамка — дія не є оптимальною за Q* з КП2", fontweight='bold'); plt.tight_layout(); plt.show()

for name, acts, Qtab in [("SARSA", a_sarsa, Q_sarsa), ("Q-learning", a_ql, Q_ql)]:
    bad = [s for s in range(nS) if nonterminal[s] and acts[s] not in opt_set[s]]
    print(f"{name}: " + "; ".join(f"s={s}: {ARROWS[acts[s]]} замість {''.join(ARROWS[a] for a in opt_set[s])}"
                                   f" (втрата q* = {Q_star[s].max() - Q_star[s, acts[s]]:.4f})" for s in bad))

# Що саме оцінюють таблиці Q: SARSA — ε-жадібну поведінку, Q-learning — оптимальну
def eps_greedy_policy(Q, eps):
    pol = np.full(Q.shape, eps / Q.shape[1]); pol[np.arange(len(Q)), Q.argmax(1)] += 1 - eps
    return pol
v_eps = {}
for name, Qtab in [("SARSA", Q_sarsa), ("Q-learning", Q_ql)]:
    pol = eps_greedy_policy(Qtab, EPS0)
    T = rl.compute_transition_matrix(P_ctrl, pol); r = rl.compute_policy_reward_vector(P_ctrl, pol)
    v_eps[name] = np.linalg.solve(np.eye(nS) - GAMMA * T, r)[start]
print(f"\nmax_a Q_SARSA(s0,a) = {Q_sarsa[start].max():.4f}  ≈  v(s0) ε-жадібної політики (ε=0.1) = {v_eps['SARSA']:.4f}")
print(f"max_a Q_QL(s0,a)    = {Q_ql[start].max():.4f}  ≈  v*(s0) = {V_star[start]:.4f}")

# %%
plot_learning_comparison(G0_sarsa, G0_ql, window_size=1000)

# %% [markdown]
# **Аналіз.** Криві навчання SARSA і Q-learning за однакових параметрів майже збігаються, бо обидва агенти діють $\varepsilon$-жадібно за своїми таблицями. Дохід навчальних епізодів (≈0.27) суттєво нижчий за $v^*(s_0)$, бо 10 % випадкових дій на слизькому льоду іноді ведуть в ополонку. Принципова відмінність — у змісті таблиць. $\max_aQ_{\text{SARSA}}(s_0,a)$ близьке до цінності самої $\varepsilon$-жадібної поведінки, а $\max_aQ_{\text{QL}}(s_0,a)$ — до $v^*(s_0)$, як і має бути для on- та off-policy методів. Жадібні політики обох методів досягають цілі майже завжди. У цьому запуску Q-learning знайшов оптимальну дію в усіх 30 станах, але це результат одного запуску: у серії A з тими самими $\alpha=0.1$, $\varepsilon=0.1$ (завдання 6, три інші seed) Q-learning у середньому не кращий за SARSA (87 % проти 91 % від $v^*$). SARSA помилилася в трьох станах, де різниця $q^*$ між діями мала (≤ 0.015): оцінки за сталих $\alpha$ та $\varepsilon$ ще недостатньо точні, щоб розрізнити такі близькі дії, до того ж SARSA оцінює дії з урахуванням подальших випадкових кроків.
#
# ## Завдання 5. Теплові карти відвідування станів
#
# Функцію `train_td_control` модифіковано вище. Нижче — відносні частоти відвідування станів за весь час навчання.

# %%
fig, axes = plt.subplots(1, 2, figsize=(10, 4.3))
for ax, (name, vis) in zip(axes, [("SARSA", vis_sarsa), ("Q-learning", vis_ql)]):
    im = plot_state_visits(ax, vis, FL_map, f"{name} (α=0.1, ε=0.1): частоти відвідувань")
    plt.colorbar(im, ax=ax, fraction=0.046)
plt.tight_layout(); plt.show()

# Незалежна перевірка лічильника: обгортка середовища сама рахує стани після reset() і step()
class CountingEnv(gym.Wrapper):
    def __init__(self, env):
        super().__init__(env); self.counts = np.zeros(env.observation_space.n, dtype=np.int64)
    def reset(self, **kwargs):
        obs, info = self.env.reset(**kwargs); self.counts[obs] += 1
        return obs, info
    def step(self, action):
        obs, *rest = self.env.step(action); self.counts[obs] += 1
        return (obs, *rest)

env_cnt = CountingEnv(gym.make("FrozenLake-v1", is_slippery=True, desc=FL_map, max_episode_steps=H_FL))
np.random.seed(SEED); env_cnt.reset(seed=SEED); env_cnt.counts[:] = 0     # посів генераторів, потім обнуляємо лічильник обгортки
_, _, vis_chk = train_td_control(env_cnt, sarsa, 500, alpha_start=ALPHA0, epsilon=EPS0, gamma=GAMMA)
print(f"Перевірка лічильника на 500 епізодах SARSA: train_td_control нарахувала {vis_chk.sum()} відвідувань, "
      f"обгортка середовища — {env_cnt.counts.sum()}; збіг по кожному стану: {np.array_equal(vis_chk, env_cnt.counts)}")

# %% [markdown]
# ## Завдання 6. Вплив $\alpha$ та $\varepsilon$
#
# Дві серії для обох методів; кожен варіант — **3 незалежні запуски** (seed 0, 1, 2, нова нульова $Q$), 20 000 епізодів, $\gamma=0.99$, $H=250$.
#
# * **Серія A (вплив $\alpha$):** стале $\varepsilon=0.1$; $\alpha\in\{0.01,\,0.1,\,0.5\}$ і лінійне зменшення $\alpha:0.5\to0.01$.
# * **Серія B (вплив $\varepsilon$):** однаковий режим $\alpha$ — лінійне зменшення $0.5\to0.01$; $\varepsilon\in\{0.01,\,0.1,\,0.3\}$ і лінійне зменшення $\varepsilon:1.0\to0.01$.
#
# Для кожного запуску: крива навчання, перевірка жадібної політики (1 000 епізодів без дослідження), точна $v(s_0)$ жадібної політики, кількість оптимальних дій.

# %%
N_SEEDS = 3
N_TEST_SERIES = 1_000

def run_series(variants, env, success_fn, P_model, nonterm, gamma, n_episodes, s0, opt_sets, n_test, seeds=range(N_SEEDS)):
    results = []
    for method_name, fn in [("SARSA", sarsa), ("Q-learning", q_learning)]:
        for label, kw in variants:
            for seed in seeds:
                Q, G0, vis = train_td_control(env, fn, n_episodes, gamma=gamma, seed=seed, **kw)
                acts = greedy(Q, nonterm)
                test = test_greedy(env, acts, gamma, n_test, success_fn, seed=1000 + seed)
                results.append(dict(method=method_name, variant=label, seed=seed, G0=np.array(G0), visits=vis,
                                    actions=acts, Q=Q,
                                    v_exact=exact_value(P_model, acts, gamma, s0),
                                    test_success=test.success.mean(), test_G0=test.G0.mean(),
                                    test_steps=test.steps.mean(),
                                    n_opt=sum(acts[s] in opt_sets[s] for s in range(len(nonterm)) if nonterm[s]),
                                    train_G0_last=np.mean(G0[-2000:])))
    return results

def summarize_series(results, v_star, n_nonterm):
    df = pd.DataFrame([{k: r[k] for k in ["method", "variant", "seed", "v_exact", "test_success", "test_G0",
                                          "test_steps", "n_opt", "train_G0_last"]} for r in results])
    agg = df.groupby(["method", "variant"], sort=False).agg(
        v_mean=("v_exact", "mean"), v_std=("v_exact", "std"),
        test_success=("test_success", "mean"), test_G0=("test_G0", "mean"),
        test_steps=("test_steps", "mean"), n_opt=("n_opt", "mean"), train_G0=("train_G0_last", "mean")).reset_index()
    agg["v / v*"] = agg.v_mean / v_star
    agg = agg.rename(columns={"v_mean": "v(s0) жадібної, сер.", "v_std": "std за запусками",
                              "test_success": "успішність перевірки", "test_G0": "G0 перевірки",
                              "test_steps": "довжина перевірки", "n_opt": f"оптим. дій (з {n_nonterm})",
                              "train_G0": "G0 навчання (ост. 2000)"})
    return df, agg

def plot_series_curves(results, title, window=1000):
    variants = list(dict.fromkeys(r["variant"] for r in results))
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.2), sharey=True)
    for ax, method in zip(axes, ["SARSA", "Q-learning"]):
        for i, v in enumerate(variants):
            curves = np.array([moving_average(r["G0"], window) for r in results if r["method"] == method and r["variant"] == v])
            k = np.arange(1, curves.shape[1] + 1)
            ax.plot(k, curves.mean(0), color=f"C{i}", lw=2, label=v)
            ax.fill_between(k, curves.min(0), curves.max(0), color=f"C{i}", alpha=0.15)
        ax.set_title(f"{method}: {title}"); ax.set_xlabel("епізод"); ax.grid(alpha=.3)
    axes[0].set_ylabel(f"ковзне середнє $G_0$ (вікно {window})"); axes[1].legend(fontsize=9)
    plt.tight_layout(); plt.show()

fmt_series = {"v(s0) жадібної, сер.": "{:.4f}", "std за запусками": "{:.4f}", "успішність перевірки": "{:.1%}",
              "G0 перевірки": "{:.4f}", "довжина перевірки": "{:.1f}", "v / v*": "{:.1%}", "G0 навчання (ост. 2000)": "{:.4f}"}

# %% [markdown]
# ### Серія A: вплив кроку навчання $\alpha$ ($\varepsilon=0.1$)

# %%
variants_A = [("α=0.01", dict(alpha_start=0.01, epsilon=0.1)),
              ("α=0.1",  dict(alpha_start=0.1,  epsilon=0.1)),
              ("α=0.5",  dict(alpha_start=0.5,  epsilon=0.1)),
              ("α: 0.5→0.01", dict(alpha_start=0.5, alpha_finish=0.01, epsilon=0.1))]
t0 = time.time()
res_A = run_series(variants_A, env, fl_success, P_ctrl, nonterminal, GAMMA, N_EPISODES, start, opt_set, N_TEST_SERIES)
print(f"Серія A: {len(res_A)} запусків за {time.time() - t0:.0f} с")
df_A, agg_A = summarize_series(res_A, V_star[start], nonterminal.sum())
display(agg_A.style.hide(axis="index").format(fmt_series))
plot_series_curves(res_A, "вплив α (ε = 0.1)")

# %% [markdown]
# ### Серія B: вплив параметра дослідження $\varepsilon$ ($\alpha: 0.5\to0.01$)

# %%
variants_B = [("ε=0.01", dict(alpha_start=0.5, alpha_finish=0.01, epsilon=0.01)),
              ("ε=0.1",  dict(alpha_start=0.5, alpha_finish=0.01, epsilon=0.1)),
              ("ε=0.3",  dict(alpha_start=0.5, alpha_finish=0.01, epsilon=0.3)),
              ("ε: 1.0→0.01", dict(alpha_start=0.5, alpha_finish=0.01, epsilon=1.0, epsilon_finish=0.01))]
t0 = time.time()
res_B = run_series(variants_B, env, fl_success, P_ctrl, nonterminal, GAMMA, N_EPISODES, start, opt_set, N_TEST_SERIES)
print(f"Серія B: {len(res_B)} запусків за {time.time() - t0:.0f} с")
df_B, agg_B = summarize_series(res_B, V_star[start], nonterminal.sum())
display(agg_B.style.hide(axis="index").format(fmt_series))
plot_series_curves(res_B, "вплив ε (α: 0.5→0.01)")

# %%
# Розкид за незалежними запусками: точна v(s0) жадібної політики кожного запуску
fig, axes = plt.subplots(1, 2, figsize=(14, 3.8), sharey=True)
for ax, (df, title) in zip(axes, [(df_A, "Серія A (α)"), (df_B, "Серія B (ε)")]):
    variants = list(dict.fromkeys(df.variant))
    for m_i, method in enumerate(["SARSA", "Q-learning"]):
        for v_i, v in enumerate(variants):
            vals = df[(df.method == method) & (df.variant == v)].v_exact
            ax.scatter(np.full(len(vals), v_i + (m_i - 0.5) * 0.25), vals, color=f"C{m_i}", s=30,
                       label=method if v_i == 0 else None)
    ax.axhline(V_star[start], color='k', ls='--', lw=1, label="$v^*(s_0)$")
    ax.set_xticks(range(len(variants))); ax.set_xticklabels(variants); ax.set_title(title); ax.grid(alpha=.3)
axes[0].set_ylabel("v(s0) жадібної політики (точно)"); axes[1].legend()
plt.tight_layout(); plt.show()

# %%
# Теплові карти для найпоказовіших варіантів (seed 0)
show = [("SARSA", "ε=0.01", res_B), ("SARSA", "ε=0.3", res_B), ("SARSA", "ε: 1.0→0.01", res_B),
        ("Q-learning", "ε=0.01", res_B), ("Q-learning", "ε=0.3", res_B), ("Q-learning", "ε: 1.0→0.01", res_B)]
fig, axes = plt.subplots(2, 3, figsize=(14, 9))
for ax, (method, v, res) in zip(axes.ravel(), show):
    r = next(r for r in res if r["method"] == method and r["variant"] == v and r["seed"] == 0)
    im = plot_state_visits(ax, r["visits"], FL_map, f"{method}, {v}\nv(s0) жадібної = {r['v_exact']:.3f}")
plt.suptitle("Відносні частоти відвідування станів за навчання (α: 0.5→0.01, seed 0)", fontweight='bold')
plt.tight_layout(); plt.show()

fig, axes = plt.subplots(2, 4, figsize=(15, 8))
for row, method in enumerate(["SARSA", "Q-learning"]):
    for col, (v, _) in enumerate(variants_B):
        r = next(r for r in res_B if r["method"] == method and r["variant"] == v and r["seed"] == 0)
        bad = {s for s in range(nS) if nonterminal[s] and r["actions"][s] not in opt_set[s]}
        draw_policy(axes[row, col], r["actions"], FL_map, f"{method}, {v}: неоптим. {len(bad)}", highlight=bad)
plt.suptitle("Жадібні політики серії B (seed 0); рамка — неоптимальна дія", fontweight='bold')
plt.tight_layout(); plt.show()

# %% [markdown]
# ## Завдання 7. Аналіз результатів і висновки
#
# **Базове порівняння (α = 0.1, ε = 0.1).** Криві навчання SARSA і Q-learning майже збігаються: дохід навчальних епізодів ≈ 0.27–0.28 при $v^*(s_0)=0.568$, бо 10 % випадкових дій на слизькому льоду іноді ведуть в ополонку. Після перевірки без дослідження жадібна політика Q-learning виявилася оптимальною в усіх 30 станах: $v(s_0)=0.5676=v^*$, успішність 99.8 % (це один запуск: у серії A з тими самими параметрами Q-learning у середньому не кращий за SARSA — 87 % проти 91 % від $v^*$). SARSA має 3 неоптимальні дії з малими втратами ($\Delta q^*\le0.015$), $v(s_0)=0.534$. Головна різниця — у змісті таблиць: $\max_aQ_{\text{SARSA}}(s_0,a)=0.25$ близьке до цінності ε-жадібної поведінки (0.27), а $\max_aQ_{\text{QL}}(s_0,a)=0.58$ — до $v^*$. SARSA (on-policy) оцінює і покращує саме ту поведінку, яку виконує, з урахуванням випадкових дій. Q-learning (off-policy) оцінює жадібне продовження.
#
# **Вплив $\alpha$ (серія A, ε = 0.1, 3 запуски).**
# * $\alpha=0.01$ — надто повільно: за 20 000 епізодів винагорода цілі не встигає «дійти» до старту (≈ 60 кроків), тож жадібна політика дає лише 7–9 % від $v^*$.
# * $\alpha=0.1$ — добре навчання (87–91 % від $v^*$, успішність ≈ 97–99 %).
# * $\alpha=0.5$ — швидкий старт, але нестійкість: оцінки «стрибають» за останнім результатом у стохастичному середовищі. Розкид між запусками великий ($\sigma_v\approx0.15$–0.20), у середньому лише 44–65 % від $v^*$, а криві навчання виходять на плато значно нижче.
# * Лінійне зменшення $\alpha: 0.5\to0.01$ — найкраще й найстабільніше для обох методів (97–98 % від $v^*$, $\sigma_v\approx0.01$). Великі кроки на початку швидко поширюють винагороду, малі в кінці усереднюють шум переходів.
#
# **Вплив $\varepsilon$ (серія B, α: 0.5 → 0.01).**
# * За вдалого розкладу $\alpha$ усі варіанти дають добрі жадібні політики (95–99 % від $v^*$), але навчальна поведінка відрізняється кардинально. Дохід навчальних епізодів: ≈ 0.50–0.52 при $\varepsilon=0.01$, ≈ 0.08–0.09 при $\varepsilon=0.3$.
# * Теплові карти (seed 0): при $\varepsilon=0.01$ відвідування розподілені по більшій частині карти (найчастіша клітинка — лише 6–9 % відвідувань): на слизькому льоду ковзання «розкидає» агента навіть за майже жадібної поведінки. При $\varepsilon=0.3$ майже половина відвідувань (45–51 %) припадає на шість клітинок біля старту, сам старт — 15–19 %: випадкові дії часто ведуть в ополонку 7, і епізоди короткі. Лінійне $\varepsilon: 1\to0.01$ на початку поводиться як випадкова політика, тому теж часто перебуває біля старту (15–17 %), а наприкінці — майже жадібно.
# * Q-learning з $\varepsilon=0.01$ менш стабільний ($\sigma_v=0.04$, один запуск із помітно гіршою політикою): частину дій майже не перевірено. Найкращий результат — Q-learning з $\varepsilon: 1\to0.01$: 99.4 % від $v^*$, 29 із 30 оптимальних дій, $\sigma_v=0.003$.
# * SARSA за великого $\varepsilon$ трохи гірша (95 % при $\varepsilon=0.3$): як on-policy метод вона знаходить політику, найкращу *з урахуванням* випадкових дій, а не жадібно-оптимальну.
#
# **Зв'язок з умовами збіжності.** Стале $\alpha$ не задовольняє умову Роббінса–Монро ($\sum\alpha_n^2=\infty$), тому оцінки коливаються; при $\alpha=0.5$ це й видно. Лінійне зменшення до 0.01 за скінченну кількість епізодів теж формально не задовольняє ці умови. До того ж крок задається за номером епізоду, а не за номером оновлення пари $(s,a)$: рідко відвідувані пари отримують мало оновлень ще з великим $\alpha$, а потім їхні оцінки «заморожуються». Стале $\varepsilon$ не є GLIE, тому SARSA збігається до найкращої ε-м'якої політики (що й видно з $Q_{\text{SARSA}}(s_0)$). Q-learning за сталого $\varepsilon$ теоретично збігається до $Q^*$, і його $Q(s_0)$ справді близьке до $v^*$. Гарантії стосуються границі нескінченного навчання з нескінченними відвідуваннями кожної пари. За 20 000 епізодів зменшення $\alpha$ і $\varepsilon$ саме по собі оптимальності не гарантує: у кількох запусках залишилися неоптимальні дії в рідко відвідуваних станах або в станах із дуже близькими $q^*$.

# %% [markdown]
# ---
# # Частина 2. Власне MDP «Сходження на вершину»
#
# Стани: 0 — базовий табір (старт), 1 — перевал, 2 — штурмовий табір, 3 — вершина ($+100$, термінальний), 4 — евакуація ($-50$, термінальний). Дії: $a_0$ — обережно, $a_1$ — ривок, $a_2$ — перечекати. $\gamma=0.95$ (як у КП1–КП2), ліміт епізоду $H=100$ (як у КП2; у КП1 було $H=30$). Оптимальна політика (КП2, DP): скрізь $a_0$, $v^*=(67.09,\,74.14,\,83.73)$.
#
# ![MDP](MDP_climb.png)
#
# Епізоди тут короткі (≈3–5 кроків), тому беремо **3 000 навчальних епізодів** на запуск і **5 незалежних запусків** на варіант.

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
GAMMA_C, H_C, N_EP_C = 0.95, 100, 3_000

class MDPEnv(MDP):
    '''Клас MDP з КП1 + атрибути .n у просторах (як у Gymnasium), потрібні train_td_control.'''
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.observation_space = _Space(self.n_states); self.action_space = _Space(self.n_actions)

class _Space:
    '''Мінімальний дискретний простір: підтримує .n, `in` та ітерацію.'''
    def __init__(self, n): self.n = n
    def __contains__(self, x): return isinstance(x, (int, np.integer)) and 0 <= x < self.n
    def __iter__(self): return iter(range(self.n))
    def __len__(self): return self.n

env_c = MDPEnv(P_climb, initial_state=0, max_steps=H_C)
nS_c, nA_c = env_c.n_states, env_c.n_actions
nonterm_c = np.array([True, True, True, False, False])
climb_success = lambda traj: traj[-1][3] == 3

# DP-еталон (як у КП2): value iteration
V = np.zeros(nS_c)
for _ in range(5000):
    Qs_c = rl.compute_q_from_v(P_climb, V, GAMMA_C); V = Qs_c.max(1)
V_star_c, Q_star_c = V, rl.compute_q_from_v(P_climb, V, GAMMA_C)
pi_star_c = greedy(Q_star_c, nonterm_c)
opt_set_c = [set(np.flatnonzero(Q_star_c[s] >= Q_star_c[s].max() - 1e-9)) for s in range(nS_c)]
print("π* (DP):", [action_names[a] for a in pi_star_c[:3]], " v* =", V_star_c[:3].round(2))
print("Q* =\n", Q_star_c[:3].round(2))

# %% [markdown]
# ### SARSA і Q-learning з базовими параметрами ($\alpha=0.1$, $\varepsilon=0.1$)

# %%
Qc_s, G0c_s, visc_s = train_td_control(env_c, sarsa, N_EP_C, alpha_start=0.1, epsilon=0.1, gamma=GAMMA_C, seed=SEED)
Qc_q, G0c_q, visc_q = train_td_control(env_c, q_learning, N_EP_C, alpha_start=0.1, epsilon=0.1, gamma=GAMMA_C, seed=SEED)
plot_learning_comparison(G0c_s, G0c_q, window_size=200)

rows = []
for name, Qt in [("SARSA", Qc_s), ("Q-learning", Qc_q)]:
    acts = greedy(Qt, nonterm_c)
    df = test_greedy(env_c, acts, GAMMA_C, 5_000, climb_success, seed=SEED + 100)
    rows.append({"метод": name, "жадібна політика": ", ".join(action_names[a] for a in acts[:3]),
                 "= π*": all(acts[s] in opt_set_c[s] for s in range(3)),
                 "P(вершина) перевірки": df.success.mean(), "сер. G0 перевірки": df.G0.mean(),
                 "v(s0) точно": exact_value(P_climb, acts, GAMMA_C), "max_a Q(s0,a)": Qt[0].max()})
    print(f"{name}: Q =\n{Qt[:3].round(2)}")
df = test_greedy(env_c, pi_star_c, GAMMA_C, 5_000, climb_success, seed=SEED + 100)
rows.append({"метод": "DP π* (КП2)", "жадібна політика": ", ".join(action_names[a] for a in pi_star_c[:3]), "= π*": True,
             "P(вершина) перевірки": df.success.mean(), "сер. G0 перевірки": df.G0.mean(),
             "v(s0) точно": V_star_c[0], "max_a Q(s0,a)": Q_star_c[0].max()})
display(pd.DataFrame(rows).style.hide(axis="index").format(precision=3))

fig, axes = plt.subplots(1, 2, figsize=(10, 3))
for ax, (name, vis) in zip(axes, [("SARSA", visc_s), ("Q-learning", visc_q)]):
    ax.bar([state_names[s] for s in range(nS_c)], vis / vis.sum(), color=['C0', 'C0', 'C0', 'gold', 'C3'])
    ax.set_title(f"{name}: відносні частоти відвідувань"); ax.tick_params(axis='x', rotation=20)
plt.tight_layout(); plt.show()

# %% [markdown]
# ### Серії експериментів для MDP (5 запусків на варіант)

# %%
variants_A_c = [("α=0.01", dict(alpha_start=0.01, epsilon=0.1)),
                ("α=0.1",  dict(alpha_start=0.1,  epsilon=0.1)),
                ("α=0.5",  dict(alpha_start=0.5,  epsilon=0.1)),
                ("α: 0.5→0.01", dict(alpha_start=0.5, alpha_finish=0.01, epsilon=0.1))]
variants_B_c = [("ε=0.01", dict(alpha_start=0.5, alpha_finish=0.01, epsilon=0.01)),
                ("ε=0.1",  dict(alpha_start=0.5, alpha_finish=0.01, epsilon=0.1)),
                ("ε=0.3",  dict(alpha_start=0.5, alpha_finish=0.01, epsilon=0.3)),
                ("ε: 1.0→0.01", dict(alpha_start=0.5, alpha_finish=0.01, epsilon=1.0, epsilon_finish=0.01))]
seeds_c = range(5)
res_Ac = run_series(variants_A_c, env_c, climb_success, P_climb, nonterm_c, GAMMA_C, N_EP_C, 0, opt_set_c, 1000, seeds_c)
res_Bc = run_series(variants_B_c, env_c, climb_success, P_climb, nonterm_c, GAMMA_C, N_EP_C, 0, opt_set_c, 1000, seeds_c)
fmt_c = dict(fmt_series); fmt_c.update({"v(s0) жадібної, сер.": "{:.2f}", "std за запусками": "{:.2f}",
                                        "G0 перевірки": "{:.2f}", "G0 навчання (ост. 2000)": "{:.2f}"})
for title, res in [("Серія A (вплив α, ε = 0.1)", res_Ac), ("Серія B (вплив ε, α: 0.5→0.01)", res_Bc)]:
    df_, agg_ = summarize_series(res, V_star_c[0], 3)
    agg_["частка запусків з π*"] = df_.groupby(["method", "variant"], sort=False).n_opt.apply(lambda x: np.mean(x == 3)).values
    agg_["сер. |Q(s0,·) − Q*(s0,·)|"] = [np.mean([np.abs(r["Q"][0] - Q_star_c[0]).mean() for r in res
                                                  if r["method"] == m and r["variant"] == v]) for m, v in zip(agg_.method, agg_.variant)]
    print(title)
    display(agg_.drop(columns=["довжина перевірки"]).style.hide(axis="index").format(fmt_c | {"частка запусків з π*": "{:.0%}",
                                                                              "сер. |Q(s0,·) − Q*(s0,·)|": "{:.2f}"}))
plot_series_curves(res_Ac, "MDP, вплив α", window=200)
plot_series_curves(res_Bc, "MDP, вплив ε", window=200)

# %%
fig, axes = plt.subplots(1, 4, figsize=(16, 3))
for ax, v in zip(axes, [v for v, _ in variants_B_c]):
    w = 0.38
    for m_i, method in enumerate(["SARSA", "Q-learning"]):
        r = next(r for r in res_Bc if r["method"] == method and r["variant"] == v and r["seed"] == 0)
        ax.bar(np.arange(nS_c) + (m_i - 0.5) * w, r["visits"] / r["visits"].sum(), width=w, label=method)
    ax.set_xticks(range(nS_c)); ax.set_xticklabels(["s0", "s1", "s2", "верш.", "евак."]); ax.set_title(f"MDP, {v}")
axes[0].set_ylabel("відносна частота"); axes[-1].legend(fontsize=8)
plt.suptitle("Частоти відвідування станів (seed 0)", fontweight='bold', y=1.03); plt.tight_layout(); plt.show()

# %% [markdown]
# ### Висновки для власного MDP
#
# * Обидва методи з базовими параметрами знайшли оптимальну політику (скрізь «обережно», $v(s_0)=67.09$, перевірка: $P(\text{вершина})=0.922$). Таблиці знову відрізняються змістом: $\max_aQ_{\text{SARSA}}(s_0)=63.5$ — нижче за $v^*=67.1$, бо враховує випадкові ризиковані дії. $Q_{\text{QL}}(s_0)=70.3$ — близько до $v^*$, але зі шумом сталого $\alpha$.
# * **Вплив $\alpha$** якісно схожий на FrozenLake: стале велике $\alpha$ нестабільне, лінійне зменшення — найкраще. При $\alpha=0.5$ лише 60 % запусків дають $\pi^*$, середня цінність 46–48 % від $v^*$: один результат $+100$ чи $-50$ сильно зсуває оцінку порівняно з невеликою різницею $Q^*$ між діями (≈4–7). Натомість мале $\alpha=0.01$ тут працює значно краще, ніж на FrozenLake (82–92 % від $v^*$ проти 7–9 %), бо винагорода близько, а епізоди короткі. Проте самі оцінки при $\alpha=0.01$ повільні й неточні (похибка $|Q(s_0,\cdot)-Q^*|\approx14$–23). Найточніші таблиці дає лінійне зменшення $\alpha$ (особливо в Q-learning: похибка ≈ 3).
# * **Вплив $\varepsilon$:** за розкладу $\alpha: 0.5\to0.01$ майже всі варіанти знаходять $\pi^*$ у всіх 5 запусках. Розрив між $Q^*$ дій тут великий, тож навіть неточні оцінки дають правильний вибір. Але за $\varepsilon=0.01$ оцінки *невибраних* дій лишаються грубими (похибка $Q(s_0,\cdot)$ ≈ 14–17 проти ≈ 3 для Q-learning з $\varepsilon\ge0.1$). Без дослідження агент не дізнається справжньої цінності альтернатив.
# * Головна відмінність від FrozenLake: короткі епізоди і часта винагорода, тому для навчання досить 3 000 епізодів. Абсолютний масштаб винагород ($+100/-50$ проти $+1$ у FrozenLake) сам по собі на навчання не впливає: якщо помножити всі винагороди на константу, $Q$ помножиться на неї ж, а вибір дій не зміниться. Важливе співвідношення між розкидом результатів і різницею $Q^*$ між діями.

# %% [markdown]
# ---
# # Контрольні запитання (коротко)
#
# 1. TD оновлює оцінку після кожного кроку, використовуючи власну оцінку наступного стану (bootstrapping); MC чекає кінця епізоду і використовує повний дохід $G_t$.
# 2. SARSA: $Q\leftarrow Q+\alpha[r+\gamma Q(s',a')-Q]$; Q-learning: $Q\leftarrow Q+\alpha[r+\gamma\max_bQ(s',b)-Q]$. Ціль SARSA — цінність фактично вибраної наступної дії, Q-learning — найкращої.
# 3. SARSA оцінює ту саму ($\varepsilon$-жадібну) політику, за якою діє — on-policy; Q-learning діє $\varepsilon$-жадібно, а оцінює жадібну — off-policy.
# 4. За оцінками $Q(s',\cdot)$ наступного стану; цю ж дію виконують на наступному кроці, інакше ціль не відповідала б реальній поведінці.
# 5. `terminated`: ціль $=r$ (майбутнього немає); `truncated`: епізод штучно обірвано, тому ціль містить $\gamma Q(s',\cdot)$.
# 6. Більший $\alpha$ — швидше, але шумніше; надто великий — оцінки «стрибають» за останніми результатами (особливо в стохастичному середовищі); надто малий — повільне поширення винагороди.
# 7. $\sum_n\alpha_n(s,a)=\infty$, $\sum_n\alpha_n^2(s,a)<\infty$; кожна пара оновлюється з різною частотою, тому умови стосуються послідовності кроків саме цієї пари.
# 8. Баланс дослідження/використання; $\varepsilon=0$ — лише жадібні дії, $\varepsilon=1$ — випадкові.
# 9. GLIE: кожна пара відвідується нескінченно часто, а політика в границі жадібна ($\varepsilon\to0$). SARSA оцінює поточну поведінку; без $\varepsilon\to0$ вона збігається до найкращої $\varepsilon$-м'якої політики, а не до оптимальної.
# 10. Так, при достатніх відвідуваннях і умовах на $\alpha$ $Q\to Q^*$; але поведінка під час навчання лишається $\varepsilon$-жадібною, тобто неоптимальною.
# 11. Граничні теореми стосуються нескінченного навчання; за скінченну кількість епізодів частину пар оновлено мало, а зменшені $\alpha,\varepsilon$ «заморожують» неточні оцінки.
# 12. Щоб оцінити саме отриману жадібну політику, а не процес навчання з випадковими діями.
# 13. Ковзне середнє згладжує шум доходів окремих епізодів; більше вікно — гладша, але більш запізнена крива.
# 14. Які стани агент справді відвідує і наскільки широко досліджує середовище; порівнюючи карти для різних $\varepsilon$, видно вплив дослідження. У нашому слизькому FrozenLake великий $\varepsilon$ концентрує відвідування біля старту (ранні падіння в ополонки), а за малого $\varepsilon$ агент частіше доходить до далеких частин карти.
# 15. Можуть існувати кілька однаково або майже однаково цінних дій; відмінність варто оцінювати за $v(s_0)$ чи результатами перевірки, а не лише за збігом стрілок.
# 16. Однакові середовище, $\gamma$, кількість епізодів, ліміт, розклади $\alpha$, $\varepsilon$, умови перевірки; кілька запусків — бо результати одного запуску сильно залежать від випадковості.
