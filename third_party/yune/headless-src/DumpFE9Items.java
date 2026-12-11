import io.FileHandler;
import io.gcn.GCNISOHandler;
import random.gcnwii.fe9.loader.FE9CommonTextLoader;
import random.gcnwii.fe9.loader.FE9ItemDataLoader;
import fedata.gcnwii.fe9.FE9Item;

/** Development utility that documents the on-disc FE9 item-table order. */
public final class DumpFE9Items {
    private DumpFE9Items() {}

    public static void main(String[] args) throws Exception {
        GCNISOHandler iso = new GCNISOHandler(new FileHandler(args[0]));
        FE9CommonTextLoader text = new FE9CommonTextLoader(iso);
        FE9ItemDataLoader items = new FE9ItemDataLoader(iso, text);
        int index = 0;
        for (FE9Item item : items.allItems()) {
            System.out.println(
                index + " " + item.getAddressOffset() + " " + items.iidOfItem(item) +
                " name=" + items.getMIIDOfItem(item) +
                " durability=" + item.getItemDurability() + " type=" + items.getEquipType(item)
            );
            index++;
        }
    }
}
