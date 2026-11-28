package io.github.amitelia.occultech.items;

import io.github.amitelia.occultech.core.Tasks;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

import javax.annotation.Nullable;

import org.bukkit.Bukkit;
import org.bukkit.ChatColor;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.attribute.Attribute;
import org.bukkit.entity.AbstractArrow;
import org.bukkit.entity.ArmorStand;
import org.bukkit.entity.Entity;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Mob;
import org.bukkit.entity.Monster;
import org.bukkit.entity.Player;
import org.bukkit.entity.Projectile;
import org.bukkit.entity.Skeleton;
import org.bukkit.entity.WitherSkeleton;
import org.bukkit.entity.Tameable;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.entity.EntityDeathEvent;
import org.bukkit.event.entity.EntityTargetLivingEntityEvent;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.entity.ProjectileLaunchEvent;
import org.bukkit.event.player.PlayerChangedWorldEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.Plugin;

import io.github.amitelia.occultech.core.Keys;

/**
 * Necromancy minions: undead that fight for a player for a short time.
 * <ul>
 * <li>They attack <b>whatever their owner attacks</b> (except players, other minions and the owner's pets) and whatever
 * attacks their owner. That target is re-applied every half second so vanilla AI can't drop it.</li>
 * <li>On their own they only pick fights with hostile mobs and bosses. They never hurt players.</li>
 * <li>They follow their owner, don't burn in daylight, never drop anything, and despawn when their time runs out or
 * the owner logs out, dies or changes world. They are never saved with the world.</li>
 * <li>Mobs killed only by minions give no XP, so AFK minion farms don't pay.</li>
 * <li>Against bosses they fight at full strength and their damage counts as their owner's.</li>
 * </ul>
 */
public final class MinionService implements Listener {

    private static final double COMMAND_RANGE = 32;

    /** What a necromancy item raises. */
    public enum Kind {
        /** Bone Scepter (tier 1): skeleton archers. */
        SKELETON_ARCHER,
        /** Grave Lantern (tier 2): wither skeleton knights with swords and armor, 40 HP. */
        WITHER_KNIGHT,
        /** Lich's Grimoire (tier 3): hollow knights in netherite, 80 HP, that stay until killed. */
        HOLLOW_KNIGHT
    }

    /** @param anchor a fixed spot to guard when there is no online owner (self-test only), else null */
    private record Minion(Mob entity, UUID owner, long expires, @Nullable Location anchor) {}

    private final Map<UUID, List<Minion>> byOwner = new java.util.concurrent.ConcurrentHashMap<>();
    private final Map<UUID, LivingEntity> commanded = new java.util.concurrent.ConcurrentHashMap<>();

    public MinionService(Plugin plugin) {
        Bukkit.getPluginManager().registerEvents(this, plugin);
        // each minion keeps itself (an entity task per minion, on whatever region it walks into: Folia)
    }

    /** Raises minions of a kind around the owner. */
    public void raise(Player owner, Kind kind, int count, int seconds) {
        raise(owner.getUniqueId(), owner.getName(), owner.getLocation(), kind, count, seconds, null);
        owner.getWorld().playSound(owner.getLocation(), kind == Kind.WITHER_KNIGHT ? Sound.ENTITY_WITHER_SKELETON_AMBIENT
            : Sound.ENTITY_SKELETON_AMBIENT, 1F, 0.6F);
    }

    /** Self-test: raises skeleton archers for an owner who isn't online, guarding {@code at}. */
    public List<Mob> raiseForTest(UUID owner, Location at, int count, int seconds) {
        return raiseForTest(owner, at, Kind.SKELETON_ARCHER, count, seconds);
    }

    public List<Mob> raiseForTest(UUID owner, Location at, Kind kind, int count, int seconds) {
        return raise(owner, "Test", at, kind, count, seconds, at);
    }

    /** Orders an owner's minions to attack a target (what an owner's hit does). False if the target isn't allowed. */
    public boolean command(UUID owner, LivingEntity target) {
        if (!mayBeCommanded(owner, target)) {
            return false;
        }
        commanded.put(owner, target);
        List<Minion> minions = byOwner.get(owner);
        if (minions != null) {
            // each minion takes the order on its own thread, if the target is where it can reach it
            minions.forEach(m -> Tasks.on(m.entity(), () -> {
                if (Tasks.owns(target) && target.isValid()) {
                    m.entity().setTarget(target);
                }
            }));
        }
        return true;
    }

    public int count(Player owner) {
        List<Minion> minions = byOwner.get(owner.getUniqueId());
        return minions == null ? 0 : minions.size();
    }

    /** Removes an owner's minions (plugin disable, self-test cleanup). */
    public void dismissAll(UUID owner) {
        commanded.remove(owner);
        List<Minion> minions = byOwner.remove(owner);
        if (minions != null) {
            minions.forEach(m -> {
                if (Tasks.owns(m.entity())) {
                    dismiss(m.entity());
                } else {
                    Tasks.on(m.entity(), () -> dismiss(m.entity()));
                }
            });
        }
    }

    public void shutdown() {
        for (UUID owner : new ArrayList<>(byOwner.keySet())) {
            try {
                dismissAll(owner);
            } catch (RuntimeException e) {
                // Folia, shutting down: minions aren't saved, so they go anyway
            }
        }
    }

    private List<Mob> raise(UUID owner, String ownerName, Location around, Kind kind, int count, int seconds, @Nullable Location anchor) {
        long expires = System.currentTimeMillis() + seconds * 1000L;
        List<Mob> raised = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            double angle = ThreadLocalRandom.current().nextDouble(Math.PI * 2);
            Location at = around.clone().add(Math.cos(angle) * 1.5, 0, Math.sin(angle) * 1.5);
            Mob minion = kind == Kind.HOLLOW_KNIGHT ? at.getWorld().spawn(at, WitherSkeleton.class, s -> {
                prepare(s, owner, ChatColor.DARK_AQUA + ownerName + "'s Hollow Knight");
                s.getEquipment().setItemInMainHand(new ItemStack(Material.NETHERITE_SWORD));
                s.getEquipment().setHelmet(new ItemStack(Material.NETHERITE_HELMET));
                s.getEquipment().setChestplate(new ItemStack(Material.NETHERITE_CHESTPLATE));
                s.getAttribute(Attribute.MAX_HEALTH).setBaseValue(80);
                s.setHealth(80);
                s.getAttribute(Attribute.ATTACK_DAMAGE).setBaseValue(20);
            }) : kind == Kind.WITHER_KNIGHT ? at.getWorld().spawn(at, WitherSkeleton.class, s -> {
                prepare(s, owner, ChatColor.DARK_GRAY + ownerName + "'s Wither Knight");
                s.getEquipment().setItemInMainHand(new ItemStack(Material.IRON_SWORD));
                s.getEquipment().setChestplate(new ItemStack(Material.CHAINMAIL_CHESTPLATE));
                s.getEquipment().setHelmet(new ItemStack(Material.CHAINMAIL_HELMET));
                s.getAttribute(Attribute.MAX_HEALTH).setBaseValue(40);
                s.setHealth(40);
            }) : at.getWorld().spawn(at, Skeleton.class, s -> {
                prepare(s, owner, ChatColor.GRAY + ownerName + "'s Bound Skeleton");
                s.setShouldBurnInDay(false);
                s.getEquipment().setItemInMainHand(new ItemStack(Material.BOW));
                s.getEquipment().setHelmet(new ItemStack(Material.LEATHER_HELMET));
            });
            for (EquipmentSlot slot : new EquipmentSlot[] { EquipmentSlot.HAND, EquipmentSlot.HEAD, EquipmentSlot.CHEST }) {
                minion.getEquipment().setDropChance(slot, 0F);
            }
            Minion record = new Minion(minion, owner, expires, anchor);
            byOwner.computeIfAbsent(owner, k -> new java.util.concurrent.CopyOnWriteArrayList<>()).add(record);
            Tasks.onTimer(minion, handle -> {
                if (!upkeep(record)) {
                    handle.cancel();
                }
            }, 10L, 10L);
            raised.add(minion);
            at.getWorld().spawnParticle(Particle.SOUL, at.clone().add(0, 1, 0), 20, 0.3, 0.6, 0.3, 0.02);
        }
        return raised;
    }

    private static void prepare(Mob mob, UUID owner, String name) {
        mob.setPersistent(false);
        mob.setRemoveWhenFarAway(false);
        mob.setCanPickupItems(false);
        mob.setCustomName(name);
        mob.setCustomNameVisible(false);
        mob.getPersistentDataContainer().set(Keys.MINION_OWNER, PersistentDataType.STRING, owner.toString());
    }

    // ------------------------------------------------------------------ upkeep

    /** Every half second, on the minion's own thread: expire, follow its owner or take its owner's order. */
    private boolean upkeep(Minion minion) {
        Mob mob = minion.entity();
        UUID ownerId = minion.owner();
        Player owner = Bukkit.getPlayer(ownerId);
        boolean ownerGone = minion.anchor() == null && (owner == null || owner.isDead() || owner.getWorld() != mob.getWorld());
        if (!mob.isValid() || mob.isDead() || System.currentTimeMillis() >= minion.expires() || ownerGone) {
            dismiss(mob);
            forget(minion);
            return false;
        }
        LivingEntity order = commanded.get(ownerId);
        if (order != null && (!order.isValid() || order.isDead())) {
            commanded.remove(ownerId, order);
            order = null;
        }
        if (order != null && Tasks.owns(order) && order.getWorld() == mob.getWorld()
            && order.getLocation().distanceSquared(mob.getLocation()) < COMMAND_RANGE * COMMAND_RANGE) {
            if (mob.getTarget() != order) {
                mob.setTarget(order);
            }
        } else if (owner != null && minion.anchor() == null) {
            if (Tasks.owns(owner)) {
                follow(mob, owner);
            } else {
                // the owner is on another region (far off): catch up there, from the owner's own thread
                Tasks.on(owner, () -> {
                    Location behind = owner.getLocation().add(owner.getLocation().getDirection().setY(0).normalize().multiply(-4));
                    Tasks.on(mob, () -> Tasks.teleport(mob, behind));
                });
            }
        }
        return true;
    }

    private void forget(Minion minion) {
        List<Minion> minions = byOwner.get(minion.owner());
        if (minions != null) {
            minions.remove(minion);
            if (minions.isEmpty() && byOwner.remove(minion.owner(), minions)) {
                commanded.remove(minion.owner());
            }
        }
    }

    /** Followers keep a loose escort: they close in once more than 9 blocks away, stopping about 5 blocks short. */
    private static void follow(Mob minion, Player owner) {
        double distance = minion.getLocation().distanceSquared(owner.getLocation());
        if (distance > 28 * 28) {
            Tasks.teleport(minion, owner.getLocation().add(owner.getLocation().getDirection().setY(0).normalize().multiply(-4)));
        } else if (distance > 9 * 9 && minion.getTarget() == null) {
            org.bukkit.util.Vector back = minion.getLocation().toVector().subtract(owner.getLocation().toVector()).setY(0);
            Location spot = owner.getLocation().add(back.lengthSquared() > 0.01 ? back.normalize().multiply(5) : new org.bukkit.util.Vector());
            minion.getPathfinder().moveTo(spot, 1.2);
        }
    }

    private static void dismiss(Entity minion) {
        if (minion.isValid()) {
            minion.getWorld().spawnParticle(Particle.SOUL, minion.getLocation().add(0, 1, 0), 10, 0.2, 0.5, 0.2, 0.02);
            minion.remove();
        }
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent e) {
        dismissAll(e.getPlayer().getUniqueId());
    }

    @EventHandler
    public void onOwnerDeath(PlayerDeathEvent e) {
        dismissAll(e.getEntity().getUniqueId());
    }

    @EventHandler
    public void onWorldChange(PlayerChangedWorldEvent e) {
        dismissAll(e.getPlayer().getUniqueId());
    }

    // ------------------------------------------------------------------ targeting & damage rules

    @EventHandler(ignoreCancelled = true)
    public void onTarget(EntityTargetLivingEntityEvent e) {
        UUID owner = Keys.minionOwner(e.getEntity());
        if (owner == null || e.getTarget() == null) {
            return;
        }
        boolean ordered = e.getTarget() == commanded.get(owner);
        if (!ordered && !mayPickOnItsOwn(e.getTarget())) {
            e.setCancelled(true);
        }
    }

    /** Owner hits something, or something hits the owner: their minions go after it. */
    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onOwnerFight(EntityDamageByEntityEvent e) {
        Entity damager = source(e.getDamager());
        if (damager instanceof Player owner && byOwner.containsKey(owner.getUniqueId()) && e.getEntity() instanceof LivingEntity victim) {
            command(owner.getUniqueId(), victim);
        } else if (e.getEntity() instanceof Player owner && byOwner.containsKey(owner.getUniqueId()) && damager instanceof LivingEntity attacker) {
            command(owner.getUniqueId(), attacker);
        }
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onMinionHurtsPlayer(EntityDamageByEntityEvent e) {
        if (e.getEntity() instanceof Player && Keys.minionOwner(source(e.getDamager())) != null) {
            e.setCancelled(true);
        }
    }

    @EventHandler(ignoreCancelled = true)
    public void onLaunch(ProjectileLaunchEvent e) {
        if (e.getEntity().getShooter() instanceof Entity shooter && Keys.minionOwner(shooter) != null && e.getEntity() instanceof AbstractArrow arrow) {
            arrow.setPickupStatus(AbstractArrow.PickupStatus.DISALLOWED);
        }
    }

    @EventHandler
    public void onDeath(EntityDeathEvent e) {
        if (Keys.minionOwner(e.getEntity()) != null) {
            e.getDrops().clear();
            e.setDroppedExp(0);
            return;
        }
        // no XP for kills made only by minions
        if (e.getEntity().getKiller() == null && e.getEntity().getLastDamageCause() instanceof EntityDamageByEntityEvent last
            && Keys.minionOwner(source(last.getDamager())) != null) {
            e.setDroppedExp(0);
        }
    }

    /** What an owner may send minions after: anything alive except players, other minions, decoys and the owner's own pets. */
    private static boolean mayBeCommanded(UUID owner, @Nullable LivingEntity target) {
        if (target == null || target instanceof Player || target instanceof ArmorStand || Keys.minionOwner(target) != null) {
            return false;
        }
        return !(target instanceof Tameable pet && pet.getOwner() != null && owner.equals(pet.getOwner().getUniqueId()));
    }

    /** What minions attack without orders: hostile mobs and bosses only. */
    private static boolean mayPickOnItsOwn(@Nullable Entity target) {
        if (target == null || target instanceof Player || Keys.minionOwner(target) != null) {
            return false;
        }
        return target instanceof Monster || Keys.isSummoned(target);
    }

    private static Entity source(Entity damager) {
        return damager instanceof Projectile projectile && projectile.getShooter() instanceof Entity shooter ? shooter : damager;
    }
}
