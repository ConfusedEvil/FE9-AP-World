import java.util.List;

import fedata.gcnwii.fe9.FE9Data;
import fedata.gcnwii.fe9.FE9ScriptScene;
import fedata.gcnwii.fe9.scripting.ScriptInstruction;
import io.FileHandler;
import io.gcn.GCNCMBFileHandler;
import io.gcn.GCNISOHandler;
import random.gcnwii.fe9.loader.FE9ChapterDataLoader;
import random.gcnwii.fe9.loader.FE9CommonTextLoader;

/** Development utility that prints every decoded instruction for one FE9 chapter. */
public final class DumpFE9ChapterScript {
    private DumpFE9ChapterScript() {}

    public static void main(String[] args) throws Exception {
        if (args.length != 2) {
            throw new IllegalArgumentException("usage: ISO CHAPTER_ENUM");
        }
        GCNISOHandler iso = new GCNISOHandler(new FileHandler(args[0]));
        FE9CommonTextLoader text = new FE9CommonTextLoader(iso);
        FE9ChapterDataLoader chapters = new FE9ChapterDataLoader(iso, text);
        FE9Data.Chapter chapter = FE9Data.Chapter.valueOf(args[1]);
        GCNCMBFileHandler handler = chapters.getHandlerForScripts(chapter);
        for (FE9ScriptScene scene : handler.getScenes()) {
            System.out.println(
                "SCENE " + scene.getSceneIndex() + " " + scene.getIdentifierName());
            List<ScriptInstruction> instructions = scene.getInstructions();
            for (int index = 0; index < instructions.size(); index++) {
                System.out.println("  " + index + " " + instructions.get(index).displayString());
            }
        }
    }
}
