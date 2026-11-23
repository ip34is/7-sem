package petri;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.StringJoiner;
import java.util.function.DoubleSupplier;

/** Стохастична мережа Петрі: позиції, переходи і генератор випадкових чисел. */
public final class PetriNet {
    final List<Place> places = new ArrayList<>();
    final List<Transition> transitions = new ArrayList<>();
    final Random random;

    public PetriNet(long seed) {
        random = new Random(seed);
    }

    public Place place(String name, int initial) {
        Place p = new Place(name, initial);
        places.add(p);
        return p;
    }

    public Transition transition(String name, DoubleSupplier delay, int priority,
                                 double probability) {
        Transition t = new Transition(name, delay, priority, probability);
        transitions.add(t);
        return t;
    }

    public Transition transition(String name, DoubleSupplier delay) {
        return transition(name, delay, 0, 1.0);
    }

    /** Експоненційна затримка з середнім mean: −mean·ln(1 − ζ), ζ ∈ [0; 1). */
    public DoubleSupplier exp(double mean) {
        return () -> -mean * Math.log(1 - random.nextDouble());
    }

    public static DoubleSupplier det(double value) {
        return () -> value;
    }

    public List<Place> places() {
        return places;
    }

    public List<Transition> transitions() {
        return transitions;
    }

    void reset() {
        places.forEach(Place::reset);
        transitions.forEach(Transition::reset);
    }

    void resetStatistics() {
        places.forEach(Place::resetStatistics);
        transitions.forEach(Transition::resetStatistics);
    }

    String marking() {
        StringJoiner s = new StringJoiner(", ", "(", ")");
        places.forEach(p -> s.add(String.valueOf(p.mark)));
        return s.toString();
    }
}
