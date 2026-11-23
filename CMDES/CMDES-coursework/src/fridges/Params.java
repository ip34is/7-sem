package fridges;

/**
 * Вхідні змінні моделі (час — у тижнях): контрольний рівень S, точка замовлення s, період
 * перегляду запасу, час доставки, середній інтервал між замовленнями покупців, ймовірність того,
 * що покупець без холодильника піде в інший магазин, і початковий запас.
 */
public record Params(int level, int reorderPoint, double review, double lead, double demandMean,
                     double lostProbability, int initialStock) {

    /** Значення за текстом завдання. */
    public static final Params BASE = new Params(72, 18, 4, 3, 0.2, 0.8, 72);

    public Params withLevel(int v) {
        return new Params(v, reorderPoint, review, lead, demandMean, lostProbability, v);
    }

    public Params withReorderPoint(int v) {
        return new Params(level, v, review, lead, demandMean, lostProbability, initialStock);
    }

    public Params withReview(double v) {
        return new Params(level, reorderPoint, v, lead, demandMean, lostProbability, initialStock);
    }

    public Params withLead(double v) {
        return new Params(level, reorderPoint, review, v, demandMean, lostProbability,
                initialStock);
    }

    public Params withDemandMean(double v) {
        return new Params(level, reorderPoint, review, lead, v, lostProbability, initialStock);
    }

    public Params withLostProbability(double v) {
        return new Params(level, reorderPoint, review, lead, demandMean, v, initialStock);
    }

    public Params withInitialStock(int v) {
        return new Params(level, reorderPoint, review, lead, demandMean, lostProbability, v);
    }
}
