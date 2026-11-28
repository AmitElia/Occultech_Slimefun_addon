package io.github.amitelia.occultech.items;

import io.github.amitelia.occultech.boss.BossFight;
import io.github.amitelia.occultech.platform.OcGroup;
import io.github.amitelia.occultech.platform.OcItem;
import io.github.amitelia.occultech.platform.OcRecipeType;
import io.github.amitelia.occultech.platform.handlers.ItemUseHandler;
import org.bukkit.GameMode;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;

/**
 * Banishing Salt (Session P2): thrown toward a boss fight that has gone wrong - the circle is too dangerous to walk up
 * to - it ends the nearest fight within {@value #RANGE} blocks of its arena. Asks first (use it again within 5 s); one
 * salt is used up and the catalyst is lost, as with every early end. Only the summoner or someone who fought the boss
 * may banish it.
 */
public class BanishingSalt extends OcItem {

    public static final double RANGE = 48;

    public BanishingSalt(OcGroup group, ItemStack item, OcRecipeType type, ItemStack[] recipe, ItemStack output, RitualService rituals) {
        super(group, item, type, recipe, output);

        addItemHandler((ItemUseHandler) e -> {
            e.cancel();
            Player player = e.getPlayer();
            BossFight fight = rituals.bosses().nearestFight(player.getLocation(), RANGE);
            if (fight == null) {
                player.sendActionBar(MenuUtils.color("&7No summoned creature walks a circle nearby."));
                return;
            }
            if (rituals.bosses().requestBanish(player, fight)) {
                if (player.getGameMode() != GameMode.CREATIVE) {
                    e.getItem().subtract();
                }
                player.getWorld().spawnParticle(Particle.WHITE_ASH, player.getEyeLocation(), 40, 0.4, 0.3, 0.4, 0.02);
                player.getWorld().playSound(player.getLocation(), Sound.BLOCK_SAND_BREAK, 1F, 1.6F);
            }
        });
    }
}
