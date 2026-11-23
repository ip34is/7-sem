package fridges;

/** Середнє, середнє квадратичне відхилення, мінімум і максимум випадкової величини. */
public record Stats(double mean, double std, double min, double max) {

    public static Stats of(double[] x) {
        if (x.length == 0) {
            return new Stats(Double.NaN, Double.NaN, Double.NaN, Double.NaN);
        }
        double sum = 0, min = Double.POSITIVE_INFINITY, max = Double.NEGATIVE_INFINITY;
        for (double v : x) {
            sum += v;
            min = Math.min(min, v);
            max = Math.max(max, v);
        }
        double mean = sum / x.length, squares = 0;
        for (double v : x) {
            squares += (v - mean) * (v - mean);
        }
        return new Stats(mean, x.length > 1 ? Math.sqrt(squares / (x.length - 1)) : 0, min, max);
    }
}
