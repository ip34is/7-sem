package experiments;

import fridges.FridgeModel;
import fridges.Params;
import java.io.PrintWriter;
import java.util.List;

/**
 * Дослідження перехідного періоду: кілька прогонів з різними зернами; для кожного — середні з
 * початку імітації значення відгуків y_i(t) (формула 3.2). Шукаємо момент T, після якого
 * |y_i(t) − y_j(t)| < ε для всіх пар прогонів.
 */
public class Transient {
    static final int RUNS = 8;
    static final double HORIZON = 4000, STEP = 10;
    static final double EPS_STOCK = 1.0, EPS_BETWEEN = 0.5; // холодильників, тижнів

    public static void main(String[] args) throws Exception {
        int points = (int) (HORIZON / STEP);
        double[][] stock = new double[RUNS][points], between = new double[RUNS][points];
        for (int i = 0; i < RUNS; i++) {
            FridgeModel m = new FridgeModel(Params.BASE, 100 + i);
            double[] area = {0};
            double[] row = stock[i];
            m.simulator.observe((t, dt) -> { // площа під кривою запасу і її значення в точках сітки
                int k = (int) Math.ceil(t / STEP - 1e-9);
                for (double g = Math.max(k, 1) * STEP; g <= t + dt && g <= HORIZON; g += STEP) {
                    row[(int) Math.round(g / STEP) - 1] = (area[0] + m.stock.mark() * (g - t)) / g;
                }
                area[0] += m.stock.mark() * dt;
            });
            m.run(HORIZON, 0);
            List<Double> lost = m.otherShop.exitTimes();
            int n = 0;
            for (int k = 0; k < points; k++) {
                double g = (k + 1) * STEP;
                while (n < lost.size() && lost.get(n) <= g) {
                    n++;
                }
                between[i][k] = n > 1 ? (lost.get(n - 1) - lost.get(0)) / (n - 1) : Double.NaN;
            }
        }
        try (PrintWriter w = Experiment.csv("transient.csv", header())) {
            for (int k = 0; k < points; k++) {
                StringBuilder s = new StringBuilder(String.valueOf((k + 1) * STEP));
                for (int i = 0; i < RUNS; i++) {
                    s.append(',').append(stock[i][k]);
                }
                for (int i = 0; i < RUNS; i++) {
                    s.append(',').append(between[i][k]);
                }
                w.println(s);
            }
        }
        System.out.printf("Перехідний період: %d прогонів по %.0f тижнів (results/transient.csv)%n",
                RUNS, HORIZON);
        System.out.println("     t | розкид середнього запасу "
                + "| розкид середнього часу між втратами");
        for (double t : new double[]{50, 100, 200, 500, 1000, 1500, 2000, 3000, 4000}) {
            int k = (int) (t / STEP) - 1;
            System.out.printf(" %5.0f | %24.3f | %35.3f%n", t, spread(stock, k),
                    spread(between, k));
        }
        System.out.printf("Розкид менший за ε = %.1f холодильника з t = %.0f, "
                + "менший за ε = %.1f тижня з t = %.0f тижнів%n", EPS_STOCK,
                settled(stock, EPS_STOCK), EPS_BETWEEN, settled(between, EPS_BETWEEN));
        warmup();
    }

    /**
     * Початкова ділянка (метод Велча): середній за періодом перегляду запас, усереднений по
     * багатьох прогонах, як функція номера періоду. Перегляди в усіх прогонах відбуваються в ті
     * самі моменти 4k, тому усереднюємо по періодах, а не по окремих моментах часу.
     */
    static void warmup() throws Exception {
        int runs = 2000, periods = 75;
        double review = Params.BASE.review();
        double[] mean = new double[periods];
        for (int i = 0; i < runs; i++) {
            FridgeModel m = new FridgeModel(Params.BASE, 10_000 + i);
            m.simulator.observe((t, dt) -> { // запас m.stock тримався на [t; t + dt)
                for (double a = t; a < t + dt; ) {
                    int k = (int) (a / review);
                    double b = Math.min(t + dt, (k + 1) * review);
                    if (k < periods) {
                        mean[k] += m.stock.mark() * (b - a) / review / runs;
                    }
                    a = b;
                }
            });
            m.run(periods * review, 0);
        }
        double steady = 0;
        for (int k = periods / 2; k < periods; k++) {
            steady += mean[k] / (periods - periods / 2);
        }
        int first = periods;
        while (first > 0 && Math.abs(mean[first - 1] - steady) < 1.0) {
            first--;
        }
        try (PrintWriter w = Experiment.csv("warmup.csv", "period,stock")) {
            for (int k = 0; k < periods; k++) {
                w.printf("%d,%.4f%n", k + 1, mean[k]);
            }
        }
        System.out.printf("%nСередній запас за періодами перегляду (%d прогонів, "
                + "results/warmup.csv): сталий рівень %.2f; відхилення менше 1 холодильника "
                + "з %d-го періоду (%.0f тижнів)%n",
                runs, steady, first + 1, first * review);
        for (int k = 0; k < 12; k++) {
            System.out.printf("  період %2d (%3.0f–%3.0f тиж.): %.2f%n", k + 1, k * review,
                    (k + 1) * review, mean[k]);
        }
    }

    static double spread(double[][] y, int k) {
        double min = Double.POSITIVE_INFINITY, max = Double.NEGATIVE_INFINITY;
        for (double[] run : y) {
            if (Double.isNaN(run[k])) {
                return Double.POSITIVE_INFINITY;
            }
            min = Math.min(min, run[k]);
            max = Math.max(max, run[k]);
        }
        return max - min;
    }

    /** Найменший момент, починаючи з якого розкид залишається меншим за eps до кінця. */
    static double settled(double[][] y, double eps) {
        int k = y[0].length - 1;
        while (k >= 0 && spread(y, k) < eps) {
            k--;
        }
        return (k + 2) * STEP;
    }

    static String header() {
        StringBuilder s = new StringBuilder("t");
        for (int i = 1; i <= RUNS; i++) {
            s.append(",stock").append(i);
        }
        for (int i = 1; i <= RUNS; i++) {
            s.append(",between").append(i);
        }
        return s.toString();
    }
}
