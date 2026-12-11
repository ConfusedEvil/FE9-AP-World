import fedata.gcnwii.fe9.FE9ChapterRewards;
import fedata.gcnwii.fe9.FE9Data;
import fedata.gcnwii.fe9.FE9ScriptScene;
import io.FileHandler;
import io.gcn.GCNISOHandler;
import random.gcnwii.fe9.loader.FE9ChapterDataLoader;
import random.gcnwii.fe9.loader.FE9CommonTextLoader;

/** Development utility that prints every scripted MindGetItem reward site. */
public final class DumpFE9Rewards {
    private DumpFE9Rewards() {}

    public static void main(String[] args) throws Exception {
        GCNISOHandler iso = new GCNISOHandler(new FileHandler(args[0]));
        FE9CommonTextLoader text = new FE9CommonTextLoader(iso);
        FE9ChapterDataLoader chapters = new FE9ChapterDataLoader(iso, text);
        for (FE9Data.Chapter chapter : FE9Data.Chapter.allChapters()) {
            FE9ChapterRewards rewards = chapters.rewardsForChapter(chapter);
            if (rewards == null) { continue; }
            for (FE9ChapterRewards.RewardSite site : rewards.rewardSites()) {
                FE9ScriptScene scene = site.scene;
                System.out.println(
                    chapter.name() + "\t" + scene.getSceneIndex() + "\t" +
                    String.valueOf(scene.getIdentifierName()) + "\t" +
                    site.instructionIndex + "\t" + site.iid
                );
            }
        }
    }
}
