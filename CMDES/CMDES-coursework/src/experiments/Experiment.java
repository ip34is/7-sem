package experiments;

import fridges.FridgeModel;
import fridges.Params;
import fridges.Results;
import java.io.IOException;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

/** Спільні засоби експериментів: повторні прогони моделі і запис результатів у CSV. */
final class Experiment {
    static final Path RESULTS = Path.of("results");
    /** Тривалість одного прогону і перехідного періоду, тижнів (визначені в Transient). */
    static final double TIME = 2000, WARMUP = 50;

    private Experiment() {
    }

    record Response(double stock, double between, double lostShare, int missedOrders) {
    }

    static Response response(Params p, long seed) {
        FridgeModel m = new FridgeModel(p, seed);
        Results r = m.run(TIME + WARMUP, WARMUP);
        return new Response(r.stock().mean(), r.between().mean(), r.lostShare(), m.missedOrders);
    }

    /** Сумарна кількість пропущених замовлень (потрібне було друге замовлення в дорозі). */
    static long missedOrders;

    /** n прогонів із зернами seed, seed + 1, …: стовпці stock, between, lostShare. */
    static double[][] replicate(Params p, int n, long seed) {
        double[][] y = new double[3][n];
        for (int i = 0; i < n; i++) {
            Response r = response(p, seed + i);
            missedOrders += r.missedOrders();
            y[0][i] = r.stock();
            y[1][i] = r.between();
            y[2][i] = r.lostShare();
        }
        return y;
    }

    static double mean(double[] x) {
        double s = 0;
        for (double v : x) {
            s += v;
        }
        return s / x.length;
    }

    static double std(double[] x) {
        double m = mean(x), s = 0;
        for (double v : x) {
            s += (v - m) * (v - m);
        }
        return Math.sqrt(s / (x.length - 1));
    }

    static PrintWriter csv(String name, String header) throws IOException {
        Files.createDirectories(RESULTS);
        PrintWriter w = new PrintWriter(Files.newBufferedWriter(RESULTS.resolve(name),
                StandardCharsets.UTF_8));
        w.println(header);
        return w;
    }
}
