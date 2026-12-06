package io.github.amitelia.occultech.integration.mythic;

import org.bukkit.entity.Entity;

import kr.toxicity.model.api.BetterModel;
import kr.toxicity.model.api.bukkit.platform.BukkitAdapter;
import kr.toxicity.model.api.tracker.DummyTracker;
import kr.toxicity.model.api.tracker.TrackerUpdateAction;

/** The pinned BetterModel 3.5.0 API: tracker probes, and models placed at a location for fight objects. */
public final class BetterModelVisuals {
    private BetterModelVisuals() {}

    /** How near a player must be to be shown a prop (blocks). */
    private static final double PROP_VIEW = 48;

    /**
     * A model standing on {@code at}, or null if BetterModel has no such model. Packets only: nothing is saved. A
     * model at a location is shown to no one by itself, so it is spawned for the players near it, and for anyone who
     * comes near later on each refresh.
     */
    public static io.github.amitelia.occultech.boss.Prop prop(String modelId, org.bukkit.Location at) {
        var renderer = BetterModel.model(modelId).orElse(null);
        if (renderer == null) {
            return null;
        }
        return wrap(renderer.create(BukkitAdapter.adapt(at)), at);
    }

    /**
     * A model standing on {@code at} wearing {@code skin}'s skin and armor: BetterModel's player-limb bones draw them
     * from the profile (live, so it follows the player's armor). Null if BetterModel has no such model.
     */
    public static io.github.amitelia.occultech.boss.Prop profiledProp(String modelId, org.bukkit.Location at,
                                                                      org.bukkit.entity.Player skin) {
        var renderer = BetterModel.model(modelId).orElse(null);
        if (renderer == null) {
            return null;
        }
        return wrap(renderer.create(BukkitAdapter.adapt(at),
            kr.toxicity.model.api.profile.ModelProfile.of(BukkitAdapter.adapt(skin))), at);
    }

    private static io.github.amitelia.occultech.boss.Prop wrap(DummyTracker tracker, org.bukkit.Location at) {
        Runnable show = () -> {
            // only players near the prop (its own region on Folia): reading every player in the world reaches other regions
            for (org.bukkit.entity.Player player : at.getWorld().getNearbyPlayers(at, PROP_VIEW)) {
                if (player.getLocation().distanceSquared(at) < PROP_VIEW * PROP_VIEW && !tracker.isSpawned(player.getUniqueId())) {
                    tracker.spawn(BukkitAdapter.adapt(player));
                }
            }
        };
        show.run();
        return wrap(tracker, show);
    }

    /** A Prop over any tracker; {@code show} brings it to players who came near since (props at a location only). */
    private static io.github.amitelia.occultech.boss.Prop wrap(kr.toxicity.model.api.tracker.Tracker tracker, Runnable show) {
        return new io.github.amitelia.occultech.boss.Prop() {
            @Override
            public void refresh() {
                if (!tracker.isClosed()) {
                    show.run();
                }
            }

            @Override
            public void animate(String clip) {
                if (!tracker.isClosed()) {
                    tracker.animate(clip);
                }
            }

            @Override
            public void hidePart(String part) {
                if (!tracker.isClosed()) {
                    tracker.update(TrackerUpdateAction.togglePart(false), bone -> bone.name().name().equals(part));
                }
            }

            @Override
            public void showPart(String part) {
                if (!tracker.isClosed()) {
                    tracker.update(TrackerUpdateAction.togglePart(true), bone -> bone.name().name().equals(part));
                }
            }

            @Override
            public void tint(int rgb, String... parts) {
                java.util.List<String> names = java.util.List.of(parts);
                if (!tracker.isClosed()) {
                    tracker.update(TrackerUpdateAction.tint(rgb), bone -> names.contains(bone.name().name()));
                }
            }

            @Override
            public void tintAll(int rgb) {
                if (!tracker.isClosed()) {
                    tracker.update(TrackerUpdateAction.tint(rgb));
                }
            }

            @Override
            public void brightness(int block, int sky) {
                if (!tracker.isClosed()) {
                    tracker.update(TrackerUpdateAction.brightness(block, sky));
                }
            }

            @Override
            public void brightness(int block, int sky, String... parts) {
                java.util.List<String> names = java.util.List.of(parts);
                if (!tracker.isClosed()) {
                    tracker.update(TrackerUpdateAction.brightness(block, sky), bone -> names.contains(bone.name().name()));
                }
            }

            @Override
            public void glow(boolean on, int rgb) {
                if (!tracker.isClosed()) {
                    tracker.update(TrackerUpdateAction.composite(TrackerUpdateAction.glow(on), TrackerUpdateAction.glowColor(rgb)));
                }
            }

            @Override
            public void remove() {
                if (!tracker.isClosed()) {
                    tracker.close();
                }
            }
        };
    }

    /** Whose skin a carrier's model was drawn in (by carrier), so its corpse keeps the same face. */
    private static final java.util.Map<java.util.UUID, java.util.UUID> SKINS = new java.util.concurrent.ConcurrentHashMap<>();

    /**
     * Puts {@code modelId} on {@code entity}, replacing any copy of it already there, and hides the entity. With
     * {@code skin}, the model's player-limb bones draw that player's skin and armor (read live from the player). Needs
     * BetterModel's {@code module.player-animation} for the skin limbs.
     */
    public static io.github.amitelia.occultech.boss.Prop wear(String modelId, Entity entity,
                                                               @javax.annotation.Nullable org.bukkit.entity.Player skin) {
        var renderer = BetterModel.model(modelId).orElse(null);
        if (renderer == null) {
            return null;
        }
        BetterModel.registry(entity.getUniqueId()).ifPresent(registry -> registry.trackers().stream()
            .filter(tracker -> tracker.renderer().name().equals(modelId)).toList().forEach(kr.toxicity.model.api.tracker.Tracker::close));
        kr.toxicity.model.api.tracker.EntityTracker tracker = skin == null
            ? renderer.create(BukkitAdapter.adapt(entity))
            : renderer.create(BukkitAdapter.adapt(entity), kr.toxicity.model.api.profile.ModelProfile.of(BukkitAdapter.adapt(skin)).asUncompleted());
        if (skin != null) {
            SKINS.put(entity.getUniqueId(), skin.getUniqueId());
        } else {
            SKINS.remove(entity.getUniqueId());
        }
        entity.setInvisible(true);
        return wrap(tracker, () -> { });
    }

    /** How long a corpse stays: the longest death clip (2.8 s) and a moment lying still. */
    private static final long CORPSE_TICKS = 90;

    /** See {@link io.github.amitelia.occultech.boss.BossBody#corpse}. */
    public static io.github.amitelia.occultech.boss.Prop corpse(org.bukkit.plugin.Plugin plugin, Entity dead) {
        var registry = BetterModel.registry(dead.getUniqueId()).orElse(null);
        if (registry == null || registry.trackers().isEmpty()) {
            return null;
        }
        String modelId = registry.trackers().iterator().next().renderer().name();
        org.bukkit.Location at = dead.getLocation();
        at.setYaw(dead instanceof org.bukkit.entity.LivingEntity living ? living.getBodyYaw() : at.getYaw());
        at.setPitch(0F);
        // a model drawn in a player's skin keeps that face in death, if the player is still here
        java.util.UUID skinId = SKINS.remove(dead.getUniqueId());
        org.bukkit.entity.Player skin = skinId == null ? null : org.bukkit.Bukkit.getPlayer(skinId);
        io.github.amitelia.occultech.boss.Prop corpse = skin != null ? profiledProp(modelId, at, skin) : prop(modelId, at);
        if (corpse == null) {
            return null;
        }
        registry.trackers().forEach(tracker -> tracker.update(TrackerUpdateAction.togglePart(false)));
        corpse.animate("death");
        long[] age = {0};
        io.github.amitelia.occultech.core.Tasks.atTimer(at, task -> {
            age[0] += 10;
            if (age[0] >= CORPSE_TICKS) {
                corpse.remove();
                at.getWorld().spawnParticle(org.bukkit.Particle.LARGE_SMOKE, at.clone().add(0, 0.6, 0), 14, 0.4, 0.3, 0.4, 0.01);
                task.cancel();
            } else {
                corpse.refresh();
            }
        }, 10L, 10L);
        return corpse;
    }

    public static boolean available(String modelId) {
        return BetterModel.model(modelId).isPresent();
    }

    public static boolean attached(Entity entity, String modelId) {
        return BetterModel.registry(entity.getUniqueId())
            .map(registry -> registry.trackers().stream().anyMatch(tracker -> tracker.renderer().name().equals(modelId)))
            .orElse(false);
    }

    /** Puts {@code modelId} on {@code entity} (after a Mythic reload lost it). */
    public static void attach(Entity entity, String modelId) {
        BetterModel.model(modelId).ifPresent(renderer -> renderer.create(BukkitAdapter.adapt(entity)));
    }

    public static long count(Entity entity, String modelId) {
        return BetterModel.registry(entity.getUniqueId())
            .map(registry -> registry.trackers().stream().filter(tracker -> tracker.renderer().name().equals(modelId)).count())
            .orElse(0L);
    }

    /** Whether the model's ob_/b_ hitbox bone has its hitbox entity, which passes hits on to the carrier. */
    public static boolean hasHitbox(Entity entity, String modelId) {
        return BetterModel.registry(entity.getUniqueId())
            .map(registry -> registry.trackers().stream().filter(tracker -> tracker.renderer().name().equals(modelId))
                .anyMatch(tracker -> tracker.bones().stream().anyMatch(bone -> bone.getHitBox() != null)))
            .orElse(false);
    }

    /** How many hitbox entities the model's ob_/b_ bones have (a long body carries several). */
    public static long hitboxCount(Entity entity, String modelId) {
        return BetterModel.registry(entity.getUniqueId())
            .map(registry -> registry.trackers().stream().filter(tracker -> tracker.renderer().name().equals(modelId))
                .mapToLong(tracker -> tracker.bones().stream().filter(bone -> bone.getHitBox() != null).count()).sum())
            .orElse(0L);
    }

    /** Debug: each model on the entity, the lowest and highest bone and the head, relative to the entity's feet. */
    public static java.util.List<String> describe(Entity entity) {
        java.util.List<String> out = new java.util.ArrayList<>();
        BetterModel.registry(entity.getUniqueId()).ifPresent(registry -> registry.trackers().forEach(tracker -> {
            float low = Float.MAX_VALUE;
            float high = -Float.MAX_VALUE;
            StringBuilder named = new StringBuilder();
            for (var bone : tracker.bones()) {
                org.joml.Vector3f at = bone.worldPosition();
                low = Math.min(low, at.y);
                high = Math.max(high, at.y);
                String name = bone.name().toString();
                if (name.contains("head") || name.contains("foot") || name.contains("root")) {
                    named.append(String.format(" %s=(%.2f, %.2f, %.2f)", bone.name().name(), at.x, at.y, at.z));
                }
            }
            String boxes = tracker.bones().stream().filter(bone -> bone.getHitBox() != null)
                .map(bone -> bone.name().name()).toList().toString();
            out.add(String.format("%s: bone pivots y %.2f..%.2f;%s; hitboxes %s", tracker.renderer().name(), low, high, named, boxes));
        }));
        return out;
    }

    public static String trackerNames(Entity entity) {
        return BetterModel.registry(entity.getUniqueId())
            .map(registry -> registry.trackers().stream().map(tracker -> tracker.renderer().name()).toList().toString())
            .orElse("no registry");
    }
}
