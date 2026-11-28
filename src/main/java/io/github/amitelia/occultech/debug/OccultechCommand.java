package io.github.amitelia.occultech.debug;

import org.bukkit.inventory.ItemStack;

import java.util.List;

import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.command.BlockCommandSender;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;

import io.github.amitelia.occultech.Occultech;
import io.github.amitelia.occultech.platform.OcBlocks;
import io.github.amitelia.occultech.platform.OcMenu;

/**
 * {@code /occultech} admin command:
 * <ul>
 * <li>{@code selftest}: in-game integration test (console friendly)</li>
 * <li>{@code showcase}: (re)build the item wall and ready-to-summon circles near spawn</li>
 * <li>{@code showcase clear}: remove the showcase and restore the original blocks</li>
 * <li>{@code studio <armor|weapons|machines|cosmetics|rituals> [next|prev|N]}, {@code studio stop}: the showcase studios'
 * camera (see {@link StudioCamera})</li>
 * <li>{@code restock <x> <y> <z> <BOSS_ID>}: refill a circle's altar and bowls for a boss (showcase buttons)</li>
 * <li>{@code inspect <x> <y> <z>}: print a Slimefun block's id and menu contents (debugging)</li>
 * <li>{@code unlockhalos <player>}: unlock every Hollow Halo style for a player (operators always have them)</li>
 * <li>{@code event ...}: the Staff Raid (see {@link io.github.amitelia.occultech.event.RaidCommand})</li>
 * </ul>
 */
public final class OccultechCommand implements TabExecutor {

    private final Occultech plugin;

    public OccultechCommand(Occultech plugin) {
        this.plugin = plugin;
    }

    /** Keeps the showcase's machine and contract demos running (a no-op without a showcase). */
    public static void startShowcaseLoop(Occultech plugin) {
        new ShowcaseLoop(plugin);
    }

    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        // Folia: commands come in on the global thread, which can't touch the world; run them on the region that owns
        // the player (or, from the console, spawn), where the self-test, showcase and block tools work
        if (io.github.amitelia.occultech.core.Tasks.folia()) {
            Runnable work = () -> handle(sender, command, label, args);
            org.bukkit.entity.Player target = targetPlayer(args);
            if (target != null) {
                io.github.amitelia.occultech.core.Tasks.on(target, work);   // gives and unlocks touch that player
                return true;
            }
            org.bukkit.Location at = targetLocation(sender, args);
            if (at == null) {
                at = sender instanceof org.bukkit.entity.Entity entity ? entity.getLocation()
                    : sender instanceof BlockCommandSender block ? block.getBlock().getLocation()
                    : org.bukkit.Bukkit.getWorlds().get(0).getSpawnLocation();
            }
            io.github.amitelia.occultech.core.Tasks.at(at, work);
            return true;
        }
        return handle(sender, command, label, args);
    }

    /** Folia: the player a command acts on (gives, halo unlocks, the fog test on someone), or null. */
    @javax.annotation.Nullable
    private static org.bukkit.entity.Player targetPlayer(String[] args) {
        String sub = args.length > 0 ? args[0].toLowerCase(java.util.Locale.ROOT) : "";
        String name = null;
        if ((sub.equals("lamp") || sub.equals("strobe") || sub.equals("fog")) && args.length >= 3 && args[1].equalsIgnoreCase("give")) {
            name = args[2];
        } else if (sub.equals("unlockhalos") && args.length == 2) {
            name = args[1];
        } else if (sub.equals("fogtest") && args.length >= 4 && !args[3].equalsIgnoreCase("at")) {
            name = args[3];
        }
        return name == null ? null : Bukkit.getPlayerExact(name);
    }

    /** Folia: the place a command works at (coordinates it names, a fight it ends), or null for where the sender is. */
    @javax.annotation.Nullable
    private org.bukkit.Location targetLocation(CommandSender sender, String[] args) {
        String sub = args.length > 0 ? args[0].toLowerCase(java.util.Locale.ROOT) : "";
        World world = sender instanceof BlockCommandSender block ? block.getBlock().getWorld()
            : sender instanceof org.bukkit.entity.Entity entity ? entity.getWorld() : Bukkit.getWorlds().get(0);
        if (sub.equals("showcase") || sub.equals("selftest")) {
            return Bukkit.getWorlds().get(0).getSpawnLocation();   // both work next to spawn
        }
        try {
            if ((sub.equals("begin") && args.length == 4) || (sub.equals("restock") && args.length == 5)
                || (sub.equals("inspect") && args.length == 4) || (sub.equals("setslot") && args.length >= 6)) {
                return new org.bukkit.Location(world, Integer.parseInt(args[1]), Integer.parseInt(args[2]), Integer.parseInt(args[3]));
            }
            if (sub.equals("fogtest") && args.length >= 8 && args[3].equalsIgnoreCase("at")) {
                return new org.bukkit.Location(world, Integer.parseInt(args[4]), Integer.parseInt(args[5]), Integer.parseInt(args[6]));
            }
            if (sub.equals("fights") && args.length == 3 && args[1].equalsIgnoreCase("end")) {
                List<io.github.amitelia.occultech.boss.BossFight> fights = List.copyOf(plugin.rituals().bosses().fights());
                return fights.get(Integer.parseInt(args[2]) - 1).center();
            }
        } catch (RuntimeException e) {
            return null;   // bad numbers: the command itself reports them
        }
        return null;
    }

    private boolean handle(CommandSender sender, Command command, String label, String[] args) {
        if (args.length == 1 && args[0].equalsIgnoreCase("selftest")) {
            new SelfTest(plugin, sender).run();
            return true;
        }
        if (args.length >= 1 && args[0].equalsIgnoreCase("showcase")) {
            Showcase showcase = new Showcase(plugin, sender);
            if (args.length == 2 && args[1].equalsIgnoreCase("clear")) {
                showcase.clear(true);
            } else {
                showcase.rebuild();
            }
            return true;
        }
        if (args.length >= 2 && args[0].equalsIgnoreCase("studio")) {
            if (sender instanceof org.bukkit.entity.Player player) {
                StudioCamera.command(plugin, player, args[1], args.length > 2 ? args[2] : null);
            } else {
                sender.sendMessage("Only a player can use the studio camera.");
            }
            return true;
        }
        if (args.length == 1 && args[0].equalsIgnoreCase("balance")) {
            List<String> lines = new java.util.ArrayList<>();
            Balance.report(plugin, lines);
            lines.forEach(sender::sendMessage);
            return true;
        }
        if (args.length == 2 && args[0].equalsIgnoreCase("kit")) {
            if (!(sender instanceof org.bukkit.entity.Player player)) {
                sender.sendMessage("Only a player can take a kit.");
            } else {
                try {
                    Balance.kit(player, Math.max(0, Math.min(3, Integer.parseInt(args[1]))));
                } catch (NumberFormatException e) {
                    sender.sendMessage("Usage: /occultech kit <0-3>");
                }
            }
            return true;
        }
        if (args.length >= 1 && args[0].equalsIgnoreCase("event")) {
            io.github.amitelia.occultech.event.RaidCommand.run(plugin.raids(), sender, args);
            return true;
        }
        if (args.length >= 2 && args[0].equalsIgnoreCase("fogtest")) {
            fogTest(sender, args);
            return true;
        }
        if (args.length >= 1 && args[0].equalsIgnoreCase("strobe")) {
            strobe(sender, args);
            return true;
        }
        if (args.length >= 1 && args[0].equalsIgnoreCase("fog")) {
            fog(sender, args);
            return true;
        }
        if (args.length >= 1 && args[0].equalsIgnoreCase("lamp")) {
            lamp(sender, args);
            return true;
        }
        if (args.length >= 1 && args[0].equalsIgnoreCase("skinrig")) {
            skinRig(sender, args);
            return true;
        }
        if (args.length == 1 && args[0].equalsIgnoreCase("models")) {
            // where BetterModel puts each boss model relative to its carrier (positions in blocks from the feet)
            if (!plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")) {
                sender.sendMessage("BetterModel is not installed.");
                return true;
            }
            // Folia: only this region's entities can be read, so it looks 96 blocks around (Paper: every world)
            List<org.bukkit.entity.LivingEntity> seen = new java.util.ArrayList<>();
            if (io.github.amitelia.occultech.core.Tasks.folia()) {
                org.bukkit.Location here = sender instanceof org.bukkit.entity.Entity e ? e.getLocation()
                    : Bukkit.getWorlds().get(0).getSpawnLocation();
                here.getWorld().getNearbyEntities(here, 96, 96, 96, e -> e instanceof org.bukkit.entity.LivingEntity)
                    .forEach(e -> seen.add((org.bukkit.entity.LivingEntity) e));
            } else {
                plugin.getServer().getWorlds().forEach(w -> seen.addAll(w.getLivingEntities()));
            }
            {
                for (org.bukkit.entity.LivingEntity entity : seen) {
                    List<String> lines = io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.describe(entity);
                    if (!lines.isEmpty()) {
                        org.bukkit.util.BoundingBox box = entity.getBoundingBox();
                        sender.sendMessage(String.format("%s at %.1f %.1f %.1f, hitbox %.2f x %.2f, yaw %.0f body %.0f",
                            entity.getName(), entity.getX(), entity.getY(), entity.getZ(), box.getWidthX(), box.getHeight(),
                            entity.getLocation().getYaw(), entity.getBodyYaw()));
                        lines.forEach(line -> sender.sendMessage("  " + line));
                    }
                }
            }
            return true;
        }
        if (args.length >= 1 && args[0].equalsIgnoreCase("fights")) {
            fights(sender, args);
            return true;
        }
        if (args.length == 4 && args[0].equalsIgnoreCase("begin")) {
            Block altar = blockAt(sender, args);
            if (altar != null) {
                sender.sendMessage("Ritual at " + altar.getX() + " " + altar.getY() + " " + altar.getZ() + ": " + plugin.rituals().begin(null, altar));
            }
            return true;
        }
        if (args.length == 5 && args[0].equalsIgnoreCase("restock")) {
            Block altar = blockAt(sender, args);
            if (altar != null) {
                Showcase.restock(plugin, sender, altar, args[4].toUpperCase());
            }
            return true;
        }
        if (args.length == 2 && args[0].equalsIgnoreCase("inspect") && args[1].equalsIgnoreCase("shrines")) {
            // registered shrines, and every chunk the showcase built in (its shrines only tick while someone is near);
            // each chunk is read on its own region (Folia), loaded first: Occultech's block data lives in the chunk
            java.util.Map<Long, org.bukkit.Location> chunks = new java.util.LinkedHashMap<>();
            java.util.function.Consumer<org.bukkit.Location> add = at -> chunks.putIfAbsent(
                ((long) (at.getBlockX() >> 4) << 32) ^ ((at.getBlockZ() >> 4) & 0xffffffffL), at);
            plugin.servitors().shrineLocations().forEach(add);
            java.io.File file = new java.io.File(plugin.getDataFolder(), "showcase.yml");
            if (file.exists()) {
                var data = org.bukkit.configuration.file.YamlConfiguration.loadConfiguration(file);
                World world = Bukkit.getWorld(data.getString("world", Bukkit.getWorlds().get(0).getName()));
                for (String entry : data.getStringList("blocks")) {
                    String[] parts = entry.split(";", 4);
                    add.accept(new org.bukkit.Location(world, Integer.parseInt(parts[0]), Integer.parseInt(parts[1]), Integer.parseInt(parts[2])));
                }
            }
            chunks.values().forEach(at -> io.github.amitelia.occultech.core.Tasks.at(at, () -> {
                for (var placed : OcBlocks.blocksIn(at.getChunk())) {
                    if ("OCCULTECH_SERVITOR_SHRINE".equals(placed.getValue())) {
                        inspect(sender, placed.getKey().getBlock());
                    }
                }
            }));
            return true;
        }
        if (args.length >= 6 && args[0].equalsIgnoreCase("setslot")) {
            Block block = blockAt(sender, args);
            OcMenu menu = block == null ? null : OcBlocks.getInventory(block);
            if (menu != null) {
                int amount = args.length > 6 ? Integer.parseInt(args[6]) : 1;
                menu.replaceExistingItem(Integer.parseInt(args[4]), args[5].equalsIgnoreCase("none") ? null : DebugWorld.item(args[5], amount));
                inspect(sender, block);
            }
            return true;
        }
        if (args.length == 2 && args[0].equalsIgnoreCase("iteminfo")) {
            io.github.amitelia.occultech.platform.OcItem item = io.github.amitelia.occultech.platform.OcItem.getById(args[1].toUpperCase());
            if (item == null) {
                sender.sendMessage("No Slimefun item " + args[1]);
                return true;
            }
            org.bukkit.inventory.ItemStack stack = item.getItem();
            sender.sendMessage(item.getId() + " (" + stack.getType() + ", " + item.getClass().getSimpleName() + ")");
            stack.getEnchantments().forEach((e, level) -> sender.sendMessage("  enchant " + e.getKey().getKey() + " " + level));
            var meta = stack.getItemMeta();
            if (meta != null) {
                if (meta.hasAttributeModifiers()) {
                    meta.getAttributeModifiers().forEach((attribute, modifier) -> sender.sendMessage("  attribute " + attribute.getKey().getKey() + " "
                        + modifier.getOperation() + " " + modifier.getAmount() + " " + modifier.getSlotGroup()));
                }
                sender.sendMessage("  unbreakable " + meta.isUnbreakable());
                if (meta.hasLore()) {
                    meta.getLore().forEach(line -> sender.sendMessage("  lore " + org.bukkit.ChatColor.stripColor(line)));
                }
            }
            return true;
        }
        if (args.length >= 1 && args[0].equalsIgnoreCase("skins")) {
            if (!(sender instanceof org.bukkit.entity.Player player)) {
                sender.sendMessage("Run it in game: it skins the Occultech blocks around you.");
                return true;
            }
            int radius = args.length > 1 ? Math.min(64, Integer.parseInt(args[1])) : 24;
            int made = plugin.skins().ensureAround(player.getLocation(), radius);
            sender.sendMessage(plugin.skins().blocks().enabled()
                ? "Made " + made + " Occultech block(s) within " + radius + " blocks their custom blocks."
                : "Skinned " + made + " Occultech block(s) within " + radius + " blocks (" + plugin.skins().count() + " skins tracked).");
            return true;
        }
        if (args.length == 1 && args[0].equalsIgnoreCase("pack")) {
            var pack = plugin.resourcePack();
            sender.sendMessage("Resource pack: mode " + pack.mode() + ", " + pack.modelCount() + " item models, "
                + pack.packSize() / 1024 + " KiB, sha1 " + pack.sha1() + (pack.url() != null ? ", " + pack.url() : ""));
            if (sender instanceof org.bukkit.entity.Player player) {
                pack.send(player);
                sender.sendMessage("Sent it to you again" + (pack.url() != null ? " from " + pack.urlFor(player) : "") + ".");
            }
            return true;
        }
        if (args.length == 2 && args[0].equalsIgnoreCase("unlockhalos")) {
            org.bukkit.entity.Player target = Bukkit.getPlayerExact(args[1]);
            if (target == null) {
                sender.sendMessage("No online player " + args[1]);
            } else {
                target.getPersistentDataContainer().set(io.github.amitelia.occultech.items.HaloStyle.ALL_UNLOCKED,
                    org.bukkit.persistence.PersistentDataType.BYTE, (byte) 1);
                sender.sendMessage("Unlocked every Hollow Halo style for " + target.getName() + ".");
                target.sendMessage(org.bukkit.ChatColor.GOLD + "Every Hollow Halo style is now unlocked for you.");
            }
            return true;
        }
        if (args.length == 4 && args[0].equalsIgnoreCase("inspect")) {
            Block block = blockAt(sender, args);
            if (block != null) {
                inspect(sender, block);
            }
            return true;
        }
        sender.sendMessage("Usage: /" + label + " <selftest | showcase [clear] | restock x y z BOSS | inspect x y z | pack | skins [radius]>");
        return true;
    }

    /** Coordinates from args 1-3, in the sender's world (command blocks and players) or the main world (console). */
    private static Block blockAt(CommandSender sender, String[] args) {
        World world = sender instanceof BlockCommandSender block ? block.getBlock().getWorld()
            : sender instanceof org.bukkit.entity.Entity entity ? entity.getWorld() : Bukkit.getWorlds().get(0);
        try {
            return world.getBlockAt(Integer.parseInt(args[1]), Integer.parseInt(args[2]), Integer.parseInt(args[3]));
        } catch (NumberFormatException e) {
            sender.sendMessage("Coordinates must be whole numbers.");
            return null;
        }
    }

    /** {@code fights}: every running boss fight; {@code fights end N}: ends fight N (no loot, the catalyst is lost). */
    private void fights(CommandSender sender, String[] args) {
        List<io.github.amitelia.occultech.boss.BossFight> fights = List.copyOf(plugin.rituals().bosses().fights());
        if (args.length >= 2 && args[1].equalsIgnoreCase("stats")) {
            if (fights.isEmpty()) {
                sender.sendMessage("No boss fight is running.");
            }
            for (int i = 0; i < fights.size(); i++) {
                if (args.length == 3 && !args[2].equals(String.valueOf(i + 1))) {
                    continue;
                }
                fights.get(i).stats().forEach(sender::sendMessage);
            }
            return;
        }
        if (args.length == 3 && args[1].equalsIgnoreCase("end")) {
            try {
                io.github.amitelia.occultech.boss.BossFight fight = fights.get(Integer.parseInt(args[2]) - 1);
                plugin.rituals().bosses().abort(fight);
                sender.sendMessage("Ended " + fight.spec().name() + ".");
            } catch (RuntimeException e) {
                sender.sendMessage("No fight " + args[2] + " (see /occultech fights).");
            }
            return;
        }
        sender.sendMessage(fights.size() + " boss fight(s) running.");
        for (int i = 0; i < fights.size(); i++) {
            io.github.amitelia.occultech.boss.BossFight fight = fights.get(i);
            Block altar = fight.altar();
            int away = fight.awayTicksLeft();
            sender.sendMessage("  " + (i + 1) + ". " + fight.spec().name() + " at " + altar.getWorld().getName() + " " + altar.getX() + " "
                + altar.getY() + " " + altar.getZ() + ": " + Math.round(fight.healthFraction() * 100) + "% health, " + fight.elapsed() / 20
                + "s in, " + fight.players().size() + " in the arena" + (away >= 0 ? ", everyone away (" + away / 20 + "s left)" : ""));
        }
    }

    private static void inspect(CommandSender sender, Block block) {
        sender.sendMessage("Block " + block.getType() + " at " + block.getX() + " " + block.getY() + " " + block.getZ()
            + ": Slimefun id " + OcBlocks.checkID(block));
        OcMenu menu = OcBlocks.getInventory(block);
        if (menu == null) {
            sender.sendMessage("  no menu");
            return;
        }
        for (int slot = 0; slot < menu.toInventory().getSize(); slot++) {
            org.bukkit.inventory.ItemStack item = menu.getItemInSlot(slot);
            if (item != null && !item.getType().isAir() && !menu.getPreset().getPresetSlots().contains(slot)) {
                io.github.amitelia.occultech.platform.OcItem sf = io.github.amitelia.occultech.platform.OcItem.getByItem(item);
                sender.sendMessage("  slot " + slot + ": " + (sf != null ? sf.getId() : item.getType()) + " x" + item.getAmount());
            }
        }
    }

    @Override
    public List<String> onTabComplete(CommandSender sender, Command command, String label, String[] args) {
        if (args.length == 1) {
            return List.of("selftest", "showcase", "studio", "restock", "inspect", "unlockhalos", "iteminfo", "setslot", "fights", "begin", "kit", "balance", "event", "models", "lamp", "strobe", "fog");
        }
        if (args.length == 3 && args[0].equalsIgnoreCase("fog") && args[1].equalsIgnoreCase("give")) {
            return null;   // player names
        }
        if (args.length == 4 && args[0].equalsIgnoreCase("fog") && args[1].equalsIgnoreCase("give")) {
            List<String> names = new java.util.ArrayList<>(io.github.amitelia.occultech.decor.FogRecords.LIGHTS);
            names.add("all");
            return names;
        }
        if (args.length == 2 && (args[0].equalsIgnoreCase("lamp") || args[0].equalsIgnoreCase("strobe")
            || args[0].equalsIgnoreCase("fog"))) {
            return List.of("give", "list");
        }
        if (args.length == 3 && args[0].equalsIgnoreCase("strobe") && args[1].equalsIgnoreCase("give")) {
            return null;   // player names
        }
        if (args.length == 4 && args[0].equalsIgnoreCase("strobe") && args[1].equalsIgnoreCase("give")) {
            List<String> names = new java.util.ArrayList<>(io.github.amitelia.occultech.decor.StrobeRecords.LIGHTS);
            names.add("all");
            return names;
        }
        if (args.length == 3 && args[0].equalsIgnoreCase("lamp") && args[1].equalsIgnoreCase("give")) {
            return null;   // player names
        }
        if (args.length == 4 && args[0].equalsIgnoreCase("lamp") && args[1].equalsIgnoreCase("give")) {
            List<String> names = new java.util.ArrayList<>(io.github.amitelia.occultech.decor.LampRecords.COLOURWAYS);
            names.add("all");
            return names;
        }
        if (args.length >= 2 && args[0].equalsIgnoreCase("event")) {
            return io.github.amitelia.occultech.event.RaidCommand.complete(args, plugin.raids().roster());
        }
        if (args.length == 2 && args[0].equalsIgnoreCase("showcase")) {
            return List.of("clear");
        }
        if (args.length == 2 && args[0].equalsIgnoreCase("studio")) {
            return List.of("armor", "weapons", "machines", "cosmetics", "rituals", "stop");
        }
        if (args.length == 3 && args[0].equalsIgnoreCase("studio")) {
            return List.of("next", "prev");
        }
        if (args.length == 2 && args[0].equalsIgnoreCase("fights")) {
            return List.of("end", "stats");
        }
        return List.of();
    }

    /**
     * {@code /occultech lamp give <player> <colourway|all> [amount]}: lava lamp items; {@code lamp list}: the lamps
     * drawn now (in loaded chunks).
     */
    private void lamp(CommandSender sender, String[] args) {
        io.github.amitelia.occultech.decor.LavaLamps lamps = plugin.lavaLamps();
        if (lamps == null) {
            sender.sendMessage("Lava lamps need BetterModel.");
            return;
        }
        List<String> all = io.github.amitelia.occultech.decor.LampRecords.COLOURWAYS;
        if (args.length == 2 && args[1].equalsIgnoreCase("list")) {
            List<String> lines = lamps.summary();
            sender.sendMessage(lines.isEmpty() ? "No lava lamps in loaded chunks." : "Lava lamps in loaded chunks: " + String.join(", ", lines));
            return;
        }
        if (args.length < 4 || !args[1].equalsIgnoreCase("give")) {
            sender.sendMessage("Usage: /occultech lamp give <player> <" + String.join("|", all) + "|all> [amount], or /occultech lamp list");
            return;
        }
        org.bukkit.entity.Player target = Bukkit.getPlayerExact(args[2]);
        if (target == null) {
            sender.sendMessage("No player " + args[2] + " online.");
            return;
        }
        int amount = 1;
        if (args.length >= 5) {
            try {
                amount = Math.max(1, Math.min(64, Integer.parseInt(args[4])));
            } catch (NumberFormatException e) {
                sender.sendMessage("The amount must be a number.");
                return;
            }
        }
        List<String> colourways = args[3].equalsIgnoreCase("all") ? all : List.of(args[3]);
        for (String cw : colourways) {
            if (!io.github.amitelia.occultech.decor.LampRecords.isColourway(cw)) {
                sender.sendMessage("Unknown colourway " + cw + "; one of " + all + " or all.");
                return;
            }
        }
        for (String cw : colourways) {
            target.getInventory().addItem(lamps.item(cw, amount)).values()
                .forEach(left -> target.getWorld().dropItemNaturally(target.getLocation(), left));
        }
        sender.sendMessage("Gave " + target.getName() + " " + amount + " of each: " + String.join(", ", colourways) + ".");
    }

    /**
     * {@code /occultech fog give <player> <colour|all> [amount]}: fog machine items; {@code fog list}: the machines
     * drawn now (in loaded chunks).
     */
    private void fog(CommandSender sender, String[] args) {
        io.github.amitelia.occultech.decor.FogMachines foggers = plugin.fogMachines();
        if (foggers == null) {
            sender.sendMessage("Fog machines need BetterModel.");
            return;
        }
        List<String> all = io.github.amitelia.occultech.decor.FogRecords.LIGHTS;
        if (args.length == 2 && args[1].equalsIgnoreCase("list")) {
            List<String> lines = foggers.summary();
            sender.sendMessage(lines.isEmpty() ? "No fog machines in loaded chunks." : "Fog machines in loaded chunks: " + String.join(", ", lines));
            return;
        }
        if (args.length < 4 || !args[1].equalsIgnoreCase("give")) {
            sender.sendMessage("Usage: /occultech fog give <player> <" + String.join("|", all) + "|all> [amount], or /occultech fog list");
            return;
        }
        org.bukkit.entity.Player target = Bukkit.getPlayerExact(args[2]);
        if (target == null) {
            sender.sendMessage("No player " + args[2] + " online.");
            return;
        }
        int amount = 1;
        if (args.length >= 5) {
            try {
                amount = Math.max(1, Math.min(64, Integer.parseInt(args[4])));
            } catch (NumberFormatException e) {
                sender.sendMessage("The amount must be a number.");
                return;
            }
        }
        List<String> colours = args[3].equalsIgnoreCase("all") ? all : List.of(args[3]);
        for (String colour : colours) {
            if (!io.github.amitelia.occultech.decor.FogRecords.isColour(colour)) {
                sender.sendMessage("Unknown colour " + colour + "; one of " + all + " or all.");
                return;
            }
        }
        for (String colour : colours) {
            target.getInventory().addItem(foggers.item(colour, amount)).values()
                .forEach(left -> target.getWorld().dropItemNaturally(target.getLocation(), left));
        }
        sender.sendMessage("Gave " + target.getName() + " " + amount + " of each: " + String.join(", ", colours) + ".");
    }

    /** The fog machine's effect spike (session 2), one run at a time. */
    @javax.annotation.Nullable
    private FogSpike fogSpike;

    /**
     * Art review (fog machine, session 2): {@code /occultech fogtest <particles|sprites|bright|mix|stop> [seconds]
     * [player]}: a stage fogger's jet from the block the player looks at, the way they face.
     */
    private void fogTest(CommandSender sender, String[] args) {
        if (fogSpike == null) {
            fogSpike = new FogSpike(plugin, plugin.resourcePack()::modelFor);
        }
        if (args[1].equalsIgnoreCase("stop")) {
            sender.sendMessage("Fog test stopped." + fogSpike.stop());
            return;
        }
        if (args.length >= 8 && args[3].equalsIgnoreCase("at")) {         // fogtest <mode> <s> at x y z <facing> [colour]
            try {
                org.bukkit.World world = sender instanceof org.bukkit.entity.Player p ? p.getWorld() : Bukkit.getWorlds().get(0);
                org.bukkit.block.Block block = world.getBlockAt(Integer.parseInt(args[4]), Integer.parseInt(args[5]),
                    Integer.parseInt(args[6]));
                org.bukkit.block.BlockFace face = org.bukkit.block.BlockFace.valueOf(args[7].toUpperCase(java.util.Locale.ROOT));
                int s = Math.max(1, Math.min(300, Integer.parseInt(args[2])));
                sender.sendMessage(fogSpike.startAt(block, face.getDirection(), args[1], s, args.length >= 9 ? args[8] : "white"));
            } catch (IllegalArgumentException e) {
                sender.sendMessage("Usage: /occultech fogtest <mode> <seconds> at <x> <y> <z> <north|south|east|west> [colour]");
            }
            return;
        }
        org.bukkit.entity.Player player = args.length >= 4 ? Bukkit.getPlayerExact(args[3])
            : sender instanceof org.bukkit.entity.Player p ? p : null;
        if (player == null) {
            sender.sendMessage("Usage: /occultech fogtest <particles|sprites|bright|mix|stop> [seconds] [player]");
            return;
        }
        int seconds = 20;
        if (args.length >= 3) {
            try {
                seconds = Math.max(1, Math.min(300, Integer.parseInt(args[2])));
            } catch (NumberFormatException e) {
                sender.sendMessage("The seconds must be a number.");
                return;
            }
        }
        sender.sendMessage(fogSpike.start(player, args[1], seconds));
    }

    /**
     * {@code /occultech strobe give <player> <light|all> [amount]}: strobe light items; {@code strobe list}: the strobes
     * drawn now (in loaded chunks).
     */
    private void strobe(CommandSender sender, String[] args) {
        io.github.amitelia.occultech.decor.Strobes strobes = plugin.strobes();
        if (strobes == null) {
            sender.sendMessage("Strobe lights need BetterModel.");
            return;
        }
        List<String> all = io.github.amitelia.occultech.decor.StrobeRecords.LIGHTS;
        if (args.length == 2 && args[1].equalsIgnoreCase("list")) {
            List<String> lines = strobes.summary();
            sender.sendMessage(lines.isEmpty() ? "No strobes in loaded chunks." : "Strobes in loaded chunks: " + String.join(", ", lines));
            return;
        }
        if (args.length < 4 || !args[1].equalsIgnoreCase("give")) {
            sender.sendMessage("Usage: /occultech strobe give <player> <" + String.join("|", all) + "|all> [amount], or /occultech strobe list");
            return;
        }
        org.bukkit.entity.Player target = Bukkit.getPlayerExact(args[2]);
        if (target == null) {
            sender.sendMessage("No player " + args[2] + " online.");
            return;
        }
        int amount = 1;
        if (args.length >= 5) {
            try {
                amount = Math.max(1, Math.min(64, Integer.parseInt(args[4])));
            } catch (NumberFormatException e) {
                sender.sendMessage("The amount must be a number.");
                return;
            }
        }
        List<String> lights = args[3].equalsIgnoreCase("all") ? all : List.of(args[3]);
        for (String light : lights) {
            if (!io.github.amitelia.occultech.decor.StrobeRecords.isLight(light)) {
                sender.sendMessage("Unknown light " + light + "; one of " + all + " or all.");
                return;
            }
        }
        for (String light : lights) {
            target.getInventory().addItem(strobes.item(light, amount)).values()
                .forEach(left -> target.getWorld().dropItemNaturally(target.getLocation(), left));
        }
        sender.sendMessage("Gave " + target.getName() + " " + amount + " of each: " + String.join(", ", lights) + ".");
    }

    /** Review models placed by {@code skinrig}, removed by {@code skinrig clear}. */
    private final List<io.github.amitelia.occultech.boss.Prop> skinRigs = new java.util.ArrayList<>();

    /**
     * Art review (Doppelganger, session 3): {@code /occultech skinrig [clip] [echo clip] }: the Doppelganger rig 3 blocks
     * ahead wearing your skin and armor, the echo rig to its left and a reflection rig, also in your skin, to its
     * right. {@code skinrig clear} removes them.
     */
    private void skinRig(CommandSender sender, String[] args) {
        skinRigs.forEach(io.github.amitelia.occultech.boss.Prop::remove);
        skinRigs.clear();
        if (args.length >= 2 && args[1].equalsIgnoreCase("clear")) {
            sender.sendMessage("Review rigs removed.");
            return;
        }
        if (!(sender instanceof org.bukkit.entity.Player player)) {
            sender.sendMessage("Only a player can place a skin rig (it wears your skin).");
            return;
        }
        if (!plugin.getServer().getPluginManager().isPluginEnabled("BetterModel")) {
            sender.sendMessage("BetterModel is not installed.");
            return;
        }
        String clip = args.length >= 2 ? args[1] : "idle";
        String echoClip = args.length >= 3 ? args[2] : "run";
        org.bukkit.Location eye = player.getLocation();
        org.bukkit.util.Vector ahead = eye.getDirection().setY(0).normalize();
        org.bukkit.util.Vector left = new org.bukkit.util.Vector(ahead.getZ(), 0, -ahead.getX());
        float facing = eye.getYaw() + 180;
        String[][] rigs = {{"occultech_doppelganger_rig", clip, "0"}, {"occultech_doppelganger_echo_rig", echoClip, "1"},
            {"occultech_doppelganger_reflection_rig", "idle", "-1"}};
        for (String[] rig : rigs) {
            org.bukkit.Location at = eye.clone().add(ahead.clone().multiply(3)).add(left.clone().multiply(2.2 * Integer.parseInt(rig[2])));
            at.setYaw(facing);
            at.setPitch(0F);
            io.github.amitelia.occultech.boss.Prop prop = rig[0].contains("echo")
                ? io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.prop(rig[0], at)
                : io.github.amitelia.occultech.integration.mythic.BetterModelVisuals.profiledProp(rig[0], at, player);
            if (prop == null) {
                sender.sendMessage("BetterModel has no model " + rig[0] + " (copy it into plugins/BetterModel/models and /bm reload).");
                continue;
            }
            prop.animate(rig[1]);
            skinRigs.add(prop);
            sender.sendMessage("Placed " + rig[0] + " playing " + rig[1] + ".");
        }
    }
}
