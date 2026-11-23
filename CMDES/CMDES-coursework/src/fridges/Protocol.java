package fridges;

/** Фрагменти протоколу подій: перегляд із замовленням і доставка замовлення. */
public class Protocol {
    public static void main(String[] args) {
        FridgeModel m = new FridgeModel(Params.BASE, 1);
        StringBuilder names = new StringBuilder("Позиції: ");
        m.net.places().forEach(p -> names.append(p.name).append("; "));
        System.out.println(names);
        double[][] windows = {{0, 1}, {11.95, 12.05}, {14.95, 15.05}};
        for (double[] w : windows) {
            System.out.printf("%nПротокол на інтервалі [%.2f; %.2f] тижнів:%n", w[0], w[1]);
            FridgeModel run = new FridgeModel(Params.BASE, 1); // той самий прогін (те саме зерно)
            run.simulator.protocol(System.out, w[0], w[1]);
            run.run(w[1], 0);
        }
    }
}
