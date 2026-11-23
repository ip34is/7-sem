package experiments;

import java.util.ArrayList;
import java.util.List;
import java.util.function.DoubleUnaryOperator;

/** Перевірка гіпотези про закон розподілу за критерієм згоди χ² (рівень значущості 0,05). */
final class Chi2 {
    static final double ALPHA = 0.05;

    record Result(double statistic, int df, double critical, double pValue, int bins) {
        boolean accepted() {
            return statistic < critical;
        }
    }

    private Chi2() {
    }

    /**
     * Вибірка x групується в bins рівних інтервалів на [min; max]; сусідні інтервали з очікуваною
     * частотою менше 5 об'єднуються. params — кількість параметрів, оцінених за вибіркою.
     */
    static Result test(double[] x, DoubleUnaryOperator cdf, int bins, int params) {
        double min = Double.POSITIVE_INFINITY, max = Double.NEGATIVE_INFINITY;
        for (double v : x) {
            min = Math.min(min, v);
            max = Math.max(max, v);
        }
        double width = (max - min) / bins;
        int[] observed = new int[bins];
        for (double v : x) {
            observed[Math.min((int) ((v - min) / width), bins - 1)]++;
        }
        // крайні інтервали охоплюють хвости розподілу: (−∞; a1) і [a(k−1); +∞)
        List<double[]> groups = new ArrayList<>(); // {спостережено, очікувано}
        double obs = 0, exp = 0;
        for (int k = 0; k < bins; k++) {
            double lo = k == 0 ? Double.NEGATIVE_INFINITY : min + k * width;
            double hi = k == bins - 1 ? Double.POSITIVE_INFINITY : min + (k + 1) * width;
            obs += observed[k];
            exp += x.length * (cdf(cdf, hi) - cdf(cdf, lo));
            if (exp >= 5) {
                groups.add(new double[]{obs, exp});
                obs = exp = 0;
            }
        }
        if (exp > 0 && !groups.isEmpty()) { // залишок приєднуємо до останньої групи
            groups.getLast()[0] += obs;
            groups.getLast()[1] += exp;
        }
        double chi = 0;
        for (double[] g : groups) {
            chi += (g[0] - g[1]) * (g[0] - g[1]) / g[1];
        }
        int df = groups.size() - 1 - params;
        return new Result(chi, df, critical(df), 1 - gammaP(df / 2.0, chi / 2), groups.size());
    }

    private static double cdf(DoubleUnaryOperator f, double x) {
        if (x == Double.NEGATIVE_INFINITY) {
            return 0;
        }
        return x == Double.POSITIVE_INFINITY ? 1 : f.applyAsDouble(x);
    }

    /** Критичне значення χ²(1 − α; df): розв'язок 1 − P(df/2, χ/2) = α бісекцією. */
    static double critical(int df) {
        double lo = 0, hi = 10 * df + 100;
        for (int i = 0; i < 200; i++) {
            double mid = (lo + hi) / 2;
            if (1 - gammaP(df / 2.0, mid / 2) > ALPHA) {
                lo = mid;
            } else {
                hi = mid;
            }
        }
        return (lo + hi) / 2;
    }

    static DoubleUnaryOperator exponential(double mean) {
        return x -> x <= 0 ? 0 : 1 - Math.exp(-x / mean);
    }

    static DoubleUnaryOperator normal(double mean, double std) {
        return x -> 0.5 * (1 + erf((x - mean) / (std * Math.sqrt(2))));
    }

    /** Гамма-розподіл з параметром форми k і масштабу theta (Ерланга при цілому k). */
    static DoubleUnaryOperator gamma(double k, double theta) {
        return x -> x <= 0 ? 0 : gammaP(k, x / theta);
    }

    /** Регуляризована нижня неповна гамма-функція P(a, x) (ряд або ланцюговий дріб). */
    static double gammaP(double a, double x) {
        if (x <= 0) {
            return 0;
        }
        double lnPrefix = a * Math.log(x) - x - logGamma(a);
        if (x < a + 1) {
            double sum = 1 / a, term = sum;
            for (int n = 1; n < 1000 && Math.abs(term) > Math.abs(sum) * 1e-15; n++) {
                term *= x / (a + n);
                sum += term;
            }
            return sum * Math.exp(lnPrefix);
        }
        double b = x + 1 - a, c = 1e300, d = 1 / b, h = d;
        for (int i = 1; i < 1000; i++) {
            double an = -i * (i - a);
            b += 2;
            d = an * d + b;
            d = Math.abs(d) < 1e-300 ? 1e-300 : d;
            c = b + an / c;
            c = Math.abs(c) < 1e-300 ? 1e-300 : c;
            d = 1 / d;
            double delta = d * c;
            h *= delta;
            if (Math.abs(delta - 1) < 1e-15) {
                break;
            }
        }
        return 1 - Math.exp(lnPrefix) * h;
    }

    /** ln Γ(x), наближення Ланцоша. */
    static double logGamma(double x) {
        double[] c = {76.18009172947146, -86.50532032941677, 24.01409824083091,
            -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5};
        double y = x, tmp = x + 5.5, ser = 1.000000000190015;
        tmp -= (x + 0.5) * Math.log(tmp);
        for (double v : c) {
            ser += v / ++y;
        }
        return -tmp + Math.log(2.5066282746310005 * ser / x);
    }

    /** Функція помилок (наближення Абрамовіца–Стіган 7.1.26, похибка < 1,5·10⁻⁷). */
    static double erf(double z) {
        double t = 1 / (1 + 0.3275911 * Math.abs(z));
        double poly = ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t
                + 0.254829592) * t;
        double y = 1 - poly * Math.exp(-z * z);
        return z >= 0 ? y : -y;
    }
}
