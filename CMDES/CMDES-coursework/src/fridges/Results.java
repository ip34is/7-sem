package fridges;

import java.util.List;

/**
 * Вихідні характеристики одного прогону моделі (після перехідного періоду).
 *
 * @param stock     середнє, СКВ, мінімум і максимум кількості холодильників у запасі за часом
 * @param intervals інтервали між продажами, що не відбулися, тижнів
 */
public record Results(double time, long customers, long sold, long lost, long backorders,
                      Stats stock, double meanBacklog, long orders, double meanOrder,
                      double[] intervals) {

    static Results of(FridgeModel m, double time) {
        List<Double> moments = m.otherShop.exitTimes();
        double[] intervals = new double[Math.max(moments.size() - 1, 0)];
        for (int i = 1; i < moments.size(); i++) {
            intervals[i - 1] = moments.get(i) - moments.get(i - 1);
        }
        long orders = m.order.exits();
        return new Results(time, m.demand.exits(), m.sale.exits() + m.fill.exits(),
                m.otherShop.exits(), m.backorder.exits(),
                new Stats(m.stock.mean(), m.stock.std(), m.stock.min(), m.stock.max()),
                m.backlog.mean(), orders, orders == 0 ? 0 : (double) m.order.delivered(0) / orders,
                intervals);
    }

    public double lostShare() {
        return customers == 0 ? 0 : (double) lost / customers;
    }

    public Stats between() {
        return Stats.of(intervals);
    }
}
