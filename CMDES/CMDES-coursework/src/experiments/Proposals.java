package experiments;

import fridges.FridgeModel;
import fridges.Params;
import fridges.Results;

/** Пробні запуски запропонованих змін стратегії управління запасами порівняно з поточною. */
public class Proposals {
    static final int REPS = 100;

    public static void main(String[] args) {
        Params b = Params.BASE;
        Object[][] variants = {
            {"поточна: S = 72, s = 18, R = 4", b},
            {"перегляд кожні 2 тижні", b.withReview(2)},
            {"точка замовлення s = 30", b.withReorderPoint(30)},
            {"S = 60, s = 34, R = 3", b.withLevel(60).withReorderPoint(34).withReview(3)},
            {"S = 60, s = 26, R = 2", b.withLevel(60).withReorderPoint(26).withReview(2)},
        };
        System.out.printf("Пробні запуски: %d прогонів по %.0f тижнів для кожного варіанта%n", REPS,
                Experiment.TIME);
        System.out.println(" варіант                         | запас  | частка втрат "
                + "| втрат за рік | між втратами, тиж. | замовлень за рік | розмір замовлення");
        for (Object[] v : variants) {
            Params p = (Params) v[1];
            double stock = 0, lost = 0, lostPerYear = 0, between = 0, orders = 0, size = 0;
            int withBetween = 0;
            for (int i = 0; i < REPS; i++) {
                FridgeModel m = new FridgeModel(p, 7000 + i);
                Results r = m.run(Experiment.TIME + Experiment.WARMUP, Experiment.WARMUP);
                stock += r.stock().mean() / REPS;
                lost += r.lostShare() / REPS;
                lostPerYear += r.lost() * 52.0 / Experiment.TIME / REPS;
                orders += r.orders() * 52.0 / Experiment.TIME / REPS;
                size += r.meanOrder() / REPS;
                if (r.intervals().length > 0) {
                    between += r.between().mean();
                    withBetween++;
                }
            }
            System.out.printf(" %-31s | %6.2f | %12.4f | %12.1f | %18.2f | %16.1f | %17.1f%n",
                    v[0], stock, lost, lostPerYear, between / withBetween, orders, size);
        }
    }
}
