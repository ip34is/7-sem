/**
 * Завдання 3: Петрі-об'єктна модель маршруту з двома мікроавтобусами (завдання 3 практикуму 5),
 * час у хвилинах. Об'єкти: дві зупинки і два мікроавтобуси, створені з двох мереж.
 */
public class Task3Minibus {
    static final double DAY = 600; // 10 годин роботи
    static final int DAYS = 40, FARE = 20;
    static final String[] BUSES = {"A", "B"};

    record Day(double queueWait, double inBus, int boardedA, int boardedB, int lost, int revenue) {
    }

    /**
     * Пріоритети об'єктів: зупинка (2) ставить пасажира в чергу раніше, ніж автобус почне посадку,
     * а автобус A (1) забирає пасажирів раніше за B (0) — «у B сідають, лише коли немає A».
     */
    static Day day(int seats) throws Exception {
        Model m = new Model().add("зупинка 1", Nets.CreateNetStop(), 2)
                .add("зупинка 2", Nets.CreateNetStop(), 2)
                .add("A", Nets.CreateNetBus(seats, 20, 5, 1), 1)
                .add("B", Nets.CreateNetBus(seats, 30, 5, 2), 0);
        for (String bus : BUSES) {
            m.link(bus, "черга на зупинці 1", "зупинка 1", "черга")
                    .link(bus, "черга на зупинці 2", "зупинка 2", "черга")
                    .track(bus, "посадка на 1", "посадка на 2");
        }
        m.run(DAY);
        int[] boarded = new int[2];
        double seated = 0;
        for (int b = 0; b < 2; b++) {
            boarded[b] = m.fired(BUSES[b], "посадка на 1") + m.fired(BUSES[b], "посадка на 2");
            seated += m.mean(BUSES[b], "пасажири в салоні");
        }
        int all = boarded[0] + boarded[1]; // сіли в мікроавтобус і заплатили за проїзд
        int lost = m.mark("зупинка 1", "пішли з зупинки") + m.mark("зупинка 2", "пішли з зупинки");
        double queue = m.mean("зупинка 1", "черга") + m.mean("зупинка 2", "черга");
        // середній час очікування = сумарне очікування (Σ M·Δt) / кількість пасажирів, що сіли
        return new Day(queue * DAY / all, seated * DAY / all, boarded[0], boarded[1], lost,
                FARE * (all - lost));
    }

    /** Середні за DAYS днів: очікування, у салоні, сіли в A і в B, пішли, виручка, похибка. */
    static double[] days(int seats) throws Exception {
        double[] s = new double[7];
        double revenue2 = 0;
        for (int d = 0; d < DAYS; d++) {
            Day r = day(seats);
            double[] v = {r.queueWait(), r.inBus(), r.boardedA(), r.boardedB(), r.lost(),
                r.revenue()};
            for (int i = 0; i < v.length; i++) {
                s[i] += v[i] / DAYS;
            }
            revenue2 += (double) r.revenue() * r.revenue() / DAYS;
        }
        s[6] = Math.sqrt((revenue2 - s[5] * s[5]) / (DAYS - 1));
        return s;
    }

    public static void main(String[] args) throws Exception {
        System.out.printf("Маршрутки, Петрі-об'єктна модель: %d днів по %.0f хв для кожного n%n",
                DAYS, DAY);
        System.out.println("  n | очікування в черзі, хв | у салоні, хв | сіли в A | сіли в B "
                + "| пішли | оплата, грн | недоотримано, грн | виручка, грн");
        int best = 0;
        double bestWait = Double.MAX_VALUE;
        for (int seats = 5; seats <= 25; seats += 5) {
            double[] s = days(seats);
            System.out.printf(" %2d | %22.2f | %12.3f | %8.0f | %8.0f | %5.0f | %11.0f | %17.0f "
                    + "| %7.0f ± %.0f%n", seats, s[0], s[1], s[2], s[3], s[4], FARE * (s[2] + s[3]),
                    FARE * s[4], s[5], s[6]);
            if (s[0] < bestWait) {
                bestWait = s[0];
                best = seats;
            }
        }
        System.out.printf("Найменше очікування в черзі — при n = %d: %.2f хв%n", best, bestWait);
        System.out.println("Виручка = плата всіх, хто сів, − недоотримане від тих, хто пішов; ± — "
                + "стандартна похибка середнього за днями");
    }
}
