# IAD Mobile Lounges for X-Plane 12

Version 0.7.0. The number follows the MSFS version. Tested in X-Plane 12 on Windows at Dulles by script. Driving with a real throttle and rudder is new in this version and was only tested outside the simulator so far. **Windows only for now.** It is separate from the MSFS version, and uses the same models, liveries and sounds.

- **IAD Plane-Mate 663**: the type with two towers, a screw lift and a canopy that closes against an aircraft.
- **IAD Mobile Lounge 626**: the original 1962 type with a flat roof, a cab at each end and a scissor lift.

## Install

1. Unzip the download. It holds one folder, `IAD Mobile Lounges`.
2. Put that folder in the `Aircraft` folder of X-Plane 12.
3. Start X-Plane, choose New Flight, and search for "Plane-Mate" or "Mobile Lounge" in the aircraft list. The liveries are under Customize.
4. Start at a ramp or gate, not in the air.

To remove it, delete the folder. Nothing else in X-Plane is changed.

## Driving

The usual airplane controls work. Nothing has to be set up for the vehicles, as long as your throttle and rudder are assigned in X-Plane's Joystick settings.

| Action | On your hardware | Menu, or command to bind | Cab button |
|---|---|---|---|
| Drive | Throttle. With several levers, the one moved last counts, also if it is set up as throttle 1 to 8. Or the throttle keys, F1 and F2 | | |
| Back up | Thrust reverser toggle or speed brake toggle, then throttle forward. A held reverser switch works too, or a lever set up as a reverse axis | Change drive direction | FWD/REV |
| Steer | Rudder pedals, yoke or stick left and right, or tiller. The one moved furthest counts | | |
| Brake | Toe brakes, or the regular and maximum brake commands | | |
| Parking brake | Parking brake switch, or the B and V keys | Parking brake | PARK BRK |
| Raise body | Flaps down, one step at a time. A flap axis sets the height, once you move it | Raise the body a step, or all the way | RAISE |
| Lower body | Flaps up | Lower the body a step, or all the way | LOWER |
| Rear doors | Landing gear: up opens, down closes | Open or close the rear doors | REAR DOORS |
| Cab end doors | Open door 1 | Open or close the cab end doors | CAB DOORS |
| Engine on / off | Engage starter / shut down | Start or stop the engine | |
| Canopy, Plane-Mate only | | Extend or retract the canopy | CANOPY |
| Lights | Landing or taxi, beacon and navigation light switches | Headlights, Beacon, Marker lights, Cabin lights | HEAD LT, BEACON, MARKER, CABIN LT |
| Wiper | | Wiper | WIPER |
| Other cab, Mobile Lounge only | | Move to the other cab | |

All of these are in X-Plane's aircraft menu too. To put one on a key or button, search for `iadml` in the Keyboard or Joystick settings.

**It does not move?** If you open the throttle while something holds the vehicle, the lamp of that button flashes: PARK BRK, CAB DOORS or REAR DOORS. It starts with the parking brake as X-Plane sets it.

**No lamp flashes, and the throttle does nothing?**

1. Start the engine, if you began with it off: engage starter, or the engine entry in the aircraft menu.
2. Move the throttle lever. With several levers, nothing counts until you move one.
3. Look for `IAD Mobile Lounges:` in `Log.txt` in the X-Plane folder. It names the joystick axis that the throttle follows. If it names none after you moved the lever, assign the lever as Throttle in the Joystick settings.

When you report a problem, please send those lines.

- The throttle sets a speed, like a governor.
- Direction, doors, lift and canopy only respond when the vehicle is stopped.
- It will not move while a door is open or the lift is moving. With the body raised it creeps at 3 mph.
- On the Mobile Lounge, "Move to the other cab" also changes the driving direction when it stands still, so forward is always the way you look.

These interlocks are my choices. I found no source for how the real ones work.

## Known limits

- Pulling a throttle lever below idle does not back up in X-Plane. It counts as idle. Use the reverser toggle, or a reverse axis.
- **The cab buttons have not been clicked with a mouse yet.** The commands behind them were tested.
- The sound was checked by measuring the output level, not by ear.
- Not tested: Mac and Linux (they will not drive there), VR, X-Plane 11, multiplayer, replay.
- Buildings and other objects do not stop the vehicle.
- X-Plane needs an engine in every aircraft file. The one in ours is a placeholder that stays off, so engine instruments of other plugins show nothing. The diesel is simulated by our plugin.
- X-Plane shows warnings if some of your scenery packages are incomplete. Those are not from this add-on.

## Liveries and sources

There are 28 real Plane-Mates and 19 real Mobile Lounges, plus four special schemes, with numbers and codes read from public photos. The letter of 628 I is inferred. "Cherry Blossom", "Airfield Operations" and "Blue Stripe" are fictional, and the paint colors of "1962 as delivered" are an estimate. I found no photo of Plane-Mates 653, 666 and 667 or Mobile Lounges 621 and 637, so they are not included.

Length, width, height, weight and top speed follow published figures. The wheelbase and the shapes are scaled from photos. Lift travel, lift speed and floor height are estimates.

All sounds are generated by a program. None is a recording of a real lounge.
