import ua.stetsenkoinna.libnet.NetLibrary;
import ua.stetsenkoinna.petriobj.ArcIn;
import ua.stetsenkoinna.petriobj.ArcOut;
import ua.stetsenkoinna.petriobj.PetriP;
import ua.stetsenkoinna.petriobj.PetriT;

/**
 * Завдання 1: тестування алгоритму Петрі-об'єктного моделювання бібліотеки PetriObjModelPaint
 * на мережі масового обслуговування з Петрі-об'єктів бібліотеки мереж NetLibrary.
 */
public class Task1QueueNetwork {
    static final double TIME = 1_000_000, ARRIVAL = 2.0;
    static final double[] ROUTE = {0.15, 0.13, 0.3}; // з СМО 1 до СМО 2, 3, 4; решта — вихід

    /** Генератор → СМО 1 → розгалуження → СМО 2, 3, 4 → знову СМО 1. */
    static Model network(int[] channels, double[] service) throws Exception {
        Model m = new Model().add("генератор", NetLibrary.CreateNetGenerator(ARRIVAL));
        for (int k = 1; k <= 4; k++) {
            m.add("СМО " + k, NetLibrary.CreateNetSMOwithoutQueue(channels[k - 1],
                    service[k - 1], String.valueOf(k)));
        }
        m.add("розгалуження", NetLibrary.CreateNetFork(ROUTE[0], ROUTE[1], ROUTE[2]));
        // CreateNetFork, на відміну від інших методів бібліотеки, не скидає лічильники номерів
        // елементів, а дуги наступної мережі посилаються на позиції саме за цими номерами
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();
        // P1 — черга СМО, P2 — вільні канали, P3 — обслуговано; у розгалуженні P1 — вхід
        m.link("генератор", "P2", "СМО 1", "P1").link("СМО 1", "P3", "розгалуження", "P1");
        for (int k = 2; k <= 4; k++) {
            m.link("розгалуження", "P" + k, "СМО " + k, "P1").link("СМО " + k, "P3", "СМО 1", "P1");
        }
        return m;
    }

    /** Черга і зайняті канали M/M/c за формулами Ерланга: {Lq, a}. */
    static double[] erlang(double lambda, int c, double service) {
        double a = lambda * service, rho = a / c, sum = 0, term = 1;
        for (int k = 0; k < c; k++) {
            sum += term;
            term *= a / (k + 1);
        }
        double p0 = 1 / (sum + term / (1 - rho)); // term = a^c / c!
        return new double[]{p0 * term * rho / ((1 - rho) * (1 - rho)), a};
    }

    static void test(String title, int[] channels, double[] service) throws Exception {
        Model m = network(channels, service).run(TIME);
        double lambda1 = 1 / ARRIVAL / (1 - ROUTE[0] - ROUTE[1] - ROUTE[2]);
        double[] lambda = {lambda1, ROUTE[0] * lambda1, ROUTE[1] * lambda1, ROUTE[2] * lambda1};
        System.out.printf("%s, T = %.0f, подій %d%n", title, TIME, m.events);
        System.out.println("  СМО | канали | tобсл | λ      | черга: теорія | модель  | похибка "
                + "| зайнято каналів: теорія | модель | похибка");
        double inTheory = 0, inModel = 0;
        for (int k = 1; k <= 4; k++) {
            double[] th = erlang(lambda[k - 1], channels[k - 1], service[k - 1]);
            double queue = m.mean("СМО " + k, "P1");
            double busy = channels[k - 1] - m.mean("СМО " + k, "P2");
            inTheory += th[0] + th[1];
            inModel += queue + m.busy("СМО " + k, "T1");
            String queueError = th[0] < 1e-3 ? "—" // черга практично нульова
                    : String.format("%.2f%%", error(queue, th[0]));
            System.out.printf("  %3d | %6d | %5.2f | %.4f | %13.5f | %7.5f | %7s "
                    + "| %23.4f | %6.4f | %6.2f%%%n", k, channels[k - 1], service[k - 1],
                    lambda[k - 1], th[0], queue, queueError, th[1], busy, error(busy, th[1]));
        }
        double out = m.mark("розгалуження", "P5") / TIME; // вийшли з мережі
        System.out.printf("  час перебування в мережі (Літтл): теорія %.4f, модель %.4f, "
                + "похибка %.2f%%%n%n", inTheory * ARRIVAL, inModel / out,
                error(inModel / out, inTheory * ARRIVAL));
    }

    static double error(double value, double theory) {
        return Math.abs(value - theory) / theory * 100;
    }

    /** Ланцюг з n однакових СМО: генератор → СМО 1 → … → СМО n. */
    static Model chain(int n) throws Exception {
        Model m = new Model().add("генератор", NetLibrary.CreateNetGenerator(1.0));
        String previous = "генератор", out = "P2";
        for (int k = 1; k <= n; k++) {
            m.add("СМО " + k, NetLibrary.CreateNetSMOwithoutQueue(1, 0.5, String.valueOf(k)));
            m.link(previous, out, "СМО " + k, "P1");
            previous = "СМО " + k;
            out = "P3";
        }
        return m;
    }

    /** Найменший із повторних замірів часу імітації ланцюга, мс; повертає також кількість подій. */
    static double[] measure(int n, double time) throws Exception {
        double best = Double.MAX_VALUE, total = 0;
        long events = 0;
        while (total < 1000 || best == Double.MAX_VALUE) {
            Model m = chain(n);
            System.gc();
            long start = System.nanoTime();
            m.run(time);
            double ms = (System.nanoTime() - start) / 1e6;
            best = Math.min(best, ms);
            total += ms;
            events = m.events;
        }
        return new double[]{best, events};
    }

    public static void main(String[] args) throws Exception {
        test("Тестова модель бібліотеки", new int[]{1, 1, 1, 2}, new double[]{0.6, 0.3, 0.4, 0.1});
        test("Модель з навантаженими СМО 2–4", new int[]{1, 1, 1, 2},
                new double[]{0.6, 3.0, 4.0, 3.0});

        double time = 2000;
        System.out.printf("Час імітації ланцюга з n СМО (λ = 1, tобсл = 0,5), T = %.0f%n", time);
        System.out.println("   n | об'єктів | подій   | подій/(n+1)T | час, мс | мкс на подію "
                + "| нс на подію і об'єкт");
        measure(20, time); // прогрів JIT
        int[] ns = {5, 10, 20, 40, 80, 160};
        double[] logN = new double[ns.length], logT = new double[ns.length];
        double[] logE = new double[ns.length];
        for (int i = 0; i < ns.length; i++) {
            int n = ns[i];
            double[] r = measure(n, time);
            double perEvent = r[0] * 1000 / r[1];
            System.out.printf(" %3d | %8d | %7.0f | %12.3f | %7.1f | %12.3f | %20.1f%n", n, n + 1,
                    r[1], r[1] / ((n + 1) * time), r[0], perEvent, perEvent * 1000 / (n + 1));
            logN[i] = Math.log(n);
            logT[i] = Math.log(r[0]);
            logE[i] = Math.log(perEvent);
        }
        System.out.printf("Показник степеня: час імітації ~ n^%.2f, час однієї події ~ n^%.2f%n",
                slope(logN, logT), slope(logN, logE));
    }

    static double slope(double[] x, double[] y) {
        double mx = 0, my = 0, sxy = 0, sxx = 0;
        for (int i = 0; i < x.length; i++) {
            mx += x[i] / x.length;
            my += y[i] / y.length;
        }
        for (int i = 0; i < x.length; i++) {
            sxy += (x[i] - mx) * (y[i] - my);
            sxx += (x[i] - mx) * (x[i] - mx);
        }
        return sxy / sxx;
    }
}
