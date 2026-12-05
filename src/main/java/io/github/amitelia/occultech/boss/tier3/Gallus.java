package io.github.amitelia.occultech.boss.tier3;

import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;

import javax.annotation.Nullable;

import org.bukkit.ChatColor;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.SoundCategory;
import org.bukkit.attribute.Attribute;
import org.bukkit.attribute.AttributeInstance;
import org.bukkit.entity.Chicken;
import org.bukkit.entity.Entity;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Player;
import org.bukkit.util.Vector;

import io.github.amitelia.occultech.boss.BossBehavior;
import io.github.amitelia.occultech.boss.BossFight;
import io.github.amitelia.occultech.boss.tier2.Abyss;

/**
 * Tier-3 gate and the final boss (Infinity gear): Gallus, the chicken jockey's prehistoric ancestor, which evolves
 * backwards as it takes damage (docs/design.md, "Gate: Gallus"; art and effects in docs/art/bosses/gallus).
 * <ol>
 * <li><b>The Ancestor (100-65%)</b>: a towering feathered rex with a chicken's face; stomp, roar, jackhammer peck, tail
 * whip; the caveman Rider bonks climbers and throws pebbles. It hatches from a fossil egg and wears half the shell.</li>
 * <li><b>The Missing Link (65-35%)</b>: a flier that bombs eggs, swoops, screeches and crash-lands.</li>
 * <li><b>The Broiler (35-12%)</b>: a fat chicken that belly-flops, charges, slaps and lays splat eggs.</li>
 * <li><b>The Last Cluck (12-0%)</b>: a real-size chicken jockey to catch; it drops eggs that hatch dino chicks, and
 * when caught it lays the golden egg that holds the loot.</li>
 * </ol>
 * One health pool runs across the four forms: each form is its own boss part ({@code fight.spawnBoss("ANCESTOR", ...)})
 * holding its share of the pool. When a form's share runs out, a ball of feathers swallows it and bursts, and the next
 * form comes out (E1); the old body is retired, not killed, so the fight goes on. The fight saves which form it is in.
 * <p>
 * Every attack's warning is on the floor (FloorDecals), timed to its clip; the Rider's signs are part of each clip's
 * skill. Without Mythic the forms are scaled vanilla chickens fighting the same way.
 */
public final class Gallus extends BossBehavior {

    /** The four forms: their share of the pool, solo health, the vanilla chicken's scale without models, hit feathers. */
    enum Form {
        ANCESTOR(0.35, 175, 6.0, "the Ancestor", 1.6, GallusRig.ANCESTOR_CHEST, "entity.chicken", 0.55F, 3F, 13, true),
        MISSING_LINK(0.30, 150, 4.0, "the Missing Link", 1.4, GallusRig.MISSING_LINK_CHEST, "entity.chicken_picky", 0.8F, 2.5F, 0,
            false),
        BROILER(0.23, 115, 5.0, "the Broiler", 1.9, GallusRig.BROILER_CHEST, "entity.chicken", 0.6F, 3F, 12, true),
        LAST_CLUCK(0.12, 60, 1.0, "the Last Cluck", 0.45, GallusRig.LAST_CLUCK_BODY, "entity.chicken", 1.0F, 1.2F, 6, false);

        final double share;
        final double health;
        final double vanillaScale;
        final String title;
        /** Feathers knocked off by its hits are this long (E6: sized to the form). */
        final double feather;
        final double[] chest;
        /** Its voice (E6 sounds.yml): the chicken sound set, base pitch and volume. */
        final String chicken;
        final float pitch;
        final float volume;
        /** Ticks between footfalls while it walks (0: it flies), and whether they land heavy. */
        final int stepEvery;
        final boolean heavy;

        Form(double share, double health, double vanillaScale, String title, double feather, double[] chest, String chicken,
            float pitch, float volume, int stepEvery, boolean heavy) {
            this.share = share;
            this.health = health;
            this.vanillaScale = vanillaScale;
            this.title = title;
            this.feather = feather;
            this.chest = chest;
            this.chicken = chicken;
            this.pitch = pitch;
            this.volume = volume;
            this.stepEvery = stepEvery;
            this.heavy = heavy;
        }

        @Nullable
        Form next() {
            return ordinal() + 1 < values().length ? values()[ordinal() + 1] : null;
        }
    }

    /** Players' hits do a twentieth (health attributes cap at 1024; the pool is 500 solo). */
    private static final double ARMOR = 0.05;
    /** Feathers off a hit at most this often (E6: fast weapons mustn't flood the arena). */
    private static final int FEATHER_GAP = 10;
    private static final int FLINCH_GAP = 20;

    /**
     * A transformation (E1), in seconds from its start: the old form's clip, the feather ball (in blocks {ahead, up,
     * right} from the old form's feet), when the new form is swapped in inside the ball, the burst, the new form's clip.
     */
    private record Change(String oldClip, double[] centre, double[] endCentre, double radius, int feathers, double scale,
        double shed, double ball, double swap, double burst, double[] lo, double[] hi, double shrink, double burstSpeed,
        String newClip, int newClipTicks) {}

    private static final Map<Form, Change> CHANGES = Map.of(
        Form.ANCESTOR, new Change("FLINCH", new double[] {-2.3, 6.04, 0}, new double[] {-2.3, 6.04, 0}, 8.09, 147, 4.05,
            0.15, 1.3, 1.4, 2.2, new double[] {-8.9, 0.6, -2.5}, new double[] {4.3, 11.5, 2.5}, 0, 13, "TAKEOFF", 36),
        Form.MISSING_LINK, new Change("CRASH", new double[] {-0.74, 6.54, 0}, new double[] {-0.74, 6.54, 0}, 8.71, 166, 4.36,
            1.4, 2.4, 2.5, 3.2, new double[] {-7.9, 0.2, -6.5}, new double[] {6.4, 4.2, 6.5}, 0, 13, "SPAWN", 60),
        Form.BROILER, new Change("WINDED", new double[] {-0.17, 4.56, 0}, new double[] {0, 1.4, 0}, 7.21, 123, 3.6,
            0.3, 1.3, 1.4, 2.7, new double[] {-5.1, 0.5, -7.6}, new double[] {4.8, 8.7, 4.2}, 0.806, 15, "POP", 32));

    static {
        // the forms' attacks are declared when Gallus loads (the balance report lists them without a fight)
        GallusAncestor.declare();
        GallusMissingLink.declare();
        GallusBroiler.declare();
        GallusLastCluck.declare();
    }

    private Form form = Form.ANCESTOR;
    private LivingEntity body;
    private boolean modelled;
    private FormLogic logic;
    private GallusFx fx;
    /** A resumed fight's form and its logic's saved state, read before the spawn. */
    private Form resumeForm;
    private String resumeLogic = "";

    // the transformation under way
    private int changeStart = -1;
    private Change change;
    private GallusFx.Ball ball;
    private LivingEntity oldBody;
    private Form nextForm;
    private boolean swapped;
    /** The form's share is spent but it can't change where it is (in the air): it holds at 1 until it can. */
    private boolean changeDue;

    private int featherReady;
    private int flinchReady;
    private int nextCall;
    private int stepTimer;

    public Gallus(BossFight fight) {
        super(fight);
    }

    // ---- the frame --------------------------------------------------------------------------------------------------

    @Override
    public void prepareResume(String data) {
        Map<String, String> saved = parse(data);
        try {
            resumeForm = Form.valueOf(saved.getOrDefault("form", "ANCESTOR"));
        } catch (IllegalArgumentException e) {
            resumeForm = Form.ANCESTOR;
        }
        resumeLogic = saved.getOrDefault("logic", "");
    }

    @Override
    public void spawn(Location at) {
        fx = new GallusFx(fight);
        Form start = resumeForm != null ? resumeForm : Form.ANCESTOR;
        spawnForm(start, at.clone(), at.getYaw());
        logic = logicFor(start);
        logic.load(resumeLogic);
        logic.begin(resumeForm == null);
        if (resumeForm != null) {
            logic.resumed();
        }
    }

    @Override
    public String saveData() {
        // '/' and '=' only: the state line is split on '|' and the logic's own state on ','
        return "form=" + form.name() + (logic == null ? "" : ";logic=" + logic.save());
    }

    @Override
    public void restoreData(String data) {
        // read in prepareResume, before the spawn
    }

    /** The pool: this form's share as its health stands, plus the forms still to come. */
    @Override
    public double healthFraction() {
        if (body == null) {
            return Double.NaN;
        }
        AttributeInstance max = body.getAttribute(Attribute.MAX_HEALTH);
        double own = body.isDead() || max == null ? 0 : body.getHealth() / max.getValue();
        double later = 0;
        for (Form f = form.next(); f != null; f = f.next()) {
            later += f.share;
        }
        return form.share * own + later;
    }

    @Override
    public int phase() {
        return form.ordinal() + 1;
    }

    @Override
    public boolean vanillaMelee() {
        return false;
    }

    @Override
    public boolean usesAntiPillar() {
        return false;
    }

    @Override
    public double verticalLeash() {
        return 20;
    }

    /** A form's share runs out on a hit: it holds at 1 and the feather ball takes it (the last form can die). */
    @Override
    public double modifyIncomingDamage(LivingEntity boss, double damage) {
        if (boss != body || changeStart >= 0 || logic == null || !logic.hittable()) {
            return 0;
        }
        double dealt = damage * ARMOR;
        if (boss.getHealth() - dealt <= 1) {
            if (logic.readyToChange()) {
                transform();
            } else if (!changeDue) {
                changeDue = true;
                logic.forceLand();
            }
            return Math.max(0, boss.getHealth() - 1);
        }
        return dealt;
    }

    @Override
    public void onDamagedBy(LivingEntity boss, Player player, double damage) {
        if (boss != body || changeStart >= 0) {
            return;
        }
        int now = fight.elapsed();
        if (now >= featherReady) {
            // E6: 1-3 feathers off the front of the body, sized to the form, and a small puff
            featherReady = now + FEATHER_GAP;
            Location chest = point(form.chest);
            fx.knock(chest, 1 + ThreadLocalRandom.current().nextInt(3), form.feather, 4.0, Math.max(1.6, form.feather));
            fx.cloud(chest, 3, 2.0, 0.5);
        }
        if (now >= flinchReady && logic.free() && form != Form.LAST_CLUCK) {     // the Last Cluck flutters instead
            flinchReady = now + FLINCH_GAP;
            act("FLINCH");
            logic.flinched();
        }
        logic.onHit(player, damage);
    }

    /**
     * A form that dies outright (not by a player's hit: an outside kill, the self-test) goes straight to the next one
     * without the ball; the last one's death wins the fight.
     */
    @Override
    public void onBossDeath(LivingEntity boss) {
        if (boss != body) {
            return;
        }
        Form next = form.next();
        if (next == null) {
            logic.end();
            return;
        }
        Location at = boss.getLocation();
        float yaw = boss.getBodyYaw();
        logic.end();
        if (ball != null) {
            ball = null;
        }
        changeStart = -1;
        changeDue = false;
        LivingEntity dead = body;
        spawnForm(next, at, yaw);
        fight.retireBoss(dead);
        if (oldBody != null && oldBody != dead && oldBody.isValid()) {
            fight.retireBoss(oldBody);
        }
        oldBody = null;
        logic = logicFor(next);
        logic.begin(false);
    }

    @Override
    public void onAddDeath(Entity entity, @Nullable Player killer) {
        if (logic != null) {
            logic.onAddDeath(entity, killer);
        }
    }

    @Override
    public void move() {
        fx.step();
        footfalls();
        if (changeStart >= 0) {
            changing(fight.elapsed());
            return;
        }
        if (body != null && body.isValid() && logic != null) {
            logic.move(fight.elapsed());
        }
    }

    @Override
    public void tick() {
        if (body == null || !body.isValid() || logic == null || changeStart >= 0) {
            return;
        }
        if (changeDue && logic.readyToChange()) {
            transform();
            return;
        }
        int now = fight.elapsed();
        if (now >= nextCall) {
            // E6: its call now and then, never in an attack's wind-up
            nextCall = now + 120 + ThreadLocalRandom.current().nextInt(120);
            if (logic.calm()) {
                voice("ambient", 1F);
            }
        }
        logic.tick(now);
    }

    // ---- the transformation (E1) ------------------------------------------------------------------------------------

    private void transform() {
        Form next = form.next();
        Change c = CHANGES.get(form);
        if (next == null || c == null) {
            return;
        }
        changeDue = false;
        changeStart = fight.elapsed();
        change = c;
        nextForm = next;
        swapped = false;
        oldBody = body;
        String oldClip = logic.changeClip(c.oldClip());
        logic.end();
        act(oldClip);
        act("SWALLOWED");
        float yaw = body.getBodyYaw();
        Location feet = body.getLocation();
        feet.setY(floorY(feet));     // a flier is dropped onto the floor as it goes in (its end())
        ball = fx.ball(feet, yaw, c.centre(), c.endCentre(), c.radius(), c.feathers(), c.scale(), c.shed(), c.ball(),
            c.burst(), c.lo(), c.hi(), c.shrink(), c.burstSpeed());
    }

    private void changing(int now) {
        double t = (now - changeStart) / 20.0;
        Change c = change;
        Location middle = ball.middle();
        if (t >= c.ball() - 0.1 && t < c.burst() && (now - changeStart) % 2 == 0) {
            // a churn of clouds inside the ball hides the swap
            ThreadLocalRandom r = ThreadLocalRandom.current();
            double rad = ball.radiusAt(t) * 0.6;
            for (int i = 0; i < 8; i++) {
                Location p = middle.clone().add(r.nextGaussian() * rad / 2, r.nextGaussian() * rad / 2, r.nextGaussian() * rad / 2);
                p.getWorld().spawnParticle(Particle.CLOUD, p, 0, r.nextGaussian(), r.nextGaussian(), r.nextGaussian(), 0.08);
            }
        }
        if (!swapped && t >= c.swap()) {
            swapped = true;
            Location at = oldBody.getLocation();
            float yaw = oldBody.getBodyYaw();
            spawnForm(nextForm, at, yaw);
            fight.retireBoss(oldBody);
            oldBody = null;
            logic = logicFor(nextForm);
        }
        if (swapped && t >= c.burst()) {
            changeStart = -1;
            ball = null;
            middle.getWorld().spawnParticle(Particle.EXPLOSION, middle, 2, 1, 1, 1, 0);
            for (int i = 0; i < 24; i++) {
                double a = Math.PI * 2 * i / 24;
                middle.getWorld().spawnParticle(Particle.POOF, middle, 0, Math.cos(a), 0.2, Math.sin(a), 0.5);
            }
            if ("TAKEOFF".equals(c.newClip())) {
                // the Missing Link's takeoff carries no burst: the ball's own (sounds.yml, transformations.burst)
                sound(middle, "entity.wind_charge.wind_burst", 3F, 0.6F);
                sound(middle, "block.wool.break", 2F, 0.7F);
            }
            act(c.newClip());
            fight.broadcast("&6Gallus evolves backwards - &f" + form.title + " bursts out of the feathers!");
            logic.begin(false);
            logic.busyFor(c.newClipTicks());
        }
    }

    // ---- bodies -----------------------------------------------------------------------------------------------------

    private void spawnForm(Form f, Location at, float yaw) {
        form = f;
        modelled = fight.usesMythicBody(f.name());
        Location spot = at.clone();
        spot.setYaw(yaw);
        spot.setPitch(0F);
        body = fight.spawnBoss(f.name(), Chicken.class, spot, c -> {
            c.setCustomName(ChatColor.GOLD + "Gallus" + ChatColor.GRAY + ", " + f.title);
            c.setCustomNameVisible(true);
            Abyss.puppet(c);
            c.setGravity(true);
            c.setAdult();
            c.setEggLayTime(Integer.MAX_VALUE);
            c.setRotation(yaw, 0F);
            BossFight.setAttribute(c, Attribute.MAX_HEALTH, f.health);
            BossFight.setAttribute(c, Attribute.KNOCKBACK_RESISTANCE, 1);
            BossFight.setAttribute(c, Attribute.SAFE_FALL_DISTANCE, 1024);
        });
        body.setBodyYaw(yaw);
        if (!modelled) {
            BossFight.setAttribute(body, Attribute.SCALE, f.vanillaScale);
        }
    }

    private FormLogic logicFor(Form f) {
        return switch (f) {
            case ANCESTOR -> new GallusAncestor(this);
            case MISSING_LINK -> new GallusMissingLink(this);
            case BROILER -> new GallusBroiler(this);
            case LAST_CLUCK -> new GallusLastCluck(this);
        };
    }

    // ---- for the forms ----------------------------------------------------------------------------------------------

    BossFight fight() {
        return fight;
    }

    LivingEntity body() {
        return body;
    }

    GallusFx fx() {
        return fx;
    }

    Form form() {
        return form;
    }

    boolean modelled() {
        return modelled;
    }

    /** The form's clip skill, GALLUS_<FORM>_<CLIP> (look and sound only). */
    void act(String clip) {
        if (modelled && body != null) {
            fight.playAction(body, form.name() + "_" + clip);
        }
    }

    /** A rig point ({ahead, up, right} in blocks, GallusRig) in the world, for the body facing its yaw. */
    Location point(double[] v) {
        Location at = body.getLocation();
        Vector ahead = ahead();
        Vector right = new Vector(-ahead.getZ(), 0, ahead.getX());
        return at.add(ahead.multiply(v[0])).add(0, v[1], 0).add(right.multiply(v[2]));
    }

    /** Where the body faces, flat. */
    Vector ahead() {
        double yaw = Math.toRadians(body.getBodyYaw());
        return new Vector(-Math.sin(yaw), 0, Math.cos(yaw));
    }

    /** Turns body and head to face along {@code direction} (flat). */
    void face(Vector direction) {
        if (direction.lengthSquared() < 1e-4) {
            return;
        }
        float yaw = (float) Math.toDegrees(Math.atan2(-direction.getX(), direction.getZ()));
        body.setBodyYaw(yaw);
        body.setRotation(yaw, 0F);
    }

    /** The top of the floor under {@code at}: the first solid block within 40 below (a flier is up to 12 off it). */
    static double floorY(Location at) {
        org.bukkit.block.Block block = at.getBlock();
        for (int i = 0; i < 40 && block.getY() > at.getWorld().getMinHeight(); i++) {
            if (!block.isPassable()) {
                return block.getY() + 1;
            }
            block = block.getRelative(0, -1, 0);
        }
        return at.getY();
    }

    /** The form's own chicken voice ({@code ambient}, {@code hurt}, {@code death}) at its pitch times {@code x}. */
    void voice(String event, float x) {
        if (body != null) {
            sound(body.getLocation(), form.chicken + "." + event, form.volume, Math.max(0.5F, Math.min(2F, form.pitch * x)));
        }
    }

    /** E6's low-health shed sounds, for a form whose shed has no clip of its own (the Ancestor's ruffle hit). */
    void shedSounds() {
        voice("hurt", 0.85F);
        Location at = body.getLocation();
        float p = Math.max(0.5F, Math.min(2F, form.pitch * 1.3F));
        for (int i = 0; i < 3; i++) {
            io.github.amitelia.occultech.core.Tasks.on(body, () -> sound(body.getLocation(), "entity.parrot.fly", 0.8F, p), 2L + 3L * i);
        }
        sound(at, "block.wool.break", 1.5F, form.pitch);
    }

    /** E6's footfalls while a form walks: a step, and a heavy one under the big forms. */
    private void footfalls() {
        if (body == null || !body.isValid() || changeStart >= 0 || form.stepEvery == 0 || !body.isOnGround()) {
            return;
        }
        Vector v = body.getVelocity();
        if (v.getX() * v.getX() + v.getZ() * v.getZ() < 0.03 * 0.03) {
            stepTimer = 0;
            return;
        }
        if (stepTimer++ % form.stepEvery == 0) {
            Location at = body.getLocation();
            sound(at, "entity.chicken.step", form.heavy ? 1.5F : 0.6F, form.pitch);
            if (form.heavy) {
                sound(at, "entity.hoglin.step", 1.5F, form.pitch);
            }
        }
    }

    static void sound(Location at, String key, float volume, float pitch) {
        at.getWorld().playSound(at, key, SoundCategory.HOSTILE, volume, pitch);
    }

    /** The fight's current form name (the self-test reads it). */
    public String formName() {
        return form.name();
    }

    /** Sets off the current form's transformation now, as a hit that empties its share would (the self-test). */
    public void transformForTest() {
        if (changeStart < 0 && logic != null && !changeDue) {
            if (logic.readyToChange()) {
                transform();
            } else {
                body.setHealth(Math.min(body.getHealth(), 1));
                changeDue = true;
                logic.forceLand();
            }
        }
    }

    /** Brings a flier down to crash as if it had taken enough damage while low (the self-test). */
    public void crashForTest() {
        if (logic instanceof GallusMissingLink link) {
            link.comeDown();
        }
    }

    /** The Broiler lays a splat egg now (the self-test). */
    public void layEggForTest() {
        if (logic instanceof GallusBroiler broiler) {
            broiler.layForTest();
        }
    }

    /** The Broiler's splat eggs still lying (the self-test). */
    public int eggsForTest() {
        return logic instanceof GallusBroiler broiler ? broiler.liveEggs() : -1;
    }

    /** The Broiler sits down winded now (the self-test). */
    public void windForTest() {
        if (logic instanceof GallusBroiler broiler) {
            broiler.windForTest();
        }
    }

    /** The Last Cluck drops a hatch egg now (the self-test). */
    public void hatchEggForTest() {
        if (logic instanceof GallusLastCluck cluck) {
            cluck.dropEgg(true);
        }
    }

    /** The dino chicks running (the self-test). */
    public int chicksForTest() {
        return logic instanceof GallusLastCluck cluck ? cluck.liveChicks() : -1;
    }

    /** Whether the current form is in the air (the self-test checks the Missing Link flies). */
    public boolean airborne() {
        return body != null && body.getLocation().getY() - floorY(body.getLocation()) > 2.5;
    }

    /** The current form's state name, for the self-test (e.g. the Missing Link's CRUISE, DAZED). */
    public String stateForTest() {
        return logic == null ? "" : logic.stateName();
    }

    /** Displays Gallus's effects have up (the self-test checks the feather ball and that they all go). */
    public int effectDisplays() {
        return fx == null ? 0 : fx.live();
    }

    static Map<String, String> parse(String data) {
        Map<String, String> out = new HashMap<>();
        if (data == null) {
            return out;
        }
        for (String part : data.split(";")) {
            int eq = part.indexOf('=');
            if (eq > 0) {
                out.put(part.substring(0, eq), part.substring(eq + 1));
            }
        }
        return out;
    }

    /** One form's fighting: Gallus runs the frame (pool, transformations, hit reactions) and calls into it. */
    abstract static class FormLogic {
        final Gallus g;
        int busyUntil;

        FormLogic(Gallus g) {
            this.g = g;
        }

        /** Its arrival is over (or it was resumed): it fights. {@code arrival}: the fight's first spawn. */
        abstract void begin(boolean arrival);

        abstract void move(int now);

        abstract void tick(int now);

        /** Swallowed by the ball or killed: anything of its own (stars, a lure) goes. */
        void end() {}

        /** A player's hit landed for {@code damage} (after armor). */
        void onHit(Player player, double damage) {}

        /** Not winding up or in an attack: a call or a turn won't step on anything. */
        boolean calm() {
            return free();
        }

        /** A flinch clip played over whatever it was doing. */
        void flinched() {}

        /** Whether the feather ball may take it where it is (a flier must be down first). */
        boolean readyToChange() {
            return true;
        }

        /** Its share is spent: get somewhere it can change (a flier crash-lands). */
        void forceLand() {}

        /** A resumed fight: it starts again from where it stands, its arrival or burst clip not played. */
        void resumed() {}

        /** The clip the old form plays as the ball takes it (E1's, unless where it is calls for another). */
        String changeClip(String planned) {
            return planned;
        }

        String stateName() {
            return "";
        }

        void onAddDeath(Entity entity, @Nullable Player killer) {}

        /** Between clips: it may flinch, turn, start something. */
        boolean free() {
            return g.fight.elapsed() >= busyUntil;
        }

        /** Whether players' hits count (not inside its arrival). */
        boolean hittable() {
            return true;
        }

        void busyFor(int ticks) {
            busyUntil = Math.max(busyUntil, g.fight.elapsed() + ticks);
        }

        /** Its state for a resumed fight, without ';' '|' or '='. */
        String save() {
            return "";
        }

        void load(String data) {}
    }
}
