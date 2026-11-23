package experiments;

import fridges.Params;
import java.io.PrintWriter;

/**
 * Кількість повторних прогонів, що забезпечує задану точність ε з довірчою ймовірністю 0,95:
 * p = σ² / (ε²(1 − β)) = 20σ²/ε² (нерівність Чебишева). σ оцінюється за пробними прогонами.
 */
public class Replications {
    static final int PILOT = 30;
    static final String[] NAMES = {"середній запас, холодильників",
        "середній час між втратами, тижнів", "частка втрачених продажів"};
    static final double[] EPS = {0.1, 0.05, 0.002};

    public static void main(String[] args) throws Exception {
        System.out.printf("Пробні прогони: %d по %.0f тижнів після перехідного періоду "
                + "%.0f тижнів%n", PILOT, Experiment.TIME, Experiment.WARMUP);
        double[][] pilot = Experiment.replicate(Params.BASE, PILOT, 1000);
        int n = 0;
        System.out.println(" відгук                            | середнє  | σ       | ε      | p");
        for (int j = 0; j < 3; j++) {
            double s = Experiment.std(pilot[j]);
            int p = (int) Math.ceil(20 * s * s / (EPS[j] * EPS[j]));
            n = Math.max(n, p);
            System.out.printf(" %-33s | %8.4f | %7.4f | %6.3f | %d%n", NAMES[j],
                    Experiment.mean(pilot[j]), s, EPS[j], p);
        }

        System.out.printf("%nОсновна серія: %d прогонів (results/replications.csv)%n", n);
        double[][] y = Experiment.replicate(Params.BASE, n, 2000);
        try (PrintWriter w = Experiment.csv("replications.csv", "run,stock,between,lostShare")) {
            for (int i = 0; i < n; i++) {
                w.printf("%d,%.6f,%.6f,%.6f%n", i + 1, y[0][i], y[1][i], y[2][i]);
            }
        }
        System.out.println(" відгук                            | середнє  | σ       | досягнута ε "
                + "| min     | max     | χ² (нормальний) | висновок");
        for (int j = 0; j < 3; j++) {
            double m = Experiment.mean(y[j]), s = Experiment.std(y[j]);
            double reached = s / Math.sqrt(n * 0.05); // ε за нерівністю Чебишева при β = 0,95
            double min = Double.POSITIVE_INFINITY, max = Double.NEGATIVE_INFINITY;
            for (double v : y[j]) {
                min = Math.min(min, v);
                max = Math.max(max, v);
            }
            Chi2.Result t = Chi2.test(y[j], Chi2.normal(m, s), 12, 2);
            System.out.printf(" %-33s | %8.4f | %7.4f | %11.4f | %7.4f | %7.4f | %6.2f < %6.2f? "
                    + "| %s%n", NAMES[j], m, s, reached, min, max, t.statistic(), t.critical(),
                    t.accepted() ? "нормальний (p = " + String.format("%.2f", t.pValue()) + ")"
                            : "відхиляється");
        }
    }
}
