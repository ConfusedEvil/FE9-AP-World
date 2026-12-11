import io.FileHandler;
import io.gcn.GCNISOHandler;
import random.gcnwii.fe9.loader.FE9CommonTextLoader;

/** Development utility for checking selected common-message replacements. */
public final class DumpFE9Text {
    private DumpFE9Text() {}

    public static void main(String[] args) throws Exception {
        GCNISOHandler iso = new GCNISOHandler(new FileHandler(args[0]));
        FE9CommonTextLoader text = new FE9CommonTextLoader(iso);
        for (int i = 1; i < args.length; i++) {
            System.out.println(args[i] + "=" + text.textStringForIdentifier(args[i]));
        }
    }
}
