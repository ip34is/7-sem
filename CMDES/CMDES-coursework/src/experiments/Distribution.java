package experiments;

import fridges.FridgeModel;
import fridges.Params;
import fridges.Results;
import fridges.Stats;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.List;
import java.util.function.DoubleUnaryOperator;

/**
 * Ідентифікація закону розподілу часу між продажами, що не відбулися. Інтервал «короткий», якщо
 * між двома втратами не було доставки (весь час запас дорівнював нулю), і «довгий», якщо
 * втрати належать різним періодам дефіциту.
 */
public class Distribution {
    static final int RUNS = 5;

    public static void main(String[] args) throws Exception {
        List<Double> all = new ArrayList<>(), shortOnes = new ArrayList<>();
        List<Double> longOnes = new ArrayList<>();
        for (int i = 0; i < RUNS; i++) {
            FridgeModel m = new FridgeModel(Params.BASE, 3000 + i);
            m.run(Experiment.TIME + Experiment.WARMUP, Experiment.WARMUP);
            List<Double> lost = m.otherShop.exitTimes(), deliveries = m.order.exitTimes();
            int d = 0;
            for (int k = 1; k < lost.size(); k++) {
                double a = lost.get(k - 1), b = lost.get(k);
                while (d < deliveries.size() && deliveries.get(d) <= a) {
                    d++;
                }
                boolean delivered = d < deliveries.size() && deliveries.get(d) <= b;
                (delivered ? longOnes : shortOnes).add(b - a);
                all.add(b - a);
            }
        }
        try (PrintWriter w = Experiment.csv("intervals.csv", "interval,type")) {
            shortOnes.forEach(v -> w.printf("%.6f,short%n", v));
            longOnes.forEach(v -> w.printf("%.6f,long%n", v));
        }
        double[] x = toArray(all), s = toArray(shortOnes), l = toArray(longOnes);
        System.out.printf("Інтервали між продажами, що не відбулися: %d прогонів по %.0f тижнів, "
                + "%d інтервалів (results/intervals.csv)%n", RUNS, Experiment.TIME, x.length);
        print("усі інтервали", x);
        print("короткі (в межах одного дефіциту)", s);
        print("довгі (між періодами дефіциту)", l);

        Stats a = Stats.of(x), sh = Stats.of(s), lo = Stats.of(l);
        double share = (double) s.length / x.length;
        double variance = lo.std() * lo.std(); // параметри гамма-розподілу методом моментів
        double k = lo.mean() * lo.mean() / variance, theta = variance / lo.mean();
        DoubleUnaryOperator mixture = v -> share * Chi2.exponential(sh.mean()).applyAsDouble(v)
                + (1 - share) * Chi2.gamma(k, theta).applyAsDouble(v);
        System.out.println("\nПеревірка гіпотез за критерієм χ² (α = 0,05):");
        test("усі: експоненційний", x, Chi2.exponential(a.mean()), 1);
        test("усі: суміш експоненційного і гамма", x, mixture, 4);
        test("короткі: експоненційний", s, Chi2.exponential(sh.mean()), 1);
        test("короткі: експоненційний із середнім 0,25", s, Chi2.exponential(0.25), 0);
        test("довгі: експоненційний", l, Chi2.exponential(lo.mean()), 1);
        test("довгі: нормальний", l, Chi2.normal(lo.mean(), lo.std()), 2);
        test(String.format("довгі: гамма (k = %.2f, θ = %.2f)", k, theta), l,
                Chi2.gamma(k, theta), 2);
        System.out.printf("%nЧастка коротких інтервалів %.4f; середнє суміші "
                + "%.4f·%.4f + %.4f·%.4f = %.4f тижня%n", share, share, sh.mean(), 1 - share,
                lo.mean(), share * sh.mean() + (1 - share) * lo.mean());
        double[] edges = {0, 18, 32, Double.POSITIVE_INFINITY};
        System.out.println("Довгі інтервали за модами гістограми (кратні циклу замовлення):");
        for (int j = 0; j < 3; j++) {
            double from = edges[j], to = edges[j + 1];
            double[] part = java.util.Arrays.stream(l).filter(v -> v >= from && v < to).toArray();
            Stats ps = Stats.of(part);
            System.out.printf("  [%2.0f; %s) тижнів: %3d інтервалів (%.1f %%), "
                    + "середнє %.2f, СКВ %.2f%n",
                    from, to == Double.POSITIVE_INFINITY ? "∞" : String.format("%.0f", to),
                    part.length, 100.0 * part.length / l.length, ps.mean(), ps.std());
        }
    }

    static void print(String name, double[] x) {
        Stats s = Stats.of(x);
        System.out.printf("  %-34s n = %5d: середнє %.4f, СКВ %.4f, min %.4f, max %.4f, "
                + "коеф. варіації %.2f%n", name, x.length, s.mean(), s.std(), s.min(), s.max(),
                s.std() / s.mean());
    }

    static void test(String name, double[] x, DoubleUnaryOperator cdf, int params) {
        Chi2.Result r = Chi2.test(x, cdf, 30, params);
        System.out.printf("  %-44s χ² = %9.2f, df = %2d, χ²кр = %6.2f, p = %.4f — %s%n", name,
                r.statistic(), r.df(), r.critical(), r.pValue(),
                r.accepted() ? "приймається" : "відхиляється");
    }

    static double[] toArray(List<Double> list) {
        return list.stream().mapToDouble(Double::doubleValue).toArray();
    }
}
