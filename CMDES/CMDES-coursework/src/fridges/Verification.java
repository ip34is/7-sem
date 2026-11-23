package fridges;

/**
 * Верифікація моделі: прогони при зміні вхідних змінних, перевірка балансу покупців і
 * інваріанта M(P3) + q(T7) − M(P4) + M(P7) + B(T2) = S на кожному кроці імітації.
 */
public class Verification {
    static final double TIME = 20_000;

    public static void main(String[] args) {
        Params b = Params.BASE;
        Object[][] runs = {
            {"базові значення", b},
            {"S = 90", b.withLevel(90)},
            {"S = 60", b.withLevel(60)},
            {"s = 30", b.withReorderPoint(30)},
            {"s = 10", b.withReorderPoint(10)},
            {"s = 71 (замовлення щоразу)", b.withReorderPoint(71)},
            {"s = −100 (великі замовлення)", b.withReorderPoint(-100)},
            {"перегляд 2 тижні", b.withReview(2)},
            {"перегляд 8 тижнів", b.withReview(8)},
            {"доставка 1 тиждень", b.withLead(1)},
            {"попит раз на 0,4 тижня", b.withDemandMean(0.4)},
            {"попит раз на 0,1 тижня", b.withDemandMean(0.1)},
            {"p(інший магазин) = 1", b.withLostProbability(1)},
            {"p(інший магазин) = 0", b.withLostProbability(0)},
        };
        System.out.printf("Верифікація моделі, T = %.0f тижнів, один прогін для кожного рядка%n",
                TIME);
        System.out.println(" зміна                        | запас  | втрачено | між втратами "
                + "| невд. попит | замовлень | розмір | баланс | інваріант");
        for (Object[] run : runs) {
            Params p = (Params) run[1];
            FridgeModel m = new FridgeModel(p, 1);
            int[] violations = {0};
            m.simulator.observe((t, dt) -> {
                if (m.invariant() != p.level()) {
                    violations[0]++;
                }
            });
            Results r = m.run(TIME, 0);
            boolean balance = r.customers() == r.sold() + r.lost() + m.backlog.mark();
            System.out.printf(" %-28s | %6.2f | %8.4f | %12.3f | %11.3f | %9d | %6.2f | %-6s "
                    + "| %s%n", run[0], r.stock().mean(), r.lostShare(), r.between().mean(),
                    r.meanBacklog(), r.orders(), r.meanOrder(), balance ? "так" : "НІ",
                    violations[0] == 0 ? "так" : "НІ (" + violations[0] + ")");
        }
    }
}
