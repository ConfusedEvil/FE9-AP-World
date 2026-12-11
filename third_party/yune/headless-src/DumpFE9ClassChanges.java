import java.util.List;

import fedata.gcnwii.fe9.FE9Data;
import fedata.gcnwii.fe9.FE9ScriptScene;
import fedata.gcnwii.fe9.scripting.CallSceneByNameInstruction;
import fedata.gcnwii.fe9.scripting.ScriptInstruction;
import io.FileHandler;
import io.gcn.GCNCMBFileHandler;
import io.gcn.GCNISOHandler;
import random.gcnwii.fe9.loader.FE9ChapterDataLoader;
import random.gcnwii.fe9.loader.FE9CommonTextLoader;

/** Development utility that locates scripted UnitClassChange calls. */
public final class DumpFE9ClassChanges {
    private DumpFE9ClassChanges() {}

    public static void main(String[] args) throws Exception {
        GCNISOHandler iso = new GCNISOHandler(new FileHandler(args[0]));
        FE9CommonTextLoader text = new FE9CommonTextLoader(iso);
        FE9ChapterDataLoader chapters = new FE9ChapterDataLoader(iso, text);
        for (FE9Data.Chapter chapter : FE9Data.Chapter.allChapters()) {
            GCNCMBFileHandler handler = chapters.getHandlerForScripts(chapter);
            if (handler == null) { continue; }
            for (FE9ScriptScene scene : handler.getScenes()) {
                List<ScriptInstruction> instructions = scene.getInstructions();
                for (int i = 0; i < instructions.size(); i++) {
                    ScriptInstruction instruction = instructions.get(i);
                    if (instruction instanceof CallSceneByNameInstruction &&
                            ((CallSceneByNameInstruction)instruction).getSceneName().equals("UnitClassChange")) {
                        System.out.println(chapter.name() + " scene=" + scene.getSceneIndex() + " instruction=" + i);
                        for (int j = Math.max(0, i - 30); j <= Math.min(instructions.size() - 1, i + 4); j++) {
                            System.out.println("  " + j + " " + instructions.get(j).displayString());
                        }
                    }
                }
            }
        }
    }
}
