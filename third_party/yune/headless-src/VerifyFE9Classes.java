import fedata.gcnwii.fe9.FE9Character;
import fedata.gcnwii.fe9.FE9ChapterArmy;
import fedata.gcnwii.fe9.FE9ChapterUnit;
import fedata.gcnwii.fe9.FE9Class;
import fedata.gcnwii.fe9.FE9Data;
import fedata.gcnwii.fe9.FE9Item;
import io.FileHandler;
import io.gcn.GCNISOHandler;
import random.gcnwii.fe9.loader.FE9ChapterDataLoader;
import random.gcnwii.fe9.loader.FE9CharacterDataLoader;
import random.gcnwii.fe9.loader.FE9ClassDataLoader;
import random.gcnwii.fe9.loader.FE9CommonTextLoader;
import random.gcnwii.fe9.loader.FE9ItemDataLoader;
import random.gcnwii.fe9.loader.FE9ItemDataLoader.WeaponType;

/** Development verifier for playable and boss class changes between two ISOs. */
public final class VerifyFE9Classes {
    private VerifyFE9Classes() {}

    public static void main(String[] args) throws Exception {
        boolean expectPlayableChanges = args.length > 2 && args[2].contains("players");
        boolean expectGrowthChanges = args.length > 2 && args[2].contains("growths");
        FE9CharacterDataLoader clean = load(args[0]);
        FE9CharacterDataLoader randomized = load(args[1]);
        int playableChanges = compare(clean.allPlayableCharacters(), randomized, clean);
        int growthChanges = compareGrowths(clean.allPlayableCharacters(), randomized, clean);
        int bossChanges = compare(clean.allBossCharacters(), randomized, clean);
        System.out.println("playable_class_changes=" + playableChanges);
        System.out.println("playable_growth_changes=" + growthChanges);
        System.out.println("boss_class_changes=" + bossChanges);
        ArmyAudit audit = auditArmies(args[0], args[1]);
        System.out.println("minion_deployments=" + audit.minions);
        System.out.println("minion_class_changes=" + audit.minionChanges);
        System.out.println("enemy_weapons_checked=" + audit.weapons);
        System.out.println("incompatible_enemy_weapons=" + audit.incompatibleWeapons);
        System.out.println("player_weapons_checked=" + audit.playerWeapons);
        System.out.println("incompatible_player_weapons=" + audit.incompatiblePlayerWeapons);
        boolean playableClassFailure = expectPlayableChanges
            ? playableChanges == 0 || changedClass(clean, randomized, FE9Data.Character.IKE)
                || changedClass(clean, randomized, FE9Data.Character.VOLKE)
                || audit.incompatiblePlayerWeapons != 0
            : playableChanges != 0;
        boolean growthFailure = expectGrowthChanges ? growthChanges == 0 : growthChanges != 0;
        if (playableClassFailure || growthFailure || bossChanges == 0 || audit.minionChanges == 0 ||
                audit.incompatibleWeapons != 0) {
            System.exit(1);
        }
    }

    private static ArmyAudit auditArmies(String cleanPath, String randomizedPath) throws Exception {
        LoadedGame clean = new LoadedGame(cleanPath);
        LoadedGame randomized = new LoadedGame(randomizedPath);
        ArmyAudit audit = new ArmyAudit();
        for (FE9Data.Chapter chapter : FE9Data.Chapter.allChapters()) {
            java.util.List<FE9ChapterArmy> cleanArmies = clean.chapters.armiesForChapter(chapter);
            java.util.List<FE9ChapterArmy> randomizedArmies = randomized.chapters.armiesForChapter(chapter);
            for (int armyIndex = 0; armyIndex < cleanArmies.size(); armyIndex++) {
                FE9ChapterArmy cleanArmy = cleanArmies.get(armyIndex);
                FE9ChapterArmy randomizedArmy = randomizedArmies.get(armyIndex);
                java.util.List<String> cleanUnitIDs = cleanArmy.getAllUnitIDs();
                java.util.List<String> randomizedUnitIDs = randomizedArmy.getAllUnitIDs();
                if (cleanUnitIDs.size() != randomizedUnitIDs.size()) {
                    throw new IllegalStateException("army unit count changed for " + chapter);
                }
                for (int unitIndex = 0; unitIndex < cleanUnitIDs.size(); unitIndex++) {
                    String unitID = cleanUnitIDs.get(unitIndex);
                    FE9ChapterUnit original = cleanArmy.getUnitForUnitID(unitID);
                    FE9Character originalCharacter = clean.characters.characterWithID(
                        cleanArmy.getPIDForUnit(original));
                    boolean minion = clean.characters.isMinionCharacter(originalCharacter);
                    boolean boss = clean.characters.isBossCharacter(originalCharacter);
                    boolean player = clean.characters.isPlayableCharacter(originalCharacter);
                    if (!minion && !boss && !player) continue;

                    FE9ChapterUnit replacement = randomizedArmy.getUnitForUnitID(
                        randomizedUnitIDs.get(unitIndex));
                    String oldJID = effectiveJID(cleanArmy, original, clean.characters);
                    String newJID = effectiveJID(randomizedArmy, replacement, randomized.characters);
                    if (minion) {
                        audit.minions++;
                        if (oldJID != null && !oldJID.equals(newJID)) audit.minionChanges++;
                    }
                    if (player) {
                        for (String iid : new String[] {
                                randomizedArmy.getWeapon1ForUnit(replacement),
                                randomizedArmy.getWeapon2ForUnit(replacement),
                                randomizedArmy.getWeapon3ForUnit(replacement),
                                randomizedArmy.getWeapon4ForUnit(replacement)}) {
                            if (iid == null) continue;
                            audit.playerWeapons++;
                            if (!isCompatible(iid, newJID, randomizedArmy, replacement, randomized)) {
                                audit.incompatiblePlayerWeapons++;
                                System.err.println("INCOMPATIBLE_PLAYER " + chapter + " " +
                                    randomizedArmy.getPIDForUnit(replacement) + " " + newJID + " " + iid);
                            }
                        }
                        continue;
                    }
                    for (String iid : new String[] {
                            randomizedArmy.getWeapon1ForUnit(replacement),
                            randomizedArmy.getWeapon2ForUnit(replacement),
                            randomizedArmy.getWeapon3ForUnit(replacement),
                            randomizedArmy.getWeapon4ForUnit(replacement)}) {
                        if (iid == null) continue;
                        audit.weapons++;
                        if (!isCompatible(iid, newJID, randomizedArmy, replacement, randomized)) {
                            audit.incompatibleWeapons++;
                            System.err.println("INCOMPATIBLE " + chapter + " " + unitID +
                                " -> " + randomizedUnitIDs.get(unitIndex) + " " +
                                randomizedArmy.getPIDForUnit(replacement) + " " + newJID + " " + iid +
                                " rawJID=" + randomizedArmy.getJIDForUnit(replacement) +
                                " classPtr=0x" + Long.toHexString(replacement.getClassIDPointer()) +
                                " originalClassPtr=0x" + Long.toHexString(original.getClassIDPointer()) +
                                " skills=" + randomizedArmy.getSkill1ForUnit(replacement) + "," +
                                randomizedArmy.getSkill2ForUnit(replacement) + "," +
                                randomizedArmy.getSkill3ForUnit(replacement));
                        }
                    }
                }
            }
        }
        return audit;
    }

    private static String effectiveJID(
            FE9ChapterArmy army, FE9ChapterUnit unit, FE9CharacterDataLoader characters) {
        String jid = army.getJIDForUnit(unit);
        if (jid != null) return jid;
        FE9Character character = characters.characterWithID(army.getPIDForUnit(unit));
        return character == null ? null : characters.getJIDForCharacter(character);
    }

    private static boolean isCompatible(
            String iid, String jid, FE9ChapterArmy army, FE9ChapterUnit unit, LoadedGame game) {
        FE9Item item = game.items.itemWithIID(iid);
        FE9Class unitClass = game.classes.classWithID(jid);
        if (item == null || unitClass == null) return false;
        FE9Item expectedLaguzWeapon = game.items.laguzWeaponForJID(jid);
        if (expectedLaguzWeapon != null && iid.equals(game.items.iidOfItem(expectedLaguzWeapon))) {
            return true;
        }
        if ((jid.equals(FE9Data.CharacterClass.NAESALA_CROW.getJID()) &&
                iid.equals(FE9Data.Item.CROW_BEAK.getIID())) ||
            (jid.equals(FE9Data.CharacterClass.TIBARN_HAWK.getJID()) &&
                iid.equals(FE9Data.Item.HAWK_BEAK.getIID()))) {
            return true;
        }
        if (game.items.isLaguzWeapon(item)) {
            return false;
        }
        WeaponType type = game.items.weaponTypeForItem(item);
        if (type == WeaponType.NONE) return false;
        java.util.Map<WeaponType, ?> usable = game.items.weaponLevelsForWeaponString(
            game.classes.getWeaponLevelsForClass(unitClass));
        if (type == WeaponType.LIGHT && !game.classes.canClassUseLightMagic(unitClass)) {
            return false;
        }
        if (type == WeaponType.KNIFE) {
            return jid.equals(FE9Data.CharacterClass.ASSASSIN.getJID()) ||
                FE9Data.Skill.EQUIP_KNIFE.getSID().equals(army.getSkill1ForUnit(unit)) ||
                FE9Data.Skill.EQUIP_KNIFE.getSID().equals(army.getSkill2ForUnit(unit)) ||
                FE9Data.Skill.EQUIP_KNIFE.getSID().equals(army.getSkill3ForUnit(unit)) ||
                FE9Data.Skill.EQUIP_KNIFE.getSID().equals(game.classes.getSID1ForClass(unitClass)) ||
                FE9Data.Skill.EQUIP_KNIFE.getSID().equals(game.classes.getSID2ForClass(unitClass)) ||
                FE9Data.Skill.EQUIP_KNIFE.getSID().equals(game.classes.getSID3ForClass(unitClass));
        }
        return usable.containsKey(type);
    }

    private static final class LoadedGame {
        final FE9CharacterDataLoader characters;
        final FE9ClassDataLoader classes;
        final FE9ItemDataLoader items;
        final FE9ChapterDataLoader chapters;

        LoadedGame(String path) throws Exception {
            GCNISOHandler iso = new GCNISOHandler(new FileHandler(path));
            FE9CommonTextLoader text = new FE9CommonTextLoader(iso);
            characters = new FE9CharacterDataLoader(iso, text);
            classes = new FE9ClassDataLoader(iso, text);
            items = new FE9ItemDataLoader(iso, text);
            chapters = new FE9ChapterDataLoader(iso, text);
        }
    }

    private static final class ArmyAudit {
        int minions;
        int minionChanges;
        int weapons;
        int incompatibleWeapons;
        int playerWeapons;
        int incompatiblePlayerWeapons;
    }

    private static FE9CharacterDataLoader load(String path) throws Exception {
        GCNISOHandler iso = new GCNISOHandler(new FileHandler(path));
        FE9CommonTextLoader text = new FE9CommonTextLoader(iso);
        return new FE9CharacterDataLoader(iso, text);
    }

    private static int compare(
            FE9Character[] originals,
            FE9CharacterDataLoader randomized,
            FE9CharacterDataLoader clean) {
        int changes = 0;
        for (FE9Character original : originals) {
            String pid = clean.getPIDForCharacter(original);
            FE9Character replacement = randomized.characterWithID(pid);
            if (!clean.getJIDForCharacter(original).equals(
                    randomized.getJIDForCharacter(replacement))) {
                changes++;
            }
        }
        return changes;
    }

    private static boolean changedClass(
            FE9CharacterDataLoader clean, FE9CharacterDataLoader randomized,
            FE9Data.Character character) {
        FE9Character original = clean.characterWithID(character.getPID());
        FE9Character replacement = randomized.characterWithID(character.getPID());
        return !clean.getJIDForCharacter(original).equals(
            randomized.getJIDForCharacter(replacement));
    }

    private static int compareGrowths(
            FE9Character[] originals,
            FE9CharacterDataLoader randomized,
            FE9CharacterDataLoader clean) {
        int changes = 0;
        for (FE9Character original : originals) {
            String pid = clean.getPIDForCharacter(original);
            FE9Character replacement = randomized.characterWithID(pid);
            int[] before = growths(original);
            int[] after = growths(replacement);
            if (!java.util.Arrays.equals(before, after)) changes++;
        }
        return changes;
    }

    private static int[] growths(FE9Character character) {
        return new int[] {
            character.getHPGrowth(), character.getSTRGrowth(), character.getMAGGrowth(),
            character.getSKLGrowth(), character.getSPDGrowth(), character.getLCKGrowth(),
            character.getDEFGrowth(), character.getRESGrowth()
        };
    }
}
