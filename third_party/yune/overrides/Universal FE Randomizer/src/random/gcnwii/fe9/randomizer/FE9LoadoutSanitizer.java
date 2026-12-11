package random.gcnwii.fe9.randomizer;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.List;

import fedata.gcnwii.fe9.FE9ChapterArmy;
import fedata.gcnwii.fe9.FE9ChapterUnit;
import fedata.gcnwii.fe9.FE9Character;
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
import random.gcnwii.fe9.loader.FE9ItemDataLoader.WeaponRank;

/** Final output audit that repairs any enemy weapon whose class pointer did not persist. */
public final class FE9LoadoutSanitizer {
    private FE9LoadoutSanitizer() {}

    public static int sanitize(String isoPath) throws Exception {
        FileHandler sourceHandler = new FileHandler(isoPath);
        GCNISOHandler iso = new GCNISOHandler(sourceHandler);
        FE9CommonTextLoader text = new FE9CommonTextLoader(iso);
        FE9CharacterDataLoader characters = new FE9CharacterDataLoader(iso, text);
        FE9ClassDataLoader classes = new FE9ClassDataLoader(iso, text);
        FE9ItemDataLoader items = new FE9ItemDataLoader(iso, text);
        FE9ChapterDataLoader chapters = new FE9ChapterDataLoader(iso, text);
        int repaired = 0;

        for (FE9Data.Chapter chapter : FE9Data.Chapter.allChapters()) {
            for (FE9ChapterArmy army : chapters.armiesForChapter(chapter)) {
                boolean armyChanged = false;
                for (String unitID : army.getAllUnitIDs()) {
                    FE9ChapterUnit unit = army.getUnitForUnitID(unitID);
                    FE9Character character = characters.characterWithID(army.getPIDForUnit(unit));
                    if (!characters.isMinionCharacter(character) &&
                            !characters.isBossCharacter(character)) continue;
                    String jid = effectiveJID(army, unit, characters);
                    FE9Class unitClass = classes.classWithID(jid);
                    if (unitClass == null) continue;

                    String[] weapons = {
                        army.getWeapon1ForUnit(unit), army.getWeapon2ForUnit(unit),
                        army.getWeapon3ForUnit(unit), army.getWeapon4ForUnit(unit)
                    };
                    for (int slot = 0; slot < weapons.length; slot++) {
                        if (weapons[slot] == null || compatible(
                                weapons[slot], jid, army, unit, classes, items)) {
                            continue;
                        }
                        String replacement = replacementIID(
                            jid, unitClass, army, unit, classes, items);
                        if (replacement == null) {
                            throw new IllegalStateException(
                                "no compatible in-file weapon for " + chapter + " " + unitID + " " + jid);
                        }
                        setWeapon(army, unit, slot, replacement);
                        repaired++;
                        armyChanged = true;
                    }
                }
                if (armyChanged) army.commitChangesInPlace();
            }
        }

        if (repaired > 0) {
            Path source = Path.of(isoPath);
            Path temporary = Path.of(isoPath + ".loadout-fix.tmp");
            Files.deleteIfExists(temporary);
            iso.recompile(temporary.toString(), null);
            if (!Files.isRegularFile(temporary) || Files.size(temporary) < Files.size(source) / 2) {
                throw new IOException("loadout repair did not produce a complete ISO");
            }

            // RandomAccessFile prevents replacement of its source on Windows. Linux
            // permits that replacement, which previously hid this bug in release tests.
            sourceHandler.close();
            replaceWithRetry(temporary, source);
        }
        sourceHandler.close();
        return repaired;
    }

    private static void replaceWithRetry(Path temporary, Path source) throws Exception {
        IOException lastError = null;
        for (int attempt = 0; attempt < 10; attempt++) {
            try {
                Files.move(temporary, source, StandardCopyOption.REPLACE_EXISTING);
                return;
            } catch (IOException error) {
                lastError = error;
                Thread.sleep(250);
            }
        }
        throw lastError;
    }

    private static String effectiveJID(
            FE9ChapterArmy army, FE9ChapterUnit unit, FE9CharacterDataLoader characters) {
        String jid = army.getJIDForUnit(unit);
        if (jid != null) return jid;
        FE9Character character = characters.characterWithID(army.getPIDForUnit(unit));
        return character == null ? null : characters.getJIDForCharacter(character);
    }

    private static boolean compatible(
            String iid, String jid, FE9ChapterArmy army, FE9ChapterUnit unit,
            FE9ClassDataLoader classes, FE9ItemDataLoader items) {
        FE9Item item = items.itemWithIID(iid);
        FE9Class unitClass = classes.classWithID(jid);
        if (item == null || unitClass == null) return false;
        FE9Item laguzWeapon = items.laguzWeaponForJID(jid);
        if (laguzWeapon != null) return iid.equals(items.iidOfItem(laguzWeapon));
        WeaponType type = items.weaponTypeForItem(item);
        if (type == WeaponType.KNIFE) return canUseKnives(jid, unitClass, army, unit, classes);
        return classes.getUsableWeaponTypesForClass(unitClass).contains(type);
    }

    private static String replacementIID(
            String jid, FE9Class unitClass, FE9ChapterArmy army, FE9ChapterUnit unit,
            FE9ClassDataLoader classes, FE9ItemDataLoader items) {
        FE9Item laguzWeapon = items.laguzWeaponForJID(jid);
        if (laguzWeapon != null) {
            String iid = items.iidOfItem(laguzWeapon);
            return army.hasOriginalString(iid) ? iid : null;
        }
        List<WeaponType> types = new java.util.ArrayList<WeaponType>(
            classes.getUsableWeaponTypesForClass(unitClass));
        if (canUseKnives(jid, unitClass, army, unit, classes) &&
                !types.contains(WeaponType.KNIFE)) {
            types.add(WeaponType.KNIFE);
        }
        WeaponRank[] ranks = {
            WeaponRank.E, WeaponRank.D, WeaponRank.C,
            WeaponRank.B, WeaponRank.A, WeaponRank.S
        };
        for (WeaponType type : types) {
            for (WeaponRank rank : ranks) {
                for (FE9Item candidate : items.weaponsOfRankAndType(rank, type)) {
                    String iid = items.iidOfItem(candidate);
                    if (army.hasOriginalString(iid)) return iid;
                }
            }
        }
        return null;
    }

    private static boolean canUseKnives(
            String jid, FE9Class unitClass, FE9ChapterArmy army,
            FE9ChapterUnit unit, FE9ClassDataLoader classes) {
        String knifeSkill = FE9Data.Skill.EQUIP_KNIFE.getSID();
        return jid.equals(FE9Data.CharacterClass.ASSASSIN.getJID()) ||
            classes.canClassUseKnives(unitClass) ||
            knifeSkill.equals(army.getSkill1ForUnit(unit)) ||
            knifeSkill.equals(army.getSkill2ForUnit(unit)) ||
            knifeSkill.equals(army.getSkill3ForUnit(unit));
    }

    private static void setWeapon(
            FE9ChapterArmy army, FE9ChapterUnit unit, int slot, String iid) {
        switch (slot) {
            case 0: army.setWeapon1ForUnit(unit, iid); break;
            case 1: army.setWeapon2ForUnit(unit, iid); break;
            case 2: army.setWeapon3ForUnit(unit, iid); break;
            case 3: army.setWeapon4ForUnit(unit, iid); break;
            default: throw new IllegalArgumentException("invalid weapon slot " + slot);
        }
    }
}
