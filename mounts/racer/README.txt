F1 racers (MythicMobs 5.13 + BetterModel 3.5, no other plugins)

Three paint jobs of the same modern F1 car: Eclipse (#13, violet and gold), Sunset (#21, cream, magenta and orange)
and Arcane (#66, charcoal and cyan), with the Adults Night Out sponsor livery.

Install: there is no plugin jar; copy these files into the MythicMobs and BetterModel folders already on the server:
  plugins/MythicMobs/Packs/Racer/packinfo.yml
  plugins/MythicMobs/Packs/Racer/Mobs/Racer.yml
  plugins/MythicMobs/Packs/Racer/Skills/Racer.yml
  plugins/BetterModel/models/racer_mount_eclipse.bbmodel
  plugins/BetterModel/models/racer_mount_sunset.bbmodel
  plugins/BetterModel/models/racer_mount_arcane.bbmodel
then run /bm reload (rebuilds the resource pack with the models) and /mm reload, and spawn one.

Spawn:  /mm mobs spawn RACER_ECLIPSE    (or RACER_SUNSET, RACER_ARCANE)
Remove: /mm mobs kill RACER_ECLIPSE     (/kill doesn't work: they are invincible)
Pick up: sneak + right-click an empty car: you get its spawn egg and the car goes (anyone can; not while
someone sits in it). Place the egg on the ground to get the car back. Give eggs: /mm eggs give <player> RACER_ECLIPSE

Driving: right-click anywhere on the car to sit in the cockpit. W drives, S brakes and reverses, the car turns to face
where you look, space revs the engine (and opens and closes the rear wing's flap, DRS, while driving), sneak gets out. One seat.
Speed: the car speeds up while W is held, from 5 to 16 blocks a second in about 1.4 s (8 steps), and drops
back to 5 at once on S, or after half a second without W (it can't coast: like every BetterModel mount it moves only
while a key is held). Reversing goes at a quarter of the current speed. The wheels roll at every step. The steps are
RUNGS in tools/art/mounts/racer_ship.py (Options.MovementSpeed 1.0 is the 12-blocks-a-second reference they multiply).
What you see: the wheels rolling (with glowing brake discs showing through the spokes), the front wheels and the
steering wheel turning, the nose diving under braking and lifting at a launch, the wing flaps opening, the rain light
blinking, exhaust and tyre smoke. Sounds are vanilla (no extra resource pack) and play only with someone in the driver's
seat: an idle hum, an engine whine with combustion and a spooling turbo while driving, a rev with a turbo blow-off on
space and when pulling away. No drift or squeal sounds. The cars can't be pushed.

Climbing: the car drives up full blocks, and no part of it goes into the step: when a step comes within reach of the
nose (or the tail, reversing) the whole car rises a block before it gets there, and settles once it is up. Walls two
blocks high or more are not climbed. Snow layers, slabs, soul sand and other low blocks are driven over without lifting, and a parked car
never lifts; a lift that hasn't carried the car up within two seconds always comes down. Off a ledge the car stays level while it drops.

Indestructible: the cars can't be hurt or killed (Invincible: no damage of any kind, no suffocation in walls, no fire,
lava, fall, explosion or drowning damage), never despawn, can't be pushed or knocked back, renamed, leashed, or turned
into another mob by lightning. Their box is 1.6 blocks tall, so they can't drive under a one-block gap and the driver's
head never ends up inside a block.

Players need BetterModel's resource pack with the models in it (rebuilt by /bm reload, then sent to players again):
without it every part shows as a purple-black cube.
Spawn cars once the server has finished starting: BetterModel builds its models in the first seconds, and a car spawned
before that stays a plain pig (kill it with /mm mobs kill and spawn it again). Cars already in the world keep their
model across restarts.
Entity clearers: the car's click box and seat are BetterModel hitbox entities (armour stands and interactions). The car
tags them and itself CLE_PROTECTED (ClearLaggEnhanced spares that tag) on spawn, on load and every minute; with a
different clearing plugin, exclude that tag or those entity types near the car.
It runs no console commands: everything uses MythicMobs' own mechanics, so it adds nothing to the console.
Ownership, despawning and how players get a car are up to you.
