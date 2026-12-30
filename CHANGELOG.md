# Changes

## 0.7.0

Both vehicles are rebuilt inside and out, for MSFS and X-Plane. Sizes were measured again from photos, by perspective.

- **Plane-Mate:** new proportions, uneven window spacing as on the real one, a thin hood over the rear with two deep housings for the folding stairs, padded bars around the canopy, a cab that sits farther forward, dark lift columns, diagonal arms under the raised body, block tread tires and larger state codes.
- **Mobile Lounge:** the two ends now differ as on the real one. The front has the pod with STAND CLEAR below the cab, the rear a rounded cab floor and a grille. New window layout, fluted sides, fenders with arrow turn lamps, a skirt around the lift, a curved hood over the windshield and round-edged ends.
- **Passenger areas:** black benches, red carpet, poles, rails with hanging loops, light panels and a sign above the cab door, after photos of the real cabins. The text on the sign is a guess.
- **Cabs:** new dashboard, gauges, steering wheel, seat and radio. I found no photo of the real cab from inside, so this is still my own design. The Mobile Lounge has a blank plate where the Plane-Mate has the CANOPY button.
- **Paint:** new surfaces with seams, rivets, streaks and wear. Small lettering no longer turns pale at a distance. The 1962 livery is clean, without modern reflective tape.
- The Mobile Lounge's wipers sweep across the glass. They swept above it before.
- **X-Plane: a hardware throttle, rudder, yoke, toe brakes and flap lever should now work.** The plugin moves the vehicle itself, and while it does, X-Plane very likely stops passing joystick axes on to the values that the plugin was reading. Tests by script did not show it, because they write those values directly. The plugin now reads the axes themselves. The parking brake keys and switch are handled by the plugin for the same reason, and the throttle keys if X-Plane ignores them. `Log.txt` says which axis the throttle follows. This passes new tests outside the simulator and **has not been driven with real hardware yet.**
- X-Plane: a throttle lever below idle counts as idle. Use the reverser toggle, a held reverser switch or a reverse axis to back up. A flap lever that was left down before loading no longer raises the body, and one that is moved up while driving lowers it at the next stop.
- MSFS: no change to the controls. New tests cover slow lever movement, both pedals and half pressed toe brakes.
- Checked in X-Plane 12 at Dulles by script, before the change to the hardware controls: driving, steering, brakes, reverse, second cab, lift, doors, canopy and rear stairs. **This version has not been opened in MSFS 2020 or 2024 yet.** The MSFS package passes its file checks and the driving tests outside the simulator.

## 0.6.2

- **Both vehicles, MSFS and X-Plane:** the walls around the end doors now have an inside face. Before, you could see outside past the closed doors from the passenger area.
- Rubber seals around the door leaves and posts beside the cab close the narrow slits that were left. The Mobile Lounge's ceiling now reaches the side walls.
- The plate under the gauges shows the vehicle's fleet number and code, such as 626 G, and changes with the livery. It said "MOBILE LOUNGE IAD" before, which was not based on a photo of the real cab.
- Plane-Mate: the frame of the narrow window beside the cab no longer has square corners sticking out.
- Checked from inside both vehicles in MSFS 2024 and X-Plane 12: the end walls are closed and the plates are right. The window frame was checked in MSFS only.
- Every build now checks that the outside is visible from the passenger area only through glass.

## 0.6.1

First release on GitHub, and the first version for X-Plane 12.

- **X-Plane 12 (Windows):** both vehicles, all liveries, lift, doors, canopy, lights and sound. Tested in 12.4.4 by script. Clicking the cab buttons with a mouse is not tested.
- **MSFS 2020 / 2024:** rebuilt Mobile Lounge cab and liveries for the real fleet. Version 0.6.1 was driven in MSFS 2024 at Dulles by script: driving, steering, braking, reverse, lift, rear doors and lights on both vehicles. The CAB DOORS and CANOPY buttons were clicked with a mouse. Two of the new Plane-Mate liveries were viewed in the simulator, not all of them. MSFS 2020 is not tested.
