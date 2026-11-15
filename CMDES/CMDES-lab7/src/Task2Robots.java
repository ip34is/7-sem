/**
 * Завдання 2: Петрі-об'єктна модель гнучкої виробничої системи (завдання 2 практикуму 5), час у с.
 * Об'єкти: надходження, два верстати, склад і роботи (варіант 1) або керування роботами та
 * три перевезення (варіант 2).
 */
public class Task2Robots {
    static final double TIME = 360_000; // 100 годин
    static final String[] FROM = {"надходження", "верстат 1", "верстат 2"};
    static final String[] TO = {"верстат 1", "верстат 2", "склад"};
    static final double[] DISTANCE = {6, 7, 5}; // довжини трьох шляхів, с

    record Result(double perHour, double queue, double robots, double[] occupied,
                  double[] processing, double timeInSystem, int stored) {
    }

    /** Надходження, верстати і склад — однакові в обох варіантах. */
    static Model stations(double arrival) throws Exception {
        return new Model().add("надходження", Nets.CreateNetArrivals(arrival))
                .add("верстат 1", Nets.CreateNetMachine("norm", 60, 10, 3))
                .add("верстат 2", Nets.CreateNetMachine("exp", 100, 0, 3))
                .add("склад", Nets.CreateNetWarehouse(3));
    }

    /** Звідки об'єкт забирає деталь, куди бронює місце і куди її кладе (шлях k = 0, 1, 2). */
    static String[] ends(int k) {
        String ready = k == 0 ? "деталь на пункті прибуття" : "оброблено";
        return k == 2
                ? new String[]{ready, "місця розвантаження", "деталь доставлено"}
                : new String[]{ready, "вільні місця", "деталь на верстаті"};
    }

    /** Варіант 1: робот k закріплений за шляхом k. */
    static Model dedicated(double arrival) throws Exception {
        Model m = stations(arrival);
        for (int k = 0; k < 3; k++) {
            String robot = "робот " + (k + 1);
            String[] e = ends(k);
            m.add(robot, Nets.CreateNetRobot(DISTANCE[k]))
                    .link(robot, "деталь чекає", FROM[k], e[0])
                    .link(robot, "місце призначення", TO[k], e[1])
                    .link(robot, "доставлена деталь", TO[k], e[2]);
            if (k > 0) { // деталь знято з верстата — місце на ньому звільнилось
                m.link(robot, "звільнене місце", FROM[k], "вільні місця");
            }
        }
        return m;
    }

    /** Варіант 2: «керування роботами» викликає найближчого робота, перевезення k везе деталь. */
    static Model shared(double arrival) throws Exception {
        Model m = stations(arrival).add("керування роботами", Nets.CreateNetDispatcher());
        String[] at = {"робот: верстат 1", "робот: верстат 2", "робот: склад"};
        for (int k = 0; k < 3; k++) {
            String[] e = ends(k);
            String tr = "перевезення " + (k + 1);
            m.link("керування роботами", "деталь чекає " + (k + 1), FROM[k], e[0])
                    .link("керування роботами", "місце призначення " + (k + 1), TO[k], e[1])
                    .add(tr, Nets.CreateNetTransport(DISTANCE[k]))
                    .link(tr, "робот біля деталі", "керування роботами",
                            "робот біля деталі " + (k + 1))
                    .link(tr, "доставлена деталь", TO[k], e[2])
                    .link(tr, "робот вільний у пункті призначення", "керування роботами", at[k]);
            if (k > 0) {
                m.link(tr, "звільнене місце", FROM[k], "вільні місця");
            }
        }
        return m;
    }

    static Result run(boolean isShared, double arrival) throws Exception {
        Model m = (isShared ? shared(arrival) : dedicated(arrival)).run(TIME);
        // деталі в системі: чекають, обробляються, лежать на верстаті або їх везе робот
        double inSystem = m.mean("надходження", "деталь на пункті прибуття")
                + m.mean("склад", "деталь доставлено");
        double[] occupied = new double[2], processing = new double[2];
        for (int i = 0; i < 2; i++) {
            String machine = "верстат " + (i + 1);
            occupied[i] = 3 - m.mean(machine, "вільні місця");
            processing[i] = m.busy(machine, "обробка");
            inSystem += m.mean(machine, "деталь на верстаті") + processing[i]
                    + m.mean(machine, "оброблено");
        }
        double robotsFree = 0;
        for (int k = 1; k <= 3; k++) {
            String carrier = (isShared ? "перевезення " : "робот ") + k;
            inSystem += m.busy(carrier, "захоплення") + m.mean(carrier, "робот з деталлю")
                    + m.busy(carrier, "переміщення і вивільнення");
            if (isShared) { // робот їде до деталі (деталь уже в переході) або стоїть біля неї
                inSystem += m.mean("керування роботами", "робот біля деталі " + k);
            } else {
                robotsFree += m.mean(carrier, "робот вільний");
            }
        }
        if (isShared) {
            inSystem += m.busy("керування роботами");
            for (String place : new String[]{"пункт прибуття", "верстат 1", "верстат 2", "склад"}) {
                robotsFree += m.mean("керування роботами", "робот: " + place);
            }
        }
        int stored = m.mark("склад", "склад");
        double throughput = stored / TIME;
        return new Result(throughput * 3600, m.mean("надходження", "деталь на пункті прибуття"),
                3 - robotsFree, occupied, processing, inSystem / throughput, stored);
    }

    static void print(String title, Result r) {
        System.out.println(title);
        System.out.printf("  на складі %d деталей; пропускна здатність %.2f деталі/год "
                + "(надходить 90 деталей/год)%n", r.stored, r.perHour);
        System.out.printf("  середня черга на пункті прибуття: %.2f; зайнятих роботів: %.3f з 3%n",
                r.queue, r.robots);
        for (int i = 0; i < 2; i++) {
            System.out.printf("  верстат %d: зайнято місць %.3f з 3, з них обробка %.3f%n",
                    i + 1, r.occupied[i], r.processing[i]);
        }
    }

    public static void main(String[] args) throws Exception {
        System.out.printf("Гнучка виробнича система, Петрі-об'єктна модель, T = %.0f с (100 год)%n",
                TIME);
        print("Варіант 1: по одному роботу на кожному шляху (7 Петрі-об'єктів)", run(false, 40));
        print("Варіант 2: кожен робот на кожному шляху, їде найближчий (8 Петрі-об'єктів)",
                run(true, 40));
        System.out.println("\nПропускна здатність при різному інтервалі надходження, деталей/год:");
        System.out.println(" інтервал, с | надходить | варіант 1 | варіант 2 "
                + "| час у системі, с: варіант 1 | варіант 2");
        for (double arrival : new double[]{60, 50, 45, 40, 30, 20}) {
            Result a = run(false, arrival), b = run(true, arrival);
            System.out.printf(" %11.0f | %9.1f | %9.2f | %9.2f | %26.0f | %9.0f%n", arrival,
                    3600 / arrival, a.perHour, b.perHour, a.timeInSystem, b.timeInSystem);
        }
    }
}
