import java.util.ArrayList;
import ua.stetsenkoinna.petriobj.ArcIn;
import ua.stetsenkoinna.petriobj.ArcOut;
import ua.stetsenkoinna.petriobj.ExceptionInvalidNetStructure;
import ua.stetsenkoinna.petriobj.ExceptionInvalidTimeDelay;
import ua.stetsenkoinna.petriobj.PetriNet;
import ua.stetsenkoinna.petriobj.PetriP;
import ua.stetsenkoinna.petriobj.PetriT;

/**
 * Мережі Петрі-об'єктів, побудовані в редакторі PetriObjModelPaint і збережені командою
 * «Save net as method» (nets/objects/*.txt). Змінено лише сигнатури: параметри об'єкта
 * передаються в метод замість чисел із редактора, тож одна мережа дає групу Петрі-об'єктів.
 * CreateNetConveyor — мережа конвеєра практикуму 5 (одна мережа) для порівняння в завданні 4.
 */
final class Nets {

    private Nets() {
    }

    static PetriNet CreateNetArrivals(double interval)
            throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("генератор",1));
        d_P.add(new PetriP("деталь на пункті прибуття",0));
        d_T.add(new PetriT("надходження",interval));
        d_T.get(0).setDistribution("exp", d_T.get(0).getTimeServ());
        d_T.get(0).setParamDeviation(0.0);
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(0),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(1),1));
        PetriNet d_Net = new PetriNet("Arrivals",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }

    static PetriNet CreateNetMachine(String distribution, double mean, double deviation, int places)
            throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("деталь на верстаті",0));
        d_P.add(new PetriP("оброблено",0));
        d_P.add(new PetriP("вільні місця",places));
        d_T.add(new PetriT("обробка",mean));
        d_T.get(0).setDistribution(distribution, d_T.get(0).getTimeServ());
        d_T.get(0).setParamDeviation(deviation);
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(1),1));
        PetriNet d_Net = new PetriNet("Machine",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }

    static PetriNet CreateNetWarehouse(int spots)
            throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("деталь доставлено",0));
        d_P.add(new PetriP("склад",0));
        d_P.add(new PetriP("місця розвантаження",spots));
        d_T.add(new PetriT("розміщення на складі",0.0));
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(1),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(2),1));
        PetriNet d_Net = new PetriNet("Warehouse",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }

    static PetriNet CreateNetRobot(double distance)
            throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("робот вільний",1));
        d_P.add(new PetriP("деталь чекає",0));
        d_P.add(new PetriP("місце призначення",0));
        d_P.add(new PetriP("звільнене місце",0));
        d_P.add(new PetriP("робот з деталлю",0));
        d_P.add(new PetriP("доставлена деталь",0));
        d_P.add(new PetriP("робот повертається",0));
        d_T.add(new PetriT("захоплення",8.0));
        d_T.get(0).setDistribution("unif", d_T.get(0).getTimeServ());
        d_T.get(0).setParamDeviation(1.0);
        d_T.add(new PetriT("переміщення і вивільнення",8 + distance));
        d_T.get(1).setDistribution("unif", d_T.get(1).getTimeServ());
        d_T.get(1).setParamDeviation(1.0);
        d_T.add(new PetriT("повернення",distance));
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(2),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(4),d_T.get(1),1));
        d_In.add(new ArcIn(d_P.get(6),d_T.get(2),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(4),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(3),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(5),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(6),1));
        d_Out.add(new ArcOut(d_T.get(2),d_P.get(0),1));
        PetriNet d_Net = new PetriNet("Robot",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }

    static PetriNet CreateNetDispatcher()
            throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("робот: пункт прибуття",1));
        d_P.add(new PetriP("робот: верстат 1",1));
        d_P.add(new PetriP("робот: верстат 2",1));
        d_P.add(new PetriP("робот: склад",0));
        d_P.add(new PetriP("деталь чекає 1",0));
        d_P.add(new PetriP("місце призначення 1",0));
        d_P.add(new PetriP("робот біля деталі 1",0));
        d_P.add(new PetriP("деталь чекає 2",0));
        d_P.add(new PetriP("місце призначення 2",0));
        d_P.add(new PetriP("робот біля деталі 2",0));
        d_P.add(new PetriP("деталь чекає 3",0));
        d_P.add(new PetriP("місце призначення 3",0));
        d_P.add(new PetriP("робот біля деталі 3",0));
        d_T.add(new PetriT("робот пункт прибуття -> пункт прибуття",0.0));
        d_T.get(0).setPriority(100);
        d_T.add(new PetriT("робот верстат 1 -> пункт прибуття",6.0));
        d_T.get(1).setPriority(94);
        d_T.add(new PetriT("робот верстат 2 -> пункт прибуття",13.0));
        d_T.get(2).setPriority(87);
        d_T.add(new PetriT("робот склад -> пункт прибуття",18.0));
        d_T.get(3).setPriority(82);
        d_T.add(new PetriT("робот пункт прибуття -> верстат 1",6.0));
        d_T.get(4).setPriority(94);
        d_T.add(new PetriT("робот верстат 1 -> верстат 1",0.0));
        d_T.get(5).setPriority(100);
        d_T.add(new PetriT("робот верстат 2 -> верстат 1",7.0));
        d_T.get(6).setPriority(93);
        d_T.add(new PetriT("робот склад -> верстат 1",12.0));
        d_T.get(7).setPriority(88);
        d_T.add(new PetriT("робот пункт прибуття -> верстат 2",13.0));
        d_T.get(8).setPriority(87);
        d_T.add(new PetriT("робот верстат 1 -> верстат 2",7.0));
        d_T.get(9).setPriority(93);
        d_T.add(new PetriT("робот верстат 2 -> верстат 2",0.0));
        d_T.get(10).setPriority(100);
        d_T.add(new PetriT("робот склад -> верстат 2",5.0));
        d_T.get(11).setPriority(95);
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(4),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(5),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(1),1));
        d_In.add(new ArcIn(d_P.get(4),d_T.get(1),1));
        d_In.add(new ArcIn(d_P.get(5),d_T.get(1),1));
        d_In.add(new ArcIn(d_P.get(2),d_T.get(2),1));
        d_In.add(new ArcIn(d_P.get(4),d_T.get(2),1));
        d_In.add(new ArcIn(d_P.get(5),d_T.get(2),1));
        d_In.add(new ArcIn(d_P.get(3),d_T.get(3),1));
        d_In.add(new ArcIn(d_P.get(4),d_T.get(3),1));
        d_In.add(new ArcIn(d_P.get(5),d_T.get(3),1));
        d_In.add(new ArcIn(d_P.get(0),d_T.get(4),1));
        d_In.add(new ArcIn(d_P.get(7),d_T.get(4),1));
        d_In.add(new ArcIn(d_P.get(8),d_T.get(4),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(5),1));
        d_In.add(new ArcIn(d_P.get(7),d_T.get(5),1));
        d_In.add(new ArcIn(d_P.get(8),d_T.get(5),1));
        d_In.add(new ArcIn(d_P.get(2),d_T.get(6),1));
        d_In.add(new ArcIn(d_P.get(7),d_T.get(6),1));
        d_In.add(new ArcIn(d_P.get(8),d_T.get(6),1));
        d_In.add(new ArcIn(d_P.get(3),d_T.get(7),1));
        d_In.add(new ArcIn(d_P.get(7),d_T.get(7),1));
        d_In.add(new ArcIn(d_P.get(8),d_T.get(7),1));
        d_In.add(new ArcIn(d_P.get(0),d_T.get(8),1));
        d_In.add(new ArcIn(d_P.get(10),d_T.get(8),1));
        d_In.add(new ArcIn(d_P.get(11),d_T.get(8),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(9),1));
        d_In.add(new ArcIn(d_P.get(10),d_T.get(9),1));
        d_In.add(new ArcIn(d_P.get(11),d_T.get(9),1));
        d_In.add(new ArcIn(d_P.get(2),d_T.get(10),1));
        d_In.add(new ArcIn(d_P.get(10),d_T.get(10),1));
        d_In.add(new ArcIn(d_P.get(11),d_T.get(10),1));
        d_In.add(new ArcIn(d_P.get(3),d_T.get(11),1));
        d_In.add(new ArcIn(d_P.get(10),d_T.get(11),1));
        d_In.add(new ArcIn(d_P.get(11),d_T.get(11),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(6),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(6),1));
        d_Out.add(new ArcOut(d_T.get(2),d_P.get(6),1));
        d_Out.add(new ArcOut(d_T.get(3),d_P.get(6),1));
        d_Out.add(new ArcOut(d_T.get(4),d_P.get(9),1));
        d_Out.add(new ArcOut(d_T.get(5),d_P.get(9),1));
        d_Out.add(new ArcOut(d_T.get(6),d_P.get(9),1));
        d_Out.add(new ArcOut(d_T.get(7),d_P.get(9),1));
        d_Out.add(new ArcOut(d_T.get(8),d_P.get(12),1));
        d_Out.add(new ArcOut(d_T.get(9),d_P.get(12),1));
        d_Out.add(new ArcOut(d_T.get(10),d_P.get(12),1));
        d_Out.add(new ArcOut(d_T.get(11),d_P.get(12),1));
        PetriNet d_Net = new PetriNet("Dispatcher",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }

    static PetriNet CreateNetTransport(double distance)
            throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("робот біля деталі",0));
        d_P.add(new PetriP("робот з деталлю",0));
        d_P.add(new PetriP("звільнене місце",0));
        d_P.add(new PetriP("доставлена деталь",0));
        d_P.add(new PetriP("робот вільний у пункті призначення",0));
        d_T.add(new PetriT("захоплення",8.0));
        d_T.get(0).setDistribution("unif", d_T.get(0).getTimeServ());
        d_T.get(0).setParamDeviation(1.0);
        d_T.add(new PetriT("переміщення і вивільнення",8 + distance));
        d_T.get(1).setDistribution("unif", d_T.get(1).getTimeServ());
        d_T.get(1).setParamDeviation(1.0);
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(1),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(1),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(2),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(3),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(4),1));
        PetriNet d_Net = new PetriNet("Transport",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }

    static PetriNet CreateNetStop() throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("генератор",1));
        d_P.add(new PetriP("пасажир прийшов",0));
        d_P.add(new PetriP("черга",0));
        d_P.add(new PetriP("пішли з зупинки",0));
        d_T.add(new PetriT("прихід",0.5));
        d_T.get(0).setDistribution("unif", d_T.get(0).getTimeServ());
        d_T.get(0).setParamDeviation(0.2);
        d_T.add(new PetriT("у чергу",0.0));
        d_T.get(1).setPriority(1);
        d_T.add(new PetriT("відмова",0.0));
        d_T.get(2).setPriority(2);
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(1),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(2),1));
        d_In.add(new ArcIn(d_P.get(2),d_T.get(2),30));
        d_In.get(3).setInf(true);
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(0),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(1),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(2),1));
        d_Out.add(new ArcOut(d_T.get(2),d_P.get(3),1));
        PetriNet d_Net = new PetriNet("Stop",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }

    static PetriNet CreateNetBus(int seats, double trip, double deviation, int start)
            throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("на зупинці 1",start == 1 ? 1 : 0));
        d_P.add(new PetriP("прибув на 2",0));
        d_P.add(new PetriP("на зупинці 2",start == 2 ? 1 : 0));
        d_P.add(new PetriP("прибув на 1",0));
        d_P.add(new PetriP("перевезено",0));
        d_P.add(new PetriP("пасажири в салоні",0));
        d_P.add(new PetriP("вільні місця",seats));
        d_P.add(new PetriP("черга на зупинці 1",0));
        d_P.add(new PetriP("черга на зупинці 2",0));
        d_T.add(new PetriT("рейс 1-2",trip));
        d_T.get(0).setDistribution("unif", d_T.get(0).getTimeServ());
        d_T.get(0).setParamDeviation(deviation);
        d_T.get(0).setPriority(1);
        d_T.add(new PetriT("висадка на 2",5.0));
        d_T.get(1).setDistribution("unif", d_T.get(1).getTimeServ());
        d_T.get(1).setParamDeviation(1.0);
        d_T.add(new PetriT("рейс 2-1",trip));
        d_T.get(2).setDistribution("unif", d_T.get(2).getTimeServ());
        d_T.get(2).setParamDeviation(deviation);
        d_T.get(2).setPriority(1);
        d_T.add(new PetriT("висадка на 1",5.0));
        d_T.get(3).setDistribution("unif", d_T.get(3).getTimeServ());
        d_T.get(3).setParamDeviation(1.0);
        d_T.add(new PetriT("посадка на 1",0.0));
        d_T.add(new PetriT("посадка на 2",0.0));
        d_In.add(new ArcIn(d_P.get(7),d_T.get(4),1));
        d_In.add(new ArcIn(d_P.get(6),d_T.get(4),1));
        d_In.add(new ArcIn(d_P.get(0),d_T.get(4),1));
        d_In.get(2).setInf(true);
        d_In.add(new ArcIn(d_P.get(8),d_T.get(5),1));
        d_In.add(new ArcIn(d_P.get(6),d_T.get(5),1));
        d_In.add(new ArcIn(d_P.get(2),d_T.get(5),1));
        d_In.get(5).setInf(true);
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(5),d_T.get(0),seats));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(1),1));
        d_In.add(new ArcIn(d_P.get(2),d_T.get(2),1));
        d_In.add(new ArcIn(d_P.get(5),d_T.get(2),seats));
        d_In.add(new ArcIn(d_P.get(3),d_T.get(3),1));
        d_Out.add(new ArcOut(d_T.get(4),d_P.get(5),1));
        d_Out.add(new ArcOut(d_T.get(5),d_P.get(5),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(1),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(4),seats));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(2),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(6),seats));
        d_Out.add(new ArcOut(d_T.get(2),d_P.get(3),1));
        d_Out.add(new ArcOut(d_T.get(2),d_P.get(4),seats));
        d_Out.add(new ArcOut(d_T.get(3),d_P.get(0),1));
        d_Out.add(new ArcOut(d_T.get(3),d_P.get(6),seats));
        PetriNet d_Net = new PetriNet("Bus",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }

    static PetriNet CreateNetPartSource(double interval)
            throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("генератор",1));
        d_P.add(new PetriP("деталь надійшла",0));
        d_T.add(new PetriT("надходження",interval));
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(0),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(1),1));
        PetriNet d_Net = new PetriNet("PartSource",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }

    static PetriNet CreateNetDevice(double move)
            throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("біля пристрою",0));
        d_P.add(new PetriP("пристрій вільний",1));
        d_P.add(new PetriP("оброблено",0));
        d_P.add(new PetriP("наступна точка",0));
        d_T.add(new PetriT("обробка",1.0));
        d_T.get(0).setDistribution("exp", d_T.get(0).getTimeServ());
        d_T.get(0).setParamDeviation(0.0);
        d_T.get(0).setPriority(1);
        d_T.add(new PetriT("конвеєр",move));
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(0),d_T.get(1),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(1),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(2),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(3),1));
        PetriNet d_Net = new PetriNet("Device",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }

    static PetriNet CreateNetConveyor(double interval)
            throws ExceptionInvalidNetStructure, ExceptionInvalidTimeDelay {
        ArrayList<PetriP> d_P = new ArrayList<>();
        ArrayList<PetriT> d_T = new ArrayList<>();
        ArrayList<ArcIn> d_In = new ArrayList<>();
        ArrayList<ArcOut> d_Out = new ArrayList<>();
        d_P.add(new PetriP("генератор",1));
        d_P.add(new PetriP("біля пристрою 1",0));
        d_P.add(new PetriP("пристрій 1 вільний",1));
        d_P.add(new PetriP("біля пристрою 2",0));
        d_P.add(new PetriP("пристрій 2 вільний",1));
        d_P.add(new PetriP("біля пристрою 3",0));
        d_P.add(new PetriP("пристрій 3 вільний",1));
        d_P.add(new PetriP("біля пристрою 4",0));
        d_P.add(new PetriP("пристрій 4 вільний",1));
        d_P.add(new PetriP("біля пристрою 5",0));
        d_P.add(new PetriP("пристрій 5 вільний",1));
        d_P.add(new PetriP("оброблено",0));
        d_T.add(new PetriT("надходження",interval));
        d_T.add(new PetriT("обробка 1",1.0));
        d_T.get(1).setDistribution("exp", d_T.get(1).getTimeServ());
        d_T.get(1).setParamDeviation(0.0);
        d_T.get(1).setPriority(1);
        d_T.add(new PetriT("конвеєр 1-2",1.0));
        d_T.add(new PetriT("обробка 2",1.0));
        d_T.get(3).setDistribution("exp", d_T.get(3).getTimeServ());
        d_T.get(3).setParamDeviation(0.0);
        d_T.get(3).setPriority(1);
        d_T.add(new PetriT("конвеєр 2-3",1.0));
        d_T.add(new PetriT("обробка 3",1.0));
        d_T.get(5).setDistribution("exp", d_T.get(5).getTimeServ());
        d_T.get(5).setParamDeviation(0.0);
        d_T.get(5).setPriority(1);
        d_T.add(new PetriT("конвеєр 3-4",1.0));
        d_T.add(new PetriT("обробка 4",1.0));
        d_T.get(7).setDistribution("exp", d_T.get(7).getTimeServ());
        d_T.get(7).setParamDeviation(0.0);
        d_T.get(7).setPriority(1);
        d_T.add(new PetriT("конвеєр 4-5",1.0));
        d_T.add(new PetriT("обробка 5",1.0));
        d_T.get(9).setDistribution("exp", d_T.get(9).getTimeServ());
        d_T.get(9).setParamDeviation(0.0);
        d_T.get(9).setPriority(1);
        d_T.add(new PetriT("повернення до 1",5.0));
        d_In.add(new ArcIn(d_P.get(0),d_T.get(0),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(1),1));
        d_In.add(new ArcIn(d_P.get(2),d_T.get(1),1));
        d_In.add(new ArcIn(d_P.get(1),d_T.get(2),1));
        d_In.add(new ArcIn(d_P.get(3),d_T.get(3),1));
        d_In.add(new ArcIn(d_P.get(4),d_T.get(3),1));
        d_In.add(new ArcIn(d_P.get(3),d_T.get(4),1));
        d_In.add(new ArcIn(d_P.get(5),d_T.get(5),1));
        d_In.add(new ArcIn(d_P.get(6),d_T.get(5),1));
        d_In.add(new ArcIn(d_P.get(5),d_T.get(6),1));
        d_In.add(new ArcIn(d_P.get(7),d_T.get(7),1));
        d_In.add(new ArcIn(d_P.get(8),d_T.get(7),1));
        d_In.add(new ArcIn(d_P.get(7),d_T.get(8),1));
        d_In.add(new ArcIn(d_P.get(9),d_T.get(9),1));
        d_In.add(new ArcIn(d_P.get(10),d_T.get(9),1));
        d_In.add(new ArcIn(d_P.get(9),d_T.get(10),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(0),1));
        d_Out.add(new ArcOut(d_T.get(0),d_P.get(1),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(2),1));
        d_Out.add(new ArcOut(d_T.get(1),d_P.get(11),1));
        d_Out.add(new ArcOut(d_T.get(2),d_P.get(3),1));
        d_Out.add(new ArcOut(d_T.get(3),d_P.get(4),1));
        d_Out.add(new ArcOut(d_T.get(3),d_P.get(11),1));
        d_Out.add(new ArcOut(d_T.get(4),d_P.get(5),1));
        d_Out.add(new ArcOut(d_T.get(5),d_P.get(6),1));
        d_Out.add(new ArcOut(d_T.get(5),d_P.get(11),1));
        d_Out.add(new ArcOut(d_T.get(6),d_P.get(7),1));
        d_Out.add(new ArcOut(d_T.get(7),d_P.get(8),1));
        d_Out.add(new ArcOut(d_T.get(7),d_P.get(11),1));
        d_Out.add(new ArcOut(d_T.get(8),d_P.get(9),1));
        d_Out.add(new ArcOut(d_T.get(9),d_P.get(10),1));
        d_Out.add(new ArcOut(d_T.get(9),d_P.get(11),1));
        d_Out.add(new ArcOut(d_T.get(10),d_P.get(1),1));
        PetriNet d_Net = new PetriNet("Conveyor",d_P,d_T,d_In,d_Out);
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();

        return d_Net;
    }
}
