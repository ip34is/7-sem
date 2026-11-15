import java.util.ArrayList;
import java.util.List;
import ua.stetsenkoinna.petriobj.PetriNet;
import ua.stetsenkoinna.petriobj.PetriObjModel;
import ua.stetsenkoinna.petriobj.PetriP;
import ua.stetsenkoinna.petriobj.PetriSim;
import ua.stetsenkoinna.petriobj.PetriT;

/**
 * Петрі-об'єктна модель: іменовані Петрі-об'єкти (PetriSim), зв'язки між ними через спільні
 * позиції та статистика за іменами об'єкта, позиції й переходу.
 */
final class Model {
    private final ArrayList<PetriSim> objects = new ArrayList<>();
    private final List<int[]> links = new ArrayList<>();
    long events; // кількість подій: скільки разів якийсь об'єкт виконав вихід маркерів
    double time;

    /** Додати Петрі-об'єкт з мережею net; priority — пріоритет об'єкта в конфлікті об'єктів. */
    Model add(String name, PetriNet net, int priority) {
        PetriSim sim = new PetriSim(net) {
            @Override
            public void doT() { // викликається алгоритмом перед виходом маркерів об'єкта
                events++;
            }
        };
        sim.setName(name);
        sim.setPriority(priority);
        objects.add(sim);
        return this;
    }

    Model add(String name, PetriNet net) {
        return add(name, net, 0);
    }

    /** Позиція aliasPlace об'єкта alias стає позицією place об'єкта owner (спільна позиція). */
    Model link(String alias, String aliasPlace, String owner, String place) {
        links.add(new int[]{objects.indexOf(obj(alias)), index(alias, aliasPlace),
            objects.indexOf(obj(owner)), index(owner, place)});
        return this;
    }

    /** Запам'ятовувати моменти виходу маркерів із переходів (щоб рахувати запуски). */
    Model track(String object, String... transitions) {
        for (String name : transitions) {
            t(object, name).setMoments(true);
        }
        return this;
    }

    Model run(double time) {
        PetriObjModel model = new PetriObjModel(objects);
        for (int[] l : links) {
            model.linkObjectsCombiningPlaces(l[0], l[1], l[2], l[3]);
        }
        model.setIsProtokol(false);
        model.go(time);
        this.time = time;
        return this;
    }

    PetriSim obj(String name) {
        for (PetriSim sim : objects) {
            if (sim.getName().equals(name)) {
                return sim;
            }
        }
        throw new IllegalArgumentException("немає об'єкта " + name);
    }

    private int index(String object, String place) {
        PetriP[] places = obj(object).getNet().getListP();
        for (int i = 0; i < places.length; i++) {
            if (places[i].getName().equals(place)) {
                return i;
            }
        }
        throw new IllegalArgumentException("немає позиції " + object + "." + place);
    }

    PetriP p(String object, String place) {
        return obj(object).getNet().getListP()[index(object, place)];
    }

    PetriT t(String object, String transition) {
        for (PetriT tr : obj(object).getNet().getListT()) {
            if (tr.getName().equals(transition)) {
                return tr;
            }
        }
        throw new IllegalArgumentException("немає переходу " + object + "." + transition);
    }

    /** Кількість маркерів у позиції в кінці моделювання. */
    int mark(String object, String place) {
        return p(object, place).getMark();
    }

    /** Середня за часом кількість маркерів у позиції. */
    double mean(String object, String place) {
        return p(object, place).getMean();
    }

    /** Середня за часом кількість маркерів, що одночасно перебувають у переході. */
    double busy(String object, String transition) {
        return t(object, transition).getMean();
    }

    /** Сума busy по всіх переходах об'єкта. */
    double busy(String object) {
        double sum = 0;
        for (PetriT tr : obj(object).getNet().getListT()) {
            sum += tr.getMean();
        }
        return sum;
    }

    /** Кількість маркерів у переході в кінці моделювання. */
    int buffer(String object, String transition) {
        return t(object, transition).getBuffer();
    }

    /** Скільки разів маркери вийшли з переходу (потрібен track). */
    int fired(String object, String transition) {
        return t(object, transition).getOutMoments().size();
    }
}
