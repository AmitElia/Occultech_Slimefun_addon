GT convertibles (MythicMobs 5.13 + BetterModel 3.5, no other plugins)

Three paint jobs of the same grand-tourer convertible: Green (the main car), Matte Black (red accent lines) and Grey.

Install: there is no plugin jar; copy these files into the MythicMobs and BetterModel folders already on the server:
  plugins/MythicMobs/Packs/GT/packinfo.yml
  plugins/MythicMobs/Packs/GT/Mobs/GT.yml
  plugins/MythicMobs/Packs/GT/Skills/GT.yml
  plugins/BetterModel/models/gt_mount_green.bbmodel
  plugins/BetterModel/models/gt_mount_black.bbmodel
  plugins/BetterModel/models/gt_mount_grey.bbmodel
then run /bm reload (rebuilds the resource pack with the models) and /mm reload, and spawn one.

Spawn:  /mm mobs spawn GT_GREEN    (or GT_BLACK, GT_GREY)
Remove: /mm mobs kill GT_GREEN     (/kill doesn't work: they are invincible)
Pick up: sneak + right-click an empty car: you get its spawn egg and the car goes (anyone can; not while
someone sits in it). Place the egg on the ground to get the car back. Give eggs: /mm eggs give <player> GT_GREEN

Seats: four. Right-click anywhere on the car: the first player takes the driver's seat (front left), the next ones the
front passenger's seat, then the back row. Sneak gets out. When the driver gets out, the passengers do too.
Driving: W drives, S brakes and reverses, the car turns to face where the driver looks, space revs the engine.
Speed: the car speeds up while W is held, from 4.5 to 15 blocks a second in about 1.75 s (8 steps), and
drops back to 4.5 at once on S, or after half a second without W (it can't coast: like every BetterModel mount it
moves only while a key is held). The wheels roll at every step. The steps are RUNGS in tools/art/mounts/gt_ship.py.
What you see: the wheels rolling, the front wheels and the steering wheel turning, the nose diving under braking and
lifting at a launch, the headlights' day lights and the taillights on while someone drives, the brake lights under
braking, exhaust and tyre smoke. Sounds are vanilla and play only with someone in the driver's seat: a V8 burble, the
engine note with spooling turbos while driving, a rev with a blow-off on space and when pulling away.

Climbing: the car drives up full blocks, and no part of it goes into the step: when a step comes within reach of the
nose (or the tail, reversing) the whole car rises a block before it gets there. Walls two blocks high or more are not
climbed. Snow layers, slabs, soul sand and other low blocks are driven over without lifting, and a parked car
never lifts; a lift that hasn't carried the car up within two seconds always comes down. Off a ledge the car stays level while it drops.

Indestructible: the cars can't be hurt or killed (no damage of any kind, no suffocation in walls), never despawn, can't
be pushed or knocked back, renamed, leashed, or turned into another mob by lightning. Their box is 1.6 blocks tall, so
they can't drive under a one-block gap and no rider's head ends up inside a block.

Players need BetterModel's resource pack with the models in it (rebuilt by /bm reload, then sent to players again).
Spawn cars once the server has finished starting (a car spawned before BetterModel has built its models stays a plain
pig: kill it with /mm mobs kill and spawn it again). Cars already in the world keep their model across restarts.
Entity clearers: the car's click box and seats are BetterModel hitbox entities (armour stands and interactions). The
car tags them and itself CLE_PROTECTED (ClearLaggEnhanced spares that tag) on spawn, on load and every minute.
It runs no console commands: everything uses MythicMobs' own mechanics, so it adds nothing to the console.
