package fridges;

/** Один прогін моделі з параметрами завдання A7 (час у тижнях). */
public class Main {
    public static void main(String[] args) {
        double time = 20_000;
        FridgeModel m = new FridgeModel(Params.BASE, 1);
        Results r = m.run(time, 0);
        System.out.printf("Запаси холодильників, T = %.0f тижнів, подій %d%n", time,
                m.simulator.events());
        System.out.printf("Покупців %d: продано %d, пішли в інший магазин %d, "
                + "повторних замовлень %d, чекають %d%n", r.customers(), r.sold(), r.lost(),
                r.backorders(), m.backlog.mark());
        System.out.printf("Кількість холодильників у запасі: середнє %.4f, СКВ %.4f, min %.0f, "
                + "max %.0f%n", r.stock().mean(), r.stock().std(), r.stock().min(),
                r.stock().max());
        Stats b = r.between();
        System.out.printf("Час між продажами, що не відбулися: середнє %.4f, СКВ %.4f, min %.4f, "
                + "max %.4f тижня (%d інтервалів)%n", b.mean(), b.std(), b.min(), b.max(),
                r.intervals().length);
        System.out.printf("Частка втрачених продажів %.4f; середній невдоволений попит %.4f; "
                + "замовлень %d, середній розмір %.2f%n", r.lostShare(), r.meanBacklog(),
                r.orders(), r.meanOrder());
    }
}
