// Which of several controls the driver is using. No simulator calls in here.
// X-Plane keeps reading the joystick hardware while a plugin moves the aircraft, but it very likely no longer passes it on to its own throttle,
// pedal and brake values. So the plugin reads both: the hardware axes, and the simulator's value, which scripts and other plugins write.
#pragma once
#include <math.h>

namespace lounge {

struct Source { bool there; double value; };

// Follows the source that moved last. Source 0 is the simulator's own value, the others are hardware axes.
struct Pick {
    enum { MAX = 12 };
    double seen[MAX] = {}, hold = 0, since = 9; bool had[MAX] = {}, started = false, passed = false; int use = -1;       // use: -1 nothing, until something moves
    double read(const Source* s, int n, double dt) {
        const double MOVED = 0.02; int now = -1; hold -= dt; since += dt;
        if (!started) {                                                                      // one axis: follow it from the start. Several: wait to see which one the driver uses, a spare slider may rest at full
            int count = 0; for (int i = 0; i < n; i++) { had[i] = s[i].there; seen[i] = s[i].value; if (i && s[i].there) { count++; use = i; } }
            started = true; if (count != 1) use = count ? -1 : 0;                            // the simulator's value may be left over from loading, so it counts from the start only without hardware
        }
        for (int i = n-1; i >= 0; i--) {
            if (s[i].there != had[i]) { had[i] = s[i].there; seen[i] = s[i].value; if (!had[i] && use == i) use = -1; }                       // unplugged, or plugged in: a new axis counts once it moves
            if (!s[i].there || fabs(s[i].value-seen[i]) <= MOVED) continue;
            if (i == 0) { passed = since < 0.2; seen[0] = s[0].value; now = 0; }             // moved right after an axis: the simulator passes the hardware on after all, and its value counts
            else if (hold <= 0 || passed) { seen[i] = s[i].value; since = 0; if (hold <= 0) now = i; }                                        // otherwise it is looked at again after the wait
        }
        if (now >= 0) use = now;
        if (now == 0) hold = 0.5;
        return use >= 0 ? s[use].value : 0;
    }
    void resume(double simulator) { seen[0] = simulator; hold = 0; }                         // after a replay: the simulator put its value back, nobody moved it
};

// A reverse axis counts only after it was seen at rest, so that one that is set up the wrong way round does not start the vehicle.
struct ReverseLever {
    bool ready = false;
    double read(const Source& s) { if (!s.there) ready = false; else if (s.value < 0.05) ready = true; return ready && s.value > 0.05 ? s.value : 0; }
};
}
