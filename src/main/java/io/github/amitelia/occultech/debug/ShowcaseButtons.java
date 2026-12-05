package io.github.amitelia.occultech.debug;

import org.bukkit.Material;
import org.bukkit.Tag;
import org.bukkit.block.Block;
import org.bukkit.block.CommandBlock;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;

import io.github.amitelia.occultech.Occultech;
import io.github.amitelia.occultech.core.Tasks;

/**
 * The showcase's restock buttons. Each sits on a command block holding {@code occultech restock x y z BOSS}; Folia
 * never runs command blocks, so a press on such a button runs the restock here instead (admins only, like the command).
 */
public final class ShowcaseButtons implements Listener {

    private static final String PREFIX = "occultech restock ";

    private final Occultech plugin;

    public ShowcaseButtons(Occultech plugin) {
        this.plugin = plugin;
    }

    @EventHandler(ignoreCancelled = false)
    public void onPress(PlayerInteractEvent event) {
        Block button = event.getClickedBlock();
        if (event.getAction() != Action.RIGHT_CLICK_BLOCK || event.getHand() != EquipmentSlot.HAND || button == null
            || !Tag.BUTTONS.isTagged(button.getType())) {
            return;
        }
        Block below = button.getRelative(0, -1, 0);
        if (below.getType() != Material.COMMAND_BLOCK || !(below.getState() instanceof CommandBlock commandBlock)) {
            return;
        }
        String command = commandBlock.getCommand();
        if (command.startsWith("/")) {
            command = command.substring(1);
        }
        if (!command.startsWith(PREFIX)) {
            return;
        }
        Player player = event.getPlayer();
        if (!player.hasPermission("occultech.admin")) {
            return;
        }
        String[] args = command.substring(PREFIX.length()).trim().split("\\s+");
        if (args.length != 4) {
            return;
        }
        try {
            Block altar = button.getWorld().getBlockAt(Integer.parseInt(args[0]), Integer.parseInt(args[1]), Integer.parseInt(args[2]));
            String bossId = args[3].toUpperCase();
            Tasks.at(altar.getLocation(), () -> Showcase.restock(plugin, player, altar, bossId));
        } catch (NumberFormatException e) {
            player.sendMessage("Bad restock command on that block: " + command);
        }
    }
}
