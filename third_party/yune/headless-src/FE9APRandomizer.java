import java.io.File;
import java.util.ArrayList;
import java.util.List;

import fedata.gcnwii.fe9.FE9Data;
import random.gcnwii.fe9.randomizer.FE9Randomizer;
import random.gcnwii.fe9.randomizer.FE9LoadoutSanitizer;
import random.general.RandomizerListener;
import ui.model.GameMechanicOptions;
import ui.model.GrowthOptions;
import ui.model.MinMaxOption;
import ui.model.MinMaxVarOption;
import ui.model.RewardOptions;
import ui.model.fe9.FE9AdvancedClassOptions;
import ui.model.fe9.FE9EnemyClassOptions;
import util.recordkeeper.RecordKeeper;
import util.recordkeeper.fe9.ChangelogBuilder;

/** Deterministic, non-GUI Yune configuration used by the FE9 AP patcher. */
public final class FE9APRandomizer {
    private FE9APRandomizer() {}

    public static void main(String[] args) {
        if (args.length != 3) {
            System.err.println("usage: FE9APRandomizer INPUT.iso OUTPUT.iso SEED");
            System.exit(2);
        }

        String input = args[0];
        String output = args[1];
        String seed = args[2];
		System.setProperty("fe9.ap.physicalChecks", "true");
        boolean randomizeEnemies = Boolean.parseBoolean(
            System.getProperty("fe9.ap.enemyClasses", "true"));
        boolean randomizePlayers = Boolean.parseBoolean(
            System.getProperty("fe9.ap.playerClasses", "false"));
        String growthMode = System.getProperty("fe9.ap.growthMode", "vanilla");
        boolean randomizeRewards = Boolean.parseBoolean(
            System.getProperty("fe9.ap.chapterRewards", "true"));
        List<FE9Data.Character> playerCharacters = new ArrayList<>(
            FE9Data.Character.allPlayableCharacters);
        playerCharacters.removeIf(character ->
            !character.isModifiable()
            || character == FE9Data.Character.IKE
            || character == FE9Data.Character.VOLKE);
        List<FE9Data.CharacterClass> playerTargetClasses = new ArrayList<>(
            FE9Data.CharacterClass.playerEligibleClasses);
        playerTargetClasses.remove(FE9Data.CharacterClass.LORD);
        playerTargetClasses.remove(FE9Data.CharacterClass.RANGER);
        FE9AdvancedClassOptions playerClasses = new FE9AdvancedClassOptions(
            randomizePlayers,
            playerCharacters,
            playerTargetClasses,
            true,
            true,
            true,
            false
        );
        GrowthOptions growths = null;
        switch (growthMode) {
            case "vanilla":
                break;
            case "redistribute":
                growths = new GrowthOptions(
                    GrowthOptions.Mode.REDISTRIBUTE,
                    new MinMaxVarOption(5, 80, 30), null, null, true, true);
                break;
            case "delta":
                growths = new GrowthOptions(
                    GrowthOptions.Mode.DELTA,
                    null, new MinMaxVarOption(5, 80, 20), null, true, true);
                break;
            case "full":
                growths = new GrowthOptions(
                    GrowthOptions.Mode.FULL,
                    null, null, new MinMaxOption(5, 80), true, true);
                break;
            default:
                System.err.println("unsupported FE9 AP growth mode: " + growthMode);
                System.exit(2);
        }
        FE9EnemyClassOptions enemyClasses = new FE9EnemyClassOptions(
            randomizeEnemies,
            randomizeEnemies,
            false,
            randomizeEnemies,
            100,
            false
        );
        RewardOptions rewards = new RewardOptions(
            RewardOptions.RewardMode.RANDOM,
            randomizeRewards,
            0
        );

        FE9Randomizer randomizer = new FE9Randomizer(
            input,
            output,
            growths,
            null,
            null,
            null,
            enemyClasses,
            null,
            playerClasses,
            null,
            new GameMechanicOptions(false),
            rewards,
            seed
        );
        final String[] failure = {null};
        randomizer.setListener(new RandomizerListener() {
            public void onStatusUpdate(String status) {}
            public void onProgressUpdate(double progress) {}
            public void onComplete(RecordKeeper record, ChangelogBuilder changelog) {}
            public void onError(String error) {
                failure[0] = error;
                System.err.println(error);
            }
        });
        randomizer.run();

        if (failure[0] == null && randomizeEnemies) {
            try {
                int repaired = FE9LoadoutSanitizer.sanitize(output);
                if (repaired > 0) {
                    System.out.println("Repaired " + repaired + " incompatible enemy loadout slots.");
                }
            } catch (Exception error) {
                failure[0] = error.toString();
                error.printStackTrace();
            }
        }

        File result = new File(output);
        if (failure[0] != null || !result.isFile() || result.length() == 0) {
            System.err.println("FE9 randomization did not produce an output image");
            System.exit(1);
        }
    }
}
