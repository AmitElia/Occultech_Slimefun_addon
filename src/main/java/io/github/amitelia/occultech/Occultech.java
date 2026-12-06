package io.github.amitelia.occultech;

import java.io.IOException;
import java.io.InputStream;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;

import org.bukkit.NamespacedKey;
import org.bukkit.plugin.java.JavaPlugin;

import io.github.amitelia.occultech.boss.BossService;
import io.github.amitelia.occultech.boss.tier0.Tier0Bosses;
import io.github.amitelia.occultech.boss.tier1.Tier1Bosses;
import io.github.amitelia.occultech.boss.tier2.Tier2Bosses;
import io.github.amitelia.occultech.boss.tier3.Tier3Bosses;
import io.github.amitelia.occultech.content.ItemCatalog;
import io.github.amitelia.occultech.debug.OccultechCommand;
import io.github.amitelia.occultech.items.DecorationService;
import io.github.amitelia.occultech.items.GearListener;
import io.github.amitelia.occultech.items.HeldWeapons;
import io.github.amitelia.occultech.items.MinionService;
import io.github.amitelia.occultech.items.OccultechFightHooks;
import io.github.amitelia.occultech.items.RitualService;
import io.github.amitelia.occultech.items.ServitorService;
import io.github.amitelia.occultech.items.WeaponListener;
import io.github.amitelia.occultech.setup.ContentRegistrar;

public final class Occultech extends JavaPlugin {

    private static Occultech instance;

    private ItemCatalog catalog;
    private BossService bosses;
    private io.github.amitelia.occultech.event.RaidService raids;
    private RitualService rituals;
    private ServitorService servitors;
    private MinionService minions;
    private DecorationService decorations;
    @javax.annotation.Nullable
    private io.github.amitelia.occultech.decor.LavaLamps lavaLamps;
    private io.github.amitelia.occultech.decor.Strobes strobes;
    private io.github.amitelia.occultech.decor.FogMachines fogMachines;
    private io.github.amitelia.occultech.items.TalismanService talismans;
    private ContentRegistrar registrar;
    private io.github.amitelia.occultech.platform.BlockRuntime blockRuntime;
    private io.github.amitelia.occultech.pack.ResourcePackService resourcePack;
    private io.github.amitelia.occultech.items.BlockSkinService skins;
    private io.github.amitelia.occultech.items.CustomBlockService customBlocks;

    @Override
    public void onEnable() {
        instance = this;
        io.github.amitelia.occultech.core.Tasks.init(this);
        io.github.amitelia.occultech.core.ChunkHolds.init(this);
        saveDefaultConfig();
        // add settings introduced by newer versions to an existing config.yml
        getConfig().options().copyDefaults(true);
        saveConfig();

        try (InputStream in = getResource("recipes.yml")) {
            if (in == null) {
                throw new IllegalStateException("recipes.yml is missing from the jar");
            }
            catalog = ItemCatalog.load(in);
        } catch (IOException e) {
            throw new IllegalStateException("Could not read recipes.yml", e);
        }

        OccultechFightHooks hooks = new OccultechFightHooks();
        bosses = new BossService(this, hooks);
        bosses.setHealthScaling(getConfig().getDouble("bosses.health-multiplier", 1.0), new io.github.amitelia.occultech.boss.GroupScaling(
            getConfig().getDouble("bosses.group-scaling", 0.45), getConfig().getDouble("bosses.group-exponent", 0.75),
            getConfig().getInt("bosses.group-cap", 5)));
        bosses.setMinFightDistance(getConfig().getDouble("bosses.min-fight-distance", 96));
        bosses.setAwaySeconds(getConfig().getInt("bosses.away-seconds", 180));
        String bodyMode = getConfig().getString("bosses.bodies", "auto");
        if (!java.util.Set.of("auto", "vanilla", "mythic").contains(bodyMode.toLowerCase(java.util.Locale.ROOT))) {
            getLogger().warning("Unknown bosses.bodies mode " + bodyMode + "; using vanilla");
            bodyMode = "vanilla";
        }
        if (getServer().getPluginManager().isPluginEnabled("MythicMobs")) {
            try {
                boolean packChanged = io.github.amitelia.occultech.integration.mythic.MythicPackInstaller.install(this);
                new io.lumine.mythic.core.skills.CustomComponentRegistry(this,
                    "io.github.amitelia.occultech.integration.mythic");
                getServer().getPluginManager().registerEvents(
                    new io.github.amitelia.occultech.integration.mythic.MythicReloadWatch(this, bosses), this);
                if (!"vanilla".equalsIgnoreCase(bodyMode)) {
                    bosses.setBody(new io.github.amitelia.occultech.integration.mythic.MythicBody(this, bodyMode));
                }
                if (packChanged) {
                    io.github.amitelia.occultech.core.Tasks.global(() ->
                        getServer().dispatchCommand(getServer().getConsoleSender(), "mythicmobs reload"));
                }
            } catch (IOException | LinkageError e) {
                getLogger().warning("Mythic integration unavailable; using vanilla bodies: " + e);
            }
        } else if ("mythic".equalsIgnoreCase(bodyMode)) {
            getLogger().warning("bosses.bodies is mythic, but MythicMobs is absent; using vanilla bodies");
        }
        if (getServer().getPluginManager().isPluginEnabled("BetterModel")) {
            try {
                if (io.github.amitelia.occultech.integration.mythic.MythicPackInstaller.installModels(this)) {
                    // BetterModel normally loads its models after every plugin is enabled; reload only if it already had
                    io.github.amitelia.occultech.core.Tasks.global(() -> {
                        if (!io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.available("occultech_volley")) {
                            getServer().dispatchCommand(getServer().getConsoleSender(), "bettermodel reload");
                        }
                    });
                }
            } catch (IOException | LinkageError e) {
                getLogger().warning("Could not install the boss models into BetterModel: " + e);
            }
            try {
                getServer().getPluginManager().registerEvents(
                    new io.github.amitelia.occultech.integration.mythic.HitBoxFireGuard(), this);
            } catch (LinkageError e) {
                getLogger().warning("BetterModel hitbox fire guard unavailable: " + e);
            }
        }
        Tier0Bosses.all().forEach(bosses::register);
        Tier1Bosses.all().forEach(bosses::register);
        Tier2Bosses.all().forEach(bosses::register);
        Tier3Bosses.all().forEach(bosses::register);
        rituals = new RitualService(this, bosses, hooks);
        servitors = new ServitorService(this);
        minions = new MinionService(this);
        decorations = new DecorationService(this);
        talismans = new io.github.amitelia.occultech.items.TalismanService(this);
        servitors.setRituals(rituals);
        resourcePack = new io.github.amitelia.occultech.pack.ResourcePackService(this);
        resourcePack.load();
        io.github.amitelia.occultech.boss.FloorDecals.enable(this, resourcePack.hasSigils());   // boss-fight floor markings
        // custom blocks before the items: a custom block's item is made of the block state it places (no blink)
        customBlocks = new io.github.amitelia.occultech.items.CustomBlockService(this, resourcePack);
        customBlocks.start();
        // Slimefun is SlimeFunCore (the ANO server's Folia rewrite); placed blocks are Occultech's own (BlockRuntime)
        io.github.amitelia.occultech.platform.Platform.set(new io.github.amitelia.occultech.platform.sfcore.SfcBridge(this));
        registrar = new ContentRegistrar(this, catalog, rituals);
        registrar.registerAll();
        registrar.problems().forEach(problem -> getLogger().warning("Content problem: " + problem));
        io.github.amitelia.occultech.platform.Platform.slimefun().register(io.github.amitelia.occultech.platform.OcItem.all(),
            registrar.researches());
        blockRuntime = new io.github.amitelia.occultech.platform.BlockRuntime();
        blockRuntime.start(this);

        bosses.start();
        raids = new io.github.amitelia.occultech.event.RaidService(this, bosses);
        raids.start();
        resourcePack.start();
        skins = new io.github.amitelia.occultech.items.BlockSkinService(this, resourcePack, customBlocks);
        skins.start();
        getServer().getPluginManager().registerEvents(new io.github.amitelia.occultech.core.ClearLagGuard(), this);
        getServer().getPluginManager().registerEvents(new io.github.amitelia.occultech.debug.ShowcaseButtons(this), this);
        getServer().getPluginManager().registerEvents(new io.github.amitelia.occultech.items.CircleGuard(rituals), this);
        getServer().getPluginManager().registerEvents(new WeaponListener(this), this);
        getServer().getPluginManager().registerEvents(new GearListener(this), this);
        getServer().getPluginManager().registerEvents(new HeldWeapons(this), this);
        getServer().getPluginManager().registerEvents(new io.github.amitelia.occultech.items.HollowGearListener(this), this);
        getServer().getPluginManager().registerEvents(new io.github.amitelia.occultech.items.CosmeticListener(decorations), this);
        if (getServer().getPluginManager().isPluginEnabled("BetterModel")) {
            try {
                // decor blocks drawn by BetterModel (no MythicMobs needed)
                lavaLamps = new io.github.amitelia.occultech.decor.LavaLamps(this,
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals::prop, resourcePack::modelFor);
                getServer().getPluginManager().registerEvents(lavaLamps, this);
                lavaLamps.start();
            } catch (LinkageError e) {
                getLogger().warning("Lava lamps unavailable: " + e);
                lavaLamps = null;
            }
            try {
                strobes = new io.github.amitelia.occultech.decor.Strobes(this,
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals::prop, resourcePack::modelFor);
                getServer().getPluginManager().registerEvents(strobes, this);
                strobes.start();
            } catch (LinkageError e) {
                getLogger().warning("Strobes unavailable: " + e);
                strobes = null;
            }
            try {
                fogMachines = new io.github.amitelia.occultech.decor.FogMachines(this,
                    io.github.amitelia.occultech.integration.mythic.BetterModelVisuals::prop, resourcePack::modelFor);
                getServer().getPluginManager().registerEvents(fogMachines, this);
                fogMachines.start();
            } catch (LinkageError e) {
                getLogger().warning("Fog machines unavailable: " + e);
                fogMachines = null;
            }
        }
        getCommand("occultech").setExecutor(new OccultechCommand(this));
        io.github.amitelia.occultech.debug.OccultechCommand.startShowcaseLoop(this);

        getLogger().info("Occultech enabled: " + registrar.stacks().size() + " items, " + rituals.recipes().size()
            + " rituals, " + registrar.researchCount() + " researches - the circles are listening.");
    }

    @Override
    public void onDisable() {
        if (rituals != null) {
            rituals.shutdown();
        }
        if (raids != null) {
            raids.shutdown();   // before the bosses: its fights end as dismissed, not as a shutdown to resume
        }
        if (bosses != null) {
            bosses.shutdown();
        }
        if (servitors != null) {
            servitors.shutdown();
        }
        if (minions != null) {
            minions.shutdown();
        }
        if (decorations != null) {
            decorations.shutdown();
        }
        if (lavaLamps != null) {
            lavaLamps.shutdown();
        }
        if (strobes != null) {
            strobes.shutdown();
        }
        if (fogMachines != null) {
            fogMachines.shutdown();
        }
        if (talismans != null) {
            talismans.shutdown();
        }
        if (resourcePack != null) {
            resourcePack.shutdown();
        }
        if (registrar != null && registrar.arcaneAltar() != null) {
            registrar.arcaneAltar().shutdown();
        }
        if (blockRuntime != null) {
            blockRuntime.shutdown();   // last: everything above may still put items back into block menus
        }
        instance = null;
    }

    @Nonnull
    public static Occultech instance() {
        return instance;
    }

    @Nonnull
    public static NamespacedKey key(@Nonnull String id) {
        return new NamespacedKey(instance, id);
    }

    @Nonnull
    public ItemCatalog catalog() {
        return catalog;
    }

    @Nonnull
    public RitualService rituals() {
        return rituals;
    }

    /** The Staff Raid (server-wide event). */
    public io.github.amitelia.occultech.event.RaidService raids() {
        return raids;
    }

    @Nonnull
    public ServitorService servitors() {
        return servitors;
    }

    @Nonnull
    public MinionService minions() {
        return minions;
    }

    @Nonnull
    /** The lava lamps, or null without BetterModel. */
    @javax.annotation.Nullable
    public io.github.amitelia.occultech.decor.LavaLamps lavaLamps() {
        return lavaLamps;
    }

    /** The strobe lights, or null without BetterModel. */
    @javax.annotation.Nullable
    public io.github.amitelia.occultech.decor.Strobes strobes() {
        return strobes;
    }

    /** The fog machines, or null without BetterModel. */
    @javax.annotation.Nullable
    public io.github.amitelia.occultech.decor.FogMachines fogMachines() {
        return fogMachines;
    }

    public DecorationService decorations() {
        return decorations;
    }

    @Nonnull
    @javax.annotation.Nullable
    public io.github.amitelia.occultech.items.CustomBlockService customBlocks() {
        return customBlocks;
    }

    public io.github.amitelia.occultech.items.BlockSkinService skins() {
        return skins;
    }

    public io.github.amitelia.occultech.pack.ResourcePackService resourcePack() {
        return resourcePack;
    }

    public BossService bosses() {
        return bosses;
    }

    public ContentRegistrar registrar() {
        return registrar;
    }

}
