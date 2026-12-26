// Drive, lift and door model for the Dulles mobile lounges. No simulator calls in here, so it can be tested on its own.
#pragma once
#include <math.h>

namespace lounge {

const double PI = 3.14159265358979323846, MPH = 0.44704, FT = 0.3048;

struct Spec {
    double vmax, vrev;        // m/s, governed speed forward and in reverse
    double wheelbase, cgRear; // m, center of gravity ahead of the rear axle
    double tireR, mass, power;// m, kg, W at the wheels
    double liftMax, liftRate; // m, m/s
    bool rearCab, canopy;     // reverse is driven from the rear cab with the rear axle steering
};
// Speeds, power and weight are published figures. Lift travel, lift rate and wheelbase are estimates (see the guide).
inline Spec planeMate()    { return { 20*MPH,  8*MPH,  6.8, 3.1, 0.70, 41957, 200000, 3.40, 0.085, false, true }; }
inline Spec mobileLounge() { return { 26*MPH, 26*MPH, 11.4, 5.7, 0.79, 45359, 205000, 1.10, 0.040, true, false }; }

struct Input {
    double throttle = 0, brake = 0, steer = 0;  // 0..1, 0..1, -1 (left) .. 1 (right), as seen by the driver
    bool park = false, headlights = false, wiper = false, rearView = true;  // rearView: the driver looks out of the rear cab
};

// Real hardware is never quite still in the middle: ignore the first few percent, then start gently for small corrections.
inline double shape(double x) { double a = fabs(x) > 1 ? 1 : fabs(x), z = 0.04; if (a <= z) return 0; a = (a-z)/(1-z); a = 0.45*a+0.55*a*a*a; return x < 0 ? -a : a; }

struct State {
    bool leverRev = false; double pause = 0;  // reverse was chosen by pulling the throttle below idle; time at rest before it takes effect
    int dir = 1;                 // 1 forward, -1 reverse (rear cab on the Mobile Lounge)
    double v = 0, steer = 0;     // m/s along the body, steering angle in radians in the driver's frame
    double lift = 0, liftTarget = 0;
    double doorF = 0, doorR = 0, canopy = 0; bool wantF = false, wantR = false, wantCanopy = false;
    double wheel = 0, wipe = 0, clock = 0, blinkHold = 0; int turn = 0; bool braking = false;
    // engine and sound signals. Pulses count down from 0.3 s; the sound files start when they appear
    bool engine = true; double rpm = 750, load = 0, crank = 0;
    double pStart = 0, pStop = 0, pThud = 0, pLiftStop = 0, pAir = 0, pClick = 0; bool wasPark = false, wasDoor = false, wasLift = false;
    // results for the simulator
    double velX = 0, velZ = 0, yawRate = 0;
};

inline double clampd(double x, double a, double b) { return x < a ? a : x > b ? b : x; }
inline double toward(double x, double t, double step) { return x < t ? fmin(t, x+step) : fmax(t, x-step); }
inline double smooth(double t) { return t*t*(3-2*t); }

inline bool raised(const State& s) { return s.lift > 0.02 || s.liftTarget > 0.02; }
inline bool doorsOpen(const State& s) { return s.wantF || s.wantR || s.doorF > 0.01 || s.doorR > 0.01; }
inline bool stopped(const State& s) { return fabs(s.v) < 0.05; }

// Driver requests. Each returns true when it was accepted.
inline bool setDir(State& s, int d) { if (!stopped(s)) return false; s.dir = d; s.leverRev = false; return true; }
inline bool toggleDir(State& s) { return setDir(s, -s.dir); }
inline bool liftTo(State& s, const Spec& p, double part) { if (!stopped(s) || !s.engine || s.crank > 0) return false; s.liftTarget = clampd(part, 0, 1)*p.liftMax; return true; }
inline bool moveLift(State& s, const Spec& p, double by) { if (!stopped(s) || !s.engine || s.crank > 0) return false; s.liftTarget = clampd(s.liftTarget+by, 0, p.liftMax); return true; }
inline bool toggleFront(State& s) { if (!stopped(s)) return false; s.wantF = !s.wantF; return true; }
inline bool toggleRear(State& s) { if (!stopped(s)) return false; s.wantR = !s.wantR; return true; }
inline bool toggleCanopy(State& s, const Spec& p) { if (!p.canopy || !stopped(s)) return false; s.wantCanopy = !s.wantCanopy; return true; }

const double PULSE = 0.3, IDLE = 750, CRANK = 1.6;
inline bool running(const State& s) { return s.engine && s.crank <= 0; }
inline bool startEngine(State& s) { if (s.engine) return false; s.engine = true; s.crank = CRANK; s.pStart = PULSE; return true; }
inline bool stopEngine(State& s) { if (!s.engine || !stopped(s)) return false; s.engine = false; s.crank = 0; s.liftTarget = s.lift; s.pStop = PULSE; return true; }

// Engine speed, measured from two ride videos: the firing tone idles near 75 Hz and climbs without steps to about 120 Hz at speed. Scaled so that 10 rpm is 1 Hz;
// the real engine speed and cylinder count are not known. The raised idle for the lift is an assumption.
// how hard the driver asks the converter to pull
inline double pullOf(const State& s, const Input& in) { return in.park || doorsOpen(s) || in.brake > 0.02 ? 0 : clampd(in.throttle*3, 0, 1); }
inline void engineStep(State& s, const Spec& p, const Input& in, double acc, bool lifting, bool door, double dt) {
    double mph = fabs(s.v)/MPH, target = 0;
    double pull = pullOf(s, in);
    if (running(s)) target = lifting ? 950 : fmax(IDLE+pull*190, IDLE+470*mph*MPH/p.vmax);
    s.crank = fmax(0, s.crank-dt); s.rpm = toward(s.rpm, target, (running(s) ? 160 : 500)*dt);
    double want = !running(s) ? 0 : lifting ? 70 : clampd(12+110*fmax(acc, 0)/0.7+2.0*mph, 0, 100); s.load = toward(s.load, want, 160*dt);
    double* q8[] = { &s.pStart, &s.pStop, &s.pThud, &s.pLiftStop, &s.pAir, &s.pClick }; for (double* q : q8) *q = fmax(0, *q-dt);
    if (s.wasDoor && !door) s.pThud = PULSE;
    if (s.wasLift && !lifting) s.pLiftStop = PULSE;
    if (s.wasPark != in.park) s.pAir = PULSE;
    s.wasDoor = door; s.wasLift = lifting; s.wasPark = in.park;
}

// Throttle below idle (the reverse range of a throttle quadrant) means drive backward: brake to a stop, wait a moment, change direction, go.
// Pushing the lever forward again does the same the other way round. Reverse chosen with the button stays until the button is used.
inline Input lever(State& s, const Input& raw, double dt) {
    Input in = raw; const double z = 0.03; bool back = raw.throttle < -z, ahead = raw.throttle > z;
    in.throttle = back ? clampd((-raw.throttle-z)/(0.25-z), 0, 1) : ahead ? clampd((raw.throttle-z)/(1-z), 0, 1) : 0;
    int want = back ? -1 : ahead && s.leverRev ? 1 : s.dir;
    if (want != s.dir) { in.throttle = 0; if (!stopped(s)) { s.pause = 0.7; in.brake = fmax(in.brake, 0.35); } else if ((s.pause -= dt) <= 0) { s.dir = want; s.leverRev = back; s.pause = 0; } }
    return in;
}

inline void step(State& s, const Spec& p, const Input& raw, double dt) {
    Input in = lever(s, raw, dt); dt = clampd(dt, 0, 0.1); s.clock += dt;
    if (p.rearCab && s.dir < 0 && !in.rearView) in.steer = -in.steer;                       // backing up while looking forward steers like a car
    // body systems
    s.lift = toward(s.lift, s.liftTarget, p.liftRate*dt);
    s.doorF = toward(s.doorF, s.wantF ? 1 : 0, dt/3); s.doorR = toward(s.doorR, s.wantR ? 1 : 0, dt/3); s.canopy = toward(s.canopy, s.wantCanopy ? 1 : 0, dt/6);
    // speed: governed, power limited, 3 mph while the body is raised, held while a door is open or the lift is moving
    double limit = s.dir > 0 ? p.vmax : p.vrev; if (raised(s)) limit = fmin(limit, 3*MPH);
    bool hold = in.park || !running(s) || doorsOpen(s) || fabs(s.lift-s.liftTarget) > 1e-6;
    double want = hold ? 0 : clampd(in.throttle, 0, 1)*limit, sp = s.v*s.dir, brake = clampd(in.brake, 0, 1);
    if (in.throttle < 0.02) want = 0;
    double acc;
    if (sp < want) acc = fmin(fmin(0.7, p.power/(p.mass*fmax(sp, 0.5))), (want-sp)/0.6);
    else acc = -fmin(0.55, (sp-want)/0.5+0.05);                                             // retarder and rolling drag
    acc = fmin(acc, brake > 0.02 ? -3.2*brake : 9.0); if (hold) acc = fmin(acc, -2.2);
    double before = sp; sp += acc*dt;
    if (sp < 0 || (want == 0 && sp < 0.03)) sp = 0;                                         // brakes stop the vehicle, they never push it back
    s.braking = brake > 0.02 || in.park || hold || (before > 0.2 && acc < -0.45); s.v = sp*s.dir;
    bool moving = s.doorF != (s.wantF ? 1 : 0) || s.doorR != (s.wantR ? 1 : 0);
    engineStep(s, p, in, sp > 0.05 ? acc : 0, fabs(s.lift-s.liftTarget) > 1e-6, moving, dt);
    // steering: 35 degrees at a crawl, reduced so that side acceleration stays below 0.12 g
    double most = 35*PI/180; if (sp > 0.5) most = fmin(most, atan(1.2*p.wheelbase/(sp*sp)));
    s.steer = clampd(toward(s.steer, clampd(in.steer, -1, 1)*35*PI/180, 28*PI/180*dt), -most, most);
    // kinematics: the axle that does not steer cannot slide sideways
    bool rear = p.rearCab && s.dir < 0; double w = (rear ? sp : s.v)*tan(s.steer)/p.wheelbase;
    s.yawRate = w; s.velZ = s.v; s.velX = rear ? -w*(p.wheelbase-p.cgRear) : w*p.cgRear;
    s.wheel += s.v*dt/(2*PI*p.tireR); s.wheel -= floor(s.wheel);
    s.wipe = in.wiper || fmod(s.wipe, 1) > 0.02 ? fmod(s.wipe+dt/1.5, 1) : 0;
    // turn signals follow the wheel, hazards run while the body is raised
    if (fabs(in.steer) > 0.35 && sp > 0.1) { s.turn = in.steer > 0 ? 1 : -1; s.blinkHold = 1.5; } else if ((s.blinkHold -= dt) <= 0) { s.turn = 0; s.blinkHold = 0; }
}

// Animation and light outputs, 0..100 for animations and 0..1 for lights
struct Output { double lift, doorF, doorR, canopy, steerF, steerR, wheelSteer, wheel, wiper, speed, liftDial, turnL, turnR, brake, head;
    double hint, rpm, load, start, stop, door, thud, canopyMove, liftMove, liftStop, air, click, tick, beep, chime; };
inline Output outputs(const State& s, const Spec& p, const Input& in) {
    Output o; bool rear = p.rearCab && s.dir < 0, flash = fmod(s.clock, 0.75) < 0.4; double a = 50+50*s.steer/(35*PI/180);
    o.lift = 100*s.lift/p.liftMax; o.doorF = 100*smooth(s.doorF); o.doorR = 100*smooth(s.doorR); o.canopy = 100*smooth(s.canopy);
    o.steerF = rear ? 50 : a; o.steerR = rear ? a : 50; o.wheelSteer = a; o.wheel = 100*s.wheel; o.wiper = 100*(s.wipe < 0.5 ? smooth(2*s.wipe) : smooth(2-2*s.wipe));
    o.speed = clampd(fabs(s.v)/MPH/30*100, 0, 100); o.liftDial = clampd(s.lift/FT/12*100, 0, 100);
    int t = rear ? -s.turn : s.turn; bool hazard = raised(s);          // left and right swap sides when driving from the rear cab
    o.turnL = flash && (hazard || t < 0); o.turnR = flash && (hazard || t > 0); o.brake = s.braking; o.head = in.headlights;
    auto on = [](bool b) { return b ? 1.0 : 0.0; }; bool lifting = fabs(s.lift-s.liftTarget) > 1e-6;
    // throttle is up but something holds the vehicle: 1 parking brake, 2 cab end doors, 3 rear doors. The lamp of that button flashes.
    bool go = fabs(in.throttle) > 0.05 && running(s); o.hint = !go || !flash ? 0 : in.park ? 1 : s.wantF ? 2 : s.wantR ? 3 : 0;
    o.rpm = s.rpm; o.load = s.load; o.start = on(s.pStart > 0); o.stop = on(s.pStop > 0); o.thud = on(s.pThud > 0); o.liftStop = on(s.pLiftStop > 0); o.air = on(s.pAir > 0); o.click = on(s.pClick > 0);
    o.door = on(s.doorF != (s.wantF ? 1 : 0) || s.doorR != (s.wantR ? 1 : 0)); o.canopyMove = on(s.canopy != (s.wantCanopy ? 1 : 0)); o.liftMove = on(lifting); o.chime = on(lifting);
    o.tick = on(hazard || s.turn != 0); o.beep = on(s.dir < 0 && !p.rearCab && running(s) && !in.park); return o;
}

// The simulator's yaw sign and scale are measured while driving instead of assumed. MSFS 2024 turns 3.25 times faster
// than asked (the rotation is taken as feet based, whatever unit is given), so that is where the scale starts.
struct YawSign {
    double sum = 0, gain = 0.3048; int sign = 1;
    void feed(double commanded, double measured) {
        if (fabs(commanded) < 0.02 || fabs(measured) < 0.005) return;
        sum = clampd(sum+(commanded*measured > 0 ? 1 : -1), -30, 30); if (sum <= -30) { sign = -sign; sum = 0; }
        if (commanded*measured > 0) gain = clampd(gain*(1+0.05*clampd(commanded/measured-1, -0.8, 2)), 0.1, 3);
    }
    double command(double rate) const { return rate*sign*gain; }
};
}
