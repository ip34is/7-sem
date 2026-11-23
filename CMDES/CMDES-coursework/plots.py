"""Рисунки до курсової роботи за CSV-файлами, які записують програми з src/experiments."""
import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = Path(__file__).parent / "results"
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 12, "figure.dpi": 150})


def read(name):
    with open(RES / name, encoding="utf8") as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.tight_layout()
    fig.savefig(RES / name)
    plt.close(fig)
    print("written", RES / name)


def trajectory():
    rows = read("trajectory.csv")
    t = [float(r["t"]) for r in rows]
    fig, ax = plt.subplots(figsize=(9, 4))
    for key, label, style in (("stock", "запас", "-"), ("position", "стан запасу", "--"),
                              ("backlog", "невдоволений попит", ":")):
        ax.step(t, [int(r[key]) for r in rows], style, where="post", label=label)
    ax.axhline(18, color="grey", lw=0.8)
    ax.text(1, 19, "точка замовлення s = 18", color="grey")
    ax.set_xlabel("Час, тижні")
    ax.set_ylabel("Кількість холодильників, шт.")
    ax.legend(loc="lower center", ncol=3, bbox_to_anchor=(0.5, 1.0), frameon=False)
    save(fig, "trajectory.png")


def transient():
    rows = read("transient.csv")
    t = [float(r["t"]) for r in rows]
    runs = sum(1 for k in rows[0] if k.startswith("stock"))
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for key, ax, ylabel, lim in (("stock", axes[0], "Середній запас, шт.", (24, 34)),
                                 ("between", axes[1], "Середній час між втратами, тижні", (1, 4))):
        for i in range(1, runs + 1):
            ax.plot(t, [float(r[f"{key}{i}"]) for r in rows], lw=0.8)
        ax.axvline(2000, color="black", ls="--", lw=0.8)
        ax.set_ylim(*lim)
        ax.set_xlabel("Час моделювання, тижні")
        ax.set_ylabel(ylabel)
    save(fig, "transient.png")


def warmup():
    rows = read("warmup.csv")
    k = [int(r["period"]) for r in rows]
    y = [float(r["stock"]) for r in rows]
    steady = sum(y[len(y) // 2:]) / (len(y) - len(y) // 2)
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.plot([4 * (i - 0.5) for i in k], y, "o-", ms=3)
    ax.axhspan(steady - 1, steady + 1, color="grey", alpha=0.2)
    ax.axvline(50, color="black", ls="--", lw=0.8)
    ax.set_xlabel("Час, тижні (середина періоду перегляду)")
    ax.set_ylabel("Середній запас, шт.")
    save(fig, "warmup.png")


def normal_pdf(x, m, s):
    return math.exp(-((x - m) / s) ** 2 / 2) / (s * math.sqrt(2 * math.pi))


def replications():
    rows = read("replications.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for key, ax, xlabel in (("stock", axes[0], "Середній запас у прогоні, шт."),
                            ("between", axes[1], "Середній час між втратами у прогоні, тижні")):
        v = [float(r[key]) for r in rows]
        m = sum(v) / len(v)
        s = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
        ax.hist(v, bins=15, density=True, color="lightgrey", edgecolor="black")
        xs = [min(v) + (max(v) - min(v)) * i / 100 for i in range(101)]
        ax.plot(xs, [normal_pdf(x, m, s) for x in xs], "k-")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Щільність")
    save(fig, "replications.png")


def intervals():
    rows = read("intervals.csv")
    short = [float(r["interval"]) for r in rows if r["type"] == "short"]
    long_ = [float(r["interval"]) for r in rows if r["type"] == "long"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    m = sum(short) / len(short)
    axes[0].hist(short, bins=30, density=True, color="lightgrey", edgecolor="black")
    xs = [2 * i / 100 for i in range(101)]
    axes[0].plot(xs, [math.exp(-x / m) / m for x in xs], "k-", label=f"exp, середнє {m:.2f}")
    axes[0].legend()
    axes[0].set_xlabel("Короткий інтервал (в межах дефіциту), тижні")
    axes[1].hist(long_, bins=40, color="lightgrey", edgecolor="black")
    axes[1].set_xlabel("Довгий інтервал (між періодами дефіциту), тижні")
    axes[0].set_ylabel("Щільність")
    axes[1].set_ylabel("Кількість інтервалів")
    save(fig, "intervals.png")


def factors():
    rows = read("factors.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for S in (60, 72, 84, 96):
        pts = [r for r in rows if int(r["S"]) == S and float(r["R"]) == 4]
        axes[0].plot([int(r["s"]) for r in pts], [100 * float(r["lostShare"]) for r in pts], "o-",
                     label=f"S = {S}")
    axes[0].set_xlabel("Точка замовлення s, шт.")
    axes[0].set_ylabel("Частка втрачених продажів, %")
    axes[0].legend(title="R = 4 тижні")
    for R in (2, 3, 4, 6):
        pts = [r for r in rows if int(r["S"]) == 72 and float(r["R"]) == R]
        axes[1].plot([int(r["s"]) for r in pts], [100 * float(r["lostShare"]) for r in pts], "o-",
                     label=f"R = {R}")
    axes[1].set_xlabel("Точка замовлення s, шт.")
    axes[1].set_ylabel("Частка втрачених продажів, %")
    axes[1].legend(title="S = 72")
    save(fig, "factors.png")


def pareto():
    rows = read("factors.csv")
    pts = sorted((float(r["stock"]), 100 * float(r["lostShare"]), r) for r in rows)
    front, best = [], math.inf
    for s, l, r in pts:
        if l < best:
            best = l
            front.append((s, l))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=14, c="grey", label="усі стратегії")
    ax.plot([p[0] for p in front], [p[1] for p in front], "k.-", label="Парето-оптимальні")
    base = next(p for p in pts if p[2]["S"] == "72" and p[2]["s"] == "18" and float(p[2]["R"]) == 4)
    ax.scatter([base[0]], [base[1]], s=60, marker="s", c="black", label="S = 72, s = 18, R = 4")
    ax.set_xlabel("Середній запас, шт.")
    ax.set_ylabel("Частка втрачених продажів, %")
    ax.legend()
    save(fig, "pareto.png")


if __name__ == "__main__":
    for f in (trajectory, transient, warmup, replications, intervals, factors, pareto):
        f()
