package fridges;

import static petri.PetriNet.det;

import petri.PetriNet;
import petri.Place;
import petri.Simulator;
import petri.Transition;

/**
 * Стохастична мережа Петрі системи управління запасами холодильників (завдання A7).
 * Позиція P7 «нестача до рівня» завжди містить S − (запас + замовлено − невдоволений попит),
 * тому правило замовлення задається кратністю дуги, що залежить від маркірування P7.
 */
public final class FridgeModel {
    public final Params params;
    public final PetriNet net;
    public final Place generator, customer, stock, backlog, sold, lost, shortage, timer, review,
            skipped;
    public final Transition demand, sale, otherShop, backorder, fill, reviewing, order, noOrder;
    public final Simulator simulator;
    /** Переглядів, на яких потрібне замовлення не розміщено, бо попереднє ще в дорозі. */
    public int missedOrders;

    public FridgeModel(Params p, long seed) {
        params = p;
        net = new PetriNet(seed);
        generator = net.place("P1 генератор попиту", 1);
        customer = net.place("P2 покупець", 0);
        stock = net.place("P3 запас", p.initialStock());
        backlog = net.place("P4 невдоволений попит", 0);
        sold = net.place("P5 продано", 0);
        lost = net.place("P6 продаж не відбувся", 0);
        shortage = net.place("P7 нестача до рівня", p.level() - p.initialStock());
        timer = net.place("P8 таймер перегляду", 1);
        review = net.place("P9 перегляд запасу", 0);
        skipped = net.place("P10 переглядів без замовлення", 0);

        demand = net.transition("T1 попит", net.exp(p.demandMean()))
                .input(generator, 1).output(generator, 1).output(customer, 1);
        sale = net.transition("T2 продаж", det(0), 2, 1)
                .input(customer, 1).input(stock, 1).output(sold, 1).output(shortage, 1);
        otherShop = net.transition("T3 інший магазин", det(0), 1, p.lostProbability())
                .input(customer, 1).output(lost, 1).recordExits();
        backorder = net.transition("T4 повторне замовлення", det(0), 1, 1 - p.lostProbability())
                .input(customer, 1).output(backlog, 1).output(shortage, 1);
        fill = net.transition("T5 видача відкладених", det(0), 3, 1)
                .input(backlog, 1).input(stock, 1).output(sold, 1);
        reviewing = net.transition("T6 перегляд", det(p.review()))
                .input(timer, 1).output(timer, 1).output(review, 1);
        // стан запасу ≤ s ⇔ нестача ≥ S − s: кратність max(S − s, M(P7)) забирає всю нестачу
        int threshold = p.level() - p.reorderPoint();
        order = net.transition("T7 замовлення і доставка", det(p.lead()), 1, 1)
                .input(review, 1).input(shortage, () -> Math.max(threshold, shortage.mark()))
                .output(stock, shortage::mark);
        noOrder = net.transition("T8 без замовлення", det(0))
                .input(review, 1).output(skipped, 1)
                .onEnter(() -> missedOrders += shortage.mark() >= threshold ? 1 : 0);
        order.recordExits(); // моменти доставки — щоб розрізняти інтервали між втратами
        simulator = new Simulator(net);
    }

    /** Поточний стан запасу: наявний запас + замовлені холодильники − невдоволений попит. */
    public int position() {
        return stock.mark() + order.tokensInside(0) - backlog.mark();
    }

    /**
     * Ліва частина інваріанта M(P3) + q(T7) − M(P4) + M(P7) + B(T2) = S, де q(T7) — замовлені
     * холодильники в дорозі, B(T2) — продаж, що виконується (запас уже зменшено, нестачу — ще ні).
     */
    public int invariant() {
        return position() + shortage.mark() + sale.tokensInside(1);
    }

    public Results run(double time, double warmup) {
        missedOrders = 0;
        simulator.run(time, warmup);
        return Results.of(this, time - warmup);
    }
}
