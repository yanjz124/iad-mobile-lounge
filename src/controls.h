// Which of several controls the driver is using. No simulator calls in here.
// X-Plane keeps reading the joystick hardware while a plugin moves the aircraft, but it no longer passes it on to its own throttle, pedal
// and brake values. So the plugin reads both: the hardware axes, and the simulator's value, which scripts and other plugins write.
#pragma once
#include <math.h>

namespace lounge {

struct Source { bool there; double value; };

// Follows the source that moved last. Source 0 is the simulator's own value, the others are hardware axes.
struct Pick {
    enum { MAX = 12 };
    double seen[MAX] = {}, hold = 0; bool had[MAX] = {}, started = false; int use = 0;       // use: -1 nothing until something moves
    int furthest(const Source* s, int n) const { int b = -1; for (int i = 1; i < n; i++) if (s[i].there && (b < 0 || fabs(s[i].value) > fabs(s[b].value))) b = i; return b; }
    double read(const Source* s, int n, double dt) {
        const double MOVED = 0.02; int now = -1; hold -= dt;
        if (!started) { started = true; use = furthest(s, n); if (use < 0) use = 0; for (int i = 0; i < n; i++) { had[i] = s[i].there; seen[i] = s[i].value; } }   // hardware first: the other value may be left over from loading
        for (int i = n-1; i >= 0; i--) {
            if (s[i].there != had[i]) { had[i] = s[i].there; seen[i] = s[i].value; if (!had[i] && use == i) use = furthest(s, n); }             // unplugged, or plugged in: a new axis counts once it moves
            if (s[i].there && fabs(s[i].value-seen[i]) > MOVED) { seen[i] = s[i].value; now = i; }
        }
        if (now == 0) { use = 0; hold = 0.5; } else if (now > 0 && hold <= 0) use = now;     // if the simulator passes the hardware on after all, both move and its value counts
        return use >= 0 ? s[use].value : 0;
    }
};

// A reverse axis counts only after it was seen at rest, so that one that is set up the wrong way round does not start the vehicle.
struct ReverseLever {
    bool ready = false;
    double read(double value) { if (value < 0.05) ready = true; return ready && value > 0.05 ? value : 0; }
};
}
