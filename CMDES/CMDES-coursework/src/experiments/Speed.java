package experiments;

import fridges.FridgeModel;
import fridges.Params;
import fridges.Results;

/** Швидкодія власного алгоритму: ті самі 100 прогонів по 2000 тижнів, що й у check/LibraryCheck. */
public class Speed {
    public static void main(String[] args) {
        for (int round = 0; round < 2; round++) { // перший раунд — прогрів JIT-компілятора
            double stock = 0, lost = 0;
            long events = 0, start = System.nanoTime();
            for (int i = 0; i < 100; i++) {
                FridgeModel m = new FridgeModel(Params.BASE, 9000 + i);
                Results r = m.run(2000, 0);
                stock += r.stock().mean() / 100;
                lost += r.lostShare() / 100;
                events += m.simulator.events();
            }
            double seconds = (System.nanoTime() - start) / 1e9;
            if (round == 1) {
                System.out.printf("Власний алгоритм: 100 прогонів по 2000 тижнів: середній "
                        + "запас %.4f, частка втрачених продажів %.4f; час %.2f с, %d подій "
                        + "(%.0f подій/с)%n",
                        stock, lost, seconds, events, events / seconds);
            }
        }
    }
}
