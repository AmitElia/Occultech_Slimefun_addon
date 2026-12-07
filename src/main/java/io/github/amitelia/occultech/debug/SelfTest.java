package io.github.amitelia.occultech.debug;

import io.github.amitelia.occultech.core.Tasks;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import org.bukkit.Bukkit;
import org.bukkit.ChatColor;
import org.bukkit.Chunk;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Item;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Slime;
import org.bukkit.inventory.ItemStack;

import io.github.amitelia.occultech.Occultech;
import io.github.amitelia.occultech.boss.BossFight;
import io.github.amitelia.occultech.boss.BossService;
import io.github.amitelia.occultech.boss.BossSpec;
import io.github.amitelia.occultech.content.ItemCatalog;
import io.github.amitelia.occultech.content.ItemKeys;
import io.github.amitelia.occultech.core.Keys;
import io.github.amitelia.occultech.items.OfferingBowl;
import io.github.amitelia.occultech.items.RitualAltar;
import io.github.amitelia.occultech.items.RitualService;
import io.github.amitelia.occultech.ritual.Circles;
import io.github.amitelia.occultech.ritual.RitualRecipe;
import io.github.amitelia.occultech.setup.ContentRegistrar;
import io.github.amitelia.occultech.platform.OcItem;
import io.github.amitelia.occultech.platform.OcBlocks;
import io.github.amitelia.occultech.platform.OcMenu;

/**
 * In-game integration test, runnable from the console: {@code occultech selftest}.
 * <p>
 * Builds a real Initiate's circle next to spawn and checks: registration, circle detection, a crafting ritual, a
 * summoning ritual, every tier-0 boss spawning / ticking / dying cleanly (no vanilla drops, no slime splits, no
 * leftover entities), catalyst refunds and crash recovery. Restores the area afterwards.
 */
final class SelfTest {

    private static final String CATALYST = ItemKeys.slimefunId("SOVEREIGN_CATALYST");
    private static final String ACTIVE_KEY = "occultech_active_fight";
    private static final List<String> BOSSES = List.of("BROOD_MOTHER", "VOLLEY", "WITCH_COVEN", "MIRE_MONARCH");
    private static final List<String> TIER1_BOSSES = List.of("THE_UNBOUND", "NIGHT_MATRIARCH", "MASQUERADE", "ARCHEVOKER");
    private static final List<String> TIER2_BOSSES = List.of("ABYSSAL_WARDEN", "TIDEBREAKER", "BLAZE_CHOIR", "TEMPEST", "DROWNED_ELDER");
    private static final List<String> TIER3_BOSSES = List.of("HOLLOW_WARLORD", "HEARTWOOD_HORROR", "DREAD_RIDERS", "CORRUPTED_COLOSSUS", "DOPPELGANGER");

    private record Step(long delay, Runnable action) {}

    private final Occultech plugin;
    private final RitualService rituals;
    private final BossService bosses;
    private final CommandSender sender;
    private final Map<Block, BlockData> previous = new LinkedHashMap<>();
    private final Deque<Step> steps = new ArrayDeque<>();
    private int passed;
    private int failed;
    private Block altar;

    /** The self-test works next to spawn: its delayed steps run on that region (Folia). */
    private static org.bukkit.Location anchor() {
        return Bukkit.getWorlds().get(0).getSpawnLocation();
    }

    /** Where the next steps run instead of spawn (the raid arena's region while its steps run), or null. */
    private org.bukkit.Location stepsAt;
    private Chunk chunk;
    private BossFight currentFight;
    private Block bound;
    private Block testAltar;
    private Block shrine;
    private Block wart;
    private Chunk chunk2;
    private Chunk chunk3;
    private Block stand;
    private Block hive;
    private Block idolA;
    private Block idolB;
    private Block acolyte;
    private RitualRecipe acolyteRecipe;
    private int[] repairBowl;
    private org.bukkit.entity.Sheep sheep;
    private java.util.UUID minionOwner;
    private List<org.bukkit.entity.Mob> minionList = List.of();
    private org.bukkit.entity.LivingEntity victim;
    private int diamondsBefore;
    private org.bukkit.entity.Item testDrop;
    private Block broodEgg;
    private java.util.Set<java.util.UUID> slimesBefore = java.util.Set.of();

    SelfTest(Occultech plugin, CommandSender sender) {
        this.plugin = plugin;
        this.rituals = plugin.rituals();
        this.bosses = rituals.bosses();
        this.sender = sender;
    }

    /**
     * Folia keeps nothing loaded around spawn, and only merges regions whose loaded chunks touch: one connected area
     * around spawn, the test altar and the upgrade circle (with their arenas) stays loaded for the whole run, so all
     * of it is one region and the steps (run on spawn's region) can reach every site.
     */
    private static final int AREA_MIN_X = -6;
    private static final int AREA_MAX_X = 1;
    private static final int AREA_MIN_Z = -2;
    private static final int AREA_MAX_Z = 8;

    private void holdTestArea(boolean hold) {
        World world = Bukkit.getWorlds().get(0);
        int cx = world.getSpawnLocation().getBlockX() >> 4;
        int cz = world.getSpawnLocation().getBlockZ() >> 4;
        for (int x = cx + AREA_MIN_X; x <= cx + AREA_MAX_X; x++) {
            for (int z = cz + AREA_MIN_Z; z <= cz + AREA_MAX_Z; z++) {
                if (hold) {
                    io.github.amitelia.occultech.core.ChunkHolds.hold(world, x, z);
                } else {
                    io.github.amitelia.occultech.core.ChunkHolds.release(world, x, z);
                }
            }
        }
    }

    void run() {
        say("&5[Occultech] Self-test starting...");
        holdTestArea(true);
        bosses.setAwayRules(false);   // its fights run with nobody watching; the away timer is tested on its own
        then(0, this::registration);
        then(0, this::buildCircle);
        then(5, this::circleDetection);
        then(0, this::fillForHolograms);
        // Slimefun's block ticker needs a few seconds to start after the server boots
        then(120, this::hologramsShown);
        then(0, this::craftingRitual);
        then(RitualService.DURATION_TICKS + 20L, this::craftingResult);
        then(0, this::placeBroodEgg);
        then(40, this::broodEggWorks);
        then(0, this::lootTables);
        then(0, this::summonRitual);
        then(RitualService.DURATION_TICKS + 20L, this::summonResult);
        then(12, this::killCurrentFight);   // a fight's effects go with it: let the hit burst check see its frames first
        then(30, () -> checkFightEndedCleanly("Brood Mother (ritual)"));
        then(100, () -> check("the fight's sigil folds away when the fight is over", sigils().isEmpty(), String.valueOf(sigils())));
        for (String bossId : BOSSES) {
            then(0, () -> summonDirect(bossId));
            then(60, () -> checkFightRunning(bossId));
            then(0, () -> checkMovement(bossId));
            then(0, this::killCurrentFight);
            then(30, () -> checkFightEndedCleanly(ContentRegistrar.title(bossId)));
        }
        then(0, this::lootKeptForAbsent);
        then(0, this::refundOnInterruption);
        then(5, this::crashRecovery);
        then(5, this::awayStart);
        then(40, this::awayRecovering);
        then(100, this::awayEnded);
        then(5, this::banishEnds);
        then(5, () -> saveStart("BROOD_MOTHER"));
        then(110, this::fightSaved);
        then(5, this::fightResumed);
        if (plugin.getServer().getPluginManager().isPluginEnabled("MythicMobs")) {
            // the Mythic body: the restart must bring back one carrier with one model, never Mythic's old one as well
            then(5, () -> saveStart("VOLLEY"));
            then(110, this::fightSaved);
            then(5, this::fightResumed);
        }
        then(5, this::ritualCrash);

        // ---- tier 1
        then(0, this::buildUpgradeCircle);
        then(5, this::startAltarUpgrade);
        then(RitualService.DURATION_TICKS + 20L, this::altarUpgraded);
        then(0, this::buildBoundRing);
        then(5, this::boundCircleComplete);
        then(0, this::spiritEssenceRitual);
        then(RitualService.DURATION_TICKS + 20L, this::spiritEssenceResult);
        for (String bossId : TIER1_BOSSES) {
            then(0, () -> summonTier1(bossId));
            then(60, () -> checkFightRunning(bossId));
            then(0, () -> checkMovement(bossId));
            then(0, this::killCurrentFight);
            then(30, () -> checkFightEndedCleanly(ContentRegistrar.title(bossId)));
        }
        then(0, this::buildShrine);
        then(5, this::startHarvest);
        then(70, this::harvested);
        then(0, this::startGather);
        then(70, this::gathered);
        then(0, this::startWard);
        then(30, this::warded);
        then(100, this::strayOrbsSwept);
        then(0, this::scryingMirror);

        // ---- more shrine contracts and edge cases
        then(0, this::startBrewer);
        then(70, this::brewed);
        then(0, this::startShepherd);
        then(70, this::sheared);
        then(0, this::startBeekeeper);
        then(70, this::beesKept);
        then(0, this::speedRules);
        then(0, this::placementCap);
        then(0, this::placeGhostShrine);
        then(60, this::ghostShrineCleared);
        then(0, this::startAcolyte);
        then(200, this::acolyteRestocked);
        then(0, this::contractSwap);
        then(50, this::contractSwapped);

        // ---- repair ritual and necromancy
        then(0, this::startRepair);
        then(RitualService.DURATION_TICKS + 20L, this::repaired);
        then(0, this::raiseMinions);
        then(100, this::minionsAttack);

        // ---- tier 2
        then(0, this::tier2Items);
        then(0, this::startAbyssalUpgrade);
        then(RitualService.DURATION_TICKS + 20L, this::abyssalUpgraded);
        // clearing and re-placing Slimefun blocks on the same spot must not happen in one tick: the storage is async
        then(0, this::clearForAbyssalRing);
        then(20, this::buildAbyssalRing);
        then(20, this::abyssalCircleComplete);
        then(0, this::startHelmRitual);
        then(RitualService.DURATION_TICKS + 20L, this::helmResult);
        for (String bossId : TIER2_BOSSES) {
            then(0, () -> summonTier1(bossId));
            then(60, () -> checkFightRunning(bossId));
            then(0, () -> checkMovement(bossId));
            if (bossId.equals("ABYSSAL_WARDEN")) {
                then(0, this::woundWardenToAThird);
                then(20, this::wardenHandOut);
            }
            if (bossId.equals("BLAZE_CHOIR")) {
                then(0, this::killAllButOneSinger);
                then(15, this::lastSingerBare);
            }
            then(0, this::killCurrentFight);
            then(30, () -> checkFightEndedCleanly(ContentRegistrar.title(bossId)));
        }
        then(0, this::placeGuardianEye);
        then(60, this::guardianEyeFired);
        then(0, this::tetherShrine);
        then(30, this::tethered);
        then(0, this::decorationPalette);
        then(60, this::trophyShown);
        then(0, this::lavaLamp);
        then(0, this::strobe);
        then(0, this::fogMachine);
        then(80, this::fogMachineFogged);

        // ---- tier 3
        then(0, this::tier3Items);
        then(0, this::startHollowUpgrade);
        then(RitualService.DURATION_TICKS + 20L, this::hollowUpgraded);
        then(0, this::clearForHollowRing);
        then(20, this::buildHollowRing);
        then(20, this::hollowCircleComplete);
        for (String bossId : TIER3_BOSSES) {
            then(0, () -> summonTier1(bossId));
            then(60, () -> checkFightRunning(bossId));
            then(0, () -> checkMovement(bossId));
            if (bossId.equals("DOPPELGANGER")) {
                then(0, this::stuckEcho);
                then(180, this::stuckEchoFinished);
            }
            then(0, this::killCurrentFight);
            then(30, () -> checkFightEndedCleanly(ContentRegistrar.title(bossId)));
        }
        then(0, () -> summonTier1("GALLUS"));
        then(60, () -> checkFightRunning("GALLUS"));
        then(0, () -> checkMovement("GALLUS"));
        then(0, () -> gallusForm("ANCESTOR", "Gallus starts as the Ancestor"));
        then(60, this::gallusAncestorAttacks);
        then(0, this::gallusTransform);
        then(20, this::gallusBallUp);
        then(80, () -> gallusForm("MISSING_LINK", "the feather ball bursts into the Missing Link, one boss part at a time"));
        then(160, this::gallusEffectsCleared);   // the shed feathers drift down and lie a moment first
        then(0, this::gallusFlies);
        then(0, () -> { if (gallus() != null) gallus().crashForTest(); });
        then(120, () -> gallusState("DAZED", "the Missing Link crash-lands and lies dazed (the damage window)"));
        then(0, () -> check("the dazed Missing Link is on the floor", gallus() != null && !gallus().airborne(), "in the air"));
        then(160, () -> gallusState("CRUISE", "the Missing Link takes off again after its daze"));
        then(40, this::gallusFlies);
        // its share spent in the air, the Missing Link comes down first; the ball takes it on the floor
        then(0, this::gallusTransform);
        then(10, () -> gallusState("DESCEND", "the Missing Link comes down when its share is spent in the air"));
        then(240, () -> gallusForm("BROILER", "the Missing Link's feather ball bursts into the Broiler"));
        then(0, () -> check("the Broiler lands on the floor", gallus() != null && !gallus().airborne(), "in the air"));
        then(70, () -> { if (gallus() != null) gallus().layEggForTest(); });
        then(65, () -> check("the Broiler lays a splat egg you can break", gallus() != null && gallus().eggsForTest() == 1,
            gallus() == null ? "no Gallus" : gallus().eggsForTest() + " eggs"));
        then(45, () -> check("an egg left alone bursts into a yolk puddle", gallus() != null && gallus().eggsForTest() == 0,
            gallus() == null ? "no Gallus" : gallus().eggsForTest() + " eggs"));
        then(0, () -> { if (gallus() != null) gallus().windForTest(); });
        then(60, () -> gallusState("DAZED", "the Broiler sits winded, stars round its head (the damage window)"));
        then(140, () -> gallusState("WADDLE", "the Broiler gets up and waddles on"));
        then(0, this::gallusTransform);
        then(80, () -> gallusForm("LAST_CLUCK", "the Broiler's feather ball pops out the Last Cluck"));
        then(0, () -> check("Gallus's pool is down to the Last Cluck's share", currentFight != null
            && Math.abs(currentFight.healthFraction() - 0.12) < 0.02, String.format("%.2f", currentFight == null ? 0 : currentFight.healthFraction())));
        then(40, () -> gallusState("RUN", "the Last Cluck runs"));
        then(0, () -> { if (gallus() != null) gallus().hatchEggForTest(); });
        then(80, () -> check("a hatch egg left alone hatches a dino chick", gallus() != null && gallus().chicksForTest() == 1,
            gallus() == null ? "no Gallus" : gallus().chicksForTest() + " chicks"));
        // the last hit catches it: the golden egg, then the win (the loot follows the victory)
        then(0, this::creditTestFighters);
        then(0, this::gallusTransform);
        then(5, () -> gallusState("CAUGHT", "the last hit catches the Last Cluck instead of killing it"));
        then(0, () -> check("the caught hen's chicks run off", gallus() != null && gallus().chicksForTest() == 0,
            gallus() == null ? "no Gallus" : gallus().chicksForTest() + " chicks"));
        then(120, () -> check("the fight waits for the golden egg", currentFight != null && !currentFight.isOver(), "already over"));
        then(140, () -> checkFightEndedCleanly("Gallus"));
        then(0, this::buildArcaneAltar);
        then(10, this::startArcaneInfusion);
        then(90, this::arcaneResult);
        then(0, this::arcaneCrash);
        then(0, this::placeNexus);
        then(80, this::nexusLinked);
        then(70, this::nexusGathered);
        then(0, this::automationLinks);
        then(10, this::automationCleanup);

        // ---- the Staff Raid (Session E1): an event at its own arena, away from the circles; its steps run on the
        // arena's region (Folia), its chunks held so the arena stays one region
        then(0, this::raidArenaPick);
        then(20, this::raidStart);
        then(40, this::raidRunning);
        then(0, this::raidKillOne);
        then(90, this::raidRefilled);
        then(0, this::raidStop);
        then(30, this::raidCleanedUp);
        then(0, this::archetypesGraded);
        then(0, this::archetypesSpawn);
        then(200, this::archetypesRan);
        then(0, () -> raidFights.forEach(f -> List.copyOf(f.bosses()).forEach(b -> b.setHealth(0))));
        then(30, this::archetypesEnded);
        then(0, this::signaturesSpawn);
        then(200, this::signaturesRan);
        then(0, () -> raidFights.forEach(f -> List.copyOf(f.bosses()).forEach(b -> b.setHealth(0))));
        then(30, this::archetypesEnded);
        then(0, this::toolkitStart);
        then(400, this::toolkitRan);
        then(0, () -> plugin.raids().stopDemo());
        then(30, this::raidCleanedUp);
        then(0, this::councilStart);
        then(5, this::councilShares);
        then(200, this::councilRan);
        then(0, this::councilFalls);
        then(20, this::councilWon);
        then(30, this::raidCleanedUp);
        // ---- Session E8: test line-ups, the whole roster at once, the Council at its hardest band
        then(0, this::lineupStart);
        then(0, () -> plugin.raids().stop());
        then(30, this::raidCleanedUp);
        then(0, this::wholeRosterStart);
        then(200, this::wholeRosterRan);
        then(0, () -> plugin.raids().clearTests());
        then(30, this::raidCleanedUp);
        then(0, this::councilBandStart);
        then(200, this::councilBandRan);
        then(0, () -> plugin.raids().stop());
        then(30, this::raidCleanedUp);
        then(0, this::raidArenaLeave);
        next();
    }

    // ------------------------------------------------------------------ steps

    /** The resource pack: loaded, item models set on items that have art (and only those), and served if self-hosted. */
    private void resourcePack() {
        var pack = plugin.resourcePack();
        check("resource pack loaded", pack.packSize() > 0 && pack.modelCount() > 0, pack.packSize() + " bytes, " + pack.modelCount() + " models");
        ItemStack silver = OcItem.getById(ItemKeys.slimefunId("WARDED_SILVER")).getItem();
        var model = silver.getItemMeta() == null ? null : silver.getItemMeta().getItemModel();
        check("items with art get their occultech model", model != null && model.toString().equals("occultech:warded_silver"), String.valueOf(model));
        // any registered item the pack has no model for (none left once all art is done: then there is nothing to check)
        var bare = plugin.catalog().items().stream().filter(i -> i.tier() <= ContentRegistrar.IMPLEMENTED_TIER)
            .filter(i -> pack.modelFor(i.id()) == null).map(i -> OcItem.getById(ItemKeys.slimefunId(i.id())))
            .filter(java.util.Objects::nonNull).findFirst();
        check("items without art keep their vanilla look", bare.map(i -> i.getItem().getItemMeta() == null
            || !i.getItem().getItemMeta().hasItemModel()).orElse(true), bare.map(OcItem::getId).orElse("-") + " has a model");
        long modelled = plugin.catalog().items().stream().filter(i -> i.tier() <= ContentRegistrar.IMPLEMENTED_TIER)
            .map(i -> OcItem.getById(ItemKeys.slimefunId(i.id()))).filter(java.util.Objects::nonNull)
            .filter(i -> i.getItem().getItemMeta() != null && i.getItem().getItemMeta().hasItemModel()).count();
        // the pack also models items that aren't Slimefun items (the lava lamps), so count only the recipes.yml ones
        long withArt = plugin.catalog().items().stream().filter(i -> i.tier() <= ContentRegistrar.IMPLEMENTED_TIER)
            .filter(i -> pack.modelFor(i.id()) != null).count();
        check(withArt + " registered items carry a model", modelled == withArt, modelled + " carry one");
        check("blocks are skinned (Initiate's Altar, Offering Bowl, glyphs...)", plugin.skins().isSkinned(ItemKeys.slimefunId("INITIATE_ALTAR"))
            && plugin.skins().isSkinned(ItemKeys.slimefunId("OFFERING_BOWL")), "no skins in the pack");
        if ("self-host".equals(pack.mode()) && pack.url() != null) {
            try {
                java.net.URI local = java.net.URI.create("http://localhost:" + pack.url().getPort() + pack.url().getPath());
                var client = java.net.http.HttpClient.newBuilder().connectTimeout(java.time.Duration.ofSeconds(3)).build();
                var response = client.send(java.net.http.HttpRequest.newBuilder(local).timeout(java.time.Duration.ofSeconds(3)).build(),
                    java.net.http.HttpResponse.BodyHandlers.ofByteArray());
                String sha1 = java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-1").digest(response.body()));
                check("the pack is served and matches its hash", response.statusCode() == 200 && sha1.equals(pack.sha1()),
                    response.statusCode() + ", " + response.body().length + " bytes");
            } catch (Exception e) {
                check("the pack is served and matches its hash", false, e.toString());
            }
        }
    }

    private void registration() {
        ContentRegistrar registrar = plugin.registrar();
        ItemCatalog catalog = plugin.catalog();
        long expected = catalog.items().stream().filter(i -> i.tier() <= ContentRegistrar.IMPLEMENTED_TIER).count();
        long registered = catalog.items().stream().filter(i -> i.tier() <= ContentRegistrar.IMPLEMENTED_TIER)
            .filter(i -> OcItem.getById(ItemKeys.slimefunId(i.id())) != null).count();
        check("all " + expected + " items up to tier " + ContentRegistrar.IMPLEMENTED_TIER + " registered", registered == expected, registered + " registered");
        check("no content problems", registrar.problems().isEmpty(), String.join("; ", registrar.problems()));
        check("researches registered", registrar.researchCount() == catalog.researches().size(), registrar.researchCount() + " registered");
        recipeClashes();
        // Session B1: every boss declares its attacks, so the combat log and the balance report cover all its damage
        List<Balance.Grade> grades = Balance.grades(plugin, 1);
        List<String> silent = bosses.blueprints().stream().map(io.github.amitelia.occultech.boss.BossBlueprint::id)
            .filter(id -> grades.stream().noneMatch(g -> g.mechanic().bossId().equals(id))).toList();
        check("every boss declares its attacks (" + grades.size() + " attacks)", silent.isEmpty(), "none for " + silent);
        // every boss hits inside its band against its tier's benchmark gear (Sessions B2-R5)
        List<String> off = grades.stream().filter(g -> !g.ok())
            .map(g -> g.mechanic().bossId() + " " + g.mechanic().name() + String.format(" %.0f%%", g.share() * 100)).toList();
        check("boss attacks land in their bands", off.isEmpty(), String.join("; ", off));
        // Session B2 armor: Abyssal = max netherite, Hollow = Protection X with extra toughness
        ItemStack abyssal = OcItem.getById(ItemKeys.slimefunId("ABYSSAL_HELMET")).getItem();
        check("Abyssal armor has Protection IV", abyssal.getEnchantmentLevel(org.bukkit.enchantments.Enchantment.PROTECTION) == 4,
            String.valueOf(abyssal.getEnchantmentLevel(org.bukkit.enchantments.Enchantment.PROTECTION)));
        // Session G8: the Frenzied set - enchanted diamond, worn in its own look, made by Bound-circle rituals
        ItemStack frenziedHelm = OcItem.getById(ItemKeys.slimefunId("FRENZIED_HELMET")).getItem();
        check("Frenzied armor is enchanted diamond (Protection IV)", frenziedHelm.getType() == org.bukkit.Material.DIAMOND_HELMET
            && frenziedHelm.getEnchantmentLevel(org.bukkit.enchantments.Enchantment.PROTECTION) == 4, String.valueOf(frenziedHelm.getType()));
        if (plugin.resourcePack().hasEquipment("frenzied")) {
            var helmWorn = frenziedHelm.getData(io.papermc.paper.datacomponent.DataComponentTypes.EQUIPPABLE);
            var chestWorn = OcItem.getById(ItemKeys.slimefunId("FRENZIED_CHESTPLATE")).getItem()
                .getData(io.papermc.paper.datacomponent.DataComponentTypes.EQUIPPABLE);
            check("the Frenzied set is worn in its own look (3D horned helm, equipment occultech:frenzied)",
                helmWorn != null && helmWorn.assetId() == null && chestWorn != null && chestWorn.assetId() != null
                    && chestWorn.assetId().asString().equals("occultech:frenzied"),
                (helmWorn == null ? "helm: none" : "helm " + helmWorn.assetId()) + ", chest " + (chestWorn == null ? "none" : chestWorn.assetId()));
        } else {
            check("the pack draws the Frenzied set worn", false, "no equipment asset occultech:frenzied");
        }
        long frenziedRituals = rituals.recipes().stream().filter(rr -> rr.outputId() != null && rr.outputId().startsWith(ItemKeys.slimefunId("FRENZIED_"))).count();
        check("each Frenzied piece has its Bound-circle ritual", frenziedRituals == 4, frenziedRituals + " rituals");
        ItemStack hollow = OcItem.getById(ItemKeys.slimefunId("HOLLOW_CHESTPLATE")).getItem();
        var modifiers = hollow.getItemMeta().getAttributeModifiers();
        double toughness = modifiers == null ? 0 : modifiers.get(org.bukkit.attribute.Attribute.ARMOR_TOUGHNESS).stream().mapToDouble(m -> m.getAmount()).sum();
        double armor = modifiers == null ? 0 : modifiers.get(org.bukkit.attribute.Attribute.ARMOR).stream().mapToDouble(m -> m.getAmount()).sum();
        check("Hollow armor has Protection X, netherite armor and extra toughness",
            hollow.getEnchantmentLevel(org.bukkit.enchantments.Enchantment.PROTECTION) == 10 && armor == 8 && toughness == 5,
            "protection " + hollow.getEnchantmentLevel(org.bukkit.enchantments.Enchantment.PROTECTION) + ", armor " + armor + ", toughness " + toughness);
        resourcePack();
        long summons = rituals.recipes().stream().filter(RitualRecipe::isSummon).count();
        int expectedSummons = BOSSES.size() + TIER1_BOSSES.size() + TIER2_BOSSES.size() + TIER3_BOSSES.size() + 1;
        check(expectedSummons + " summoning rituals registered", summons == expectedSummons, summons + " summons");
    }

    /**
     * Two recipes with the same grid on the same machine (ours, or another addon's) mean one of them can never be
     * crafted (Session P4). Grids are compared shape and all: item id (or material) and amount per slot.
     */
    private void recipeClashes() {
        Map<String, String> grids = new java.util.HashMap<>();
        List<String> clashes = new java.util.ArrayList<>();
        int ours = 0;
        for (OcItem item : OcItem.all()) {
            if (item.getRecipeType() == null || item.getRecipe() == null
                || item.getRecipeType() == io.github.amitelia.occultech.setup.OccultechRecipeTypes.BOSS_DROP) {
                continue;   // a drop's grid only shows the boss: several drops of one boss share it, nothing is crafted
            }
            StringBuilder grid = new StringBuilder(item.getRecipeType().key()).append('|');
            boolean any = false;
            for (ItemStack in : item.getRecipe()) {
                if (in == null || in.getType().isAir()) {
                    grid.append("-,");
                    continue;
                }
                String sf = io.github.amitelia.occultech.platform.ItemIds.of(in);
                grid.append(sf != null ? sf : in.getType().name()).append('x').append(in.getAmount()).append(',');
                any = true;
            }
            if (!any) {
                continue;
            }
            boolean mine = item.getId().startsWith(ItemKeys.slimefunId(""));
            ours += mine ? 1 : 0;
            String other = grids.putIfAbsent(grid.toString(), item.getId());
            if (other != null && (mine || other.startsWith(ItemKeys.slimefunId("")))) {
                clashes.add(other + " = " + item.getId());
            }
        }
        check("no two recipes share a grid (" + ours + " Occultech recipes checked)", clashes.isEmpty(), String.join("; ", clashes));
    }

    private void buildCircle() {
        World world = Bukkit.getWorlds().get(0);
        // west of the showcase hallway, so the two never overlap
        int x = world.getSpawnLocation().getBlockX() - 48;
        int z = world.getSpawnLocation().getBlockZ() + 24;
        chunk = world.getChunkAt(x >> 4, z >> 4);
        io.github.amitelia.occultech.core.ChunkHolds.hold(chunk);
        altar = world.getBlockAt(x, world.getHighestBlockYAt(x, z) + 1, z);
        DebugWorld.buildCircle(altar, 0, block -> previous.putIfAbsent(block, block.getBlockData()));
    }

    private org.bukkit.entity.ItemDisplay glyphSkinInTest;

    /** The state an item carries for the game's placement prediction (null if none). */
    private static org.bukkit.block.data.BlockData carried(org.bukkit.inventory.ItemStack item) {
        return item.getItemMeta() instanceof org.bukkit.inventory.meta.BlockDataMeta meta && meta.hasBlockData()
            ? meta.getBlockData(item.getType() == Material.STRING ? Material.TRIPWIRE : item.getType()) : null;
    }

    /** Custom blocks place without a blink: their items are made of the state they place (see CustomBlockService). */
    private void noBlinkItems(io.github.amitelia.occultech.items.CustomBlockService blocks) {
        OcItem shrineItem = OcItem.getById(ItemKeys.slimefunId("SERVITOR_SHRINE"));
        org.bukkit.inventory.ItemStack shrineStack = shrineItem.getItem().clone();
        var shrineState = carried(shrineStack);
        check("a full-cube block's item is a note block carrying its look's state", shrineStack.getType() == Material.NOTE_BLOCK
            && shrineState != null && blocks.lookOf(placedAt(shrineState)) != null, shrineStack.getType() + " " + shrineState);
        check("the block's own vanilla block is still known", io.github.amitelia.occultech.items.CustomBlockService.vanillaMaterial(shrineItem)
            == Material.PURPUR_PILLAR, String.valueOf(io.github.amitelia.occultech.items.CustomBlockService.vanillaMaterial(shrineItem)));
        org.bukkit.inventory.ItemStack glyph = OcItem.getById(ItemKeys.slimefunId("CHALK_GLYPH")).getItem().clone();
        check("a glyph's item is string carrying its tripwire state", glyph.getType() == Material.STRING && carried(glyph) != null
            && carried(glyph).getMaterial() == Material.TRIPWIRE, glyph.getType() + " " + carried(glyph));
        // a look smaller than a cube is predicted as a note-block state showing its model, then becomes its chorus state
        String bowlId = ItemKeys.slimefunId("OFFERING_BOWL");
        org.bukkit.inventory.ItemStack bowl = OcItem.getById(bowlId).getItem().clone();
        var predicted = carried(bowl);
        check("a small block's item carries a note-block prediction state", bowl.getType() == Material.NOTE_BLOCK && predicted != null
            && blocks.lookOf(placedAt(predicted)) != null && !blocks.lookOf(placedAt(predicted)).current(), bowl.getType() + " " + predicted);
        Block spot = altar.getRelative(0, 4, 0);
        remember(spot);
        spot.setBlockData(predicted, false);
        blocks.ensure(spot, bowlId);
        check("the predicted block becomes its chorus-plant look", spot.getType() == Material.CHORUS_PLANT && blocks.lookOf(spot) != null
            && blocks.lookOf(spot).current() && blocks.lookOf(spot).itemId().equals("OFFERING_BOWL"), spot.getBlockData().getAsString());
        spot.setType(Material.AIR, false);
        // the Forge carries the facing its holder looks along
        org.bukkit.inventory.ItemStack forge = OcItem.getById(ItemKeys.slimefunId("OCCULT_FORGE")).getItem().clone();
        blocks.carryState(forge, org.bukkit.block.BlockFace.EAST);
        var forgeLook = carried(forge) == null ? null : blocks.lookOf(placedAt(carried(forge)));
        check("a held Occult Forge carries the facing to place", forgeLook != null && forgeLook.facing() == org.bukkit.block.BlockFace.EAST,
            String.valueOf(carried(forge)));
        // an item from before (made of its vanilla block) is converted
        org.bukkit.inventory.ItemStack old = shrineItem.getItem().clone().withType(Material.PURPUR_PILLAR);
        org.bukkit.inventory.ItemStack fresh = blocks.upgrade(old);
        check("an old block item is converted to the new make", fresh != null && fresh.getType() == Material.NOTE_BLOCK && carried(fresh) != null
            && fresh.isSimilar(shrineStack), fresh == null ? "not converted" : fresh.getType().name());
    }

    /** A scratch block showing a state (for lookOf). */
    private Block placedAt(org.bukkit.block.data.BlockData data) {
        Block probe = altar.getRelative(0, 5, 0);
        remember(probe);
        probe.setBlockData(data, false);
        return probe;
    }

    private void circleDetection() {
        var blocks = plugin.skins().blocks();
        if (blocks.enabled()) {
            customBlocks(blocks);
        } else {
            skinsOnBlocks();
        }
        Optional<RitualService.CircleCheck> check = rituals.checkCircle(altar);
        check("altar recognised", check.isPresent(), "id " + OcBlocks.checkID(altar));
        check("complete circle detected", check.isPresent() && check.get().complete(), check.map(c -> c.missing().size() + " missing").orElse("-"));

        Block corner = altar.getRelative(-2, 0, -2);
        OcBlocks.clearBlockInfo(corner);
        corner.setType(Material.AIR);
        plugin.skins().validate();
        if (!blocks.enabled()) {
            check("a removed block loses its skin", glyphSkinInTest == null || !glyphSkinInTest.isValid(), "the skin is still there");
        }
        Optional<RitualService.CircleCheck> broken = rituals.checkCircle(altar);
        check("missing glyph detected", broken.isPresent() && broken.get().missing().size() == 1, broken.map(c -> c.missing().size() + " missing").orElse("-"));
        DebugWorld.placeSlimefun(corner, Circles.CHALK_GLYPH, block -> {});
        check("altar menu exists", OcBlocks.getInventory(altar) != null, "no menu");

        if (blocks.enabled()) {
            customBlockLooks(blocks);
        } else {
            skinsFollowBlocks();
        }
    }

    /** Session N: the altar and the glyphs the build placed are custom blocks (a note block, tripwire states). */
    private void customBlocks(io.github.amitelia.occultech.items.CustomBlockService blocks) {
        noBlinkItems(blocks);
        Block glyphBlock = altar.getRelative(-2, 0, -2);
        var altarLook = blocks.lookOf(altar);
        check("the altar is its custom block (a note-block state)", altar.getType() == Material.NOTE_BLOCK && altarLook != null
            && altarLook.itemId().equals("INITIATE_ALTAR"), altar.getBlockData().getAsString());
        var glyphLook = blocks.lookOf(glyphBlock);
        check("a chalk glyph is a flat custom block (a tripwire state), one of its 4 looks", glyphBlock.getType() == Material.TRIPWIRE
            && glyphLook != null && glyphLook.itemId().equals("CHALK_GLYPH") && glyphLook.look() < 4, glyphBlock.getBlockData().getAsString());
        String before = altar.getBlockData().getAsString();
        plugin.skins().ensure(altar);
        check("ensure is idempotent", altar.getBlockData().getAsString().equals(before), altar.getBlockData().getAsString());
        org.bukkit.event.block.NotePlayEvent note = new org.bukkit.event.block.NotePlayEvent(altar, org.bukkit.Instrument.PIANO, new org.bukkit.Note(1));
        Bukkit.getPluginManager().callEvent(note);
        org.bukkit.event.block.BlockPhysicsEvent physics = new org.bukkit.event.block.BlockPhysicsEvent(altar, altar.getBlockData());
        Bukkit.getPluginManager().callEvent(physics);
        check("a custom block plays no note and ignores neighbour updates", note.isCancelled() && physics.isCancelled(),
            note.isCancelled() + " " + physics.isCancelled());
    }

    /** Session N: looks that follow the block - a tile's looks, a front - and old skins converted. */
    private void customBlockLooks(io.github.amitelia.occultech.items.CustomBlockService blocks) {
        Block tile = altar.getRelative(0, 0, 6);
        DebugWorld.placeSlimefun(tile, ItemKeys.slimefunId("TIDAL_TILE"), block -> previous.putIfAbsent(block, block.getBlockData()));
        boolean first = blocks.lookOf(tile) != null && blocks.lookOf(tile).look() == 0;
        blocks.place(tile, ItemKeys.slimefunId("TIDAL_TILE"), 3, null);
        check("a Tidal Tile shows its looks as custom blocks", first && blocks.lookOf(tile) != null && blocks.lookOf(tile).look() == 3,
            tile.getBlockData().getAsString());
        Block forge = altar.getRelative(2, 0, 6);
        DebugWorld.placeSlimefun(forge, ItemKeys.slimefunId("OCCULT_FORGE"), block -> previous.putIfAbsent(block, block.getBlockData()));
        blocks.place(forge, ItemKeys.slimefunId("OCCULT_FORGE"), 0, org.bukkit.block.BlockFace.EAST);
        var forgeLook = blocks.lookOf(forge);
        check("an Occult Forge's custom block faces its front", forgeLook != null && forgeLook.facing() == org.bukkit.block.BlockFace.EAST,
            forge.getBlockData().getAsString());
        // a block from before custom blocks, with its old skin: the skin goes, the block takes its look (brain coral)
        Block old = altar.getRelative(4, 0, 6);
        previous.putIfAbsent(old, old.getBlockData());
        old.setBlockData(Material.BRAIN_CORAL_BLOCK.createBlockData(), false);
        OcBlocks.store(old, ItemKeys.slimefunId("TIDAL_TILE"));
        org.bukkit.entity.ItemDisplay skin = old.getWorld().spawn(old.getLocation().add(0.5, 0.5, 0.5), org.bukkit.entity.ItemDisplay.class,
            d -> d.getPersistentDataContainer().set(io.github.amitelia.occultech.items.BlockSkinService.SKIN,
                org.bukkit.persistence.PersistentDataType.STRING, old.getX() + "," + old.getY() + "," + old.getZ() + "|" + ItemKeys.slimefunId("TIDAL_TILE")));
        plugin.skins().adopt(skin);
        var oldLook = blocks.lookOf(old);
        check("an old skinned block converts to its custom block, keeping its look", !skin.isValid() && oldLook != null
            && oldLook.itemId().equals("TIDAL_TILE") && oldLook.look() == 1, skin.isValid() + " " + old.getBlockData().getAsString());
        Block plain = altar.getRelative(6, 0, 6);
        previous.putIfAbsent(plain, plain.getBlockData());
        plain.setType(Material.NOTE_BLOCK, false);
        check("a plain note block isn't mistaken for an Occultech block", !blocks.isCustomState(plain), plain.getBlockData().getAsString());
        Block jar = altar.getRelative(7, 0, 6);
        DebugWorld.placeSlimefun(jar, ItemKeys.slimefunId("WISP_JAR"), block -> previous.putIfAbsent(block, block.getBlockData()));
        check("a model smaller than its cube is a chorus-plant custom block (it hides no neighbour's face)",
            jar.getType() == Material.CHORUS_PLANT && blocks.lookOf(jar) != null, jar.getBlockData().getAsString());
        OcBlocks.clearBlockInfo(jar);
        jar.setType(Material.AIR);
        check("the six decorations are custom blocks (G7)", java.util.stream.Stream.of("WISP_JAR", "BOTTLED_GALE", "WIND_CHIME",
            "OCCULT_ORRERY", "SOULFIRE_BRAZIER", "RUNE_OBELISK").allMatch(id -> blocks.isCustom(ItemKeys.slimefunId(id))),
            "a decoration isn't");
        for (Block block : List.of(tile, forge, old, plain)) {
            OcBlocks.clearBlockInfo(block);
            block.setType(Material.AIR);
        }
    }

    /** Display skins (custom-blocks mode skins): the altar and the glyphs placed by the build got their skin displays. */
    private void skinsOnBlocks() {
        Block glyphBlock = altar.getRelative(-2, 0, -2);
        org.bukkit.entity.ItemDisplay altarSkin = plugin.skins().ensure(altar);
        check("the altar wears its skin", altarSkin != null && altarSkin.getItemStack().getItemMeta().hasItemModel()
            && altarSkin.getItemStack().getItemMeta().getItemModel().toString().equals("occultech:initiate_altar"),
            altarSkin == null ? "no skin" : String.valueOf(altarSkin.getItemStack().getItemMeta().getItemModel()));
        org.bukkit.entity.ItemDisplay glyphSkin = plugin.skins().ensure(glyphBlock);
        check("a chalk glyph wears one of its 4 skins", glyphSkin != null
            && glyphSkin.getItemStack().getItemMeta().getItemModel().getKey().startsWith("chalk_glyph"),
            glyphSkin == null ? "no skin (" + OcBlocks.checkID(glyphBlock) + ")" : String.valueOf(glyphSkin.getItemStack().getItemMeta().getItemModel()));
        check("ensure is idempotent (no second skin)", plugin.skins().ensure(altar) == altarSkin, "a second display");
        glyphSkinInTest = glyphSkin;
    }

    /** Display skins: skins that follow their block, upright decorations, weathering. */
    private void skinsFollowBlocks() {
        // skins that follow their block: a Tidal Tile's coral (right-click swaps it), an Occult Forge's front
        Block tile = altar.getRelative(0, 0, 6);
        DebugWorld.placeSlimefun(tile, ItemKeys.slimefunId("TIDAL_TILE"), block -> previous.putIfAbsent(block, block.getBlockData()));
        org.bukkit.entity.ItemDisplay tileSkin = plugin.skins().ensure(tile);
        tile.setBlockData(Material.BRAIN_CORAL_BLOCK.createBlockData(), false);
        org.bukkit.entity.ItemDisplay swapped = plugin.skins().ensure(tile);
        plugin.skins().validate();
        check("a Tidal Tile's skin follows its coral", tileSkin != null && swapped == tileSkin && tileSkin.isValid()
            && "tidal_tile_v1".equals(tileSkin.getItemStack().getItemMeta().getItemModel().getKey()),
            tileSkin == null ? "no skin" : tileSkin.isValid() + " " + tileSkin.getItemStack().getItemMeta().getItemModel());
        Block forge = altar.getRelative(2, 0, 6);
        DebugWorld.placeSlimefun(forge, ItemKeys.slimefunId("OCCULT_FORGE"), block -> previous.putIfAbsent(block, block.getBlockData()));
        org.bukkit.block.data.Directional facing = (org.bukkit.block.data.Directional) forge.getBlockData();
        facing.setFacing(org.bukkit.block.BlockFace.EAST);
        forge.setBlockData(facing, false);
        org.bukkit.entity.ItemDisplay forgeSkin = plugin.skins().ensure(forge);
        org.joml.Quaternionf turn = forgeSkin == null ? null : forgeSkin.getTransformation().getLeftRotation();
        org.joml.Quaternionf east = new org.joml.Quaternionf().rotationY((float) Math.PI / 2);
        check("an Occult Forge's skin turns to its front", turn != null && Math.abs(turn.y - east.y) < 1e-3 && Math.abs(turn.w - east.w) < 1e-3,
            String.valueOf(turn));
        plugin.skins().remove(forge);   // what breaking, burning or an explosion does, in the same tick
        check("a skin comes off in the same tick its block breaks", forgeSkin != null && !forgeSkin.isValid(), "still there");
        // decorations whose skins are upright objects stand their sideways-placed vanilla block up (G7)
        Block chime = altar.getRelative(4, 0, 6);
        Block rod = altar.getRelative(5, 0, 6);
        previous.putIfAbsent(chime, chime.getBlockData());
        previous.putIfAbsent(rod, rod.getBlockData());
        org.bukkit.block.data.Orientable sideways = (org.bukkit.block.data.Orientable) Material.IRON_CHAIN.createBlockData();
        sideways.setAxis(org.bukkit.Axis.X);
        chime.setBlockData(sideways, false);
        org.bukkit.block.data.Directional wall = (org.bukkit.block.data.Directional) Material.LIGHTNING_ROD.createBlockData();
        wall.setFacing(org.bukkit.block.BlockFace.EAST);
        rod.setBlockData(wall, false);
        io.github.amitelia.occultech.items.BlockSkinService.upright(chime);
        io.github.amitelia.occultech.items.BlockSkinService.upright(rod);
        check("a Wind Chime's chain and an Orrery's rod stand upright under their skins",
            ((org.bukkit.block.data.Orientable) chime.getBlockData()).getAxis() == org.bukkit.Axis.Y
                && ((org.bukkit.block.data.Directional) rod.getBlockData()).getFacing() == org.bukkit.block.BlockFace.UP,
            chime.getBlockData().getAsString() + " " + rod.getBlockData().getAsString());
        // an Occult Orrery whose copper rod weathered gets its rod (and its skin) back
        Block orrery = altar.getRelative(6, 0, 6);
        DebugWorld.placeSlimefun(orrery, ItemKeys.slimefunId("OCCULT_ORRERY"), block -> previous.putIfAbsent(block, block.getBlockData()));
        orrery.setType(Material.OXIDIZED_LIGHTNING_ROD, false);
        plugin.skins().ensureIfMissing(orrery, io.github.amitelia.occultech.platform.OcItem.getById(ItemKeys.slimefunId("OCCULT_ORRERY")));
        org.bukkit.entity.ItemDisplay orrerySkin = plugin.skins().ensure(orrery);
        check("an oxidized Occult Orrery turns back to its rod and keeps its skin", orrery.getType() == Material.LIGHTNING_ROD
            && orrerySkin != null && orrerySkin.isValid(), orrery.getType() + " " + orrerySkin);
        org.bukkit.block.BlockState aged = orrery.getState();
        aged.setType(Material.EXPOSED_LIGHTNING_ROD);
        org.bukkit.event.block.BlockFormEvent weathering = new org.bukkit.event.block.BlockFormEvent(orrery, aged);
        Bukkit.getPluginManager().callEvent(weathering);
        check("an Occult Orrery's rod doesn't weather", weathering.isCancelled(), "weathering went ahead");
        check("the six decorations have skins (G7)", java.util.stream.Stream.of("WISP_JAR", "BOTTLED_GALE", "WIND_CHIME",
            "OCCULT_ORRERY", "SOULFIRE_BRAZIER", "RUNE_OBELISK").allMatch(id -> plugin.skins().isSkinned(ItemKeys.slimefunId(id))),
            "a decoration has no skin");
        for (Block block : List.of(tile, forge, chime, rod, orrery)) {
            OcBlocks.clearBlockInfo(block);
            block.setType(Material.AIR);
        }
        plugin.skins().validate();
    }

    private void fillForHolograms() {
        rituals.recipes().stream().filter(r -> CATALYST.equals(r.outputId())).findFirst().ifPresent(this::fill);
    }

    private void hologramsShown() {
        long holograms = altar.getWorld().getNearbyEntities(altar.getLocation(), 4, 4, 4).stream()
            .filter(e -> e.getPersistentDataContainer().has(Keys.HOLOGRAM, org.bukkit.persistence.PersistentDataType.BYTE)).count();
        // 4 bowls + the altar, an item display each (no labels: blocks carry no floating text)
        check("holograms above the bowls and altar", holograms >= 5, holograms + " hologram entities");
    }

    private void placeBroodEgg() {
        broodEgg = altar.getRelative(4, 0, 0);
        DebugWorld.placeSlimefun(broodEgg, ItemKeys.slimefunId("BROOD_EGG"), block -> previous.putIfAbsent(block, block.getBlockData()));
    }

    private void broodEggWorks() {
        check("Brood Egg placed as a Slimefun block", ItemKeys.slimefunId("BROOD_EGG").equals(OcBlocks.checkID(broodEgg)), "not placed");
        check("Brood Egg has a store", OcBlocks.getInventory(broodEgg) != null, "no menu");
        var preset = io.github.amitelia.occultech.platform.OcMenuPreset.getPreset(ItemKeys.slimefunId("BROOD_EGG"));
        check("cargo/Networks can pull 9 slots from the Brood Egg",
            preset != null && preset.getSlotsAccessedByItemTransport(io.github.amitelia.occultech.platform.ItemTransportFlow.WITHDRAW).length == 9,
            "wrong withdraw slots");
        check("cargo/Networks cannot insert into the Brood Egg",
            preset != null && preset.getSlotsAccessedByItemTransport(io.github.amitelia.occultech.platform.ItemTransportFlow.INSERT).length == 0,
            "insert allowed");
        // make it start to crack; its ticker must reset it
        if (broodEgg.getBlockData() instanceof org.bukkit.block.data.Hatchable hatchable) {
            hatchable.setHatch(hatchable.getMaximumHatch());
            broodEgg.setBlockData(hatchable, false);
        }
        if (plugin.skins().blocks().enabled()) {   // a custom block (a note-block state): there's nothing to hatch
            check("Brood Egg is a custom block (it can't hatch)", plugin.skins().blocks().isCustomState(broodEgg),
                broodEgg.getBlockData().getAsString());
        } else {
            io.github.amitelia.occultech.core.Tasks.at(anchor(), () -> check("Brood Egg never hatches (crack reset)",
                broodEgg.getBlockData() instanceof org.bukkit.block.data.Hatchable h && h.getHatch() == 0, "still cracked"), 30L);
        }
    }

    private void lootTables() {
        BossSpec brood = rituals.spec("BROOD_MOTHER").orElseThrow();
        check("Brood Mother can drop a Brood Egg", brood.bonusDrops().containsKey(ItemKeys.slimefunId("BROOD_EGG")), brood.bonusDrops().toString());
        List<String> all = new java.util.ArrayList<>(BOSSES);
        all.addAll(TIER1_BOSSES);
        all.addAll(TIER2_BOSSES);
        all.addAll(TIER3_BOSSES);
        all.add("GALLUS");
        for (String bossId : all) {
            BossSpec spec = rituals.spec(bossId).orElse(null);
            if (spec == null) {
                check(ContentRegistrar.title(bossId) + " is registered", false, "no spec");
                continue;
            }
            check(ContentRegistrar.title(bossId) + " has mob drops and XP", !spec.mobDrops().isEmpty() && spec.xp() > 0, "none");
            check(ContentRegistrar.title(bossId) + " drops a registered item", OcItem.getById(spec.dropId()) != null && spec.drops() > 0,
                spec.dropId() + " x" + spec.drops());
        }
        if (plugin.getServer().getPluginManager().isPluginEnabled("MythicMobs")) {
            boolean extraRolled = false;
            for (int i = 0; i < 100 && !extraRolled; i++) {
                extraRolled = !io.github.amitelia.occultech.integration.mythic.MythicLoot.roll("VOLLEY", plugin.getLogger()).isEmpty();
            }
            check("Mythic Volley extras roll as serializable per-fighter rewards", extraRolled, "100 rolls gave no item");
        }
        // every chance drop in recipes.yml is wired to its boss
        for (var def : plugin.catalog().items()) {
            boolean mainDrop = def.isBossDrop()
                && ItemKeys.slimefunId(def.id()).equals(rituals.spec(def.recipe().boss()).map(BossSpec::dropId).orElse(""));
            if (def.isBossDrop() && !mainDrop) {
                boolean wired = rituals.spec(def.recipe().boss()).map(b -> b.bonusDrops().containsKey(ItemKeys.slimefunId(def.id()))).orElse(false);
                check(def.name() + " can drop from " + ContentRegistrar.title(def.recipe().boss()), wired, "not in its boss's drops");
            }
        }
    }

    private void craftingRitual() {
        RitualRecipe recipe = rituals.recipes().stream().filter(r -> CATALYST.equals(r.outputId())).findFirst().orElse(null);
        check("catalyst ritual recipe exists", recipe != null, "missing");
        if (recipe == null) {
            return;
        }
        fill(recipe);
        check("crafting ritual starts", rituals.begin(null, altar) == RitualService.Outcome.STARTED, "did not start");
        check("offerings consumed at start", bowlsEmpty(), "bowls not empty");
        check("altar locked during ritual", rituals.isLocked(altar.getLocation()), "not locked");
        check("the circle's sigil glows on the floor during the ritual", sigils().contains("ritual_sigil_t0"), String.valueOf(sigils()));
    }

    /** The ritual sigil holograms around the altar (their models). */
    private List<String> sigils() {
        return altar.getWorld().getNearbyEntitiesByType(org.bukkit.entity.ItemDisplay.class, altar.getLocation().add(0.5, 0.1, 0.5), 1.5).stream()
            .map(d -> d.getItemStack().getItemMeta())
            .filter(meta -> meta != null && meta.hasItemModel() && meta.getItemModel().getKey().startsWith("ritual_sigil"))
            .map(meta -> meta.getItemModel().getKey()).toList();
    }

    private void craftingResult() {
        check("ritual produced Sovereign's Catalyst", CATALYST.equals(idIn(RitualAltar.CENTER_SLOT)), String.valueOf(idIn(RitualAltar.CENTER_SLOT)));
        check("altar unlocked afterwards", !rituals.isLocked(altar.getLocation()), "still locked");
        io.github.amitelia.occultech.core.Tasks.at(anchor(), () -> check("the sigil folds away after the ritual", sigils().isEmpty(),
            String.valueOf(sigils())), 15L);
    }

    private void summonRitual() {
        DebugWorld.setAltarCenter(altar, null);
        RitualRecipe recipe = rituals.recipes().stream().filter(r -> "BROOD_MOTHER".equals(r.bossId())).findFirst().orElseThrow();
        fill(recipe);
        snapshotSlimes();
        check("summoning ritual starts with an empty altar", rituals.begin(null, altar) == RitualService.Outcome.STARTED, "did not start");
        check("a channeling summon holds its area (no second fight nearby)", !bosses.canSummon(altar.getLocation().add(60, 0, 0), 10)
            && bosses.canSummon(altar.getLocation().add(400, 0, 0), 10), "area not held");
        check("a summoning shows the circle's sigil (no second pentagram)", sigils().equals(List.of("ritual_sigil_t0")),
            String.valueOf(sigils()));
    }

    private void summonResult() {
        currentFight = bosses.fightAt(altar).orElse(null);
        if (currentFight != null) {
            var guard = new io.github.amitelia.occultech.items.CircleGuard(rituals);
            RitualService.CircleCheck circle = rituals.checkCircle(altar).orElseThrow();
            int[] bowl = circle.pattern().positionsOf(Circles.OFFERING_BOWL, circle.rotation()).get(0);
            check("a circle in use is bound (altar, bowls, the ground under them)", guard.isBound(altar)
                && guard.isBound(altar.getRelative(bowl[0], 0, bowl[1])) && guard.isBound(altar.getRelative(bowl[0], -1, bowl[1])),
                "not bound");
            check("blocks outside the circle stay free", !guard.isBound(altar.getRelative(circle.pattern().radius() + 2, 0, 0)), "bound");
            check("fight entities are safe from ClearLaggEnhanced", currentFight.bosses().stream().allMatch(b -> b.getScoreboardTags()
                .contains(io.github.amitelia.occultech.core.ClearLagGuard.PROTECTED)), "no CLE_PROTECTED tag");
            check("only one fight in an area", !bosses.canSummon(altar.getLocation().add(60, 0, 0), 10), "a second fight could start 60 blocks away");
        }
        check("the sigil stays on the floor, turning, through the boss fight", sigils().contains("ritual_sigil_t0"), String.valueOf(sigils()));
        if (currentFight != null && io.github.amitelia.occultech.boss.FloorDecals.enabled()) {   // Session O4 floor markings
            org.bukkit.Location spot = altar.getLocation().add(4.5, 0, 0.5);
            currentFight.telegraph(spot, 2, 40, org.bukkit.Color.RED, io.github.amitelia.occultech.boss.FloorDecals.Mark.SLAM);
            currentFight.addHazard(spot.clone().add(0, 0, 3), 2, 60, org.bukkit.Color.LIME, io.github.amitelia.occultech.boss.FloorDecals.Zone.ACID, p -> { });
            List<String> marks = altar.getWorld().getNearbyEntitiesByType(org.bukkit.entity.ItemDisplay.class, spot, 6).stream()
                .map(d -> d.getItemStack().getItemMeta()).filter(m -> m != null && m.hasItemModel() && m.getItemModel().getKey().startsWith("floor_"))
                .map(m -> m.getItemModel().getKey()).sorted().toList();
            check("boss attacks mark the floor (a warning ring, fill and symbol; an acid zone)",
                marks.containsAll(List.of("floor_warning_ring", "floor_warning_fill", "floor_mark_slam", "floor_zone_acid")), String.valueOf(marks));
            // from a spot like a player's: looking down, feet in the air - the marking must still lie flat on the floor
            org.bukkit.Location tilted = altar.getLocation().add(-4.5, 0.4, 0.5);
            tilted.setPitch(50F);
            tilted.setYaw(70F);
            currentFight.telegraph(tilted, 1.5, 40, org.bukkit.Color.ORANGE, io.github.amitelia.occultech.boss.FloorDecals.Mark.FLAME);
            io.github.amitelia.occultech.boss.FloorDecals.wedge(currentFight, altar.getLocation().add(0.5, 0, 4.5), new org.bukkit.util.Vector(1, 0, 0), 4, 30, org.bukkit.Color.RED);
            io.github.amitelia.occultech.boss.FloorDecals.lane(currentFight, altar.getLocation().add(0.5, 0, -4.5), new org.bukkit.util.Vector(0, 0, -1), 8, 3, 30, org.bukkit.Color.BLUE);
            io.github.amitelia.occultech.boss.FloorDecals.wave(currentFight, altar.getLocation().add(0.5, 0, 0.5), 1, 4, 30, org.bukkit.Color.AQUA);
            io.github.amitelia.occultech.boss.FloorDecals.splash(currentFight, altar.getLocation().add(-4.5, 0, 4.5), 2, org.bukkit.Color.PURPLE);
            List<org.bukkit.entity.ItemDisplay> flame = altar.getWorld().getNearbyEntitiesByType(org.bukkit.entity.ItemDisplay.class, tilted, 1.5).stream()
                .filter(d -> d.getItemStack().getItemMeta() != null && d.getItemStack().getItemMeta().hasItemModel()
                    && d.getItemStack().getItemMeta().getItemModel().getKey().equals("floor_mark_flame")).toList();
            double floorTop = altar.getWorld().getBlockAt(tilted.getBlockX(), altar.getY() - 1, tilted.getBlockZ()).getBoundingBox().getMaxY();
            check("a floor marking lies flat on the floor even from a tilted spot in the air", flame.size() == 1
                && flame.get(0).getLocation().getPitch() == 0F && flame.get(0).getLocation().getYaw() == 0F
                && Math.abs(flame.get(0).getLocation().getY() - floorTop) < 0.1,
                flame.isEmpty() ? "no marking" : String.format("pitch %.0f yaw %.0f y %.2f (floor %.2f)", flame.get(0).getLocation().getPitch(),
                    flame.get(0).getLocation().getYaw(), flame.get(0).getLocation().getY(), floorTop));
            List<String> shapes = altar.getWorld().getNearbyEntitiesByType(org.bukkit.entity.ItemDisplay.class, altar.getLocation(), 9).stream()
                .map(d -> d.getItemStack().getItemMeta()).filter(m -> m != null && m.hasItemModel()).map(m -> m.getItemModel().getKey()).toList();
            // effects in the air (Session O5): a beam between two points and a bolt from the sky
            io.github.amitelia.occultech.boss.AirEffects.Streak.create(currentFight, "air_beam", altar.getLocation().add(0.5, 3, 0.5),
                altar.getLocation().add(6.5, 1, 0.5), org.bukkit.Color.AQUA, 0.4F);
            io.github.amitelia.occultech.boss.AirEffects.bolt(currentFight, altar.getLocation().add(-6.5, 0, -6.5), org.bukkit.Color.PURPLE);
            List<String> air = altar.getWorld().getNearbyEntitiesByType(org.bukkit.entity.ItemDisplay.class, altar.getLocation(), 12).stream()
                .map(d -> d.getItemStack().getItemMeta()).filter(m -> m != null && m.hasItemModel()).map(m -> m.getItemModel().getKey())
                .filter(k -> k.startsWith("air_")).toList();
            // a hit burst plays from its first frame: the server steps the frame, then it goes (Session O5, phase 2)
            org.bukkit.Location burstAt = altar.getLocation().add(3.5, 2, -3.5);
            io.github.amitelia.occultech.boss.AirEffects.burst(currentFight, burstAt, io.github.amitelia.occultech.boss.AirEffects.Burst.IMPACT,
                org.bukkit.Color.ORANGE, 2F);
            java.util.function.Supplier<List<org.bukkit.entity.ItemDisplay>> bursts = () -> altar.getWorld()
                .getNearbyEntitiesByType(org.bukkit.entity.ItemDisplay.class, burstAt, 1).stream()
                .filter(d -> d.getItemStack().getItemMeta() != null && d.getItemStack().getItemMeta().hasItemModel()
                    && d.getItemStack().getItemMeta().getItemModel().getKey().equals("air_burst_impact")).toList();
            float first = bursts.get().isEmpty() ? -1 : bursts.get().get(0).getItemStack()
                .getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_MODEL_DATA).floats().get(0);
            io.github.amitelia.occultech.core.Tasks.at(anchor(), () -> {
                float later = bursts.get().isEmpty() ? -1 : bursts.get().get(0).getItemStack()
                    .getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_MODEL_DATA).floats().get(0);
                check("a hit burst starts at its first frame and steps through them", first == 0F && later == 2F, first + " then " + later);
            }, 5L);
            io.github.amitelia.occultech.core.Tasks.at(anchor(), () -> check("a hit burst is gone after its last frame", bursts.get().isEmpty(),
                bursts.get().size() + " left"), 14L);
            check("effects in the air appear (a beam, a plasma bolt)", air.contains("air_beam") && air.stream().anyMatch(k -> k.startsWith("air_bolt_")),
                String.valueOf(air));
            check("wedge, lane, wave and splash markings appear", shapes.containsAll(List.of("floor_warning_wedge", "floor_warning_lane",
                "floor_wave", "floor_splash")), String.valueOf(shapes.stream().filter(k -> k.startsWith("floor_")).distinct().toList()));
        }
        check("summoning ritual spawned the Brood Mother", currentFight != null && !currentFight.bosses().isEmpty(), "no fight");
        if (currentFight != null) {
            check("boss is tagged as summoned", currentFight.bosses().stream().allMatch(Keys::isSummoned), "untagged");
            check("second summon on a busy circle is refused", rituals.begin(null, altar) == RitualService.Outcome.BUSY, "not refused");
        }
    }

    /** The stand-in action target for the Mythic component checks (M2), between Volley's spawn and its 3 s check. */
    private org.bukkit.entity.Pig actionTarget;
    private int castsBefore;
    private double maxBeforeReload;

    private void summonDirect(String bossId) {
        snapshotSlimes();
        BossSpec spec = rituals.spec(bossId).orElseThrow();
        currentFight = bosses.summon(bossId, spec, altar, null);
        check(ContentRegistrar.title(bossId) + " spawns", !currentFight.bosses().isEmpty(), "no entities");
        if (currentFight.usesMythicBody()) {
            check(ContentRegistrar.title(bossId) + " has an active Mythic carrier", currentFight.carrierMatchesMode(),
                "Mythic did not register the fight carrier");
            // Mythic applies its mob file during the spawn; Occultech's setup must still win afterwards
            check(ContentRegistrar.title(bossId) + " keeps Occultech's persistence over Mythic's despawn option",
                currentFight.bosses().stream().noneMatch(LivingEntity::getRemoveWhenFarAway), "removed when far away");
            if ("VOLLEY".equals(bossId)) {
                // Mythic reloads mid-fight, then the burst skill draws a target ring under the action target
                // (occultechTelegraph on @trigger, the action's target); the 3 s check counts the cast
                LivingEntity carrier = currentFight.bosses().get(0);
                // a living stand-in (Mythic's targeters skip armour stands, so a marker stand never reached @trigger)
                actionTarget = carrier.getWorld().spawn(carrier.getLocation().add(4, 0, 0), org.bukkit.entity.Pig.class, a -> {
                    a.setAI(false);
                    a.setInvulnerable(true);
                    a.setSilent(true);
                    a.setInvisible(true);
                    a.setPersistent(false);
                });
                maxBeforeReload = carrier.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getBaseValue();
                // console commands run on the global thread (Folia); the action plays after it, on the boss's thread
                BossFight fight = currentFight;
                LivingEntity target = actionTarget;
                io.github.amitelia.occultech.core.Tasks.global(() -> {
                    plugin.getServer().dispatchCommand(plugin.getServer().getConsoleSender(), "mythicmobs reload");
                    io.github.amitelia.occultech.core.Tasks.on(carrier, () -> {
                        castsBefore = io.github.amitelia.occultech.integration.mythic.OccultechTelegraph.casts();
                        fight.playAction(carrier, "BURST_PREPARE", target);
                    });
                });
            }
        }
    }

    private void checkFightRunning(String bossId) {
        if ("VOLLEY".equals(bossId) && currentFight.usesMythicBody() && actionTarget != null) {
            LivingEntity carrier = currentFight.bosses().get(0);
            check("after /mm reload the fight keeps its Mythic carrier", currentFight.carrierMatchesMode(), "carrier lost");
            check("after /mm reload Occultech's carrier rules are back", !carrier.getRemoveWhenFarAway()
                && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getBaseValue() - maxBeforeReload) < 1e-6,
                "removed when far away " + carrier.getRemoveWhenFarAway() + ", max health "
                    + carrier.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getBaseValue() + " (was " + maxBeforeReload + ")");
            // occultechTelegraph on the action target (@trigger), after the reload
            check("after /mm reload a Mythic skill draws a telegraph under the action target",
                io.github.amitelia.occultech.integration.mythic.OccultechTelegraph.casts() > castsBefore, "the mechanic never ran");
            actionTarget.remove();
            actionTarget = null;
        }
        if ("VOLLEY".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_volley")) {
            LivingEntity carrier = currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
            check("Volley has one BetterModel tracker", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.attached(carrier, "occultech_volley"),
                carrier == null ? "no carrier" : io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier));
            if (io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_volley_ward")) {
                // Volley raises his first wards after 15 s, so spawn one the way he does and check the model draws it
                BossFight.FightObject ward = currentFight.spawnObject(altar.getLocation().add(3.5, 1, 0.5), "occultech_volley_ward",
                    org.bukkit.Material.AMETHYST_CLUSTER, 1.4F, 1.4F, 2.0F, 4, () -> { });
                check("Volley's wards are drawn by the ward model", ward.hasProp(), "vanilla look");
                // spawned level with the altar's top, a block above the floor: it must drop to stand on the floor
                check("a ward stands on the ground", ward.location().clone().subtract(0, 0.6, 0).getBlock().getType().isSolid(),
                    "floating at y " + ward.location().getY());
                ward.remove();
            }
            check("Volley's model has its hitbox", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_volley"), "no hitbox entity");
        }
        if ("BROOD_MOTHER".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_brood_mother")) {
            LivingEntity carrier = currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
            check("the Brood Mother has one BetterModel tracker", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.attached(carrier, "occultech_brood_mother"),
                carrier == null ? "no carrier" : io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier));
            check("the Brood Mother's model has its hitbox", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_brood_mother"),
                "no hitbox entity");
            check("the Brood Mother's Mythic carrier stays unscaled under the model", carrier != null
                && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001,
                carrier == null ? "no carrier" : "scale " + carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue());
            if (io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_brood_egg")) {
                // she lays her first sacs at once; spawn one the way she does and check the model draws it
                BossFight.FightObject sac = currentFight.spawnObject(altar.getLocation().add(3.5, 1, 0.5), "occultech_brood_egg",
                    org.bukkit.Material.SNIFFER_EGG, 1.3F, 1.5F, 1.6F, 3, () -> { });
                check("the Brood Mother's egg sacs are drawn by the egg model", sac.hasProp(), "vanilla look");
                check("an egg sac stands on the ground", sac.location().clone().subtract(0, 0.6, 0).getBlock().getType().isSolid(),
                    "floating at y " + sac.location().getY());
                sac.remove();
            }
        }
        if ("THE_UNBOUND".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_the_unbound")) {
            LivingEntity carrier = currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
            check("The Unbound has one BetterModel tracker", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.attached(carrier, "occultech_the_unbound"),
                carrier == null ? "no carrier" : io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier));
            check("The Unbound's model has its hitbox", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_the_unbound"),
                "no hitbox entity");
            check("The Unbound's Mythic carrier stays unscaled and holds nothing under the model", carrier != null
                && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001
                && carrier.getEquipment() != null && carrier.getEquipment().getItemInMainHand().getType().isAir(),
                carrier == null ? "no carrier" : "scale " + carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue()
                    + ", holding " + carrier.getEquipment().getItemInMainHand().getType());
        }
        if ("MIRE_MONARCH".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_mire_monarch")) {
            LivingEntity carrier = currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
            check("The Elder of Ash has one BetterModel tracker", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.attached(carrier, "occultech_mire_monarch"),
                carrier == null ? "no carrier" : io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier));
            check("The Elder of Ash's model has its hitbox", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_mire_monarch"),
                "no hitbox entity");
            check("The Elder of Ash's carrier is an unscaled magma cube under the model", carrier instanceof org.bukkit.entity.MagmaCube
                && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001,
                carrier == null ? "no carrier" : carrier.getType() + ", scale " + carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue());
        }
        if ("NIGHT_MATRIARCH".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_night_matriarch")) {
            LivingEntity carrier = currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
            check("The Night Matriarch has one BetterModel tracker", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.attached(carrier, "occultech_night_matriarch"),
                carrier == null ? "no carrier" : io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier));
            check("The Night Matriarch's model has its hitbox", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_night_matriarch"),
                "no hitbox entity");
            check("The Night Matriarch's Mythic carrier stays unscaled under the model", carrier != null
                && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001,
                carrier == null ? "no carrier" : "scale " + carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue());
        }
        if ("MASQUERADE".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_masquerade")) {
            LivingEntity carrier = currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
            check("The Masquerade has one BetterModel tracker", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.attached(carrier, "occultech_masquerade"),
                carrier == null ? "no carrier" : io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier));
            check("The Masquerade's model has its hitbox", carrier != null
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_masquerade"),
                "no hitbox entity");
            check("The Masquerade's Mythic carrier stays unscaled and holds nothing under the model", carrier != null
                && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001
                && carrier.getEquipment() != null && carrier.getEquipment().getItemInMainHand().getType().isAir(),
                carrier == null ? "no carrier" : "scale " + carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue()
                    + ", holding " + carrier.getEquipment().getItemInMainHand().getType());
            check("The Jack-in-the-Box model is loaded",
                io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_masquerade_jack"), "missing");
        }
        if ("ARCHEVOKER".equals(bossId) && !currentFight.bosses().isEmpty()) {
            LivingEntity carrier = currentFight.bosses().get(0);
            java.util.List<org.bukkit.entity.Vex> hands = carrier.getWorld()
                .getNearbyEntitiesByType(org.bukkit.entity.Vex.class, carrier.getLocation(), 16).stream()
                .filter(io.github.amitelia.occultech.core.Keys::isSummoned).toList();
            check("The Archevoker raises his two casting hands", hands.size() == 2, hands.size() + " hands");
            check("The Archevoker's carrier has no mind of its own (no vexes, no fangs of its own)",
                carrier instanceof org.bukkit.entity.Mob mob && org.bukkit.Bukkit.getMobGoals().getAllGoals(mob).isEmpty(),
                carrier instanceof org.bukkit.entity.Mob mob ? org.bukkit.Bukkit.getMobGoals().getAllGoals(mob).size() + " goals" : "not a mob");
            if (currentFight.usesMythicBody() && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_archevoker")) {
                check("The Archevoker has one BetterModel tracker",
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.attached(carrier, "occultech_archevoker"),
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier));
                check("The Archevoker's model has its hitbox",
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_archevoker"),
                    "no hitbox entity");
                check("The Archevoker's carrier is an unscaled evoker under the model", carrier instanceof org.bukkit.entity.Evoker
                    && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001,
                    carrier.getType() + ", scale " + carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue());
                java.util.Set<String> worn = new java.util.HashSet<>();
                for (org.bukkit.entity.Vex hand : hands) {
                    for (String glow : List.of("cyan", "purple")) {
                        String model = "occultech_archevoker_hand_" + glow;
                        if (io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.attached(hand, model)
                            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(hand, model)) {
                            worn.add(glow);
                        }
                    }
                }
                check("Each casting hand wears its own model with its hitbox (cyan, purple)", worn.size() == 2, String.valueOf(worn));
            }
        }
        if ("ABYSSAL_WARDEN".equals(bossId) && !currentFight.bosses().isEmpty()) {
            LivingEntity carrier = currentFight.bosses().get(0);
            check("The Abyssal Warden's carrier has no mind of its own (no laser, no flopping)",
                carrier instanceof org.bukkit.entity.Mob mob && org.bukkit.Bukkit.getMobGoals().getAllGoals(mob).isEmpty(),
                carrier instanceof org.bukkit.entity.Mob mob ? org.bukkit.Bukkit.getMobGoals().getAllGoals(mob).size() + " goals" : "not a mob");
            if (currentFight.usesMythicBody() && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_abyssal_warden")) {
                check("The Abyssal Warden has one BetterModel tracker",
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.attached(carrier, "occultech_abyssal_warden"),
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier));
                check("The Abyssal Warden's model has its hitbox",
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_abyssal_warden"),
                    "no hitbox entity");
                check("The Abyssal Warden's carrier is an unscaled, invisible guardian under the model",
                    carrier instanceof org.bukkit.entity.Guardian && carrier.isInvisible()
                        && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001,
                    carrier.getType() + ", scale " + carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue()
                        + ", invisible " + carrier.isInvisible());
            }
        }
        if ("TEMPEST".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_tempest")) {
            LivingEntity carrier = currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
            if (carrier != null) {
                check("Tempest wears the Shattered Seal once, with its hitbox",
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.count(carrier, "occultech_tempest") == 1
                        && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_tempest"),
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier).toString());
                // a breeze would still draw its wind and eyes under the model: its layers ignore invisibility
                check("Tempest's carrier is an unscaled, invisible blaze, never a breeze",
                    carrier instanceof org.bukkit.entity.Blaze && carrier.isInvisible()
                        && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001,
                    carrier.getType() + ", invisible " + carrier.isInvisible());
            }
        }
        if ("DROWNED_ELDER".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_drowned_elder")) {
            LivingEntity carrier = currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
            if (carrier != null) {
                long hitboxes = io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hitboxCount(carrier, "occultech_drowned_elder");
                // the long body carries four hitboxes: the head and three that follow the swimming body
                check("Drowned Elder wears the Abyssal Serpent once, with its four hitboxes",
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.count(carrier, "occultech_drowned_elder") == 1
                        && hitboxes == 4,
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier) + ", hitboxes " + hitboxes);
                check("Drowned Elder's carrier is an unscaled, invisible elder guardian",
                    carrier instanceof org.bukkit.entity.ElderGuardian && carrier.isInvisible()
                        && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001,
                    carrier.getType() + ", invisible " + carrier.isInvisible());
            }
        }
        if ("HOLLOW_WARLORD".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_hollow_warlord")) {
            LivingEntity carrier = currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
            if (carrier != null) {
                check("Hollow Warlord wears the Headsman once, with its hitbox",
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.count(carrier, "occultech_hollow_warlord") == 1
                        && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_hollow_warlord"),
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier).toString());
                // the model draws his plate and sword: the carrier must wear and hold nothing, or it shows through
                org.bukkit.inventory.EntityEquipment gear = carrier.getEquipment();
                boolean bare = gear != null && gear.getItemInMainHand().getType().isAir()
                    && java.util.Arrays.stream(gear.getArmorContents()).allMatch(i -> i == null || i.getType().isAir());
                check("Hollow Warlord's carrier is an unscaled, invisible wither skeleton holding and wearing nothing",
                    carrier instanceof org.bukkit.entity.WitherSkeleton && carrier.isInvisible() && bare
                        && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001,
                    carrier.getType() + ", invisible " + carrier.isInvisible() + ", bare " + bare);
            }
        }
        if ("CORRUPTED_COLOSSUS".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_corrupted_colossus")) {
            LivingEntity carrier = currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
            if (carrier != null) {
                check("Corrupted Colossus wears the Wired Brute once, with its hitbox",
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.count(carrier, "occultech_corrupted_colossus") == 1
                        && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_corrupted_colossus"),
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier).toString());
                // an invisible iron golem draws nothing (the 26.2 client skips its cracks when invisible)
                check("Corrupted Colossus's carrier is an unscaled, invisible iron golem",
                    carrier instanceof org.bukkit.entity.IronGolem && carrier.isInvisible()
                        && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001,
                    carrier.getType() + ", invisible " + carrier.isInvisible());
            }
        }
        if ("DOPPELGANGER".equals(bossId) && currentFight.behavior() instanceof io.github.amitelia.occultech.boss.tier3.Doppelganger doppel
            && !currentFight.bosses().isEmpty()) {
            LivingEntity carrier = currentFight.bosses().get(0);
            // it floats down on its strings for 5 s and can't be hurt until its skin has developed
            check("the Doppelganger can't be hurt while it descends",
                doppel.descending() && doppel.modifyIncomingDamage(carrier, 10) == 0, "descending " + doppel.descending());
            if (plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
                && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_doppelganger")) {
                check("the Doppelganger wears its model once, with its hitbox",
                    doppel.modelled() && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.count(carrier, "occultech_doppelganger") == 1
                        && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_doppelganger"),
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier).toString());
                // the model draws the copied gear: the carrier must wear and hold nothing, or it shows through
                org.bukkit.inventory.EntityEquipment gear = carrier.getEquipment();
                boolean bare = gear != null && gear.getItemInMainHand().getType().isAir()
                    && java.util.Arrays.stream(gear.getArmorContents()).allMatch(i -> i == null || i.getType().isAir());
                check("the Doppelganger's carrier is an invisible Mannequin wearing nothing",
                    carrier instanceof org.bukkit.entity.Mannequin && carrier.isInvisible() && bare,
                    carrier.getType() + ", invisible " + carrier.isInvisible() + ", bare " + bare);
            }
        }
        if ("HEARTWOOD_HORROR".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_heartwood_horror")) {
            LivingEntity carrier = currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
            if (carrier != null) {
                check("Heartwood Horror wears the Crutch once, with its hitbox",
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.count(carrier, "occultech_heartwood_horror") == 1
                        && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(carrier, "occultech_heartwood_horror"),
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.trackerNames(carrier).toString());
                // an invisible creaking draws nothing (its eyes included): the model is all that shows
                check("Heartwood Horror's carrier is an unscaled, invisible creaking",
                    carrier instanceof org.bukkit.entity.Creaking && carrier.isInvisible()
                        && Math.abs(carrier.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001,
                    carrier.getType() + ", invisible " + carrier.isInvisible());
            }
        }
        if ("BLAZE_CHOIR".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_blaze_choir_soprano")) {
            // three singers, three instruments: each carrier wears its own singer's model, once, unscaled
            java.util.Set<String> worn = new java.util.HashSet<>();
            boolean each = currentFight.bosses().size() == 3;
            for (LivingEntity singer : currentFight.bosses()) {
                int models = 0;
                for (String voice : List.of("soprano", "alto", "bass")) {
                    long n = io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.count(singer, "occultech_blaze_choir_" + voice);
                    if (n > 0) {
                        models += (int) n;
                        worn.add(voice);
                    }
                }
                each &= models == 1 && Math.abs(singer.getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue() - 1.0) < 0.001;
            }
            check("each Blaze Choir singer wears one instrument's model, unscaled", each,
                currentFight.bosses().stream().map(io.github.amitelia.occultech.integration.mythic.BetterModelVisuals::trackerNames).toList().toString());
            check("the choir's three singers are three different models", worn.size() == 3, "worn " + worn);
        }
        if ("WITCH_COVEN".equals(bossId) && currentFight.usesMythicBody()
            && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
            && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_witch_coven_cauldron")) {
            // three sisters, three bodies: each carrier wears its own sister's model, once, with its hitbox
            java.util.Set<String> worn = new java.util.HashSet<>();
            boolean each = currentFight.bosses().size() == 3;
            for (LivingEntity witch : currentFight.bosses()) {
                int models = 0;
                for (String sister : List.of("cauldron", "bottles", "pot")) {
                    String model = "occultech_witch_coven_" + sister;
                    long n = io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.count(witch, model);
                    if (n > 0) {
                        models += (int) n;
                        worn.add(sister);
                        each &= io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.hasHitbox(witch, model);
                    }
                }
                each &= models == 1;
            }
            check("each coven witch wears one sister's model, with its hitbox", each,
                currentFight.bosses().stream().map(io.github.amitelia.occultech.integration.mythic.BetterModelVisuals::trackerNames).toList().toString());
            check("the coven's three sisters are three different models", worn.size() == 3, "worn " + worn);
        }
        check(ContentRegistrar.title(bossId) + " is not scaled up for a solo summon", Math.abs(currentFight.healthMultiplier() - 1.0) < 0.001,
            "multiplier " + currentFight.healthMultiplier());
        check(ContentRegistrar.title(bossId) + " runs 3s without errors", !currentFight.isOver(),
            "ended early: " + currentFight.result());
        String aura = switch (bossId) {   // Session O5 phase 3: the aura showing its state
            case "BLAZE_CHOIR" -> "aura_flame";
            case "HOLLOW_WARLORD" -> "aura_soul_halo";
            case "HEARTWOOD_HORROR" -> "aura_roots";
            default -> null;
        };
        if (aura != null && io.github.amitelia.occultech.boss.AirEffects.enabled()) {
            org.bukkit.Location near = currentFight.bosses().isEmpty() ? altar.getLocation() : currentFight.bosses().get(0).getLocation();
            List<String> shown = near.getWorld().getNearbyEntitiesByType(org.bukkit.entity.ItemDisplay.class, near, 12).stream()
                .map(d -> d.getItemStack().getItemMeta() == null || !d.getItemStack().getItemMeta().hasItemModel() ? "?" + d.getItemStack().getType()
                    : d.getItemStack().getItemMeta().getItemModel().getKey()).toList();
            check(ContentRegistrar.title(bossId) + " wears its aura (" + aura + ")", shown.contains(aura), String.valueOf(shown));
        }
    }

    private void killAllButOneSinger() {
        if (currentFight != null) {
            List<LivingEntity> singers = List.copyOf(currentFight.bosses());
            for (int i = 1; i < singers.size(); i++) {
                singers.get(i).setHealth(0);
            }
        }
    }

    private void lastSingerBare() {
        LivingEntity last = currentFight == null || currentFight.bosses().isEmpty() ? null : currentFight.bosses().get(0);
        check("the Blaze Choir's last singer is never shielded", last != null && currentFight.bosses().size() == 1 && !last.isGlowing(),
            last == null ? "no singer" : currentFight.bosses().size() + " singers, glowing " + last.isGlowing());
    }

    /**
     * Test fighters (never online, so their shares are kept on disk): one hitting the boss, one only fighting the adds,
     * one who barely scratched it (under 5% of 3 fighters' total: no share), one who only stood there (no share).
     */
    private final java.util.UUID bossFighter = java.util.UUID.randomUUID();
    private final java.util.UUID addFighter = java.util.UUID.randomUUID();
    private final java.util.UUID scratcher = java.util.UUID.randomUUID();
    private final java.util.UUID idler = java.util.UUID.randomUUID();

    private void killCurrentFight() {
        creditTestFighters();
        if (currentFight != null) {
            // copy: each death removes the boss from the fight's live list
            for (LivingEntity boss : List.copyOf(currentFight.bosses())) {
                boss.setHealth(0);
            }
        }
    }

    /** The test's fighters' contributions, as if they had fought (rewards are checked after the win). */
    private void creditTestFighters() {
        if (currentFight != null && !currentFight.isOver()) {
            currentFight.creditForTest(bossFighter, 1000, 0);
            currentFight.creditForTest(addFighter, 0, 150);
            currentFight.creditForTest(scratcher, 20, 0);
            currentFight.creditForTest(idler, 0, 0);
        }
    }

    private void checkFightEndedCleanly(String name) {
        if (currentFight == null) {
            check(name + " fight existed", false, "no fight");
            return;
        }
        check(name + " ends in victory", currentFight.isOver() && currentFight.result() == BossFight.Result.VICTORY,
            String.valueOf(currentFight.result()));
        checkShares(name, currentFight.spec());
        List<Entity> left = nearby().stream().filter(Keys::isSummoned).toList();
        check(name + " leaves no summoned entities", left.isEmpty(),
            left.size() + " left: " + left.stream().map(e -> e.getType() + (e.isDead() ? " (dead)" : "")).toList());
        List<Item> dropped = nearby().stream().filter(e -> e instanceof Item).map(e -> (Item) e).toList();
        check(name + " drops no vanilla loot", dropped.isEmpty(), dropped.size() + " items on the ground: "
            + dropped.stream().map(i -> i.getItemStack().getType() + "x" + i.getItemStack().getAmount() + " " + i.getTicksLived() + "t old at "
                + i.getLocation().getBlockX() + " " + i.getLocation().getBlockY() + " " + i.getLocation().getBlockZ()).distinct().limit(6).toList());
        // superflat worlds spawn wild slimes, so only count slimes that appeared during the fight
        long slimes = nearby().stream().filter(e -> e instanceof org.bukkit.entity.AbstractCubeMob && !slimesBefore.contains(e.getUniqueId())
            && !Keys.isSummoned(e)).count();                  // slimes and magma cubes (the Elder of Ash's spawn)
        check(name + " leaves no split slimes", slimes == 0, slimes + " new slimes");
        nearby().stream().filter(e -> e instanceof Item).forEach(Entity::remove);
        currentFight = null;
    }

    /** Both real contributors hold the boss's full reward; the scratcher and the idler hold nothing. */
    private void checkShares(String name, BossSpec spec) {
        for (java.util.UUID fighter : List.of(bossFighter, addFighter)) {
            List<String> share = bosses.pendingFor(fighter);
            List<String> missing = new java.util.ArrayList<>();
            boolean drop = share.stream().anyMatch(r -> r.startsWith("sf:" + spec.dropId() + ":")
                && Integer.parseInt(r.substring(r.lastIndexOf(':') + 1)) >= spec.drops());
            if (!drop) {
                missing.add(spec.dropId() + " x" + spec.drops());
            }
            spec.bonusDrops().forEach((id, chance) -> {
                if (chance >= 1 && !share.contains("sf:" + id + ":1")) {
                    missing.add(id);
                }
            });
            spec.mobDrops().forEach((material, range) -> {
                if (range[0] > 0 && share.stream().noneMatch(r -> r.startsWith("mc:" + material + ":"))) {
                    missing.add(material);
                }
            });
            if (spec.xp() > 0 && !share.contains("xp:" + spec.xp())) {
                missing.add("xp " + spec.xp());
            }
            if (!share.contains("win:" + spec.id())) {
                missing.add("the win");
            }
            check(name + ": the " + (fighter == bossFighter ? "boss fighter" : "add fighter") + " gets the full reward", missing.isEmpty(),
                "missing " + missing + " in " + share);
        }
        check(name + ": no share without a real contribution (a scratch, or only standing there)",
            bosses.pendingFor(scratcher).isEmpty() && bosses.pendingFor(idler).isEmpty(),
            bosses.pendingFor(scratcher) + " / " + bosses.pendingFor(idler));
        for (java.util.UUID fighter : List.of(bossFighter, addFighter, scratcher, idler)) {
            bosses.discardPending(fighter);
        }
    }

    private void lootKeptForAbsent() {
        check("a circle is free once its fight ends", !new io.github.amitelia.occultech.items.CircleGuard(rituals).isBound(altar), "still bound");
        java.util.UUID absent = java.util.UUID.randomUUID();
        bosses.reward(absent, "Test Boss", List.of("sf:" + ItemKeys.slimefunId("GRAVE_SALT") + ":2", "xp:5", "win:BROOD_MOTHER"));
        List<String> kept = bosses.pendingFor(absent);
        check("an absent fighter's reward is kept for their return", kept.contains("xp:5") && kept.size() == 4, String.valueOf(kept));
        bosses.discardPending(absent);
        if (plugin.getServer().getPluginManager().isPluginEnabled("MythicMobs")) {
            // M4: a Mythic drop-table extra rolled for a fighter who is offline at the victory
            List<String> extra = List.of();
            for (int i = 0; i < 200 && extra.isEmpty(); i++) {
                extra = io.github.amitelia.occultech.integration.mythic.MythicLoot.roll("VOLLEY", plugin.getLogger());
            }
            if (extra.isEmpty()) {
                check("a Mythic extra rolls for the offline test", false, "200 rolls gave nothing");
            } else {
                java.util.UUID offline = java.util.UUID.randomUUID();
                bosses.reward(offline, "Volley", extra);
                List<String> onDisk = bosses.pendingOnDisk(offline);
                String stored = onDisk.stream().filter(r -> r.startsWith("item:")).findFirst().orElse(null);
                org.bukkit.inventory.ItemStack rolled = org.bukkit.inventory.ItemStack.deserializeBytes(
                    java.util.Base64.getDecoder().decode(extra.get(0).substring(5)));
                org.bukkit.inventory.ItemStack back = stored == null ? null : org.bukkit.inventory.ItemStack.deserializeBytes(
                    java.util.Base64.getDecoder().decode(stored.substring(5)));
                check("an offline fighter's Mythic extra is kept on disk as the same item", back != null && back.equals(rolled),
                    String.valueOf(onDisk));
                bosses.discardPending(offline);
            }
        }
    }

    private void refundOnInterruption() {
        DebugWorld.setAltarCenter(altar, null);
        BossSpec spec = rituals.spec("MIRE_MONARCH").orElseThrow();
        BossFight fight = bosses.summon("MIRE_MONARCH", spec, altar, DebugWorld.item(CATALYST, 1));
        check("active-fight marker saved on the altar", OcBlocks.getLocationInfo(altar.getLocation(), ACTIVE_KEY) != null, "no marker");
        bosses.abort(fight, BossFight.Result.UNLOADED);
        check("interrupted gate fight refunds the catalyst", CATALYST.equals(idIn(RitualAltar.CENTER_SLOT)), String.valueOf(idIn(RitualAltar.CENTER_SLOT)));
        check("marker cleared after the fight", OcBlocks.getLocationInfo(altar.getLocation(), ACTIVE_KEY) == null, "marker left");
    }

    // ------------------------------------------------------------------ Session P2: leaving and giving up

    /** The stand-in catalyst of the P2 fights: no other test uses it, so any refund of it would show. */
    private static final String MARKER = ItemKeys.slimefunId("BANISHING_SALT");
    private BossFight awayFight;
    private double awayHealth;
    private int awayElapsed;

    private void awayStart() {
        check("Banishing Salt is registered", OcItem.getById(ItemKeys.slimefunId("BANISHING_SALT")) != null, "missing");
        DebugWorld.setAltarCenter(altar, null);
        bosses.setAwayRules(true);
        bosses.setAwaySeconds(6);
        awayFight = bosses.summon("BROOD_MOTHER", rituals.spec("BROOD_MOTHER").orElseThrow(), altar, DebugWorld.item(MARKER, 1));
        LivingEntity boss = awayFight.bosses().get(0);
        awayFight.setBossHealth(boss, boss.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue() / 2);
        awayHealth = boss.getHealth();
        awayElapsed = awayFight.elapsed();
    }

    private void awayRecovering() {
        LivingEntity boss = awayFight.bosses().isEmpty() ? null : awayFight.bosses().get(0);
        check("with everyone gone the fight pauses (its clock stops)", awayFight.elapsed() == awayElapsed && awayFight.awayTicksLeft() >= 0,
            awayElapsed + " -> " + awayFight.elapsed() + ", left " + awayFight.awayTicksLeft());
        check("a boss everyone walked away from recovers", boss != null && boss.getHealth() > awayHealth,
            awayHealth + " -> " + (boss == null ? "gone" : boss.getHealth()));
    }

    private void awayEnded() {
        check("the away timer ends the fight (abandoned)", awayFight.isOver() && awayFight.result() == BossFight.Result.ABANDONED,
            String.valueOf(awayFight.result()));
        check("an abandoned fight's catalyst is lost", !refunded(), "refunded");
        if (!awayFight.isOver()) {
            bosses.abort(awayFight);   // don't let a failed check leak its boss into the rest of the test
        }
        bosses.setAwaySeconds(180);
        bosses.setAwayRules(false);
    }

    /** Whether the marker catalyst came back: in the altar, or dropped by it. */
    private boolean refunded() {
        boolean dropped = altar.getWorld().getNearbyEntities(altar.getLocation().add(0.5, 1, 0.5), 3, 3, 3, e -> e instanceof Item item
            && OcItem.getByItem(item.getItemStack()) != null && MARKER.equals(OcItem.getByItem(item.getItemStack()).getId())).size() > 0;
        return dropped || MARKER.equals(idIn(RitualAltar.CENTER_SLOT));
    }

    private void banishEnds() {
        DebugWorld.setAltarCenter(altar, null);
        BossFight fight = bosses.summon("BROOD_MOTHER", rituals.spec("BROOD_MOTHER").orElseThrow(), altar, DebugWorld.item(MARKER, 1));
        check("Banishing Salt finds the fight nearby", bosses.nearestFight(altar.getLocation().add(40, 0, 0), 48) == fight
            && bosses.nearestFight(altar.getLocation().add(200, 0, 0), 48) == null, "not found / found too far");
        fight.banish(null);
        check("banishing ends the fight", fight.isOver() && fight.result() == BossFight.Result.BANISHED, String.valueOf(fight.result()));
        check("a banished fight's catalyst is lost", !refunded(), "refunded");
        List<Entity> left = nearby().stream().filter(Keys::isSummoned).toList();
        check("banishing leaves no summoned entities", left.isEmpty(), left.size() + " left");
    }

    // ------------------------------------------------------------------ Session P3: restarts and crashes

    private BossFight savedFight;
    private int savedElapsed;

    private String savedBoss;
    private List<java.util.UUID> savedCarriers = List.of();

    private void saveStart(String bossId) {
        DebugWorld.setAltarCenter(altar, null);
        savedBoss = bossId;
        savedFight = bosses.summon(bossId, rituals.spec(bossId).orElseThrow(), altar, DebugWorld.item(MARKER, 1));
        savedCarriers = savedFight.bosses().stream().map(Entity::getUniqueId).toList();
        LivingEntity boss = savedFight.bosses().get(0);
        savedFight.setBossHealth(boss, boss.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue() * 0.4);
    }

    private void fightSaved() {
        String state = OcBlocks.getLocationInfo(altar.getLocation(), "occultech_fight_state");
        check("a running fight saves itself every few seconds", state != null && state.contains(savedBoss), String.valueOf(state));
        savedElapsed = savedFight.elapsed();
        bosses.abort(savedFight, BossFight.Result.SHUTDOWN);   // a server stop
        check("a server stop keeps the fight (no refund)", !refunded()
            && OcBlocks.getLocationInfo(altar.getLocation(), "occultech_fight_state") != null, "refunded or state lost");
        rituals.recoverAltar(altar);   // the altar loads again
    }

    private void fightResumed() {
        BossFight back = bosses.fightAt(altar).orElse(null);
        check("the fight resumes when its altar loads", back != null && back != savedFight, "no fight");
        if (back != null) {
            check("the resumed boss keeps its health", Math.abs(back.healthFraction() - 0.4) < 0.05, String.valueOf(back.healthFraction()));
            check("the resumed fight keeps its clock", back.elapsed() >= savedElapsed, savedElapsed + " -> " + back.elapsed());
            if (back.usesMythicBody()) {
                String title = ContentRegistrar.title(savedBoss);
                long bodies = nearby().stream().filter(e -> e instanceof LivingEntity && Keys.isSummoned(e)).count();
                check(title + " resumes with one Mythic carrier", back.bosses().size() == 1 && bodies == 1 && back.carrierMatchesMode(),
                    back.bosses().size() + " bosses, " + bodies + " summoned bodies near the altar, carrier matches mode "
                        + back.carrierMatchesMode());
                // Mythic forgets removed mobs on its own schedule (a little later on Folia): checked a few seconds on
                List<java.util.UUID> old = savedCarriers;
                io.github.amitelia.occultech.core.Tasks.at(anchor(), () -> check(title + "'s old carriers leave Mythic",
                    old.stream().noneMatch(io.github.amitelia.occultech.integration.mythic.MythicBody::isActive), "still active"), 100L);
                if ("VOLLEY".equals(savedBoss) && plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")
                    && io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_volley")) {
                    check(title + " resumes with one model", back.bosses().stream().allMatch(e ->
                        io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.count(e, "occultech_volley") == 1),
                        back.bosses().stream().map(io.github.amitelia.occultech.integration.mythic.BetterModelVisuals::trackerNames).toList().toString());
                }
            }
            bosses.abort(back);
            check("a fight over for good clears its saved state",
                OcBlocks.getLocationInfo(altar.getLocation(), "occultech_fight_state") == null, "state left");
        }
        check("resuming never refunds the catalyst", !refunded(), "refunded");
    }

    private void ritualCrash() {
        RitualRecipe recipe = rituals.recipes().stream().filter(r -> CATALYST.equals(r.outputId())).findFirst().orElseThrow();
        fill(recipe);
        int offered = bowlTotal();
        RitualService.Outcome began = rituals.begin(null, altar);
        check("a ritual for the crash test starts", began == RitualService.Outcome.STARTED && bowlsEmpty(), began + ", bowls "
            + (bowlsEmpty() ? "empty" : "not empty") + ", altar menu " + (OcBlocks.getInventory(altar) == null ? "missing" : "there")
            + ", center " + idIn(RitualAltar.CENTER_SLOT) + " (want " + recipe.center() + "), bowls " + bowlIds() + " (want " + recipe.offerings() + ")");
        rituals.crashSessionsForTest();   // the server dies mid-ritual
        rituals.recoverAltar(altar);      // ...and the altar loads again
        check("a crash mid-ritual gives every offering back", bowlTotal() == offered, offered + " offered, " + bowlTotal() + " back");
        check("a crash mid-ritual gives the center item back", recipe.center() == null || idIn(RitualAltar.CENTER_SLOT) != null
            || altarHolds(recipe.center()), "center item lost");
        rituals.recoverAltar(altar);      // a second load returns nothing more
        check("crash returns happen only once", bowlTotal() == offered, bowlTotal() + " after a second load");
    }

    private List<String> bowlIds() {
        List<String> ids = new java.util.ArrayList<>();
        RitualService.CircleCheck check = rituals.checkCircle(altar).orElseThrow();
        for (int[] offset : check.pattern().positionsOf(Circles.OFFERING_BOWL, check.rotation())) {
            OcMenu menu = OcBlocks.getInventory(altar.getRelative(offset[0], 0, offset[1]));
            ItemStack item = menu == null ? null : menu.getItemInSlot(OfferingBowl.SLOT);
            if (menu == null) {
                ids.add("no menu");
            } else if (item != null && !item.getType().isAir()) {
                String sf = io.github.amitelia.occultech.platform.ItemIds.of(item);
                ids.add((sf != null ? sf : item.getType().name()) + " x" + item.getAmount());
            }
        }
        return ids;
    }

    private boolean altarHolds(String key) {
        OcMenu menu = OcBlocks.getInventory(altar);
        ItemStack item = menu == null ? null : menu.getItemInSlot(RitualAltar.CENTER_SLOT);
        return item != null && !item.getType().isAir();
    }

    private int bowlTotal() {
        int total = 0;
        RitualService.CircleCheck check = rituals.checkCircle(altar).orElseThrow();
        for (int[] offset : check.pattern().positionsOf(Circles.OFFERING_BOWL, check.rotation())) {
            OcMenu menu = OcBlocks.getInventory(altar.getRelative(offset[0], 0, offset[1]));
            ItemStack item = menu == null ? null : menu.getItemInSlot(OfferingBowl.SLOT);
            total += item == null || item.getType().isAir() ? 0 : item.getAmount();
        }
        return total;
    }

    private void crashRecovery() {
        DebugWorld.setAltarCenter(altar, null);
        // simulate a crash: the marker survived but the fight is gone
        OcBlocks.addBlockInfo(altar, ACTIVE_KEY, CATALYST);
        plugin.rituals().recoverAltar(altar);
        long dropped = altar.getWorld().getNearbyEntities(altar.getLocation().add(0.5, 1, 0.5), 2, 2, 2, e -> e instanceof Item).size();
        check("crash recovery returns the catalyst", CATALYST.equals(idIn(RitualAltar.CENTER_SLOT)), idIn(RitualAltar.CENTER_SLOT)
            + " (menu " + (OcBlocks.getInventory(altar) == null ? "missing" : "there") + ", " + dropped + " dropped, fight here: "
            + bosses.fightAt(altar).isPresent() + ")");
        check("crash marker cleared", OcBlocks.getLocationInfo(altar.getLocation(), ACTIVE_KEY) == null, "marker left");
    }

    // ------------------------------------------------------------------ tier 1 steps

    private void buildUpgradeCircle() {
        World world = Bukkit.getWorlds().get(0);
        int x = world.getSpawnLocation().getBlockX() - 48;
        int z = world.getSpawnLocation().getBlockZ() + 64;
        chunk2 = world.getChunkAt(x >> 4, z >> 4);
        io.github.amitelia.occultech.core.ChunkHolds.hold(chunk2);
        bound = world.getBlockAt(x, world.getHighestBlockYAt(x, z) + 1, z);
        DebugWorld.buildCircle(bound, 0, this::remember);
    }

    private void startAltarUpgrade() {
        RitualRecipe upgrade = rituals.recipes().stream().filter(RitualRecipe::inPlace).findFirst().orElse(null);
        check("altar-upgrade ritual registered", upgrade != null, "missing");
        if (upgrade == null) {
            return;
        }
        fillAt(bound, upgrade);
        RitualService.Outcome outcome = rituals.begin(null, bound);
        check("upgrade ritual starts with an empty altar", outcome == RitualService.Outcome.STARTED, String.valueOf(outcome));
    }

    private void altarUpgraded() {
        check("Initiate's Altar upgraded in place to a Bound Altar", Circles.BOUND_ALTAR.equals(OcBlocks.checkID(bound)),
            String.valueOf(OcBlocks.checkID(bound)));
    }

    private void buildBoundRing() {
        io.github.amitelia.occultech.ritual.CirclePattern pattern = Circles.forTier(1);
        for (int dz = -3; dz <= 3; dz++) {
            for (int dx = -3; dx <= 3; dx++) {
                if (Math.abs(dx) == 3 || Math.abs(dz) == 3) {
                    DebugWorld.placeSlimefun(bound.getRelative(dx, 0, dz), pattern.glyphAt(dx, dz), this::remember);
                }
            }
        }
    }

    private void boundCircleComplete() {
        Optional<RitualService.CircleCheck> check = rituals.checkCircle(bound);
        check("7x7 Bound circle detected", check.isPresent() && check.get().tier() == 1 && check.get().complete(),
            check.map(c -> "tier " + c.tier() + ", " + c.missing().size() + " missing").orElse("-"));
        check("Bound circle has 8 offering bowls", check.isPresent() && check.get().pattern().positionsOf(Circles.OFFERING_BOWL, 0).size() == 8, "wrong");
    }

    private void spiritEssenceRitual() {
        RitualRecipe recipe = rituals.recipes().stream().filter(r -> ItemKeys.slimefunId("SPIRIT_ESSENCE").equals(r.outputId())).findFirst().orElse(null);
        check("Spirit Essence ritual registered", recipe != null, "missing");
        if (recipe != null) {
            fillAt(bound, recipe);
            check("Spirit Essence ritual starts on the Bound circle", rituals.begin(null, bound) == RitualService.Outcome.STARTED, "did not start");
        }
    }

    private void spiritEssenceResult() {
        OcMenu menu = OcBlocks.getInventory(bound);
        ItemStack out = menu == null ? null : menu.getItemInSlot(RitualAltar.CENTER_SLOT);
        OcItem item = out == null || out.getType().isAir() ? null : OcItem.getByItem(out);
        check("ritual produced 4 Spirit Essence", item != null && item.getId().equals(ItemKeys.slimefunId("SPIRIT_ESSENCE")) && out.getAmount() == 4,
            item == null ? "nothing" : item.getId() + " x" + out.getAmount());
        DebugWorld.setAltarCenter(bound, null);
    }

    private void summonTier1(String bossId) {
        snapshotSlimes();
        BossSpec spec = rituals.spec(bossId).orElseThrow();
        testAltar = bound;
        currentFight = bosses.summon(bossId, spec, bound, null);
        check(ContentRegistrar.title(bossId) + " spawns", !currentFight.bosses().isEmpty(), "no entities");
        if (List.of("ABYSSAL_WARDEN", "DROWNED_ELDER").contains(bossId) && !currentFight.bosses().isEmpty()) {
            // with nobody in the arena, gliders head back to the altar: start one 10 blocks out and see it move
            Tasks.teleport(currentFight.bosses().get(0), currentFight.center().clone().add(10, 2, 0));
        }
    }

    /** Drops the Warden to 30% health: on its next step its side window bursts and the hand comes out (phase 3). */
    private void woundWardenToAThird() {
        if (currentFight == null || currentFight.bosses().isEmpty()) {
            return;
        }
        LivingEntity warden = currentFight.bosses().get(0);
        warden.setHealth(warden.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue() * 0.3);
    }

    private void wardenHandOut() {
        if (currentFight == null || currentFight.bosses().isEmpty()) {
            return;
        }
        check("At a third the Abyssal Warden's hand bursts out (phase 3)", currentFight.behavior().phase() == 3,
            "phase " + currentFight.behavior().phase() + ", health " + String.format("%.2f", currentFight.healthFraction()));
    }

    /** Scripted movement really moves (needs mobs ticking without players: activation range 0 on the test server). */
    private void checkMovement(String bossId) {
        if (currentFight == null || currentFight.bosses().isEmpty()) {
            return;
        }
        org.bukkit.Location center = currentFight.center();
        LivingEntity first = currentFight.bosses().get(0);
        double flat = Math.hypot(first.getLocation().getX() - center.getX(), first.getLocation().getZ() - center.getZ());
        switch (bossId) {
            case "ABYSSAL_WARDEN", "DROWNED_ELDER" -> check(ContentRegistrar.title(bossId) + " glides back toward the altar",
                flat < 8, String.format("%.1f blocks out (started at 10)", flat));
            case "BLAZE_CHOIR" -> {
                boolean orbiting = currentFight.bosses().stream().allMatch(b -> {
                    double d = Math.hypot(b.getLocation().getX() - center.getX(), b.getLocation().getZ() - center.getZ());
                    return d > 3.5 && d < 6.5 && b.getLocation().getY() > center.getY() + 0.3;   // the modelled singers fly at 1
                });
                check("Blaze Choir circles the altar in the air", orbiting, "positions off the orbit");
            }
            case "TIDEBREAKER" -> check("Tidebreaker stays on its nautilus", first.getVehicle() != null, "dismounted");
            case "DREAD_RIDERS" -> check("both Dread Riders ride their horses", currentFight.bosses().stream().allMatch(b -> b.getVehicle() != null),
                "a rider is on foot");
            case "GALLUS" -> check("Gallus is a puppet on the ground (driven in code)",
                first instanceof org.bukkit.entity.Mob mob && !mob.isAware() && first.hasGravity(), "aware or floating");
            case "HEARTWOOD_HORROR" -> check("the Heartwood Horror never freezes when watched (no vanilla creaking AI)",
                first instanceof org.bukkit.entity.Mob mob && !mob.isAware() && first.hasGravity(), "aware or floating");
            case "DOPPELGANGER" -> check("the Doppelganger is a player model", first instanceof org.bukkit.entity.Mannequin, String.valueOf(first.getType()));
            case "NIGHT_MATRIARCH" -> {
                org.bukkit.Location anchor = first instanceof org.bukkit.entity.Phantom phantom ? phantom.getAnchorLocation() : null;
                check("Night Matriarch circles above its own altar", anchor != null
                    && Math.hypot(anchor.getX() - center.getX(), anchor.getZ() - center.getZ()) < 1, String.valueOf(anchor));
            }
            default -> { }
        }
    }

    /** An echo path the dark copy can't walk all of: a point recorded mid-jump, 3 blocks up (it used to stop there for good). */
    private void stuckEcho() {
        if (currentFight == null || !(currentFight.behavior() instanceof io.github.amitelia.occultech.boss.tier3.Doppelganger doppelganger)) {
            check("the Doppelganger fight is running for the echo test", false, "no fight");
            return;
        }
        org.bukkit.Location c = currentFight.center().clone().add(0.5, 0, 0.5);
        doppelganger.echoForTest(List.of(c.clone().add(4, 0, 0), c.clone().add(5, 0, 1), c.clone().add(6, 3, 2), c.clone().add(7, 0, 3),
            c.clone().add(7, 0, 5), c.clone().add(6, 0, 6)));
        check("the dark copy appears on its path", doppelganger.shadeActive(), "no shade");
    }

    private void stuckEchoFinished() {
        boolean gone = currentFight != null && currentFight.behavior() instanceof io.github.amitelia.occultech.boss.tier3.Doppelganger d && !d.shadeActive();
        check("the dark copy finishes a path with an unreachable point and goes", gone, "still out (stuck)");
    }

    private void buildShrine() {
        testAltar = altar;
        shrine = altar.getRelative(12, 0, 0);
        // the shrine may sit in the next chunk: keep it loaded (nobody is online during the test)
        chunk3 = shrine.getChunk();
        io.github.amitelia.occultech.core.ChunkHolds.hold(chunk3);
        for (int dx = -2; dx <= 2; dx++) {
            for (int dz = -2; dz <= 2; dz++) {
                Block soil = shrine.getRelative(dx, -1, dz);
                remember(soil);
                soil.setType(Material.SOUL_SAND, false);
                Block above = shrine.getRelative(dx, 0, dz);
                remember(above);
                above.setType(Material.AIR, false);
            }
        }
        DebugWorld.placeSlimefun(shrine, ItemKeys.slimefunId("SERVITOR_SHRINE"), this::remember);
        OcBlocks.addBlockInfo(shrine, "occultech_owner", new java.util.UUID(0, 0).toString());
        wart = shrine.getRelative(2, 0, 0);
        wart.setType(Material.NETHER_WART, false);
        org.bukkit.block.data.Ageable age = (org.bukkit.block.data.Ageable) wart.getBlockData();
        age.setAge(age.getMaximumAge());
        wart.setBlockData(age, false);
    }

    private void startHarvest() {
        setContract("HARVEST_CONTRACT");
    }

    private void harvested() {
        org.bukkit.block.data.Ageable age = wart.getBlockData() instanceof org.bukkit.block.data.Ageable a ? a : null;
        check("Harvest contract replants the wart", wart.getType() == Material.NETHER_WART && age != null && age.getAge() < age.getMaximumAge(),
            wart.getType() + " age " + (age == null ? "-" : age.getAge()));
        check("Harvest contract stores the crop", storeCount(Material.NETHER_WART) > 0, "store empty");
    }

    private void startGather() {
        // clear stray items (e.g. left by an earlier interrupted run) so we measure only our drop
        shrine.getWorld().getNearbyEntities(shrine.getLocation(), 8, 4, 8, e -> e instanceof org.bukkit.entity.Item).forEach(Entity::remove);
        diamondsBefore = storeCount(Material.DIAMOND);
        setContract("GATHER_CONTRACT");
        testDrop = shrine.getWorld().dropItem(shrine.getLocation().add(2.5, 0.5, 1.5), new ItemStack(Material.DIAMOND, 3));
        testDrop.setPickupDelay(0);
    }

    private void gathered() {
        int gained = storeCount(Material.DIAMOND) - diamondsBefore;
        check("Gather contract collects exactly the dropped items", gained == 3, gained + " diamonds gained");
        check("gathered item entity is gone", !testDrop.isValid(), "still on the ground");
    }

    private void startWard() {
        setContract("WARD_CONTRACT");
    }

    private org.bukkit.entity.ItemDisplay strayOrb;

    private void warded() {
        // a spirit stranded in a chunk that stopped ticking (Session P1): the shrine must sweep it, not keep it
        strayOrb = shrine.getWorld().spawn(shrine.getLocation().add(3.5, 1.6, 0.5), org.bukkit.entity.ItemDisplay.class, d -> {
            d.setPersistent(false);
            d.getPersistentDataContainer().set(Keys.SPIRIT_OF, org.bukkit.persistence.PersistentDataType.STRING,
                shrine.getWorld().getName() + "," + shrine.getX() + "," + shrine.getY() + "," + shrine.getZ());
        });
        check("Ward contract protects its area", plugin.servitors().isWarded(shrine.getLocation().add(5, 0, 5)), "not warded");
        check("Ward contract covers 24 blocks out", plugin.servitors().isWarded(shrine.getLocation().add(20, 0, 0)), "not warded at 20");
        check("Ward contract doesn't reach far", !plugin.servitors().isWarded(shrine.getLocation().add(40, 0, 0)), "warded too far");
    }

    private void strayOrbsSwept() {
        check("a stray Servitor orb is swept away", !strayOrb.isValid(), "still there");
        long orbs = shrine.getWorld().getNearbyEntities(shrine.getLocation().add(0.5, 1, 0.5), 30, 30, 30,
            e -> e.getPersistentDataContainer().has(Keys.SPIRIT_OF)).size();
        check("the Ward shrine has exactly one orb", orbs == 1, orbs + " orbs");
    }

    private void scryingMirror() {
        Block mirror = altar.getRelative(-6, 0, 0);
        DebugWorld.placeSlimefun(mirror, ItemKeys.slimefunId("SCRYING_MIRROR"), this::remember);
        OcBlocks.addBlockInfo(mirror, "occultech_link", altar.getWorld().getName() + ";" + altar.getX() + ";" + altar.getY() + ";" + altar.getZ());
        String status = io.github.amitelia.occultech.items.ScryingMirrorAccess.status(rituals, mirror);
        check("Scrying Mirror reads its linked circle", status.contains("Circle complete"), ChatColor.stripColor(status));
    }

    // ---- more contracts

    private void clearStore() {
        OcMenu menu = OcBlocks.getInventory(shrine);
        if (menu != null) {
            for (int slot : io.github.amitelia.occultech.items.ServitorShrine.STORE) {
                menu.replaceExistingItem(slot, null);
            }
        }
    }

    private void supply(Material type, int amount) {
        OcMenu menu = OcBlocks.getInventory(shrine);
        if (menu != null) {
            menu.pushItem(new ItemStack(type, amount), io.github.amitelia.occultech.items.ServitorShrine.STORE);
        }
    }

    private void startBrewer() {
        clearStore();
        stand = shrine.getRelative(-2, 0, 0);
        remember(stand);
        stand.setType(Material.BREWING_STAND, false);
        if (stand.getState() instanceof org.bukkit.block.BrewingStand bs) {
            ItemStack water = new ItemStack(Material.POTION);
            org.bukkit.inventory.meta.PotionMeta meta = (org.bukkit.inventory.meta.PotionMeta) water.getItemMeta();
            meta.setBasePotionType(org.bukkit.potion.PotionType.WATER);
            water.setItemMeta(meta);
            bs.getInventory().setItem(0, water);
        }
        supply(Material.NETHER_WART, 4);
        supply(Material.BLAZE_POWDER, 2);
        setContract("BREWER_CONTRACT");
    }

    private void brewed() {
        org.bukkit.block.BrewingStand bs = (org.bukkit.block.BrewingStand) stand.getState();
        ItemStack ingredient = bs.getInventory().getIngredient();
        boolean fueled = bs.getFuelLevel() > 0 || (bs.getInventory().getFuel() != null && bs.getInventory().getFuel().getType() == Material.BLAZE_POWDER);
        check("Brewer's Aid fuels the brewing stand", fueled, "no fuel");
        boolean wartIn = (ingredient != null && ingredient.getType() == Material.NETHER_WART) || bs.getBrewingTime() > 0 || storeCount(Material.NETHER_WART) < 4;
        check("Brewer's Aid adds nether wart to water bottles", wartIn, "no wart added");
        stand.setType(Material.AIR, false);
    }

    private void startShepherd() {
        clearStore();
        sheep = shrine.getWorld().spawn(shrine.getLocation().add(2.5, 0, 2.5), org.bukkit.entity.Sheep.class, s -> s.setColor(org.bukkit.DyeColor.PURPLE));
        setContract("SHEPHERD_CONTRACT");
    }

    private void sheared() {
        check("Shepherd shears the sheep", sheep.isSheared(), "not sheared");
        check("Shepherd stores wool of the sheep's color", storeCount(Material.PURPLE_WOOL) > 0, "no purple wool");
        sheep.remove();
    }

    private void startBeekeeper() {
        clearStore();
        hive = shrine.getRelative(0, 0, 2);
        remember(hive);
        hive.setType(Material.BEEHIVE, false);
        org.bukkit.block.data.type.Beehive data = (org.bukkit.block.data.type.Beehive) hive.getBlockData();
        data.setHoneyLevel(data.getMaximumHoneyLevel());
        hive.setBlockData(data, false);
        setContract("BEEKEEPER_CONTRACT");
    }

    private void beesKept() {
        org.bukkit.block.data.type.Beehive data = (org.bukkit.block.data.type.Beehive) hive.getBlockData();
        check("Beekeeper empties the full hive", data.getHoneyLevel() == 0, "honey level " + data.getHoneyLevel());
        check("Beekeeper stores honeycomb", storeCount(Material.HONEYCOMB) == 3, storeCount(Material.HONEYCOMB) + " honeycomb");
        hive.setType(Material.AIR, false);
    }

    private void speedRules() {
        var servitors = plugin.servitors();
        OcBlocks.addBlockInfo(shrine, "occultech_empowered_until", null);
        check("base speed: one action every 2s", servitors.intervalMs(shrine) == 2000, servitors.intervalMs(shrine) + "ms");
        servitors.empower(shrine);
        check("empowered: double speed", servitors.intervalMs(shrine) == 1000, servitors.intervalMs(shrine) + "ms");
        check("empowering banks one hour", Math.abs(servitors.empoweredFor(shrine) - 3_600_000L) < 5000, servitors.empoweredFor(shrine) + "ms");

        idolA = shrine.getRelative(3, 0, 3);
        idolB = shrine.getRelative(-3, 0, 3);
        DebugWorld.placeSlimefun(idolA, ItemKeys.slimefunId("FRENZY_IDOL"), this::remember);
        DebugWorld.placeSlimefun(idolB, ItemKeys.slimefunId("FRENZY_IDOL"), this::remember);
        io.github.amitelia.occultech.core.Tasks.at(anchor(), () -> {
            check("empowered + Frenzy Idol: x3 speed", servitors.intervalMs(shrine) == 666, servitors.intervalMs(shrine) + "ms");
            check("two Frenzy Idols don't stack", servitors.intervalMs(shrine) == 666, servitors.intervalMs(shrine) + "ms");
            OcBlocks.addBlockInfo(shrine, "occultech_empowered_until", null);
            check("idol alone: x1.5 speed", servitors.intervalMs(shrine) == 1333, servitors.intervalMs(shrine) + "ms");
            for (Block idol : List.of(idolA, idolB)) {
                plugin.rituals().holograms().clear(idol);
                OcBlocks.clearBlockInfo(idol);
                idol.setType(Material.AIR, false);
            }
        }, 40L);
    }

    private void placementCap() {
        var servitors = plugin.servitors();
        List<org.bukkit.Location> fakes = List.of(shrine.getLocation().add(4, 0, 0), shrine.getLocation().add(0, 0, 4), shrine.getLocation().add(-4, 0, 0));
        fakes.forEach(servitors::registerForTest);
        org.bukkit.Location here = shrine.getLocation().add(2, 0, 2);
        check("4 shrines within 12 blocks block a 5th", !servitors.canPlace(here), servitors.nearbyShrines(here) + " nearby");
        check("a shrine 30 blocks away is still allowed", servitors.canPlace(shrine.getLocation().add(30, 0, 0)), "blocked");
        fakes.forEach(servitors::unregisterForTest);
        check("with 3 fakes gone, placing is allowed again", servitors.canPlace(here), servitors.nearbyShrines(here) + " nearby");
    }

    private Block ghost;

    /** Slimefun data for a shrine on an empty spot (what a placement cancelled too late used to leave behind). */
    private void placeGhostShrine() {
        ghost = shrine.getRelative(3, 2, 3);
        check("the ghost shrine's spot is empty", ghost.getType().isAir(), ghost.getType().name());
        OcBlocks.store(ghost, ItemKeys.slimefunId("SERVITOR_SHRINE"));
    }

    private void ghostShrineCleared() {
        check("a ghost shrine (data on air) is cleared by its ticker", OcBlocks.checkID(ghost) == null, OcBlocks.checkID(ghost));
        check("the ghost shrine's spirit is gone", !plugin.servitors().shrineLocations().contains(ghost.getLocation()), "still registered");
        OcBlocks.clearBlockInfo(ghost);
    }

    private void startAcolyte() {
        // the acolyte needs an altar within 8 blocks: use the test circle, which sits 12 away, via a second shrine
        acolyte = altar.getRelative(6, 0, 0);
        remember(acolyte.getRelative(0, -1, 0));
        DebugWorld.placeSlimefun(acolyte, ItemKeys.slimefunId("SERVITOR_SHRINE"), this::remember);
        OcBlocks.addBlockInfo(acolyte, "occultech_owner", new java.util.UUID(0, 0).toString());
        RitualRecipe brood = rituals.recipes().stream().filter(r -> "BROOD_MOTHER".equals(r.bossId())).findFirst().orElseThrow();
        acolyteRecipe = brood;
        rituals.rememberRitual(altar, brood);
        RitualService.CircleCheck check = rituals.checkCircle(altar).orElseThrow();
        check.pattern().positionsOf(Circles.OFFERING_BOWL, check.rotation()).forEach(o -> DebugWorld.setBowl(altar.getRelative(o[0], 0, o[1]), null));
        DebugWorld.setAltarCenter(altar, null);
        io.github.amitelia.occultech.core.Tasks.at(anchor(), () -> {
            OcMenu menu = OcBlocks.getInventory(acolyte);
            if (menu == null) {
                return;
            }
            for (Map.Entry<String, Integer> offering : brood.offerings().entrySet()) {
                ItemStack stock = DebugWorld.item(offering.getKey(), offering.getValue() * 2);
                if (stock != null) {
                    menu.pushItem(stock, io.github.amitelia.occultech.items.ServitorShrine.STORE);
                }
            }
            menu.replaceExistingItem(io.github.amitelia.occultech.items.ServitorShrine.CONTRACT_SLOT,
                OcItem.getById(ItemKeys.slimefunId("ACOLYTE_CONTRACT")).getItem().clone());
        }, 5L);
    }

    private void acolyteRestocked() {
        RitualService.CircleCheck check = rituals.checkCircle(altar).orElseThrow();
        java.util.Map<String, Integer> inBowls = new java.util.HashMap<>();
        for (int[] o : check.pattern().positionsOf(Circles.OFFERING_BOWL, check.rotation())) {
            OcMenu menu = OcBlocks.getInventory(altar.getRelative(o[0], 0, o[1]));
            ItemStack item = menu == null ? null : menu.getItemInSlot(io.github.amitelia.occultech.items.OfferingBowl.SLOT);
            if (item != null && !item.getType().isAir()) {
                String sf = io.github.amitelia.occultech.platform.ItemIds.of(item);
                inBowls.merge(sf != null ? sf : ItemKeys.vanilla(item.getType().name()), item.getAmount(), Integer::sum);
            }
        }
        check("Acolyte restocks every offering of the last ritual", inBowls.equals(acolyteRecipe.offerings()), inBowls.toString());
        check("Acolyte never starts the ritual", rituals.bosses().fightAt(altar).isEmpty() && !rituals.isLocked(altar.getLocation()), "started");
        plugin.rituals().holograms().clear(acolyte);
        plugin.servitors().unregisterForTest(acolyte.getLocation());
        OcMenu menu = OcBlocks.getInventory(acolyte);
        if (menu != null) {
            menu.replaceExistingItem(io.github.amitelia.occultech.items.ServitorShrine.CONTRACT_SLOT, null);
            for (int slot : io.github.amitelia.occultech.items.ServitorShrine.STORE) {
                menu.replaceExistingItem(slot, null);
            }
        }
        OcBlocks.clearBlockInfo(acolyte);
        acolyte.setType(Material.AIR, false);
        check.pattern().positionsOf(Circles.OFFERING_BOWL, check.rotation()).forEach(o -> DebugWorld.setBowl(altar.getRelative(o[0], 0, o[1]), null));
    }

    private void contractSwap() {
        clearStore();
        setContract("WARD_CONTRACT");
    }

    private void contractSwapped() {
        check("swapping the contract changes the job (now Ward)", plugin.servitors().isWarded(shrine.getLocation().add(1, 0, 1)), "not warding");
        setContract("HARVEST_CONTRACT");
    }

    // ---- repair ritual

    private void startRepair() {
        rituals.checkCircle(altar).ifPresent(check ->
            check.pattern().positionsOf(Circles.OFFERING_BOWL, check.rotation()).forEach(o -> DebugWorld.setBowl(altar.getRelative(o[0], 0, o[1]), null)));
        ItemStack bow = OcItem.getById(ItemKeys.slimefunId("QUILLSHOT_BOW")).getItem().clone();
        org.bukkit.inventory.meta.Damageable meta = (org.bukkit.inventory.meta.Damageable) bow.getItemMeta();
        meta.setDamage(300);
        bow.setItemMeta(meta);
        DebugWorld.setAltarCenter(altar, bow);
        RitualService.CircleCheck check = rituals.checkCircle(altar).orElseThrow();
        int[] first = check.pattern().positionsOf(Circles.OFFERING_BOWL, check.rotation()).get(0);
        DebugWorld.setBowl(altar.getRelative(first[0], 0, first[1]), DebugWorld.item(ItemKeys.slimefunId("FLETCHERS_QUILL"), 5));
        check("repair ritual starts (damaged bow + Fletcher's Quills)", rituals.begin(null, altar) == RitualService.Outcome.STARTED, "did not start");
        OcMenu bowl = OcBlocks.getInventory(altar.getRelative(first[0], 0, first[1]));
        ItemStack left = bowl == null ? null : bowl.getItemInSlot(io.github.amitelia.occultech.items.OfferingBowl.SLOT);
        check("repair uses only the quills it needs (2 of 5)", left != null && left.getAmount() == 3, left == null ? "none left" : left.getAmount() + " left");
        repairBowl = first;
    }

    private void repaired() {
        OcMenu menu = OcBlocks.getInventory(altar);
        ItemStack bow = menu == null ? null : menu.getItemInSlot(RitualAltar.CENTER_SLOT);
        int damage = bow != null && bow.getItemMeta() instanceof org.bukkit.inventory.meta.Damageable d ? d.getDamage() : -1;
        check("repair ritual restores the bow to full", damage == 0, "damage " + damage);
        DebugWorld.setAltarCenter(altar, null);
        DebugWorld.setBowl(altar.getRelative(repairBowl[0], 0, repairBowl[1]), null);
    }

    // ---- necromancy

    private void raiseMinions() {
        org.bukkit.Location at = altar.getLocation().add(-6, 0, 6);
        minionOwner = java.util.UUID.randomUUID();
        minionList = plugin.minions().raiseForTest(minionOwner, at, 2, 30);
        victim = altar.getWorld().spawn(at.clone().add(6, 0, 0), org.bukkit.entity.Cow.class);
        check("minions obey an attack order on any mob (a cow)", plugin.minions().command(minionOwner, victim), "order refused");
    }

    private void minionsAttack() {
        boolean targeting = minionList.stream().allMatch(m -> !m.isValid() || m.getTarget() == victim || victim.isDead());
        check("minions keep the ordered target", targeting, "targets: " + minionList.stream().map(m -> String.valueOf(m.getTarget())).toList());
        double max = victim.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue();
        boolean playerNear = !victim.getWorld().getNearbyEntities(victim.getLocation(), 32, 32, 32, e -> e instanceof org.bukkit.entity.Player).isEmpty();
        if (playerNear) {
            check("minions actually hurt the target", victim.isDead() || victim.getHealth() < max, victim.getHealth() + "/" + max);
        } else {
            // Paper freezes mob AI far from players (entity activation range), so the bows only fire with someone nearby
            say("&e  SKIP &7minions actually hurt the target &8(needs a player within 32 blocks for mob AI)");
        }
        plugin.minions().dismissAll(minionOwner);
        victim.remove();
        check("dismissed minions are gone", minionList.stream().noneMatch(org.bukkit.entity.Entity::isValid), "still there");
    }

    // ---- tier 2

    private Block eye;
    private Block trophyBoard;
    private Chunk chunk4;
    private org.bukkit.entity.Husk husk;

    private void tier2Items() {
        ItemStack chest = OcItem.getById(ItemKeys.slimefunId("ABYSSAL_CHESTPLATE")).getItem();
        check("Abyssal Chestplate has Thorns V", chest.getEnchantmentLevel(org.bukkit.enchantments.Enchantment.THORNS) == 5,
            "thorns " + chest.getEnchantmentLevel(org.bukkit.enchantments.Enchantment.THORNS));
        ItemStack breath = OcItem.getById(ItemKeys.slimefunId("WYRMBREATH")).getItem();
        check("Wyrmbreath is holdable (consumable data)", breath.hasData(io.papermc.paper.datacomponent.DataComponentTypes.CONSUMABLE), "no data");
        for (String machine : List.of("OCCULT_FORGE", "SOUL_CONDENSER")) {
            OcItem item = OcItem.getById(ItemKeys.slimefunId(machine));
            int recipes = item instanceof io.github.amitelia.occultech.items.OccultMachine m ? m.getMachineRecipes().size() : -1;
            check(ContentRegistrar.title(machine) + " has its recipes", recipes > 0, recipes + " recipes");
        }
    }

    private void startAbyssalUpgrade() {
        String abyssal = ItemKeys.slimefunId("ABYSSAL_ALTAR");
        RitualRecipe upgrade = rituals.recipes().stream().filter(r -> r.inPlace() && abyssal.equals(r.outputId())).findFirst().orElse(null);
        check("Abyssal Altar upgrade ritual registered", upgrade != null, "missing");
        if (upgrade == null) {
            return;
        }
        testAltar = bound;
        fillAt(bound, upgrade);
        check("Abyssal upgrade starts on the Bound circle", rituals.begin(null, bound) == RitualService.Outcome.STARTED, "did not start");
    }

    private void abyssalUpgraded() {
        check("Bound Altar upgraded in place to an Abyssal Altar", ItemKeys.slimefunId("ABYSSAL_ALTAR").equals(OcBlocks.checkID(bound)),
            String.valueOf(OcBlocks.checkID(bound)));
    }

    /** Removes Bound-circle pieces that the 9x9 pattern replaces with something else. */
    private void clearForAbyssalRing() {
        io.github.amitelia.occultech.ritual.CirclePattern pattern = Circles.forTier(2);
        for (int dz = -4; dz <= 4; dz++) {
            for (int dx = -4; dx <= 4; dx++) {
                String glyph = pattern.glyphAt(dx, dz);
                Block block = bound.getRelative(dx, 0, dz);
                String id = OcBlocks.checkID(block);
                if ((dx == 0 && dz == 0) || glyph == null || glyph.equals(id) || id == null) {
                    continue;
                }
                remember(block);
                DebugWorld.emptyMenu(block);
                OcBlocks.clearBlockInfo(block);
                block.setType(Material.AIR, false);
            }
        }
    }

    private void buildAbyssalRing() {
        io.github.amitelia.occultech.ritual.CirclePattern pattern = Circles.forTier(2);
        for (int dz = -4; dz <= 4; dz++) {
            for (int dx = -4; dx <= 4; dx++) {
                String glyph = pattern.glyphAt(dx, dz);
                Block block = bound.getRelative(dx, 0, dz);
                if ((dx == 0 && dz == 0) || glyph == null || glyph.equals(OcBlocks.checkID(block))) {
                    continue;
                }
                DebugWorld.placeSlimefun(block, glyph, this::remember);
            }
        }
    }

    private void abyssalCircleComplete() {
        Optional<RitualService.CircleCheck> check = rituals.checkCircle(bound);
        check("9x9 Abyssal circle detected", check.isPresent() && check.get().tier() == 2 && check.get().complete(),
            check.map(c -> "tier " + c.tier() + ", " + c.missing().size() + " missing").orElse("-"));
    }

    private void startHelmRitual() {
        String helm = ItemKeys.slimefunId("ABYSSAL_HELMET");
        RitualRecipe recipe = rituals.recipes().stream().filter(r -> helm.equals(r.outputId())).findFirst().orElse(null);
        check("Abyssal Helm ritual registered", recipe != null, "missing");
        if (recipe == null) {
            return;
        }
        fillAt(bound, recipe);
        ItemStack enchanted = new ItemStack(Material.NETHERITE_HELMET);
        enchanted.addEnchantment(org.bukkit.enchantments.Enchantment.PROTECTION, 4);
        DebugWorld.setAltarCenter(bound, enchanted);
        check("Abyssal Helm ritual starts with an enchanted netherite helmet", rituals.begin(null, bound) == RitualService.Outcome.STARTED, "did not start");
    }

    private void helmResult() {
        OcMenu menu = OcBlocks.getInventory(bound);
        ItemStack out = menu == null ? null : menu.getItemInSlot(RitualAltar.CENTER_SLOT);
        OcItem item = out == null || out.getType().isAir() ? null : OcItem.getByItem(out);
        long dropped = bound.getWorld().getNearbyEntities(bound.getLocation().add(0.5, 1, 0.5), 3, 3, 3, e -> e instanceof Item).size();
        check("ritual produced the Abyssal Helm", item != null && item.getId().equals(ItemKeys.slimefunId("ABYSSAL_HELMET")),
            (item == null ? "nothing" : item.getId()) + " (slot: " + (menu == null ? "no menu" : out == null ? "empty" : out.getType())
                + ", ritual still running: " + rituals.isLocked(bound.getLocation()) + ", " + dropped + " dropped)");
        check("the helmet's enchantments carry over (Protection IV)", out != null && out.getEnchantmentLevel(org.bukkit.enchantments.Enchantment.PROTECTION) == 4,
            out == null ? "nothing" : out.getEnchantments().toString());
        DebugWorld.setAltarCenter(bound, null);
    }

    private void placeGuardianEye() {
        eye = bound.getRelative(-8, 0, 8);
        DebugWorld.placeSlimefun(eye, ItemKeys.slimefunId("GUARDIAN_EYE"), this::remember);
        // nobody is online: keep the eye's chunk loaded so Slimefun ticks it
        chunk4 = eye.getChunk();
        io.github.amitelia.occultech.core.ChunkHolds.hold(chunk4);
        husk = bound.getWorld().spawn(eye.getLocation().add(4.5, 0, 0.5), org.bukkit.entity.Husk.class, h -> h.setAI(false));
    }

    private void guardianEyeFired() {
        double max = husk.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue();
        check("Guardian Eye beams a hostile mob", husk.isDead() || husk.getHealth() < max, husk.getHealth() + "/" + max);
        if (plugin.skins().isSkinned(ItemKeys.slimefunId("GUARDIAN_EYE"))
            && OcItem.getById(ItemKeys.slimefunId("GUARDIAN_EYE")) instanceof io.github.amitelia.occultech.items.GuardianEye guardian) {
            org.bukkit.entity.ItemDisplay orb = guardian.orb(eye);
            check("the Guardian Eye has its eye on top", orb != null && orb.isValid(), "no eye");
            if (orb != null) {
                // the eye's front (its model's north face, drawn facing +z) turned onto a gaze east and up
                io.github.amitelia.occultech.items.GuardianEye.look(orb, new org.bukkit.util.Vector(1, 1, 0));
                org.joml.Vector3f front = orb.getTransformation().getLeftRotation().transform(new org.joml.Vector3f(0, 0, 1));
                check("the eye turns to look along its gaze", Math.abs(front.x - 0.7071F) < 0.01F && Math.abs(front.y - 0.7071F) < 0.01F
                    && Math.abs(front.z) < 0.01F, String.valueOf(front));
            }
        }
        // the husk may have died to the beam: its rotten flesh would turn up later in the Hollow Warlord's loot check
        org.bukkit.Location fell = husk.getLocation();
        husk.remove();
        fell.getWorld().getNearbyEntities(fell, 3, 3, 3, e -> e instanceof Item || e instanceof org.bukkit.entity.ExperienceOrb)
            .forEach(Entity::remove);
        plugin.rituals().holograms().clear(eye);
    }

    private void tetherShrine() {
        OcMenu menu = OcBlocks.getInventory(shrine);
        // an inferred menu size would stop at slot 17 and Slimefun would never save the store (items lost on reload)
        int size = menu == null ? -1 : menu.getPreset().getSize();
        check("shrine menu has an explicit 45-slot size (store is saved)", size == 45, "size " + size);
        if (menu != null) {
            menu.replaceExistingItem(io.github.amitelia.occultech.items.ServitorShrine.UPGRADE_SLOT,
                OcItem.getById(ItemKeys.slimefunId("ABYSSAL_TETHER")).getItem().clone());
        }
    }

    private void tethered() {
        int radius = plugin.servitors().radiusOf(shrine.getLocation());
        check("Abyssal Tether widens the Harvest radius 4 -> 7", radius == 7, "radius " + radius);
        OcMenu menu = OcBlocks.getInventory(shrine);
        if (menu != null) {
            menu.replaceExistingItem(io.github.amitelia.occultech.items.ServitorShrine.UPGRADE_SLOT, null);
        }
    }

    private Block prismatic;

    private void decorationPalette() {
        Block jar = bound.getRelative(-8, 0, -8);
        DebugWorld.placeSlimefun(jar, ItemKeys.slimefunId("WISP_JAR"), this::remember);
        var decorations = plugin.decorations();
        int before = decorations.paletteOf(jar);
        decorations.cyclePalette(jar, io.github.amitelia.occultech.items.DecorationService.Kind.WISP_JAR);
        check("right-click cycles a decoration's palette", decorations.paletteOf(jar) == (before + 1) % 4, before + " -> " + decorations.paletteOf(jar));

        Block coral = bound.getRelative(-8, 0, -6);
        DebugWorld.placeSlimefun(coral, ItemKeys.slimefunId("EVERLIVING_CORAL"), this::remember);
        decorations.cyclePalette(coral, io.github.amitelia.occultech.items.DecorationService.Kind.EVERLIVING_CORAL);
        check("Everliving Coral's palette swaps the coral type", coral.getType() == Material.BRAIN_CORAL, String.valueOf(coral.getType()));
        prismatic = bound.getRelative(-8, 0, -2);
        DebugWorld.placeSlimefun(prismatic, ItemKeys.slimefunId("PRISMATIC_NETHERRACK"), this::remember);
        remember(prismatic.getRelative(0, 1, 0));
        if (decorations.coloredFire()) {
            check("Prismatic Netherrack lights with its own fire (a light block, no vanilla fire)",
                decorations.lightPrismatic(prismatic) && prismatic.getRelative(0, 1, 0).getType() == Material.LIGHT,
                String.valueOf(prismatic.getRelative(0, 1, 0).getType()));
        }
        Block board = bound.getRelative(-8, 0, -4);
        DebugWorld.placeSlimefun(board, ItemKeys.slimefunId("TROPHY_BOARD"), this::remember);
        OcBlocks.addBlockInfo(board, "occultech_trophy", "ABYSSAL_WARDEN;3;Test");
        trophyBoard = board;
        plugin.decorations().setAlwaysVisible(true);
        for (String id : List.of("CHIMING_TILE", "MOONLIT_LILY", "WITCHCAP", "TIDAL_TILE", "PRISMATIC_NETHERRACK", "TROPHY_BOARD")) {
            check(ContentRegistrar.title(id) + " registered", OcItem.getById(ItemKeys.slimefunId(id)) != null, "missing");
        }
    }

    /** The lava lamp block (docs/art/decor/lava_lamp): barrier, light, switching, picking up. Needs BetterModel. */
    private void lavaLamp() {
        var lamps = plugin.lavaLamps();
        if (lamps == null) {
            return;
        }
        Block spot = bound.getRelative(-10, 0, -8);
        Block above = spot.getRelative(0, 1, 0);
        remember(spot);
        remember(above);
        spot.setType(Material.AIR);
        above.setType(Material.AIR);
        check("a lava lamp item knows its colourway",
            "soul".equals(io.github.amitelia.occultech.decor.LavaLamps.colourwayOf(lamps.item("soul", 1))), "no colourway");
        lamps.place(spot, "classic");
        check("a placed lava lamp is a barrier with a light above it",
            spot.getType() == Material.BARRIER && above.getType() == Material.LIGHT, spot.getType() + " / " + above.getType());
        lamps.switchLamp(spot, false);
        check("a lava lamp switched off puts its light out", above.getType().isAir(), String.valueOf(above.getType()));
        lamps.switchLamp(spot, true);
        check("switched on again, its light is back", above.getType() == Material.LIGHT, String.valueOf(above.getType()));
        var picked = lamps.remove(spot);
        check("a picked-up lava lamp leaves no barrier or light",
            picked != null && "classic".equals(picked.colourway()) && spot.getType().isAir() && above.getType().isAir(),
            picked + ", " + spot.getType() + " / " + above.getType());
    }

    /** The strobe light block (docs/art/decor/strobe): floor and hung, the light, programs, off, picking up. */
    private void strobe() {
        var strobes = plugin.strobes();
        if (strobes == null) {
            return;
        }
        Block floor = bound.getRelative(-12, 0, -8);
        Block above = floor.getRelative(0, 1, 0);
        Block ceiling = bound.getRelative(-14, 3, -8);
        Block hung = ceiling.getRelative(0, -1, 0);
        Block below = hung.getRelative(0, -1, 0);
        for (Block b : java.util.List.of(floor, above, ceiling, hung, below)) {
            remember(b);
            b.setType(Material.AIR);
        }
        ceiling.setType(Material.STONE);
        check("a strobe item knows its light",
            "party".equals(io.github.amitelia.occultech.decor.Strobes.lightOf(strobes.item("party", 1))), "no light");
        strobes.place(floor, "red", false);
        check("a strobe on the floor is a barrier with a light above it",
            floor.getType() == Material.BARRIER && above.getType() == Material.LIGHT, floor.getType() + " / " + above.getType());
        strobes.place(hung, "cyan", true);
        check("a hung strobe has its light below it", hung.getType() == Material.BARRIER && below.getType() == Material.LIGHT,
            hung.getType() + " / " + below.getType());
        var record = strobes.strobeAt(floor);
        check("a new strobe starts on the first program", record != null && "sweep".equals(record.program()), String.valueOf(record));
        strobes.setProgram(floor, "off");
        check("a strobe switched off puts its light out", above.getType().isAir(), String.valueOf(above.getType()));
        strobes.setProgram(floor, "circle");
        record = strobes.strobeAt(floor);
        check("on a program again, its light is back and the program is kept",
            above.getType() == Material.LIGHT && record != null && "circle".equals(record.program()),
            above.getType() + ", " + record);
        var picked = strobes.remove(floor);
        var pickedHung = strobes.remove(hung);
        check("picked-up strobes leave no barrier or light",
            picked != null && pickedHung != null && pickedHung.hung() && floor.getType().isAir() && above.getType().isAir()
                && hung.getType().isAir() && below.getType().isAir(),
            picked + ", " + pickedHung + ", " + floor.getType() + " / " + above.getType() + ", " + hung.getType() + " / " + below.getType());
    }

    private Block fogSpot;

    /** The fog machine block (docs/art/decor/fog_machine): placing, facing, modes, its fog, picking up. */
    private void fogMachine() {
        var foggers = plugin.fogMachines();
        if (foggers == null) {
            return;
        }
        fogSpot = bound.getRelative(-16, 0, -8);
        remember(fogSpot);
        fogSpot.setType(Material.AIR);
        check("a fog machine item knows its colour",
            "violet".equals(io.github.amitelia.occultech.decor.FogMachines.colourOf(foggers.item("violet", 1))), "no colour");
        foggers.place(fogSpot, "cyan", "west");
        var record = foggers.foggerAt(fogSpot);
        check("a placed fog machine is a barrier, facing the way it was placed, on its first mode",
            fogSpot.getType() == Material.BARRIER && record != null && "west".equals(record.facing())
                && "cycle".equals(record.mode()), fogSpot.getType() + ", " + record);
        foggers.setMode(fogSpot, "steady");
    }

    private void fogMachineFogged() {
        var foggers = plugin.fogMachines();
        if (foggers == null || fogSpot == null) {
            return;
        }
        int puffs = foggers.sprites(fogSpot);
        check("a fog machine on steady makes fog (when the pack has the fog sprites)",
            puffs > 0 || plugin.resourcePack().modelFor("FOG_PUFF_A0") == null, puffs + " puffs");
        foggers.setMode(fogSpot, "off");
        var record = foggers.foggerAt(fogSpot);
        check("switched off, the mode is kept", record != null && "off".equals(record.mode()), String.valueOf(record));
        var picked = foggers.remove(fogSpot);
        check("a picked-up fog machine leaves no barrier and no fog",
            picked != null && fogSpot.getType().isAir() && foggers.sprites(fogSpot) == 0, picked + ", " + fogSpot.getType());
    }

    private void trophyShown() {
        long models = trophyBoard.getWorld().getNearbyEntities(trophyBoard.getLocation().add(0.5, 1.5, 0.5), 1.5, 2, 1.5,
            e -> e instanceof org.bukkit.entity.Guardian && e.getPersistentDataContainer().has(Keys.HOLOGRAM)).size();
        check("Trophy Board shows a small model of the chosen boss", models == 1, models + " models");
        trophyBoard.getWorld().getNearbyEntities(trophyBoard.getLocation().add(0.5, 1.5, 0.5), 1.5, 2, 1.5,
            e -> e instanceof org.bukkit.entity.Guardian && e.getPersistentDataContainer().has(Keys.HOLOGRAM)).stream().findFirst()
            .ifPresent(statue -> {
                // a guardian is 0.85 across; with its spikes (x1.3) it should come out 0.75 blocks
                var scale = ((org.bukkit.entity.LivingEntity) statue).getAttribute(org.bukkit.attribute.Attribute.SCALE);
                double size = (scale == null ? 1 : scale.getValue()) * 0.85 * 1.3;
                check("the boss statue is the common statue size, standing on the pedestal's cushion",
                    Math.abs(size - 0.75) < 0.03 && Math.abs(statue.getLocation().getY() - (trophyBoard.getY() + 15 / 16.0)) < 0.02,
                    String.format("size %.2f (scale %s, box %.2f) at y %.2f", size, scale == null ? "-" : scale.getValue(),
                        Math.max(statue.getHeight(), statue.getWidth()), statue.getLocation().getY() - trophyBoard.getY()));
            });
        if (plugin.decorations().coloredFire()) {
            check("lit Prismatic Netherrack shows its coloured flames", plugin.decorations().partCount(prismatic) == 1,
                plugin.decorations().partCount(prismatic) + " parts");
            plugin.decorations().extinguishPrismatic(prismatic);
            check("its fire puts out (light and flames gone)", prismatic.getRelative(0, 1, 0).getType().isAir()
                && plugin.decorations().partCount(prismatic) == 0, String.valueOf(prismatic.getRelative(0, 1, 0).getType()));
        }
        plugin.decorations().remove(trophyBoard);
        plugin.decorations().setAlwaysVisible(false);
    }

    // ---- tier 3

    private Block nexus;

    private void tier3Items() {
        ItemStack crown = OcItem.getById(ItemKeys.slimefunId("HOLLOW_HELMET")).getItem();
        if (plugin.resourcePack().hasEquipment("hollow")) {
            var worn = crown.getData(io.papermc.paper.datacomponent.DataComponentTypes.EQUIPPABLE);
            check("the Hollow Crown is worn as its 3D model (an equippable head item with no armor asset)",
                worn != null && worn.assetId() == null && worn.slot() == org.bukkit.inventory.EquipmentSlot.HEAD,
                worn == null ? "no equippable" : worn.slot() + " " + worn.assetId());
            var cuirass = OcItem.getById(ItemKeys.slimefunId("HOLLOW_CHESTPLATE")).getItem()
                .getData(io.papermc.paper.datacomponent.DataComponentTypes.EQUIPPABLE);
            check("the Hollow Cuirass is worn in Occultech's look (equipment occultech:hollow)",
                cuirass != null && cuirass.assetId() != null && cuirass.assetId().asString().equals("occultech:hollow"),
                cuirass == null ? "no equippable" : String.valueOf(cuirass.assetId()));
        }
        check("Hollow Crown has Protection X", crown.getEnchantmentLevel(org.bukkit.enchantments.Enchantment.PROTECTION) == 10,
            "protection " + crown.getEnchantmentLevel(org.bukkit.enchantments.Enchantment.PROTECTION));
        OcItem assembler = OcItem.getById(ItemKeys.slimefunId("HOLLOW_ASSEMBLER"));
        int recipes = assembler instanceof io.github.amitelia.occultech.items.OccultMachine m ? m.getMachineRecipes().size() : -1;
        check("Hollow Assembler has its recipes", recipes >= 10, recipes + " recipes");
        check("the machines are Slimefun electric machines", assembler instanceof io.github.amitelia.occultech.platform.NativeMachine
            && OcItem.getById(ItemKeys.slimefunId("OCCULT_FORGE")) instanceof io.github.amitelia.occultech.platform.NativeMachine, "not native");
        ItemStack censer = OcItem.getById(ItemKeys.slimefunId("SOULFIRE_CENSER")).getItem();
        check("Soulfire Censer is holdable", censer.hasData(io.papermc.paper.datacomponent.DataComponentTypes.CONSUMABLE), "no data");
        wishboneSizes();
        for (String id : List.of("HOLLOW_HALO", "WISHBONE_TALISMAN", "AURA_TALISMAN", "GALLUS_EGG", "STORMSTRING_BOW", "DREADLANCE",
            "SERVITOR_NEXUS", "WATCHFUL_EYEBLOSSOM", "RESIN_TILE", "HOLLOW_GLYPH")) {
            check(ContentRegistrar.title(id) + " registered", OcItem.getById(ItemKeys.slimefunId(id)) != null, "missing");
        }
        check("Abyssal and Hollow Glyphs are placeable",
            !(OcItem.getById(ItemKeys.slimefunId("ABYSSAL_GLYPH")) instanceof io.github.amitelia.occultech.platform.NotPlaceable)
                && !(OcItem.getById(ItemKeys.slimefunId("HOLLOW_GLYPH")) instanceof io.github.amitelia.occultech.platform.NotPlaceable),
            "not placeable");
    }

    /** The Wishbone Talisman's sizes: what each does, how a talisman keeps its choice, and older talismans. */
    private void wishboneSizes() {
        var giant = io.github.amitelia.occultech.items.TalismanService.perks(3.0);
        check("a 3x giant is three times the size and reach, no faster", Math.abs(giant.scale() - 2) < 1e-9
            && Math.abs(giant.reach() - 2) < 1e-9 && giant.speed() == 0, giant.toString());
        var tiny = io.github.amitelia.occultech.items.TalismanService.perks(0.25);
        check("a quarter-size carrier runs 45% faster, reach unchanged", Math.abs(tiny.speed() - 0.45) < 1e-9 && tiny.reach() == 0
            && Math.abs(tiny.scale() + 0.75) < 1e-9, tiny.toString());
        ItemStack talisman = OcItem.getById(ItemKeys.slimefunId("WISHBONE_TALISMAN")).getItem().clone();
        check("a new Wishbone Talisman is half size and on, as before",
            io.github.amitelia.occultech.items.TalismanService.sizeOf(talisman) == 0.5 && io.github.amitelia.occultech.items.TalismanService.isOn(talisman),
            io.github.amitelia.occultech.items.TalismanService.sizeOf(talisman) + "");
        io.github.amitelia.occultech.items.TalismanService.setWishbone(talisman, 9, false);
        check("a chosen size is kept on the talisman, within a quarter to 3x",
            io.github.amitelia.occultech.items.TalismanService.sizeOf(talisman) == 3.0 && !io.github.amitelia.occultech.items.TalismanService.isOn(talisman),
            io.github.amitelia.occultech.items.TalismanService.sizeOf(talisman) + "");
        var old = talisman.getItemMeta();
        old.getPersistentDataContainer().remove(io.github.amitelia.occultech.items.TalismanService.WISHBONE_SIZE);
        old.getPersistentDataContainer().remove(io.github.amitelia.occultech.items.TalismanService.WISHBONE_ON);
        old.getPersistentDataContainer().set(io.github.amitelia.occultech.items.TalismanService.STYLE, org.bukkit.persistence.PersistentDataType.INTEGER, 1);
        talisman.setItemMeta(old);
        check("an older talisman switched off stays off", !io.github.amitelia.occultech.items.TalismanService.isOn(talisman), "on");
    }

    private void startHollowUpgrade() {
        String hollow = ItemKeys.slimefunId("HOLLOW_ALTAR");
        RitualRecipe upgrade = rituals.recipes().stream().filter(r -> r.inPlace() && hollow.equals(r.outputId())).findFirst().orElse(null);
        check("Hollow Altar upgrade ritual registered", upgrade != null, "missing");
        if (upgrade == null) {
            return;
        }
        testAltar = bound;
        fillAt(bound, upgrade);
        check("Hollow upgrade starts on the Abyssal circle", rituals.begin(null, bound) == RitualService.Outcome.STARTED, "did not start");
    }

    private void hollowUpgraded() {
        check("Abyssal Altar upgraded in place to a Hollow Altar", ItemKeys.slimefunId("HOLLOW_ALTAR").equals(OcBlocks.checkID(bound)),
            String.valueOf(OcBlocks.checkID(bound)));
    }

    private void clearForHollowRing() {
        io.github.amitelia.occultech.ritual.CirclePattern pattern = Circles.forTier(3);
        for (int dz = -5; dz <= 5; dz++) {
            for (int dx = -5; dx <= 5; dx++) {
                String glyph = pattern.glyphAt(dx, dz);
                Block block = bound.getRelative(dx, 0, dz);
                String id = OcBlocks.checkID(block);
                if ((dx == 0 && dz == 0) || glyph == null || glyph.equals(id) || id == null) {
                    continue;
                }
                remember(block);
                DebugWorld.emptyMenu(block);
                OcBlocks.clearBlockInfo(block);
                block.setType(Material.AIR, false);
            }
        }
    }

    private void buildHollowRing() {
        io.github.amitelia.occultech.ritual.CirclePattern pattern = Circles.forTier(3);
        for (int dz = -5; dz <= 5; dz++) {
            for (int dx = -5; dx <= 5; dx++) {
                String glyph = pattern.glyphAt(dx, dz);
                Block block = bound.getRelative(dx, 0, dz);
                if ((dx == 0 && dz == 0) || glyph == null || glyph.equals(OcBlocks.checkID(block))) {
                    continue;
                }
                DebugWorld.placeSlimefun(block, glyph, this::remember);
            }
        }
    }

    private void hollowCircleComplete() {
        Optional<RitualService.CircleCheck> check = rituals.checkCircle(bound);
        check("11x11 Hollow circle detected", check.isPresent() && check.get().tier() == 3 && check.get().complete(),
            check.map(c -> "tier " + c.tier() + ", " + c.missing().size() + " missing").orElse("-"));
        check("Hollow circle has 12 offering bowls", check.isPresent() && check.get().pattern().positionsOf(Circles.OFFERING_BOWL, 0).size() == 12, "wrong");
    }

    private io.github.amitelia.occultech.boss.tier3.Gallus gallus() {
        return currentFight != null && currentFight.behavior() instanceof io.github.amitelia.occultech.boss.tier3.Gallus g ? g : null;
    }

    private void gallusForm(String form, String what) {
        var g = gallus();
        boolean one = currentFight != null && currentFight.bosses().size() == 1;
        check(what, g != null && form.equals(g.formName()) && one,
            (g == null ? "no Gallus" : g.formName()) + ", " + (currentFight == null ? 0 : currentFight.bosses().size()) + " boss parts");
    }

    private void gallusState(String state, String what) {
        var g = gallus();
        check(what, g != null && state.equals(g.stateForTest()), g == null ? "no Gallus" : g.stateForTest());
    }

    private void gallusFlies() {
        var g = gallus();
        check("the Missing Link flies after its takeoff", g != null && g.airborne()
            && !List.of("TAKEOFF", "CRASH", "DAZED", "").contains(g.stateForTest()),
            g == null ? "no Gallus" : g.stateForTest() + ", airborne " + g.airborne());
    }

    private double gallusPool;

    private void gallusAncestorAttacks() {
        check("the Ancestor is hittable after its arrival", currentFight != null && !currentFight.bosses().isEmpty()
            && currentFight.behavior().modifyIncomingDamage(currentFight.bosses().get(0), 20) > 0, "hits do nothing");
        gallusPool = currentFight == null ? 1 : currentFight.healthFraction();
    }

    private void gallusTransform() {
        var g = gallus();
        if (g != null) {
            g.transformForTest();
        }
    }

    private void gallusBallUp() {
        var g = gallus();
        check("the feather ball swallows the Ancestor (E1)", g != null && g.effectDisplays() > 50,
            g == null ? "no Gallus" : g.effectDisplays() + " displays");
        check("Gallus holds its pool through the change", currentFight != null && currentFight.healthFraction() > 0.6,
            String.format("%.2f (was %.2f)", currentFight == null ? 0 : currentFight.healthFraction(), gallusPool));
    }

    private void gallusEffectsCleared() {
        var g = gallus();
        check("the feather ball's displays all go after the burst", g != null && g.effectDisplays() < 10,
            g == null ? "no Gallus" : g.effectDisplays() + " left");
        check("the boss bar reads the pool after the change (about 65%)", currentFight != null
            && Math.abs(currentFight.healthFraction() - 0.65) < 0.03, String.format("%.2f", currentFight == null ? 0 : currentFight.healthFraction()));
    }

    private Block arcane;
    private io.github.amitelia.occultech.items.ArcaneAltar.ArcaneRecipe arcaneRecipe;

    private void buildArcaneAltar() {
        io.github.amitelia.occultech.items.ArcaneAltar altarItem = plugin.registrar().arcaneAltar();
        check("Arcane Altar registered", altarItem != null, "missing");
        if (altarItem == null) {
            return;
        }
        long imported = altarItem.recipes().stream().filter(r -> !r.source().equals("Occultech")).count();
        check("Arcane Altar imported Slimefun's Ancient Altar recipes", imported >= 10, imported + " imported");
        arcane = altar.getRelative(-10, 0, -10);
        DebugWorld.placeSlimefun(arcane, ItemKeys.slimefunId("ARCANE_ALTAR"), this::remember);
        for (int[] o : new int[][] { { 2, 0 }, { 2, 2 }, { 0, 2 }, { -2, 2 }, { -2, 0 }, { -2, -2 }, { 0, -2 }, { 2, -2 } }) {
            DebugWorld.placeSlimefun(arcane.getRelative(o[0], 0, o[1]), ItemKeys.slimefunId("ARCANE_PEDESTAL"), this::remember);
        }
        arcaneRecipe = altarItem.recipes().stream().filter(r -> r.source().equals("Occultech")).findFirst().orElse(null);
    }

    private void startArcaneInfusion() {
        OcMenu menu = arcane == null ? null : OcBlocks.getInventory(arcane);
        if (menu == null || arcaneRecipe == null) {
            check("Arcane Altar has a menu and an Occultech recipe", false, "menu " + menu + ", recipe " + arcaneRecipe);
            return;
        }
        int slot = 0;
        for (Map.Entry<String, Integer> need : arcaneRecipe.needs().entrySet()) {
            menu.replaceExistingItem(io.github.amitelia.occultech.items.ArcaneAltar.INPUTS[slot++], DebugWorld.item(need.getKey(), need.getValue()));
        }
        String problem = plugin.registrar().arcaneAltar().tryInfuse(arcane, menu);
        check("Arcane Altar starts an infusion with the ingredients in the middle", problem == null, String.valueOf(problem));
        check("the infusion lays the pentagram on the ground", floorSigils(arcane).contains("ritual_sigil_pentagram"),
            String.valueOf(floorSigils(arcane)));
    }

    /** The floor sigil holograms on a block (their models). */
    private static List<String> floorSigils(Block at) {
        return at.getWorld().getNearbyEntitiesByType(org.bukkit.entity.ItemDisplay.class, at.getLocation().add(0.5, 0.1, 0.5), 1.5).stream()
            .map(d -> d.getItemStack().getItemMeta())
            .filter(meta -> meta != null && meta.hasItemModel() && meta.getItemModel().getKey().startsWith("ritual_sigil"))
            .map(meta -> meta.getItemModel().getKey()).toList();
    }

    private void arcaneResult() {
        OcMenu menu = arcane == null ? null : OcBlocks.getInventory(arcane);
        ItemStack out = menu == null ? null : menu.getItemInSlot(io.github.amitelia.occultech.items.ArcaneAltar.OUTPUT);
        boolean ok = out != null && arcaneRecipe != null && out.isSimilar(arcaneRecipe.output());
        check("Arcane Altar infusion produces the result in about 3s", ok, out == null ? "nothing" : out.getType().toString());
        boolean emptied = menu != null && java.util.Arrays.stream(io.github.amitelia.occultech.items.ArcaneAltar.INPUTS)
            .allMatch(s -> menu.getItemInSlot(s) == null || menu.getItemInSlot(s).getType().isAir());
        check("Arcane Altar used up exactly the recipe's ingredients", emptied, "inputs left over");
        check("the pentagram is gone after the infusion", floorSigils(arcane).isEmpty(), String.valueOf(floorSigils(arcane)));
        check("Floor Sigil registered", OcItem.getById(ItemKeys.slimefunId("FLOOR_SIGIL")) != null, "missing");
        check("every boss has a Hollow Halo style", io.github.amitelia.occultech.items.HaloStyle.values().length >= 19, "too few");
        plugin.rituals().holograms().clear(arcane);
    }

    private void arcaneCrash() {
        OcMenu menu = arcane == null ? null : OcBlocks.getInventory(arcane);
        if (menu == null || arcaneRecipe == null) {
            return;
        }
        var altarItem = plugin.registrar().arcaneAltar();
        menu.replaceExistingItem(io.github.amitelia.occultech.items.ArcaneAltar.OUTPUT, null);
        int slot = 0;
        int put = 0;
        for (Map.Entry<String, Integer> need : arcaneRecipe.needs().entrySet()) {
            menu.replaceExistingItem(io.github.amitelia.occultech.items.ArcaneAltar.INPUTS[slot++], DebugWorld.item(need.getKey(), need.getValue()));
            put += need.getValue();
        }
        check("a second infusion starts", altarItem.tryInfuse(arcane, menu) == null, "did not start");
        altarItem.crashForTest(arcane);    // the server dies mid-infusion
        altarItem.recoverCrashed(arcane);  // ...and the altar loads again
        altarItem.recoverCrashed(arcane);  // a second load gives nothing more
        int back = 0;
        for (int s : io.github.amitelia.occultech.items.ArcaneAltar.INPUTS) {
            ItemStack item = menu.getItemInSlot(s);
            back += item == null || item.getType().isAir() ? 0 : item.getAmount();
        }
        check("a crash mid-infusion gives the ingredients back, once", back == put, put + " put in, " + back + " back");
        for (int s : io.github.amitelia.occultech.items.ArcaneAltar.INPUTS) {
            menu.replaceExistingItem(s, null);
        }
    }

    private void placeNexus() {
        nexus = shrine.getRelative(0, 0, 3);
        DebugWorld.placeSlimefun(nexus, ItemKeys.slimefunId("SERVITOR_NEXUS"), this::remember);
    }

    private void nexusLinked() {
        org.bukkit.Location linked = plugin.servitors().nexusFor(shrine.getLocation());
        check("a Servitor Nexus links the nearby shrine", nexus.getLocation().equals(linked), String.valueOf(linked));
        // a gathering shrine delivers into the Nexus store
        clearStore();
        setContract("GATHER_CONTRACT");
        // Gather takes one stack per action: clear leftovers from earlier steps so ours is the one it finds
        shrine.getWorld().getNearbyEntities(shrine.getLocation(), 8, 4, 8, e -> e instanceof Item).forEach(Entity::remove);
        testDrop = shrine.getWorld().dropItem(shrine.getLocation().add(1.5, 0.5, 1.5), new ItemStack(Material.EMERALD, 3));
        testDrop.setPickupDelay(0);
    }

    private void nexusGathered() {
        OcMenu store = OcBlocks.getInventory(nexus);
        int emeralds = 0;
        for (int slot : io.github.amitelia.occultech.items.ServitorNexus.STORE) {
            ItemStack item = store == null ? null : store.getItemInSlot(slot);
            if (item != null && item.getType() == Material.EMERALD) {
                emeralds += item.getAmount();
            }
        }
        check("gathered items arrive in the Nexus store (nothing is lost)", emeralds == 3 && !testDrop.isValid(),
            emeralds + " in the Nexus, drop " + (testDrop.isValid() ? "still on the ground" : "gone") + ", shrine: "
                + ChatColor.stripColor(org.bukkit.ChatColor.translateAlternateColorCodes('&', plugin.servitors().statusAt(shrine.getLocation()))) + ", contract "
                + plugin.servitors().contractAt(shrine.getLocation()) + ", chunk loaded " + shrine.getChunk().isLoaded()
                + ", tickets " + shrine.getChunk().getPluginChunkTickets().size());
        setContract("HARVEST_CONTRACT");
        plugin.rituals().holograms().clear(nexus);
    }

    private Block testMachine;

    /**
     * Energy and item automation (the Folia readiness pass): an Occult Forge placed through Slimefun is one of its electric
     * machines (energy network, cargo, Networks), and the Servitor stores take items in and out through the storage path
     * cargo nodes and the Networks addon use. Plus the region checks a shrine's work area relies on.
     */
    private void automationLinks() {
        var slimefun = io.github.amitelia.occultech.platform.Platform.slimefun();
        String forgeId = ItemKeys.slimefunId("OCCULT_FORGE");
        testMachine = shrine.getRelative(-2, 0, -2);
        DebugWorld.placeSlimefun(testMachine, forgeId, this::remember);
        if (plugin.customBlocks() != null) {
            plugin.customBlocks().ensure(testMachine, forgeId);
        }
        ItemStack forgeStack = OcItem.getById(forgeId).getItem().clone();
        check("an Occultech block's item carries Slimefun's block id (or Slimefun won't store it when placed)",
            forgeId.equals(io.github.amitelia.occultech.platform.ItemIds.blockOf(forgeStack)),
            String.valueOf(io.github.amitelia.occultech.platform.ItemIds.blockOf(forgeStack)));
        ItemStack plain = OcItem.getById(ItemKeys.slimefunId("WARDED_SILVER")).getItem();
        check("an item that isn't a block carries no block id", io.github.amitelia.occultech.platform.ItemIds.blockOf(plain) == null
            || plain.getType().isBlock(), String.valueOf(io.github.amitelia.occultech.platform.ItemIds.blockOf(plain)));
        boolean placed = slimefun.placeAsSlimefun(testMachine, forgeStack);
        var forge = slimefun.automationAt(testMachine, forgeId);
        check("an Occult Forge placed through Slimefun is kept by Slimefun", placed && forge.stored(), "placed " + placed + ", " + forge);
        check("the Occult Forge takes power from an energy network", forge.energy(), forge.toString());
        check("cargo and Networks reach the Occult Forge", forge.cargo() && forge.networks(), forge.toString());
        int in = slimefun.automationInsert(testMachine, forgeId, new ItemStack(Material.PRISMARINE_CRYSTALS, 8));
        check("items go into the Occult Forge through Slimefun's storage path (cargo, Networks)", in == 8, in + " of 8 went in");

        // the Nexus and shrine were set up from code: hand them to Slimefun as a player's placement (or a chunk load) does
        String nexusId = ItemKeys.slimefunId("SERVITOR_NEXUS");
        String shrineId = ItemKeys.slimefunId("SERVITOR_SHRINE");
        boolean adopted = slimefun.placeAsSlimefun(nexus, OcItem.getById(nexusId).getItem().clone())
            & slimefun.placeAsSlimefun(shrine, OcItem.getById(shrineId).getItem().clone());
        sfcStored.add(nexus);
        sfcStored.add(shrine);
        check("Slimefun stores an Occultech menu block handed to it", adopted && slimefun.isSlimefunBlock(nexus) && slimefun.isSlimefunBlock(shrine),
            "adopted " + adopted);
        var store = slimefun.automationAt(nexus, nexusId);
        check("cargo and Networks reach the Servitor Nexus store", store.cargo() && store.networks(), store.toString());
        int before = nexusCount(Material.LAPIS_LAZULI);
        int put = slimefun.automationInsert(nexus, nexusId, new ItemStack(Material.LAPIS_LAZULI, 20));
        check("cargo puts items into the Nexus store", put == 20 && nexusCount(Material.LAPIS_LAZULI) == before + 20,
            put + " reported, " + (nexusCount(Material.LAPIS_LAZULI) - before) + " arrived");
        ItemStack out = slimefun.automationWithdraw(nexus, nexusId, Material.LAPIS_LAZULI, 64);
        check("cargo takes items out of the Nexus store, never more than it holds",
            out != null && out.getType() == Material.LAPIS_LAZULI && out.getAmount() == before + 20 && nexusCount(Material.LAPIS_LAZULI) == 0,
            (out == null ? "nothing" : out.getAmount() + " " + out.getType()) + " out, " + nexusCount(Material.LAPIS_LAZULI) + " left");
        int contractBefore = OcBlocks.getInventory(shrine) == null ? -1 : (OcBlocks.getInventory(shrine).getItemInSlot(
            io.github.amitelia.occultech.items.ServitorShrine.CONTRACT_SLOT) == null ? 0 : 1);
        int shrineIn = slimefun.automationInsert(shrine, shrineId, new ItemStack(Material.BONE_MEAL, 5));
        ItemStack shrineOut = slimefun.automationWithdraw(shrine, shrineId, Material.BONE_MEAL, 5);
        int contractAfter = OcBlocks.getInventory(shrine) == null ? -1 : (OcBlocks.getInventory(shrine).getItemInSlot(
            io.github.amitelia.occultech.items.ServitorShrine.CONTRACT_SLOT) == null ? 0 : 1);
        check("cargo uses a shrine's store and never its contract slot", shrineIn == 5 && shrineOut != null
            && shrineOut.getType() == Material.BONE_MEAL && shrineOut.getAmount() == 5 && contractBefore == contractAfter,
            shrineIn + " in, " + (shrineOut == null ? "nothing" : shrineOut.getAmount() + " " + shrineOut.getType()) + " out, contract "
                + contractBefore + " -> " + contractAfter);

        // a shrine's work area only reaches chunks its own region holds: an unloaded spot far away is never touched
        org.bukkit.Location far = shrine.getLocation().add(30_000, 0, 30_000);
        boolean farLoaded = far.getWorld().isChunkLoaded(far.getBlockX() >> 4, far.getBlockZ() >> 4);
        check("a work area skips chunks that aren't loaded (and so never loads them)", farLoaded
            || (!io.github.amitelia.occultech.core.Regions.ownsLoaded(far)
                && io.github.amitelia.occultech.core.Regions.nearbyEntities(far, 8, 2, 8, e -> true).isEmpty()
                && !far.getWorld().isChunkLoaded(far.getBlockX() >> 4, far.getBlockZ() >> 4)), "the far chunk was loaded");
        check("the shrine's own area is on its region", io.github.amitelia.occultech.core.Regions.ownsArea(shrine.getLocation(), 2), "not owned");
    }

    private void automationCleanup() {
        if (testMachine == null) {
            return;
        }
        io.github.amitelia.occultech.platform.Platform.slimefun().removeAsSlimefun(testMachine);
        OcBlocks.clearBlockInfo(testMachine);
        testMachine.setType(Material.AIR, false);
        // what the forge held drops when Slimefun forgets it: not a leftover of the test
        testMachine.getWorld().getNearbyEntities(testMachine.getLocation().add(0.5, 0.5, 0.5), 2, 2, 2, e -> e instanceof Item).forEach(Entity::remove);
        check("a machine removed through Slimefun is gone from Slimefun",
            !io.github.amitelia.occultech.platform.Platform.slimefun().automationAt(testMachine, ItemKeys.slimefunId("OCCULT_FORGE")).stored(),
            "still stored");
        testMachine = null;
    }

    private int nexusCount(Material type) {
        OcMenu menu = OcBlocks.getInventory(nexus);
        int count = 0;
        for (int slot : io.github.amitelia.occultech.items.ServitorNexus.STORE) {
            ItemStack item = menu == null ? null : menu.getItemInSlot(slot);
            if (item != null && item.getType() == type) {
                count += item.getAmount();
            }
        }
        return count;
    }

    private void setContract(String id) {
        OcMenu menu = OcBlocks.getInventory(shrine);
        if (menu != null) {
            menu.replaceExistingItem(io.github.amitelia.occultech.items.ServitorShrine.CONTRACT_SLOT, OcItem.getById(ItemKeys.slimefunId(id)).getItem().clone());
        }
    }

    private int storeCount(Material type) {
        OcMenu menu = OcBlocks.getInventory(shrine);
        int count = 0;
        for (int slot : io.github.amitelia.occultech.items.ServitorShrine.STORE) {
            ItemStack item = menu == null ? null : menu.getItemInSlot(slot);
            if (item != null && item.getType() == type) {
                count += item.getAmount();
            }
        }
        return count;
    }

    /** Blocks the test handed to Slimefun's own storage (forgotten again at the end). */
    private final List<Block> sfcStored = new java.util.ArrayList<>();

    private void remember(Block block) {
        previous.putIfAbsent(block, block.getBlockData());
    }

    private void fillAt(Block at, RitualRecipe recipe) {
        Block saved = altar;
        altar = at;
        fill(recipe);
        altar = saved;
    }

    // ------------------------------------------------------------------ helpers

    private void snapshotSlimes() {
        slimesBefore = nearby().stream().filter(e -> e instanceof org.bukkit.entity.AbstractCubeMob).map(Entity::getUniqueId)
            .collect(java.util.stream.Collectors.toSet());
    }

    private void fill(RitualRecipe recipe) {
        boolean centerItem = recipe.center() != null && !recipe.inPlace();
        DebugWorld.setAltarCenter(altar, centerItem ? DebugWorld.item(recipe.center(), 1) : null);
        RitualService.CircleCheck check = rituals.checkCircle(altar).orElseThrow();
        List<int[]> bowls = check.pattern().positionsOf(Circles.OFFERING_BOWL, check.rotation());
        bowls.forEach(offset -> DebugWorld.setBowl(altar.getRelative(offset[0], 0, offset[1]), null));
        int i = 0;
        for (Map.Entry<String, Integer> offering : recipe.offerings().entrySet()) {
            int[] offset = bowls.get(i++);
            DebugWorld.setBowl(altar.getRelative(offset[0], 0, offset[1]), DebugWorld.item(offering.getKey(), offering.getValue()));
        }
    }

    private boolean bowlsEmpty() {
        RitualService.CircleCheck check = rituals.checkCircle(altar).orElseThrow();
        for (int[] offset : check.pattern().positionsOf(Circles.OFFERING_BOWL, check.rotation())) {
            OcMenu menu = OcBlocks.getInventory(altar.getRelative(offset[0], 0, offset[1]));
            ItemStack item = menu == null ? null : menu.getItemInSlot(OfferingBowl.SLOT);
            if (item != null && !item.getType().isAir()) {
                return false;
            }
        }
        return true;
    }

    private String idIn(int slot) {
        OcMenu menu = OcBlocks.getInventory(altar);
        ItemStack item = menu == null ? null : menu.getItemInSlot(slot);
        return item == null || item.getType().isAir() ? null : io.github.amitelia.occultech.platform.ItemIds.of(item);
    }

    private List<Entity> nearby() {
        Block center = testAltar == null ? altar : testAltar;
        return List.copyOf(center.getWorld().getNearbyEntities(center.getLocation(), 30, 24, 30));
    }

    // ------------------------------------------------------------------ Staff Raid

    private io.github.amitelia.occultech.event.RaidArena raidArena;
    private List<BossFight> raidFights = List.of();

    private int raidX;
    private int raidZ;
    /** The arena's chunks, held by coordinates while its steps run (y isn't known before they load). */
    private io.github.amitelia.occultech.event.RaidArena raidHold;

    private void raidArenaPick() {
        World world = altar.getWorld();
        raidX = altar.getX() + 220;
        raidZ = altar.getZ();
        raidHold = new io.github.amitelia.occultech.event.RaidArena(world.getName(), raidX, 0, raidZ, 30);
        raidHold.hold(true);
        stepsAt = new org.bukkit.Location(world, raidX + 0.5, 0, raidZ + 0.5);
    }

    private void raidArenaLeave() {
        stepsAt = null;
        if (raidHold != null) {
            raidHold.hold(false);
            raidHold = null;
        }
    }

    private void raidStart() {
        World world = altar.getWorld();
        int x = raidX;
        int z = raidZ;
        raidArena = new io.github.amitelia.occultech.event.RaidArena(world.getName(), x, world.getHighestBlockYAt(x, z) + 1, z, 30);
        List<String> problems = plugin.raids().begin(raidArena, 3, 9);
        check("a Staff Raid starts at an open-sky arena", problems.isEmpty(), String.join("; ", problems));
        raidFights = plugin.raids().fights();
        check("3 staff slots are filled (targets set by the command)", raidFights.size() == 3, raidFights.size() + " fights");
        check("a second raid can't start alongside", !plugin.raids().begin(raidArena, 3, 9).isEmpty(), "it started");
    }

    private void raidRunning() {
        boolean ok = !raidFights.isEmpty();
        String detail = "";
        for (BossFight fight : raidFights) {
            for (LivingEntity body : fight.bosses()) {
                boolean skinned = body instanceof org.bukkit.entity.Mannequin m && m.getProfile().name() != null;
                double max = body.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue();
                if (!fight.isEvent() || fight.isOver() || !skinned || max > io.github.amitelia.occultech.event.RaidScaling.MAX_BODY_HEALTH) {
                    ok = false;
                    detail = fight.spec().name() + ": event " + fight.isEvent() + ", over " + fight.isOver() + ", skinned " + skinned + ", health " + max;
                }
            }
        }
        check("staff stand as skinned Mannequins in event fights, under the health cap", ok, detail);
        // 9 players over 3 slots: 600 x 3^0.9 = 1615 effective, over the cap, so each body takes a share of each hit
        BossFight solo = raidFights.stream().filter(f -> f.bosses().size() == 1).findFirst().orElse(null);
        check("raid scaling: a body past the cap takes a share of each hit", solo == null
            || Math.abs(solo.bosses().get(0).getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue() - 1000) < 1e-6,
            solo == null ? "-" : String.valueOf(solo.bosses().get(0).getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue()));
    }

    private void raidKillOne() {
        if (!raidFights.isEmpty()) {
            for (LivingEntity body : List.copyOf(raidFights.get(0).bosses())) {
                body.setHealth(0);
            }
        }
    }

    private void raidRefilled() {
        List<BossFight> now = plugin.raids().fights();
        check("a beaten staff member counts as a kill", plugin.raids().kills() == 1, plugin.raids().kills() + " kills");
        check("their slot is filled again by someone new", now.size() == 3 && !now.contains(raidFights.isEmpty() ? null : raidFights.get(0)),
            now.size() + " fights");
        raidFights = now;
    }

    private void raidStop() {
        plugin.raids().stop();
        check("stopping the raid dismisses everyone on the floor", raidFights.stream().allMatch(f -> f.isOver()
            && f.result() == BossFight.Result.DISMISSED) && !plugin.raids().running(), "still running");
    }

    private void raidCleanedUp() {
        org.bukkit.Location center = raidArena.center();
        long left = center.getWorld().getNearbyEntities(center, 40, 20, 40).stream().filter(Keys::isSummoned).count();
        check("nothing of the raid is left in its arena", left == 0, left + " entities");
    }

    /** Session E2: the six archetypes. */
    private void archetypesGraded() {
        List<Balance.Grade> grades = Balance.grades(plugin, 1);
        List<String> missing = new java.util.ArrayList<>();
        List<String> ids = new java.util.ArrayList<>(List.of("RAID_DEV", "RAID_ABUSING", "RAID_FM", "RAID_BUILDER",
            "RAID_S4MURAI", "RAID_CHARLES", "RAID_PYR0", "RAID_PAIR", "RAID_DWARF", "RAID_BEE", "RAID_BAT", "RAID_JENN", "RAID_GRIFFON",
            "RAID_RAVEN", "RAID_JOLLY", "RAID_TOOLKIT", "RAID_COUNCIL", "RAID_GOOB", "RAID_GRUMPY", "RAID_AMYA", "RAID_YAHOO", "RAID_SUCKEDBEAN"));
        for (io.github.amitelia.occultech.event.Archetype archetype : io.github.amitelia.occultech.event.Archetype.values()) {
            ids.add("RAID_" + archetype.name());
        }
        for (String id : ids) {
            if (grades.stream().noneMatch(g -> g.mechanic().bossId().equals(id) && g.tier() == io.github.amitelia.occultech.event.RaidService.BENCHMARK_TIER)) {
                missing.add(id);
            }
        }
        check("every raid archetype's and signature's attacks are graded against netherite", missing.isEmpty(), "none for " + missing);
    }

    private void archetypesSpawn() {
        io.github.amitelia.occultech.event.Archetype[] all = io.github.amitelia.occultech.event.Archetype.values();
        List<double[]> spots = io.github.amitelia.occultech.event.RaidScaling.spots(all.length, raidArena.radius());
        List<BossFight> made = new java.util.ArrayList<>();
        for (int i = 0; i < all.length; i++) {
            var member = new io.github.amitelia.occultech.event.StaffMember("Test" + i, all[i].name().toLowerCase(), "Test", "S4MURAI", all[i],
                List.of(), null, 1);
            List<io.github.amitelia.occultech.event.StaffMember> slot = List.of(member);
            made.add(bosses.startEvent(io.github.amitelia.occultech.event.StaffBehavior.blueprint(slot, 600),
                io.github.amitelia.occultech.event.StaffBehavior.spec(slot, 12), raidArena.floor(spots.get(i)[0], spots.get(i)[1])));
        }
        raidFights = made;
        check("one staff member of each archetype steps onto the floor", made.size() == all.length && made.stream().allMatch(f -> f.bosses().size() == 1),
            made.size() + " fights");
    }

    /** Session E3: the first signatures, on the real roster entries. */
    private final Map<BossFight, io.github.amitelia.occultech.event.StaffBehavior> signatureStaff = new LinkedHashMap<>();

    private void signaturesSpawn() {
        List<String> names = List.of("mrtroxy", "abusingytrank", "fm_radio416", "atlasleft", "s4murai", "charlesfinley", "pyr0xite",
            "mrlonelydwarf", "earlthedwarf", "konthejester", "bee_grand", "nasty_bat", "griffon_master", "jenn_vixen", "iamniixx",
            "jollydiger", "serapph", "goobtbh", "oldegrumpy", "amya_03", "yahooflop", "suckedbean");
        List<double[]> spots = io.github.amitelia.occultech.event.RaidScaling.spots(names.size(), raidArena.radius());
        List<BossFight> made = new java.util.ArrayList<>();
        signatureStaff.clear();
        for (int i = 0; i < names.size(); i++) {
            var member = plugin.raids().roster().members().get(names.get(i));
            if (member == null) {
                check("roster has " + names.get(i), false, "missing from config raid.roster");
                continue;
            }
            List<io.github.amitelia.occultech.event.StaffMember> slot = member.partner() == null ? List.of(member)
                : List.of(member, plugin.raids().roster().members().get(member.partner().toLowerCase()));
            io.github.amitelia.occultech.event.StaffBehavior[] staff = new io.github.amitelia.occultech.event.StaffBehavior[1];
            io.github.amitelia.occultech.boss.BossBlueprint blueprint = new io.github.amitelia.occultech.boss.BossBlueprint(
                io.github.amitelia.occultech.event.StaffBehavior.ID, io.github.amitelia.occultech.event.StaffBehavior.class,
                f -> staff[0] = new io.github.amitelia.occultech.event.StaffBehavior(f, slot, 600));
            BossFight fight = bosses.startEvent(blueprint, io.github.amitelia.occultech.event.StaffBehavior.spec(slot, 12),
                raidArena.floor(spots.get(i)[0], spots.get(i)[1]));
            made.add(fight);
            signatureStaff.put(fight, staff[0]);
        }
        raidFights = made;
        List<String> carried = signatureStaff.values().stream().map(s -> s.members().get(0).display() + " " + s.signatureIds()).toList();
        long built = signatureStaff.values().stream().mapToLong(s -> s.signatureIds().size()).sum();
        // E3: MrTroxy 3, Abusing 2, FM 1, Atlas 2; E4: S4MURAI 3, Charles 4, pyr0 4, mrlonelydwarf 1, Earl 3 + Sam 4;
        // E5: Kon, bee_grand, Bat, Griffon, Jenn, Nick, Raven 1 each, Jolly 3; E10: goob, OldeGrumpy, Amya, YahooFlop, SuckedBean 1 each
        check("every signature staff member carries their signatures", built == 42, built + ": " + String.join("; ", carried));
        boolean mounted = signatureStaff.entrySet().stream().anyMatch(e -> e.getValue().members().get(0).name().equals("Griffon_Master")
            && e.getKey().bosses().get(0).getVehicle() instanceof org.bukkit.entity.Horse);
        check("Griffon starts on horseback", mounted, "not mounted");
        boolean safeHorse = signatureStaff.keySet().stream().flatMap(f -> f.bosses().stream())
            .filter(b -> b.getVehicle() instanceof org.bukkit.entity.Horse).allMatch(b -> Keys.isUnhittable(b.getVehicle()));
        check("Griffon's horse can't be hurt (hit the rider)", mounted && safeHorse, "the horse can be hit");
        BossFight pair = made.stream().filter(f -> f.bosses().size() == 2).findFirst().orElse(null);
        double earlScale = pair == null ? -1 : pair.bosses().get(0).getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue();
        check("Earl and Sam share one slot, Earl small", pair != null && Math.abs(earlScale - 0.7) < 1e-6, "scale " + earlScale);
    }

    /** Session E8: test tools. */
    private void lineupStart() {
        List<String> problems = plugin.raids().begin(raidArena, null, 9, List.of("Kon", "pyr0", "Earl"));
        List<String> names = plugin.raids().fights().stream().map(f -> f.spec().name()).sorted().toList();
        check("stage 1 with a line-up puts exactly those staff on the floor", problems.isEmpty()
            && names.equals(List.of("Earl & Sam", "Kon", "pyr0")), String.join("; ", problems) + " " + names);
    }

    private int rosterSlots;

    private void wholeRosterStart() {
        var slots = plugin.raids().roster().slots();
        List<double[]> spots = io.github.amitelia.occultech.event.RaidScaling.spots(slots.size(), raidArena.radius());
        List<String> problems = new java.util.ArrayList<>();
        for (int i = 0; i < slots.size(); i++) {
            org.bukkit.Location at = raidArena.floor(spots.get(i)[0], spots.get(i)[1]).getLocation().add(0.5, 1, 0.5);
            problems.addAll(plugin.raids().spawnTest(slots.get(i).get(0).name(), at, 3));
        }
        rosterSlots = slots.size();
        check("the whole roster (" + slots.size() + " slots) spawns at once", problems.isEmpty(), String.join("; ", problems));
    }

    private void wholeRosterRan() {
        long running = bosses.fights().stream().filter(f -> f.isEvent() && !f.isOver()).count();
        double cost = plugin.raids().eventMsPerTick();
        check("the whole roster runs together for 10 s", running == rosterSlots, running + " of " + rosterSlots + " running");
        check(String.format(java.util.Locale.ROOT, "...within the raid's performance budget (%.2f ms a tick of %.1f)", cost,
            io.github.amitelia.occultech.event.RaidService.BUDGET_MS), cost <= io.github.amitelia.occultech.event.RaidService.BUDGET_MS,
            String.join(" | ", plugin.raids().perf()));
    }

    private void councilBandStart() {
        List<String> problems = plugin.raids().beginCouncil(raidArena, 25, 3);
        BossFight fight = plugin.raids().council();
        double share = fight != null && fight.behavior() instanceof io.github.amitelia.occultech.event.CouncilBehavior c ? c.poolFraction() : -1;
        check("stage 2 at band 3 starts the Council at 20% of its bar", problems.isEmpty() && Math.abs(share - 0.2) < 0.01,
            String.join("; ", problems) + " share " + share);
    }

    private void councilBandRan() {
        BossFight fight = plugin.raids().council();
        if (fight == null || !(fight.behavior() instanceof io.github.amitelia.occultech.event.CouncilBehavior council)) {
            check("the Council runs at its last pace band", false, "no council");
            return;
        }
        check("the Council runs at its last pace band, several mechanics at once", council.paceBand() == 2 && council.majorsLaunched() >= 2,
            "band " + (council.paceBand() + 1) + ", " + council.majorsLaunched() + " mechanics");
    }

    /** Session E7: the Council. */
    private BossFight council;

    private void councilStart() {
        List<String> problems = plugin.raids().begin(raidArena, 2, 9);
        plugin.raids().skip();   // straight to Act 2
        council = plugin.raids().council();
        boolean three = council != null && council.bosses().size() == 3
            && council.bosses().stream().allMatch(b -> b instanceof org.bukkit.entity.Mannequin);
        check("skipping Act 1 brings the Council: three skinned bodies in one fight", problems.isEmpty() && three,
            String.join("; ", problems) + (council == null ? " no council" : " " + council.bosses().size() + " bodies"));
        if (council != null) {
            double scale = council.bosses().get(0).getAttribute(org.bukkit.attribute.Attribute.SCALE).getValue();
            check("X is a giant", scale >= 5, "scale " + scale);
        }
    }

    private void councilShares() {
        if (council == null || !(council.behavior() instanceof io.github.amitelia.occultech.event.CouncilBehavior behavior)) {
            check("the Council shares one health pool", false, "no council");
            return;
        }
        LivingEntity x = council.bosses().get(0);
        // a quarter of the pool, all on X
        behavior.strike(x, behavior.poolSize() * 0.25);
        List<Double> shares = council.bosses().stream()
            .map(b -> b.getHealth() / b.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue()).toList();
        boolean even = shares.stream().allMatch(s -> Math.abs(s - 0.75) < 0.01);
        check("a hit on one Council member comes off everyone's shared bar", even && Math.abs(behavior.poolFraction() - 0.75) < 0.01, shares.toString());
    }

    private void councilRan() {
        boolean running = council != null && !council.isOver();
        int majors = running && council.behavior() instanceof io.github.amitelia.occultech.event.CouncilBehavior b ? b.majorsLaunched() : 0;
        check("the Council fights for 10 s and runs its raid mechanics", running && majors >= 1,
            (council == null ? "no council" : council.result() + ", " + majors + " mechanics"));
    }

    private void councilFalls() {
        if (council != null && council.behavior() instanceof io.github.amitelia.occultech.event.CouncilBehavior behavior) {
            behavior.strike(council.bosses().get(1), behavior.poolSize());
        }
    }

    private void councilWon() {
        check("emptying the bar fells all three at once and wins the raid", council != null && council.result() == BossFight.Result.VICTORY
            && !plugin.raids().running(), (council == null ? "no council" : council.result() + ", raid running " + plugin.raids().running()));
    }

    /** Session E6: Act 2's toolkit, on its own. */
    private void toolkitStart() {
        List<String> problems = plugin.raids().startDemo(raidArena, null, "all", 3);
        check("the raid toolkit demo starts at the arena", problems.isEmpty() && plugin.raids().demo() != null, String.join("; ", problems));
    }

    private void toolkitRan() {
        BossFight demo = plugin.raids().demo();
        // nobody to mark here, so markers skip; soak circles, barriers, lasers and rings go off
        check("the toolkit sets off its hazards and keeps running", demo != null && !demo.isOver() && plugin.raids().demoLaunched() >= 3,
            (demo == null ? "no demo" : demo.result() + ", " + plugin.raids().demoLaunched() + " launched"));
    }

    private void signaturesRan() {
        ranFor10s("every signature runs for 10 s without failing");
        boolean stillMounted = signatureStaff.entrySet().stream().anyMatch(e -> e.getValue().members().get(0).name().equals("Griffon_Master")
            && e.getKey().bosses().get(0).getVehicle() instanceof org.bukkit.entity.Horse);
        check("Griffon is still in the saddle after 10 s", stillMounted, "dismounted");
        List<String> problems = plugin.raids().spawnTest("Kon", raidArena.center(), 3);
        int cleared = plugin.raids().clearTests();
        check("/occultech event spawn <name> spawns one staff member by display name, and spawn clear removes them",
            problems.isEmpty() && cleared == 1, String.join("; ", problems) + ", cleared " + cleared);
    }

    private void archetypesRan() {
        ranFor10s("every archetype runs its kit for 10 s without failing");
    }

    private void ranFor10s(String name) {
        List<String> broken = raidFights.stream().filter(f -> f.isOver() || f.elapsed() < 100)
            .map(f -> f.spec().name() + " " + f.result() + " at " + f.elapsed()).toList();
        check(name, broken.isEmpty(), String.join("; ", broken));
    }

    private void archetypesEnded() {
        check("every archetype can be beaten", raidFights.stream().allMatch(f -> f.result() == BossFight.Result.VICTORY),
            raidFights.stream().map(f -> String.valueOf(f.result())).toList().toString());
        raidCleanedUp();
    }

    private void finish() {
        holdTestArea(false);
        // blocks the test handed to Slimefun: Slimefun forgets them (what it drops for them is not a leftover)
        for (Block block : sfcStored) {
            io.github.amitelia.occultech.platform.Platform.slimefun().removeAsSlimefun(block);
            block.getWorld().getNearbyEntities(block.getLocation().add(0.5, 0.5, 0.5), 2, 2, 2, e -> e instanceof Item).forEach(Entity::remove);
        }
        sfcStored.clear();
        for (Block block : previous.keySet()) {
            DebugWorld.emptyMenu(block);
            OcBlocks.clearBlockInfo(block);
        }
        previous.forEach((block, data) -> block.setBlockData(data, false));
        if (chunk != null) {
            io.github.amitelia.occultech.core.ChunkHolds.release(chunk);
        }
        if (chunk2 != null) {
            io.github.amitelia.occultech.core.ChunkHolds.release(chunk2);
        }
        if (chunk3 != null) {
            io.github.amitelia.occultech.core.ChunkHolds.release(chunk3);
        }
        if (chunk4 != null) {
            io.github.amitelia.occultech.core.ChunkHolds.release(chunk4);
        }
        bosses.setAwayRules(true);
        bosses.setAwaySeconds(plugin.getConfig().getInt("bosses.away-seconds", 180));
        say((failed == 0 ? "&a" : "&c") + "[Occultech] Self-test finished: " + passed + " passed, " + failed + " failed.");
    }

    private void then(long delay, Runnable action) {
        steps.add(new Step(delay, action));
    }

    private void next() {
        Step step = steps.poll();
        if (step == null) {
            stepsAt = null;
            if (raidHold != null) {
                raidHold.hold(false);
                raidHold = null;
            }
            if (io.github.amitelia.occultech.core.Tasks.owns(anchor())) {
                finish();
            } else {
                io.github.amitelia.occultech.core.Tasks.at(anchor(), this::finish);
            }
            return;
        }
        io.github.amitelia.occultech.core.Tasks.at(stepsAt != null ? stepsAt : anchor(), () -> {
            try {
                step.action().run();
            } catch (RuntimeException e) {
                check("step threw no exception", false, e.toString());
                plugin.getLogger().log(java.util.logging.Level.WARNING, "Self-test step failed", e);
            }
            next();
        }, Math.max(1, step.delay()));
    }

    private void check(String name, boolean ok, String detail) {
        if (ok) {
            passed++;
            say("&a  PASS &7" + name);
        } else {
            failed++;
            say("&c  FAIL &7" + name + " &8(" + detail + ")");
        }
    }

    private void say(String message) {
        sender.sendMessage(ChatColor.translateAlternateColorCodes('&', message));
    }
}
