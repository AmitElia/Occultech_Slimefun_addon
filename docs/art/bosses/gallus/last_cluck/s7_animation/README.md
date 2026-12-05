# Gallus, the Last Cluck (model 4), session 7: animation

Made by `python bosses/last_cluck_s7.py [clip ...] [--server] [--gifs | --keys]` (run from `tools/art`), on top of the
[session 6](../s6_variants/README.md) rigs.

- **Sheet:** [sheet.png](sheet.png) shows every clip of all three rigs, six frames each.
- **GIFs:** one lit GIF per clip in [lit/](lit/), framed on the rig (the scale player stands just off the left edge; the chick's and the eggs' are prefixed
  `chick_` and `egg_`). `--keys` renders 5 frames a second, for a quick check.
- **Models:** `occultech_gallus_last_cluck.bbmodel`, `occultech_gallus_chick.bbmodel` and
  `occultech_gallus_egg.bbmodel`, the session 6 rigs with the clips below in place of session 3's static poses, with
  their atlases. **Checks:** [report.json](report.json).

## How it moves

The Broiler's method, which you approved after its rework, with a lighter touch: a real-size hen is quick where the
Broiler was heavy.
- **Feet stay flat.** Each planted foot is turned back against the whole pitch above it, through crouches, the sit
  and the squat.
- **The head holds, then snaps.** It holds still and jumps to the next look, as a chicken's does. In the run it's held
  level and thrust out whatever the body does.
- **Gravity, not easing.** The flutter's jump, the chicken-out hops, the sit-down, the egg's drop and the shards all
  follow ballistic arcs or accelerating falls, and each landing rings out through the body.
- **Follow-through from springs.** The Rider is bounced a beat late, and the crown, two texels too wide for his head,
  lags his head's turns and rattles.
- **On the floor, every frame.** Each frame is set on the floor after it's posed. The loose parts (the Rider off the
  saddle, the golden egg, the last feather, the feather puff, the hat, the shards) are solved on their own, so they
  land on the floor and never sink into it.

## The jockey

| Clip | Length | What happens | Shown |
|---|---|---|---|
| pop | 1.6 s | The arrival, under the plugin's poof: it pops up out of a squash to full size with an overshoot. Ta-da: wings out, a flap, a squawk, the Rider's arms up, the crown knocked askew. Then it drops into the ready stance. | |
| idle | 2.4 s loop | Ready to bolt: quick breaths, the weight shifting foot to foot, the head snapping from look to look. A soft bok and a tail flick. The Rider points on and looks the other way, the crown lagging his head. | |
| trot | 0.7 s loop | A quick walk with the head bob, for walking up to the seeds. | |
| run | 0.48 s loop | A sprint: pitched forward, long strides with a flight phase (both feet up), the head held level, the wings out for balance. The Rider is tucked in with a hand on his crown, bounced a beat late. | |
| double_back | 0.9 s | From the run: it skids on the braced left leg, banks hard and swings round, the head turned first to look back at the players, then lowers back into the run. Mythic turns the entity round between 0.3 and 0.6 s. | |
| flutter | 1.1 s | Every hit: a squawk and a jolt, a crouch, a flapping jump 1 block up with the legs dangling, the feathers bursting out round it and drifting down, then the landing, knees soaking it up. The Rider is bounced off the saddle and his crown knocked askew. | `puff` 0.04-0.8 s |
| ruffled | 1.0 s | The low-health hit: a bigger jolt, then a full-body chicken shake that throws feathers out and leaves it ruffled and plucked. | `ruffle`, `ruffle_neck`, `loose_tail` hidden, from 0.2 s; `puff` 0.22-0.75 s |
| peck | 1.2 s loop | Lured: pitched over the seeds, three quick pecks and a scratch with the right foot. The Rider leans back, bored, with a long sigh. | |
| chicken_out | 1.0 s | Near the lurer: it snaps up out of the peck, rears back with the wings flared and flapping, squawks twice and hops back two steps. Then it settles. | |
| caught | 2.8 s, hold | Cornered: a stumble, the knees go and it drops onto its hocks like a roosting hen. The jolt tips the Rider off the left side; he lands on his seat, folds his arms and turns his head away, the crown slipping. The last feather drifts down, rocking, and lands. | `last_feather` from 0.9 s |
| sulk | 3.0 s loop | Sat: the hen breathes and looks about. The Rider sulks, glances back once over his shoulder, huffs and turns away again; the crown slips and settles. | `last_feather` |
| lay_golden | 2.6 s, hold | From the sit it rises into a squat, tail up, and strains in two trembling pushes. The golden egg pops out under it (1.55 s) and lands. A cluck of relief. The Rider looks over at the egg, then turns away with a huff. | `last_feather`, `golden_egg` from 1.55 s |

## The chick

**Reworked after review.** The first pass looked goofy, and in the hatch the chick's head showed through the shell: the
hat sat on its head, and the head is bigger than the closed egg. What changed:
- **The hatch starts as a closed egg.** The chick is tucked inside, shrunk and sunk (its body and head at 0.6, its legs
  folded to 0.3). The hat is held shut on the trousers wherever the chick moves inside, so nothing pokes through. A
  check confirms every cube stays inside the shell until it opens.
- **Calmer motion.** It holds still and looks, instead of bobbing, flapping and snapping all the time. Its wings stay
  tucked, and its tail sways as a counterweight.
- **The bite stays planted.** The trousers and feet stay on the floor; the body and head stretch out over them.

| Clip | Length | What happens | Shown |
|---|---|---|---|
| hatch | 2.2 s | It starts as the closed egg (the plugin swaps it in for the egg rig at the end of `wobble`). Two small knocks from inside. The hat lifts and the chick peeks out under the rim, looks left and right. It stands up out of the trousers, its legs unfolding, and the hat slides off the back and drops to the floor. A fluff shake, the wings stretched, a peep. | `shell_hat` |
| idle | 2.4 s loop | A slow breath that lifts it in its shell, a slow look round with one sharp bird's head-tilt and a peep, the tail swaying. | |
| run | 0.42 s loop | The pack run, a little raptor's scurry: leaning forward, quick short steps, the trousers rolling with each step, the head held level, the tail swinging against the hips, the wings held out a little for balance. | |
| bite | 0.75 s | It coils back, lunges with the jaw opening wide, snaps it shut hard at full stretch (0.3 s), holds a beat and draws back. | |

## The eggs

| Clip | Length | What happens | Shown |
|---|---|---|---|
| land | 0.6 s | Laid on the run: it falls the last block, squashes as it lands and rocks to a stop. | the egg in use |
| wobble | 3.0 s | The hatch timer: three bouts of rocking, each longer, faster and wider, the last one frantic with hops. You can read how close it is. The plugin swaps in the chick at the end. | `hatch` (`splat` hidden) |
| splat | 0.7 s | The splat egg breaks: a squash, the shell gone at 0.1 s, the shards fly out and fall, and the yolk puddle spreads. | `burst` 0.1-0.55 s, `yolk` from 0.1 s |
| smash | 0.6 s | A hatch egg broken before it hatches: a squash and the shards, no puddle. | `hatch` to 0.08 s, then `burst` to 0.5 s |
| golden_idle | 2.0 s loop | The loot egg waiting: a slow rock and a breath. | `golden` |
| crack_open | 1.2 s | The loot egg rocks harder and harder, hops, and bursts into gold shards (0.82 s). | `golden` to 0.82 s, then `gold_burst` |

"Shown" lists the variant bones Mythic should show (or hide) during the clip. The plugin drives them, not the clip.

## Checks

From [report.json](report.json):
- **The floor:** every clip's lowest point is at 0, and the loose parts never go under it.
- **Scale:** the smallest scale key is 0.3 (the yolk puddle as it starts to spread, already flat on the floor). The
  pop starts from 0.35 under the poof. Nothing goes near zero.
- **Steps between keys:** the largest single-frame turns are the flutter's wing beats and the run's foot (about 40-70
  degrees at 30 keys a second, on the fastest moves).
- **In BetterModel:** see the session notes below.
- **Not checked yet:** nobody has seen the clips in a real client.
  - `/bm test occultech_gallus_last_cluck run`
  - `/bm test occultech_gallus_chick hatch`
  - `/bm test occultech_gallus_egg wobble`
  - `/bm test` doesn't show hidden bones, so the puff, the ruffles, the feather, the golden egg and the shards only
    show once Mythic drives them (session 8).

The `_hurt` review copy from session 6 is removed from the servers.

## For session 8 (ship)

- The Mythic mobs and skills: which clip plays when, and the variant bones shown or hidden on the timings above.
- The pop's poof, the double-back's turn (0.3-0.6 s), the lured walk, the eggs laid on the run, and the chick swapped
  in at the end of `wobble`.
- The splat's slow zone sized to the yolk puddle.
