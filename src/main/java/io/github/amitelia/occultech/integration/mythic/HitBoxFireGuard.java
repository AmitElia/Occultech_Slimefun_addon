package io.github.amitelia.occultech.integration.mythic;

import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityCombustEvent;

import io.github.amitelia.occultech.core.Keys;
import kr.toxicity.model.api.bukkit.platform.BukkitEntity;
import kr.toxicity.model.api.nms.HitBox;

/**
 * Fight creatures never burn. Players hit a model's BetterModel hitbox, not the hidden carrier, and the hitbox passes
 * fire straight on to the carrier (Fire Aspect, Flame arrows): the carrier's own combust event never fires, so
 * BossService.onCombust can't cancel it. BetterModel then draws the carrier's fire on the hitbox, flames over the
 * whole model. The fire is cancelled here, on the hitbox, before it reaches the carrier.
 */
public final class HitBoxFireGuard implements Listener {
    @EventHandler(priority = EventPriority.LOWEST, ignoreCancelled = true)
    public void onCombust(EntityCombustEvent e) {
        if (e.getEntity() instanceof HitBox hitBox && hitBox.source() instanceof BukkitEntity source
            && Keys.isSummoned(source.source())) {
            e.setCancelled(true);
        }
    }
}
