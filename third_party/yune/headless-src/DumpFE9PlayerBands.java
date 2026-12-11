import fedata.gcnwii.fe9.FE9Character;
import fedata.gcnwii.fe9.FE9ChapterArmy;
import fedata.gcnwii.fe9.FE9ChapterUnit;
import fedata.gcnwii.fe9.FE9Data;
import io.FileHandler;
import io.gcn.GCNISOHandler;
import random.gcnwii.fe9.loader.FE9ChapterDataLoader;
import random.gcnwii.fe9.loader.FE9CharacterDataLoader;
import random.gcnwii.fe9.loader.FE9CommonTextLoader;

/** Development utility that finds growth bands carried by playable deployments. */
public final class DumpFE9PlayerBands {
    private DumpFE9PlayerBands() {}

    public static void main(String[] args) throws Exception {
        GCNISOHandler iso = new GCNISOHandler(new FileHandler(args[0]));
        FE9CommonTextLoader text = new FE9CommonTextLoader(iso);
        FE9CharacterDataLoader characters = new FE9CharacterDataLoader(iso, text);
        FE9ChapterDataLoader chapters = new FE9ChapterDataLoader(iso, text);
        java.util.Set<FE9Data.Item> bands = FE9Data.Item.allBands;
        int count = 0;
        int promotionCopies = 0;
        for (FE9Data.Chapter chapter : FE9Data.Chapter.allChapters()) {
            for (FE9ChapterArmy army : chapters.armiesForChapter(chapter)) {
                for (String unitID : army.getAllUnitIDs()) {
                    FE9ChapterUnit unit = army.getUnitForUnitID(unitID);
                    String pid = army.getPIDForUnit(unit);
                    for (String iid : new String[] {
                            army.getItem1ForUnit(unit), army.getItem2ForUnit(unit),
                            army.getItem3ForUnit(unit), army.getItem4ForUnit(unit)}) {
                        if (FE9Data.Item.ARMS_SCROLL.getIID().equals(iid)) {
                            System.out.println("PROMOTION\t" + chapter + "\t" + army.getID() + "\t" + pid);
                            promotionCopies++;
                        }
                        FE9Character itemCharacter = characters.characterWithID(pid);
                        FE9Data.Item item = FE9Data.Item.withIID(iid);
                        if (characters.isPlayableCharacter(itemCharacter) && item != null && bands.contains(item)) {
                            System.out.println(chapter + "\t" + army.getID() + "\t" + pid + "\t" + iid);
                            count++;
                        }
                    }
                }
            }
        }
        System.out.println("playable_band_deployments=" + count);
        System.out.println("promotion_deployment_copies=" + promotionCopies);
    }
}
