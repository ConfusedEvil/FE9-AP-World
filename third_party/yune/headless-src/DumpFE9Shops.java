import io.FileHandler;
import io.gcn.GCNDataFileHandlerV2;
import io.gcn.GCNDataFileHandlerV2.GCNDataFileDataSection;
import io.gcn.GCNCMPFileHandler;
import io.gcn.GCNFileHandler;
import io.gcn.GCNISOHandler;

/** Development utility that documents FE9's chapter-indexed shop sections. */
public final class DumpFE9Shops {
    private DumpFE9Shops() {}

    public static void main(String[] args) throws Exception {
        GCNISOHandler iso = new GCNISOHandler(new FileHandler(args[0]));
        GCNCMPFileHandler zdbx = (GCNCMPFileHandler) iso.handlerForFileWithName("zdbx.cmp");
        System.out.println("ZDBX_COUNT " + zdbx.getNames().size());
        for (String name : zdbx.getNames()) {
            if (name.toUpperCase().contains("SHOP") || name.toUpperCase().contains("ITEM")) {
                System.out.println("ZDBX " + name);
            }
        }
        GCNFileHandler generic = iso.handlerForFileWithName("shop/shopitem_n.bin");
        GCNDataFileHandlerV2 data = (GCNDataFileHandlerV2) generic;
        System.out.println("SYSTEM_SECTION_COUNT " + data.getSectionNames().size());
        for (String name : data.getSectionNames()) {
            if (!name.contains("SHOP_ITEMS_C")) {
                continue;
            }
            GCNDataFileDataSection section = data.getSectionWithName(name);
            StringBuilder items = new StringBuilder();
            for (long offset = 0; offset + 4 <= section.getLength(); offset += 4) {
                Long pointer = section.getPointerAtOffset(offset);
                if (name.equals("WSHOP_ITEMS_C00")) {
                    byte[] raw = section.getRawData(offset, 4);
                    long word = ((raw[0] & 255L) << 24) | ((raw[1] & 255L) << 16) |
                        ((raw[2] & 255L) << 8) | (raw[3] & 255L);
                    System.out.println("C00 offset=" + offset + " word=" + word +
                        " pointer=" + pointer + " string=" +
                        (pointer == null ? null : data.stringForPointer(pointer)));
                }
                if (pointer != null) {
                    if (items.length() > 0) items.append(',');
                    items.append(data.stringForPointer(pointer));
                }
            }
            System.out.println(name + " length=" + section.getLength() + " items=" + items);
        }
    }
}
