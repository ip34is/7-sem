import java.util.ArrayList;
import java.util.List;
import ua.stetsenkoinna.petriobj.ArcIn;
import ua.stetsenkoinna.petriobj.ArcOut;
import ua.stetsenkoinna.petriobj.ExceptionInvalidNetStructure;
import ua.stetsenkoinna.petriobj.ExceptionInvalidTimeDelay;
import ua.stetsenkoinna.petriobj.PetriNet;
import ua.stetsenkoinna.petriobj.PetriObjModel;
import ua.stetsenkoinna.petriobj.PetriP;
import ua.stetsenkoinna.petriobj.PetriSim;
import ua.stetsenkoinna.petriobj.PetriT;

/**
 * Перевірка власного алгоритму: та сама система, змодельована бібліотекою PetriObjModelPaint
 * (мережа практикуму 6, побудована в її редакторі). Повторні прогони без перехідного періоду.
 * Запуск: run_check.bat (потрібен jar редактора PetriObjModelPaint).
 */
public class LibraryCheck {
    static final double TIME = 2000;
    static final int RUNS = 100;

    public static void main(String[] args) throws Exception {
        for (int round = 0; round < 2; round++) { // перший раунд — прогрів JIT-компілятора
            double stock = 0, lost = 0;
            long start = System.nanoTime();
            for (int i = 0; i < RUNS; i++) {
                double[] r = run();
                stock += r[0] / RUNS;
                lost += r[1] / RUNS;
            }
            double seconds = (System.nanoTime() - start) / 1e9;
            if (round == 1) {
                System.out.printf("PetriObjModelPaint: %d прогонів по %.0f тижнів: середній запас "
                        + "%.4f, частка втрачених продажів %.4f; час %.2f с%n", RUNS, TIME, stock,
                        lost, seconds);
            }
        }
    }

    /** Один прогін: {середній запас, частка втрачених продажів}. */
    static double[] run() throws Exception {
        PetriNet net = CreateNetFridges(72, 18, 4);
        PetriT demand = null;
        for (PetriT t : net.getListT()) {
            if (t.getName().equals("попит")) {
                demand = t;
                demand.setMoments(true);
            }
        }
        PetriObjModel model = new PetriObjModel(new ArrayList<>(List.of(new PetriSim(net))));
        model.setIsProtokol(false);
        model.go(TIME);
        double stock = 0, lost = 0;
        for (PetriP p : net.getListP()) {
            if (p.getName().equals("запас")) {
                stock = p.getMean();
            }
            if (p.getName().equals("продаж не відбувся")) {
                lost = p.getMark();
            }
        }
        return new double[]{stock, lost / demand.getOutMoments().size()};
    }

    // Мережа практикуму 6 (метод, збережений редактором командою Save net as method)
    static PetriNet CreateNetFridges(int level, int reorder, double review)
            throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("генератор попиту",1));
        d_P.add(new PetriP("покупець",0));
        d_P.add(new PetriP("запас",level));
        d_P.add(new PetriP("продано",0));
        d_P.add(new PetriP("продаж не відбувся",0));
        d_P.add(new PetriP("невдоволений попит",0));
        d_P.add(new PetriP("нестача до рівня",0));
        d_P.add(new PetriP("таймер перегляду",1));
        d_P.add(new PetriP("перегляд запасу",0));
        d_P.add(new PetriP("розміщення замовлення",0));
        d_P.add(new PetriP("переглядів без замовлення",0));
        d_P.add(new PetriP("замовлено",0));
        d_P.add(new PetriP("розміщено замовлень",0));
        d_T.add(new PetriT("попит",0.2));
        d_T.get(0).setDistribution("exp", d_T.get(0).getTimeServ());
        d_T.get(0).setParamDeviation(0.0);
        d_T.add(new PetriT("продаж",0.0));
        d_T.get(1).setPriority(2);
        d_T.add(new PetriT("інший магазин",0.0));
        d_T.get(2).setPriority(1);
        d_T.get(2).setProbability(0.8);
        d_T.add(new PetriT("повторне замовлення",0.0));
        d_T.get(3).setPriority(1);
        d_T.get(3).setProbability(0.2);
        d_T.add(new PetriT("видача відкладених",0.0));
        d_T.get(4).setPriority(3);
        d_T.add(new PetriT("перегляд",review));
        d_T.add(new PetriT("замовити",0.0));
        d_T.get(6).setPriority(2);
        d_T.add(new PetriT("не замовляти",0.0));
        d_T.get(7).setPriority(1);
        d_T.add(new PetriT("замовлення одиниці",0.0));
        d_T.get(8).setPriority(3);
        d_T.add(new PetriT("доставка",3.0));
        d_T.add(new PetriT("кінець замовлення",0.0));
        d_T.get(10).setPriority(1);
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(1),1));
        d_In.add(new ArcIn(d_P.get(2),d_T.get(1),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(2),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(3),1));
        d_In.add(new ArcIn(d_P.get(5),d_T.get(4),1));
        d_In.add(new ArcIn(d_P.get(2),d_T.get(4),1));
        d_In.add(new ArcIn(d_P.get(7),d_T.get(5),1));
        d_In.add(new ArcIn(d_P.get(8),d_T.get(6),1));
        d_In.add(new ArcIn(d_P.get(6),d_T.get(6),level - reorder));
        d_In.get(9).setInf(true);
        d_In.add(new ArcIn(d_P.get(8),d_T.get(7),1));
        d_In.add(new ArcIn(d_P.get(6),d_T.get(8),1));
        d_In.add(new ArcIn(d_P.get(9),d_T.get(8),1));
        d_In.get(12).setInf(true);
        d_In.add(new ArcIn(d_P.get(11),d_T.get(9),1));
        d_In.add(new ArcIn(d_P.get(9),d_T.get(10),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(0),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(1),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(3),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(6),1));
        d_Out.add(new ArcOut(d_T.get(2),d_P.get(4),1));
        d_Out.add(new ArcOut(d_T.get(3),d_P.get(5),1));
        d_Out.add(new ArcOut(d_T.get(3),d_P.get(6),1));
        d_Out.add(new ArcOut(d_T.get(4),d_P.get(3),1));
        d_Out.add(new ArcOut(d_T.get(5),d_P.get(7),1));
        d_Out.add(new ArcOut(d_T.get(5),d_P.get(8),1));
        d_Out.add(new ArcOut(d_T.get(6),d_P.get(9),1));
        d_Out.add(new ArcOut(d_T.get(7),d_P.get(10),1));
        d_Out.add(new ArcOut(d_T.get(8),d_P.get(11),1));
        d_Out.add(new ArcOut(d_T.get(9),d_P.get(2),1));
        d_Out.add(new ArcOut(d_T.get(10),d_P.get(12),1));
        PetriNet d_Net = new PetriNet("Fridges",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }
}
