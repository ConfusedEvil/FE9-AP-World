package random.gcnwii.fe9.randomizer;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

import fedata.gcnwii.fe9.FE9Item;
import io.gcn.GCNDataFileHandlerV2;
import io.gcn.GCNDataFileHandlerV2.GCNDataFileDataSection;
import io.gcn.GCNISOException;
import io.gcn.GCNISOHandler;
import random.gcnwii.fe9.loader.FE9ItemDataLoader;

/** Randomizes every normal-difficulty, hard, and maniac weapon/item shop slot. */
public final class FE9ShopRandomizer {
    public static final int rngSalt = 94017;

    private FE9ShopRandomizer() {}

    public static void randomizeShops(
            GCNISOHandler isoHandler,
            FE9ItemDataLoader itemData,
            Random rng) throws GCNISOException {
        String[] shopFiles = {
            "shop/shopitem_n.bin",
            "shop/shopitem_h.bin",
            "shop/shopitem_m.bin"
        };
        for (String shopFile : shopFiles) {
            GCNDataFileHandlerV2 data = (GCNDataFileHandlerV2)
                isoHandler.handlerForFileWithName(shopFile);
            for (String sectionName : data.getSectionNames()) {
                if (!sectionName.startsWith("WSHOP_ITEMS_C") &&
                        !sectionName.startsWith("ISHOP_ITEMS_C")) {
                    continue;
                }
                GCNDataFileDataSection section = data.getSectionWithName(sectionName);
                for (long offset = 0; offset + 4 <= section.getLength(); offset += 4) {
                    Long pointer = section.getPointerAtOffset(offset);
                    if (pointer == null) {
                        continue;
                    }
                    String originalIID = data.stringForPointer(pointer);
                    FE9Item original = itemData.itemWithIID(originalIID);
                    if (original == null) {
                        continue;
                    }
                    List<FE9Item> candidates = new ArrayList<>(itemData.getSimilarItemsTo(original));
                    candidates.removeIf(candidate ->
                        candidate == null ||
                        itemData.iidOfItem(candidate).equals(originalIID) ||
                        data.pointerForString(itemData.iidOfItem(candidate)) == null);
                    if (candidates.isEmpty()) {
                        continue;
                    }
                    String replacementIID = itemData.iidOfItem(
                        candidates.get(rng.nextInt(candidates.size())));
                    if (!data.writeStringToOffset(section, offset, replacementIID, false)) {
                        throw new GCNISOException(
                            "Failed to replace " + sectionName + " shop slot at " + offset);
                    }
                }
            }
            data.commitSectionChangesInPlace();
        }
    }
}
