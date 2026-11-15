/**
 * Завдання 4: Петрі-об'єктна модель конвеєра (завдання 1 практикуму 5) — джерело деталей і п'ять
 * однакових Петрі-об'єктів «пристрій», з'єднаних у кільце, — і перевірка рівнянь моделі (хв).
 */
public class Task4Conveyor {
    static final double TIME = 10_000, INTERVAL = 0.25, SERVICE = 1, STEP = 1, BACK = 5;
    static final int N = 5, RUNS = 10;

    static Model conveyor() throws Exception {
        Model m = new Model().add("надходження", Nets.CreateNetPartSource(INTERVAL))
                .track("надходження", "надходження");
        for (int i = 1; i <= N; i++) {
            m.add("пристрій " + i, Nets.CreateNetDevice(i == N ? BACK : STEP))
                    .track("пристрій " + i, "конвеєр");
        }
        m.link("надходження", "деталь надійшла", "пристрій 1", "біля пристрою");
        for (int i = 1; i <= N; i++) { // наступна точка пристрою 5 — знову пристрій 1
            m.link("пристрій " + i, "наступна точка", "пристрій " + (i % N + 1), "біля пристрою");
        }
        return m;
    }

    /** {зайнято пристроїв, деталей у системі, оброблено, переміщень між пристроями, повернень}. */
    static double[] objects(Model m) {
        double[] r = new double[5];
        for (int i = 1; i <= N; i++) {
            String d = "пристрій " + i;
            r[0] += 1 - m.mean(d, "пристрій вільний");
            r[1] += m.mean(d, "біля пристрою") + m.busy(d, "обробка") + m.busy(d, "конвеєр");
            r[2] += m.mark(d, "оброблено");
            r[i < N ? 3 : 4] += m.fired(d, "конвеєр");
        }
        return r;
    }

    /** Те саме для однієї мережі Петрі конвеєра з практикуму 5. */
    static double[] singleNet() throws Exception {
        String[] moves = {"конвеєр 1-2", "конвеєр 2-3", "конвеєр 3-4", "конвеєр 4-5"};
        Model m = new Model().add("конвеєр", Nets.CreateNetConveyor(INTERVAL))
                .track("конвеєр", moves).track("конвеєр", "повернення до 1").run(TIME);
        double[] r = {0, m.busy("конвеєр", "повернення до 1"), m.mark("конвеєр", "оброблено"), 0,
            m.fired("конвеєр", "повернення до 1")};
        for (int i = 1; i <= N; i++) {
            r[0] += 1 - m.mean("конвеєр", "пристрій " + i + " вільний");
            r[1] += m.mean("конвеєр", "біля пристрою " + i) + m.busy("конвеєр", "обробка " + i);
            if (i < N) {
                r[1] += m.busy("конвеєр", moves[i - 1]);
                r[3] += m.fired("конвеєр", moves[i - 1]);
            }
        }
        return r;
    }

    /** {зайнято пристроїв, час перебування за Літтлом, переміщень і повернень на деталь}. */
    static double[] summary(double[] r) {
        return new double[]{r[0], r[1] / (r[2] / TIME), r[3] / r[2], r[4] / r[2]};
    }

    public static void main(String[] args) throws Exception {
        Model m = conveyor().run(TIME);
        int came = m.fired("надходження", "надходження"), inside = 0;
        System.out.printf("Конвеєр, Петрі-об'єктна модель (%d об'єктів), T = %.0f хв, подій %d%n",
                N + 1, TIME, m.events);
        System.out.println("Пристрій | завантаження | оброблено | M(вільний) + n(обробка) = 1");
        for (int i = 1; i <= N; i++) {
            String d = "пристрій " + i;
            inside += m.mark(d, "біля пристрою") + m.buffer(d, "обробка") + m.buffer(d, "конвеєр");
            System.out.printf("%8d | %12.4f | %9d | %d%n", i, 1 - m.mean(d, "пристрій вільний"),
                    m.mark(d, "оброблено"), m.mark(d, "пристрій вільний") + m.buffer(d, "обробка"));
        }
        double[] r = objects(m), s = summary(r);
        System.out.printf("Баланс деталей: надійшло %d = оброблено %.0f + у системі %d — %s%n",
                came, r[2], inside, came == r[2] + inside ? "виконується" : "НЕ виконується");
        System.out.printf("Середня кількість зайнятих пристроїв: %.4f (λ·tобр = %.0f)%n", s[0],
                SERVICE / INTERVAL);
        System.out.printf("Середня кількість деталей у системі: %.4f%n", r[1]);
        System.out.printf("Середній час перебування: %.4f хв (Літтл), %.4f хв (обробка + "
                + "переміщення)%n", s[1], SERVICE + STEP * s[2] + BACK * s[3]);

        System.out.printf("%nПорівняння з мережею Петрі практикуму 5, середнє ± похибка за %d "
                + "прогонів:%n", RUNS);
        String[] names = {"зайнято пристроїв", "час перебування, хв", "переміщень на деталь",
            "повернень на деталь"};
        double[][] sum = new double[2][4], sum2 = new double[2][4];
        for (int k = 0; k < RUNS; k++) {
            double[][] v = {summary(singleNet()), summary(objects(conveyor().run(TIME)))};
            for (int j = 0; j < 2; j++) {
                for (int i = 0; i < 4; i++) {
                    sum[j][i] += v[j][i] / RUNS;
                    sum2[j][i] += v[j][i] * v[j][i] / RUNS;
                }
            }
        }
        System.out.println(" показник             | одна мережа Петрі | Петрі-об'єктна модель");
        for (int i = 0; i < 4; i++) {
            System.out.printf(" %-20s | %8.4f ± %6.4f | %10.4f ± %6.4f%n", names[i], sum[0][i],
                    error(sum[0][i], sum2[0][i]), sum[1][i], error(sum[1][i], sum2[1][i]));
        }
    }

    static double error(double mean, double meanSquare) {
        return Math.sqrt(Math.max(meanSquare - mean * mean, 0) / (RUNS - 1));
    }
}
