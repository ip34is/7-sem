package petri;

/** Позиція мережі Петрі: кількість маркерів і статистика маркірування за часом. */
public final class Place {
    public final String name;
    private final int initial;
    int mark;
    private double sum, sumSquares, time;
    private int min, max;

    Place(String name, int initial) {
        this.name = name;
        this.initial = initial;
        reset();
    }

    void reset() {
        mark = initial;
        resetStatistics();
    }

    void resetStatistics() {
        sum = sumSquares = time = 0;
        min = Integer.MAX_VALUE;
        max = Integer.MIN_VALUE;
    }

    /** Маркірування mark трималось протягом інтервалу dt (миттєві стани не враховуються). */
    void observe(double dt) {
        if (dt <= 0) {
            return;
        }
        sum += mark * dt;
        sumSquares += (double) mark * mark * dt;
        time += dt;
        min = Math.min(min, mark);
        max = Math.max(max, mark);
    }

    public int mark() {
        return mark;
    }

    public double mean() {
        return time > 0 ? sum / time : mark;
    }

    public double std() {
        double m = mean();
        return time > 0 ? Math.sqrt(Math.max(sumSquares / time - m * m, 0)) : 0;
    }

    public int min() {
        return time > 0 ? min : mark;
    }

    public int max() {
        return time > 0 ? max : mark;
    }
}
