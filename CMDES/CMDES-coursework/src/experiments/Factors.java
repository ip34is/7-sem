package experiments;

import fridges.Params;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/**
 * Вплив параметрів стратегії управління запасами — контрольного рівня S, точки замовлення s і
 * періоду перегляду R — на середній запас і частку втрачених продажів: повний факторний
 * експеримент, регресійний аналіз (поліном другого степеня від нормалізованих факторів) і
 * множина Парето-оптимальних стратегій.
 */
public class Factors {
    static final int[] LEVEL = {60, 72, 84, 96};
    static final int[] POINT = {10, 18, 26, 34};
    static final double[] REVIEW = {2, 3, 4, 6};
    static final int REPS = 40;
    static final String[] TERMS = {"1", "x1", "x2", "x3", "x1²", "x2²", "x3²", "x1·x2", "x1·x3",
        "x2·x3"};

    record Point(int level, int point, double review, double stock, double between, double lost) {
    }

    public static void main(String[] args) throws Exception {
        List<Point> points = new ArrayList<>();
        long seed = 5000;
        for (int level : LEVEL) {
            for (int point : POINT) {
                for (double review : REVIEW) {
                    Params p = Params.BASE.withLevel(level).withReorderPoint(point)
                            .withReview(review);
                    double[][] y = Experiment.replicate(p, REPS, seed);
                    seed += REPS;
                    points.add(new Point(level, point, review, Experiment.mean(y[0]),
                            Experiment.mean(y[1]), Experiment.mean(y[2])));
                }
            }
        }
        try (PrintWriter w = Experiment.csv("factors.csv", "S,s,R,stock,between,lostShare")) {
            points.forEach(q -> w.printf("%d,%d,%.0f,%.4f,%.4f,%.5f%n", q.level, q.point, q.review,
                    q.stock, q.between, q.lost));
        }
        System.out.printf("Факторний експеримент: %d комбінацій S × s × R, по %d прогонів "
                + "(results/factors.csv); пропущених замовлень: %d%n", points.size(), REPS,
                Experiment.missedOrders);
        System.out.println("Нормалізація: x1 = (S − 78)/18, x2 = (s − 22)/12, x3 = (R − 4)/2");
        regression("середній запас", points, q -> q.stock);
        regression("частка втрачених продажів", points, q -> q.lost);

        System.out.println("\nПарето-оптимальні стратегії (менший запас — більші втрати):");
        System.out.println("  S  |  s  |  R  | запас  | частка втрат | між втратами, тижнів");
        points.sort(Comparator.comparingDouble(q -> q.stock));
        double best = Double.POSITIVE_INFINITY;
        for (Point q : points) {
            if (q.lost < best) {
                best = q.lost;
                System.out.printf(" %3d | %3d | %3.0f | %6.2f | %12.4f | %20.2f%n", q.level,
                        q.point, q.review, q.stock, q.lost, q.between);
            }
        }
    }

    interface Response {
        double of(Point q);
    }

    /** Метод найменших квадратів: b = (XᵀX)⁻¹XᵀY; індекс кореляції R = √(1 − SSзал/SSзаг). */
    static void regression(String name, List<Point> points, Response response) {
        int n = points.size(), m = TERMS.length;
        double[][] x = new double[n][];
        double[] y = new double[n];
        for (int i = 0; i < n; i++) {
            Point q = points.get(i);
            x[i] = terms((q.level - 78) / 18.0, (q.point - 22) / 12.0, (q.review - 4) / 2.0);
            y[i] = response.of(q);
        }
        double[][] a = new double[m][m + 1]; // нормальні рівняння XᵀX·b = XᵀY
        for (int i = 0; i < n; i++) {
            for (int j = 0; j < m; j++) {
                for (int k = 0; k < m; k++) {
                    a[j][k] += x[i][j] * x[i][k];
                }
                a[j][m] += x[i][j] * y[i];
            }
        }
        double[] b = solve(a);
        double mean = Experiment.mean(y), total = 0, residual = 0;
        for (int i = 0; i < n; i++) {
            double fit = 0;
            for (int j = 0; j < m; j++) {
                fit += b[j] * x[i][j];
            }
            residual += (y[i] - fit) * (y[i] - fit);
            total += (y[i] - mean) * (y[i] - mean);
        }
        StringBuilder s = new StringBuilder();
        for (int j = 0; j < m; j++) {
            s.append(String.format("%+.4f%s ", b[j], j == 0 ? "" : "·" + TERMS[j]));
        }
        System.out.printf("%nРегресія «%s»:%n  y = %s%n  індекс кореляції R = %.4f%n", name,
                s.toString().trim(), Math.sqrt(1 - residual / total));
    }

    static double[] terms(double x1, double x2, double x3) {
        return new double[]{1, x1, x2, x3, x1 * x1, x2 * x2, x3 * x3, x1 * x2, x1 * x3, x2 * x3};
    }

    /** Метод Гауса з вибором головного елемента; a — розширена матриця m × (m + 1). */
    static double[] solve(double[][] a) {
        int m = a.length;
        for (int c = 0; c < m; c++) {
            int pivot = c;
            for (int r = c + 1; r < m; r++) {
                if (Math.abs(a[r][c]) > Math.abs(a[pivot][c])) {
                    pivot = r;
                }
            }
            double[] tmp = a[c];
            a[c] = a[pivot];
            a[pivot] = tmp;
            for (int r = c + 1; r < m; r++) {
                double f = a[r][c] / a[c][c];
                for (int k = c; k <= m; k++) {
                    a[r][k] -= f * a[c][k];
                }
            }
        }
        double[] b = new double[m];
        for (int r = m - 1; r >= 0; r--) {
            double s = a[r][m];
            for (int k = r + 1; k < m; k++) {
                s -= a[r][k] * b[k];
            }
            b[r] = s / a[r][r];
        }
        return b;
    }
}
