package experiments;

import fridges.FridgeModel;
import fridges.Params;
import java.io.PrintWriter;

/** Траєкторія запасу, стану запасу і невдоволеного попиту протягом двох років (для рисунка). */
public class Trajectory {
    public static void main(String[] args) throws Exception {
        FridgeModel m = new FridgeModel(Params.BASE, 1);
        try (PrintWriter w = Experiment.csv("trajectory.csv", "t,stock,position,backlog")) {
            m.simulator.observe((t, dt) -> {
                if (dt > 0) {
                    w.printf("%.4f,%d,%d,%d%n", t, m.stock.mark(), m.position(), m.backlog.mark());
                }
            });
            m.run(104, 0);
        }
        System.out.println("Траєкторія за 104 тижні записана в results/trajectory.csv");
    }
}
