package petri;

import java.util.ArrayList;
import java.util.List;
import java.util.function.DoubleSupplier;
import java.util.function.IntSupplier;

/**
 * Одноканальний перехід стохастичної мережі Петрі: часова затримка, пріоритет і ймовірність
 * запуску. Кратність дуги може залежати від маркірування — її обчислюють у момент входу маркерів.
 */
public final class Transition {
    record Arc(Place place, IntSupplier weight) {
    }

    public final String name;
    final DoubleSupplier delay;
    final int priority;
    final double probability;
    final List<Arc> in = new ArrayList<>(), out = new ArrayList<>();
    double exitTime = Double.POSITIVE_INFINITY; // ∞ — у переході немає маркерів
    private int[] pending = new int[0]; // кратності вихідних дуг, обчислені під час входу
    private long exits;
    private long[] delivered = new long[0];
    private List<Double> exitTimes;
    private Runnable onEnter;

    Transition(String name, DoubleSupplier delay, int priority, double probability) {
        this.name = name;
        this.delay = delay;
        this.priority = priority;
        this.probability = probability;
    }

    public Transition input(Place place, int weight) {
        return input(place, () -> weight);
    }

    public Transition input(Place place, IntSupplier weight) {
        in.add(new Arc(place, weight));
        return this;
    }

    public Transition output(Place place, int weight) {
        return output(place, () -> weight);
    }

    public Transition output(Place place, IntSupplier weight) {
        out.add(new Arc(place, weight));
        pending = new int[out.size()];
        delivered = new long[out.size()];
        return this;
    }

    public Transition recordExits() {
        exitTimes = new ArrayList<>();
        return this;
    }

    public Transition onEnter(Runnable action) {
        onEnter = action;
        return this;
    }

    /** Умова запуску: перехід вільний і в кожній вхідній позиції маркерів не менше за кратність. */
    boolean enabled() {
        if (exitTime != Double.POSITIVE_INFINITY) {
            return false;
        }
        for (Arc arc : in) {
            if (arc.place.mark < arc.weight.getAsInt()) {
                return false;
            }
        }
        return true;
    }

    boolean conflictsWith(Transition other) {
        for (Arc a : in) {
            for (Arc b : other.in) {
                if (a.place == b.place) {
                    return true;
                }
            }
        }
        return false;
    }

    /** Вхід маркерів: усі кратності обчислюються до зміни маркірування. */
    void enter(double time) {
        if (onEnter != null) {
            onEnter.run();
        }
        int[] taken = new int[in.size()];
        for (int i = 0; i < in.size(); i++) {
            taken[i] = in.get(i).weight.getAsInt();
        }
        for (int j = 0; j < out.size(); j++) {
            pending[j] = out.get(j).weight.getAsInt();
        }
        for (int i = 0; i < in.size(); i++) {
            in.get(i).place.mark -= taken[i];
        }
        exitTime = time + delay.getAsDouble();
    }

    /** Вихід маркерів; statisticsFrom — момент, з якого ведеться статистика. */
    void exit(double time, double statisticsFrom) {
        for (int j = 0; j < out.size(); j++) {
            out.get(j).place.mark += pending[j];
        }
        exitTime = Double.POSITIVE_INFINITY;
        if (time >= statisticsFrom) {
            exits++;
            for (int j = 0; j < out.size(); j++) {
                delivered[j] += pending[j];
            }
            if (exitTimes != null) {
                exitTimes.add(time);
            }
        }
    }

    void reset() {
        exitTime = Double.POSITIVE_INFINITY;
        resetStatistics();
    }

    void resetStatistics() {
        exits = 0;
        delivered = new long[out.size()];
        if (exitTimes != null) {
            exitTimes = new ArrayList<>();
        }
    }

    public long exits() {
        return exits;
    }

    public long delivered(int j) {
        return delivered[j];
    }

    /** Скільки маркерів поточний запуск видасть у вихідну позицію j (0, якщо перехід вільний). */
    public int tokensInside(int j) {
        return exitTime == Double.POSITIVE_INFINITY ? 0 : pending[j];
    }

    public List<Double> exitTimes() {
        return exitTimes;
    }
}
