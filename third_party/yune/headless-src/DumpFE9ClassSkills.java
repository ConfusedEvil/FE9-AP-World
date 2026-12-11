import fedata.gcnwii.fe9.FE9Class;
import io.FileHandler;
import io.gcn.GCNISOHandler;
import random.gcnwii.fe9.loader.FE9ClassDataLoader;
import random.gcnwii.fe9.loader.FE9CommonTextLoader;

/** Development utility that prints the five class skill slots for one JID. */
public final class DumpFE9ClassSkills {
    private DumpFE9ClassSkills() {}

    public static void main(String[] args) throws Exception {
        if (args.length != 2) {
            throw new IllegalArgumentException("usage: ISO JID");
        }
        GCNISOHandler iso = new GCNISOHandler(new FileHandler(args[0]));
        FE9CommonTextLoader text = new FE9CommonTextLoader(iso);
        FE9ClassDataLoader classes = new FE9ClassDataLoader(iso, text);
        FE9Class characterClass = classes.classWithID(args[1]);
        if (characterClass == null) {
            throw new IllegalArgumentException("unknown class: " + args[1]);
        }
        System.out.println("SID1=" + classes.getSID1ForClass(characterClass));
        System.out.println("SID2=" + classes.getSID2ForClass(characterClass));
        System.out.println("SID3=" + classes.getSID3ForClass(characterClass));
        System.out.println("SID4=" + classes.getSID4ForClass(characterClass));
        System.out.println("SID5=" + classes.getSID5ForClass(characterClass));
    }
}
