package petri;

import java.io.PrintStream;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Алгоритм імітації стохастичної мережі Петрі з одноканальними переходами: час просувається
 * до найближчого моменту виходу маркерів, у цей момент виконується вихід маркерів з переходів,
 * а потім вхід маркерів у переходи з виконаною умовою запуску, доки такі переходи є.
 */
public final class Simulator {
    /** Спостерігач: маркірування трималось незмінним на інтервалі [time; time + dt). */
    public interface Observer {
        void step(double time, double dt);
    }

    private final PetriNet net;
    private final List<Observer> observers = new ArrayList<>();
    private PrintStream protocol;
    private double protocolFrom, protocolUntil;
    private double time, warmup;
    private long events;

    public Simulator(PetriNet net) {
        this.net = net;
    }

    public Simulator observe(Observer observer) {
        observers.add(observer);
        return this;
    }

    public Simulator protocol(PrintStream out, double from, double until) {
        protocol = out;
        protocolFrom = from;
        protocolUntil = until;
        return this;
    }

    /** Імітація на інтервалі [0; timeModeling]; статистика збирається з моменту warmup. */
    public void run(double timeModeling, double warmup) {
        this.warmup = warmup;
        net.reset();
        time = 0;
        events = 0;
        boolean collecting = warmup <= 0;
        log("початок", null);
        input();
        while (true) {
            double next = nearestEvent();
            double until = Math.min(next, timeModeling);
            for (Observer o : observers) {
                o.step(time, until - time);
            }
            if (!collecting && until > warmup) { // перехідний період закінчився
                net.resetStatistics();
                collecting = true;
            }
            if (collecting) {
                double dt = until - Math.max(time, warmup);
                net.places.forEach(p -> p.observe(dt));
            }
            if (next > timeModeling) {
                time = timeModeling;
                return;
            }
            time = next;
            output();
            input();
        }
    }

    private double nearestEvent() {
        double min = Double.POSITIVE_INFINITY;
        for (Transition t : net.transitions) {
            min = Math.min(min, t.exitTime);
        }
        return min;
    }

    /** Вихід маркерів з усіх переходів, момент виходу яких настав (у випадковому порядку). */
    private void output() {
        List<Transition> ready = new ArrayList<>();
        for (Transition t : net.transitions) {
            if (t.exitTime == time) {
                ready.add(t);
            }
        }
        Collections.shuffle(ready, net.random);
        for (Transition t : ready) {
            t.exit(time, warmup);
            events++;
            log("вихід", t);
        }
    }

    /**
     * Вхід маркерів, доки є переходи з виконаною умовою запуску. Конфлікт: перемагає найбільший
     * пріоритет; серед рівних за пріоритетом переходів, що мають спільну вхідну позицію, —
     * вибір із заданими ймовірностями запуску.
     */
    private void input() {
        while (true) {
            List<Transition> best = new ArrayList<>();
            int top = Integer.MIN_VALUE;
            for (Transition t : net.transitions) {
                if (t.enabled()) {
                    if (t.priority > top) {
                        top = t.priority;
                        best.clear();
                    }
                    if (t.priority == top) {
                        best.add(t);
                    }
                }
            }
            if (best.isEmpty()) {
                return;
            }
            Transition first = best.get(net.random.nextInt(best.size()));
            List<Transition> conflict = new ArrayList<>();
            double total = 0;
            for (Transition t : best) {
                if (t == first || t.conflictsWith(first)) {
                    conflict.add(t);
                    total += t.probability;
                }
            }
            double r = net.random.nextDouble() * total;
            Transition chosen = conflict.getLast();
            for (Transition t : conflict) {
                r -= t.probability;
                if (r < 0) {
                    chosen = t;
                    break;
                }
            }
            chosen.enter(time);
            log("вхід", chosen);
        }
    }

    private void log(String action, Transition t) {
        if (protocol != null && time >= protocolFrom && time <= protocolUntil) {
            protocol.printf("%9.4f  %-7s %-28s M = %s%n", time, action, t == null ? "" : t.name,
                    net.marking());
        }
    }

    public double time() {
        return time;
    }

    public long events() {
        return events;
    }
}
