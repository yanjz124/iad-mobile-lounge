// X-Plane 12 side of the mobile lounges. Lives in the plugins folder of the vehicle, so it only runs while the vehicle is loaded.
// The driving model is the same drive.h as in the MSFS version. The plugin moves the vehicle itself, on top of the ground under its four wheels.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define _CRT_SECURE_NO_WARNINGS
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <string>
#include <vector>
#include "xplm.h"
#include "drive.h"
#include "controls.h"
using namespace lounge;

struct Shape { double front, rear, side, cg, stationF, stationR, eyeY; };     // axles ahead of the center of gravity, half track, height, driver's stations (z, y)
static Spec spec; static Shape body; static State st; static Input in; static Output out;
static bool isPM = true, wiper = false, cabinLights = true, ready = false, on = false; static bool holdRegular = false, holdMax = false, holdReverse = false; static double flapAxis = -9, vy = 0, pitch = 0, roll = 0, height = 0; static int settle = 0;
static std::string home;
static void say(const char* s) { XPLMDebugString("IAD Mobile Lounges: "); XPLMDebugString(s); XPLMDebugString("\n"); }

// ---- simulator values ----------------------------------------------------------------------------------------------
struct Ref { const char* name; XPLMDataRef r = 0; Ref(const char* n) : name(n) {} void find() { r = XPLMFindDataRef(name); if (!r) { say("value not found:"); say(name); } }
    float f() { return r ? XPLMGetDataf(r) : 0; } int i() { return r ? XPLMGetDatai(r) : 0; } void f(double v) { if (r) XPLMSetDataf(r, (float)v); } void i(int v) { if (r) XPLMSetDatai(r, v); } };
static Ref X("sim/flightmodel/position/local_x"), Y("sim/flightmodel/position/local_y"), Z("sim/flightmodel/position/local_z"), PSI("sim/flightmodel/position/psi"), THE("sim/flightmodel/position/theta"), PHI("sim/flightmodel/position/phi"), Q("sim/flightmodel/position/q"),
    VX("sim/flightmodel/position/local_vx"), VY("sim/flightmodel/position/local_vy"), VZ("sim/flightmodel/position/local_vz"), RP("sim/flightmodel/position/P"), RQ("sim/flightmodel/position/Q"), RR("sim/flightmodel/position/R"),
    PATH("sim/operation/override/override_planepath"), PAUSED("sim/time/paused"), SPEED("sim/time/sim_speed"), REPLAY("sim/time/is_in_replay"), EXTERNAL("sim/graphics/view/view_is_external"), RUNNING("sim/operation/prefs/startup_running"),
    THR("sim/cockpit2/engine/actuators/throttle_beta_rev_ratio_all"), YOKE("sim/joystick/yoke_roll_ratio"), PEDALS("sim/joystick/yoke_heading_ratio"), AXES("sim/joystick/joy_mapped_axis_value"), AXES_OK("sim/joystick/joy_mapped_axis_avail"),
    BRK_L("sim/cockpit2/controls/left_brake_ratio"), BRK_R("sim/cockpit2/controls/right_brake_ratio"), PARK("sim/flightmodel/controls/parkbrake"), FLAP("sim/cockpit2/controls/flap_handle_request_ratio"),
    LANDING("sim/cockpit2/switches/landing_lights_on"), TAXI("sim/cockpit2/switches/taxi_light_on"), BEACON("sim/cockpit2/switches/beacon_on"), NAV("sim/cockpit2/switches/navigation_lights_on"), GENERIC("sim/cockpit2/switches/generic_lights_switch"),
    BATTERY("sim/cockpit2/electrical/battery_on"), HEAD_X("sim/graphics/view/pilots_head_x"), HEAD_Y("sim/graphics/view/pilots_head_y"), HEAD_Z("sim/graphics/view/pilots_head_z"), HEAD_PSI("sim/graphics/view/pilots_head_psi"), HEAD_THE("sim/graphics/view/pilots_head_the"),
    JET_N1("sim/flightmodel/engine/ENGN_N1_"), JET_N2("sim/flightmodel/engine/ENGN_N2_"), JET_ON("sim/flightmodel/engine/ENGN_running");
static Ref* const REFS[] = { &X, &Y, &Z, &PSI, &THE, &PHI, &Q, &VX, &VY, &VZ, &RP, &RQ, &RR, &PATH, &PAUSED, &SPEED, &REPLAY, &EXTERNAL, &RUNNING, &THR, &YOKE, &PEDALS, &AXES, &AXES_OK, &BRK_L, &BRK_R, &PARK, &FLAP, &LANDING, &TAXI, &BEACON, &NAV, &GENERIC, &BATTERY, &HEAD_X, &HEAD_Y, &HEAD_Z, &HEAD_PSI, &HEAD_THE, &JET_N1, &JET_N2, &JET_ON };

// ---- values the objects follow --------------------------------------------------------------------------------------
enum Val { A_LIFT, A_DF, A_DR, A_CANOPY, A_SF, A_SR, A_SW, A_WHEEL, A_WIPER, A_SPEED, A_DIAL, L_HEAD, L_TL, L_TR, L_BRAKE, L_MARK, L_MARKC, L_FLOOD, L_BEACON, L_CABIN, L_PANEL, B0, V_DIR = B0+12, V_ENGINE, V_RPM, V_LIFT_M, V_MPH, V_COUNT };
static const char* const NAMES[V_COUNT] = { "anim/lift", "anim/door_front", "anim/door_rear", "anim/canopy", "anim/steer_f", "anim/steer_r", "anim/steerwheel", "anim/wheel", "anim/wiper", "anim/speed", "anim/liftdial",
    "light/head", "light/turn_l", "light/turn_r", "light/brake", "light/marker", "light/marker_c", "light/flood", "light/beacon", "light/cabin", "light/panel",
    "lamp/0", "lamp/1", "lamp/2", "lamp/3", "lamp/4", "lamp/5", "lamp/6", "lamp/7", "lamp/8", "lamp/9", "lamp/10", "lamp/11", "state/direction", "state/engine", "state/rpm", "state/lift_m", "state/speed_mph" };
static float val[V_COUNT]; static XPLMDataRef own[V_COUNT];
static float getVal(void* p) { return *(float*)p; }

static void publish() {
    out = outputs(st, spec, in); const Output& o = out; bool ext = EXTERNAL.i() != 0; double glow = running(st) ? 1 : 0.75; (void)ext;
    double flash = fmod(st.clock, 1.0), beam = BEACON.i() ? fmax(0, cos(2*PI*flash)) : 0; beam = beam*beam*beam;
    const double v[V_COUNT] = { o.lift, o.doorF, o.doorR, o.canopy, o.steerF, o.steerR, o.wheelSteer, o.wheel, o.wiper, o.speed, o.liftDial,
        o.head, o.turnL, o.turnR, o.brake, NAV.i() ? 1.0 : 0, NAV.i() ? 1.0 : 0, raised(st) || st.wantR || st.wantF ? 1.0 : 0, BEACON.i() ? 0.15+0.85*beam : 0, cabinLights ? 1.0 : 0, glow,
        st.dir < 0 ? 1.0 : 0, st.liftTarget > st.lift+1e-6 ? 1.0 : raised(st) ? 0.6 : 0, st.liftTarget < st.lift-1e-6 ? 1.0 : 0, o.hint == 2 ? 1.0 : st.wantF && o.hint == 0 ? 0.8 : 0, o.hint == 3 ? 1.0 : st.wantR && o.hint == 0 ? 0.8 : 0, st.wantCanopy ? 1.0 : 0,
        in.headlights ? 1.0 : 0, BEACON.i() ? 1.0 : 0, NAV.i() ? 1.0 : 0, cabinLights ? 1.0 : 0, wiper ? 1.0 : 0, in.park ? 1.0 : 0, (double)st.dir, running(st) ? 1.0 : 0, st.rpm, st.lift, fabs(st.v)/MPH };
    for (int i = 0; i < V_COUNT; i++) val[i] = (float)v[i];
    float g[7] = { val[L_HEAD], val[L_BEACON], val[L_CABIN], val[L_TL], val[L_TR], val[L_BRAKE], val[L_MARK] }; if (GENERIC.r) XPLMSetDatavf(GENERIC.r, g, 100, 7);
}

// ---- sound -----------------------------------------------------------------------------------------------------------
struct Wave { std::string name; std::vector<char> pcm; int rate = 0, channels = 1; };
struct Curve { int n; double x[5], y[5]; double at(double v) const { if (v <= x[0]) return y[0]; for (int i = 1; i < n; i++) if (v <= x[i]) return y[i-1]+(y[i]-y[i-1])*(v-x[i-1])/(x[i]-x[i-1]); return y[n-1]; } };
struct Sound { const char* file; const char* inside; bool loop; double* on; double low, outside, inVol; double* volBy; Curve vol; double* pitchBy; Curve pit; double fade, far_;
    Wave* w[2] = { 0, 0 }; void* ch[2] = { 0, 0 }; double level = 0; bool was = false; };
static std::vector<Wave*> waves; static std::vector<Sound*> sounds; static double sEngine = 0, sWiper = 0, sSpeed = 0; static int (*setPitch)(void*, float) = 0;

static Wave* wave(const std::string& n) {
    for (Wave* w : waves) if (w->name == n) return w;
    Wave* w = new Wave; w->name = n; waves.push_back(w); FILE* f = fopen((home+"sounds/"+n+".wav").c_str(), "rb"); if (!f) { say(("sound missing: "+n).c_str()); return w; }
    fseek(f, 0, SEEK_END); std::vector<char> b(ftell(f)); fseek(f, 0, SEEK_SET); size_t got = fread(b.data(), 1, b.size(), f); fclose(f);
    for (size_t p = 12; p+8 <= got;) { uint32_t len; memcpy(&len, &b[p+4], 4); if (p+8+len > got) len = (uint32_t)(got-p-8);
        if (!memcmp(&b[p], "fmt ", 4)) { short c; int r; memcpy(&c, &b[p+10], 2); memcpy(&r, &b[p+12], 4); w->channels = c; w->rate = r; } else if (!memcmp(&b[p], "data", 4)) w->pcm.assign(b.begin()+p+8, b.begin()+p+8+len);
        p += 8+len+(len & 1); }
    return w;
}
static void ended(void* slot, int) { *(void**)slot = 0; }                // the channel is gone, forget it
static void add(const char* f, const char* fin, double* by, bool loop, double o, double i, double* volBy, Curve vol, double* pitchBy, Curve pit, double low = .5, double fade = .15, double far_ = 12) {
    Sound* s = new Sound{ f, fin, loop, by, low, o, i, volBy, vol, pitchBy, pit, fade, far_ }; if (o > 0) s->w[0] = wave(f); if (i > 0) s->w[1] = wave(fin ? fin : f); sounds.push_back(s);
}
static void makeSounds() {
    const Curve one = { 1, { 0 }, { 1 } }; Output& o = out; const char* idle = isPM ? "pm_engine_idle" : "ml_engine_idle"; const char* run = isPM ? "pm_engine_run" : "ml_engine_run"; const char* idleIn = isPM ? "pm_engine_idle_in" : "ml_engine_idle_in"; const char* runIn = isPM ? "pm_engine_run_in" : "ml_engine_run_in";
    add(idle, idleIn, &sEngine, true, .80, .55, &o.rpm, { 5, { 0, 500, 900, 1100, 1300 }, { 0, 1, .9, .5, .3 } }, &o.rpm, { 2, { 300, 1500 }, { .4, 2 } }, .5, .4, 15);
    add(run, runIn, &sEngine, true, 1, .65, &o.load, { 4, { 0, 12, 45, 100 }, { 0, 0, .6, 1 } }, &o.rpm, { 2, { 300, 1500 }, { .268, 1.339 } }, .5, .4, 15);
    add("generator", "generator_in", &sEngine, true, .35, .38, &o.liftMove, { 2, { 0, 1 }, { .7, 1 } }, &o.liftMove, { 2, { 0, 1 }, { 1, .96 } }, .5, .8);
    add("engine_start", 0, &o.start, false, .80, .50, 0, one, 0, one, .5, 0, 15); add("engine_stop", 0, &o.stop, false, .70, .45, 0, one, 0, one, .5, 0, 15);
    add("road", 0, &sSpeed, true, .60, .45, &sSpeed, { 4, { 0, 10, 45, 100 }, { 0, .2, .7, 1 } }, &sSpeed, { 2, { 0, 100 }, { .6, 1.35 } }, 1, .3);
    add("air_brake", 0, &o.air, false, .70, .40, 0, one, 0, one); add(isPM ? "pm_lift" : "ml_lift", 0, &o.liftMove, true, .75, .45, 0, one, 0, one, .5, .25); add("lift_stop", 0, &o.liftStop, false, .65, .45, 0, one, 0, one);
    add("door_move", 0, &o.door, true, .50, .40, 0, one, 0, one); add("door_thud", 0, &o.thud, false, .60, .50, 0, one, 0, one);
    if (isPM) { add("canopy_move", 0, &o.canopyMove, true, .65, .40, 0, one, 0, one); add("backup", 0, &o.beep, true, .70, .20, 0, one, 0, one, .5, .02, 18); }
    add("lift_chime", 0, &o.chime, true, .45, .45, 0, one, 0, one, .5, .3); add("blinker", 0, &o.tick, true, 0, .35, 0, one, 0, one, .5, .02);
    add("click", 0, &o.click, false, 0, .60, 0, one, 0, one); add("wiper", 0, &sWiper, true, 0, .35, 0, one, 0, one, .5, .2);
    HMODULE m = GetModuleHandleA("fmod.dll"); if (m) setPitch = (int (*)(void*, float))GetProcAddress(m, "FMOD_Channel_SetPitch"); say(setPitch ? "sound ready" : "sound ready, without pitch changes");
}
static void silence() { for (Sound* s : sounds) { for (void*& c : s->ch) if (c) { void* k = c; c = 0; XPLMStopAudio(k); } s->level = 0; s->was = false; } }
static void hear(double dt, bool quiet) {
    int view = EXTERNAL.i() ? 0 : 1; sEngine = running(st); sWiper = wiper; sSpeed = out.speed;
    FMOD_VECTOR at = { (float)XPLMGetDatad(X.r), (float)XPLMGetDatad(Y.r), (float)XPLMGetDatad(Z.r) }, v = { VX.f(), VY.f(), VZ.f() };
    for (Sound* s : sounds) {
        bool play = *s->on >= s->low; double part = s->volBy ? s->vol.at(*s->volBy) : 1;
        if (s->loop) s->level = toward(s->level, play ? 1 : 0, s->fade > 0 ? dt/s->fade : 1);
        for (int k = 0; k < 2; k++) {
            Wave* w = s->w[k]; if (!w || w->pcm.empty()) continue;
            bool want = s->loop ? s->level > 0 && k == view : play && !s->was && k == view; double level = (k ? s->inVol : s->outside)*part*(s->loop ? s->level : 1)*(quiet ? 0 : 1);
            if (want && (!s->ch[k] || !s->loop)) {
                if (s->ch[k]) { void* c = s->ch[k]; s->ch[k] = 0; XPLMStopAudio(c); }
                s->ch[k] = XPLMPlayPCMOnBus(w->pcm.data(), (uint32_t)w->pcm.size(), FMOD_PCM16, w->rate, w->channels, s->loop, k ? BUS_INTERIOR : BUS_EXTERIOR, ended, &s->ch[k]);
                if (s->ch[k] && !k) { XPLMSetAudioPosition(s->ch[k], &at, &v); XPLMSetAudioFadeDistance(s->ch[k], (float)s->far_, 1500); }
            } else if (s->loop && !want && s->ch[k]) { void* c = s->ch[k]; s->ch[k] = 0; XPLMStopAudio(c); }
            if (!s->ch[k]) continue;
            XPLMSetAudioVolume(s->ch[k], (float)level); if (!k) XPLMSetAudioPosition(s->ch[k], &at, &v); if (s->pitchBy && setPitch) setPitch(s->ch[k], (float)s->pit.at(*s->pitchBy));
        }
        s->was = play;
    }
#ifdef IADML_TEST
    static double t = 0; if ((t += dt) > 5) { t = 0; HMODULE m = GetModuleHandleA("fmod.dll"); auto G = [&](const char* n) { return (int (*)(void*, float*))GetProcAddress(m, n); };
        for (Sound* s : sounds) for (int k = 0; k < 2; k++) if (s->ch[k]) { float a = -1, v = -1, p = -1, f = -1, lo = -1, hi = -1; G("FMOD_Channel_GetAudibility")(s->ch[k], &a); G("FMOD_Channel_GetVolume")(s->ch[k], &v); G("FMOD_Channel_GetPitch")(s->ch[k], &p); G("FMOD_Channel_GetFrequency")(s->ch[k], &f);
            ((int (*)(void*, float*, float*))GetProcAddress(m, "FMOD_Channel_Get3DMinMaxDistance"))(s->ch[k], &lo, &hi); unsigned md = 0; ((int (*)(void*, unsigned*))GetProcAddress(m, "FMOD_Channel_GetMode"))(s->ch[k], &md);
            char b[256]; sprintf(b, "snd %s %s aud %.3f vol %.3f pitch %.2f freq %.0f dist %.0f %.0f mode %x at %.1f %.1f %.1f", s->file, k ? "in" : "out", a, v, p, f, lo, hi, md, at.x, at.y, at.z); say(b); } }
#endif
}

// ---- controls ----------------------------------------------------------------------------------------------------------
enum Cmd { C_DIR, C_RAISE, C_LOWER, C_FRONT, C_REAR, C_CANOPY, C_HEAD, C_BEACON, C_MARK, C_CABIN, C_WIPER, C_PARK, C_FULL, C_DOWN, C_ENGINE, C_CAB, C_OWN,
    C_ENG_ON = C_OWN, C_ENG_OFF, C_GEAR_UP, C_GEAR_DOWN, C_BRK, C_BRK_MAX, C_PARK_ON, C_PARK_OFF, C_REV_HOLD, C_KEY_UP, C_KEY_DOWN, C_NONE };
static const char* const OWN[C_OWN][2] = { { "direction", "Change drive direction" }, { "raise", "Raise the body a step" }, { "lower", "Lower the body a step" }, { "doors_cab", "Open or close the cab end doors" }, { "doors_rear", "Open or close the rear doors" }, { "canopy", "Extend or retract the canopy" },
    { "headlights", "Headlights" }, { "beacon", "Beacon" }, { "markers", "Marker lights" }, { "cabin_lights", "Cabin lights" }, { "wiper", "Wiper" }, { "parking_brake", "Parking brake" }, { "raise_full", "Raise the body all the way" }, { "lower_full", "Lower the body all the way" }, { "engine", "Start or stop the engine" }, { "other_cab", "Move to the other cab" } };
struct Hook { const char* name; int cmd; XPLMCommandRef r; };
static Hook hooks[] = { { "sim/flight_controls/flaps_down", C_RAISE }, { "sim/flight_controls/flaps_up", C_LOWER }, { "sim/flight_controls/flaps_down_full", C_FULL }, { "sim/flight_controls/flaps_up_full", C_DOWN },
    { "sim/flight_controls/landing_gear_toggle", C_REAR }, { "sim/flight_controls/landing_gear_up", C_GEAR_UP }, { "sim/flight_controls/landing_gear_down", C_GEAR_DOWN }, { "sim/flight_controls/door_open_1", C_FRONT }, { "sim/flight_controls/door_close_1", C_FRONT },
    { "sim/engines/thrust_reverse_toggle", C_DIR }, { "sim/engines/thrust_reverse_toggle_1", C_DIR }, { "sim/flight_controls/speed_brakes_toggle", C_DIR }, { "sim/flight_controls/brakes_regular", C_BRK }, { "sim/flight_controls/brakes_max", C_BRK_MAX },
    { "sim/flight_controls/brakes_toggle_regular", C_PARK }, { "sim/flight_controls/brakes_toggle_max", C_PARK }, { "sim/flight_controls/park_brake_toggle", C_PARK }, { "sim/flight_controls/park_brake_set", C_PARK_ON }, { "sim/flight_controls/park_brake_release", C_PARK_OFF },   // the last three since 12.2
    { "sim/engines/thrust_reverse_hold", C_REV_HOLD }, { "sim/engines/thrust_reverse_hold_1", C_REV_HOLD }, { "sim/engines/throttle_up", C_KEY_UP }, { "sim/engines/throttle_up_1", C_KEY_UP }, { "sim/engines/throttle_down", C_KEY_DOWN }, { "sim/engines/throttle_down_1", C_KEY_DOWN },
    { "sim/engines/engage_starters", C_ENG_ON }, { "sim/starters/engage_starter_1", C_ENG_ON }, { "sim/operation/auto_start", C_ENG_ON }, { "sim/operation/quick_start", C_ENG_ON }, { "sim/starters/shut_down", C_ENG_OFF }, { "sim/starters/shut_down_1", C_ENG_OFF } };
static XPLMCommandRef ownCmd[C_OWN];

static void flip(Ref& r) { r.i(!r.i()); }
static void otherCab() {
    if (isPM) return;
    bool rear = HEAD_Z.f() > 0; HEAD_X.f(0); HEAD_Y.f(body.eyeY); HEAD_Z.f(rear ? body.stationF : body.stationR); HEAD_PSI.f(rear ? 0 : 180); HEAD_THE.f(-18); setDir(st, rear ? 1 : -1);   // when standing still, drive the way the driver now looks
}
static void press(int c) {
    const double STEP = 0.25; st.pClick = 0.12;
    switch (c) {
        case C_DIR: toggleDir(st); break; case C_RAISE: moveLift(st, spec, STEP); break; case C_LOWER: moveLift(st, spec, -STEP); break;
        case C_FULL: liftTo(st, spec, 1); break; case C_DOWN: liftTo(st, spec, 0); break;
        case C_FRONT: toggleFront(st); break; case C_REAR: toggleRear(st); break; case C_CANOPY: toggleCanopy(st, spec); break;
        case C_GEAR_UP: if (!st.wantR) toggleRear(st); break; case C_GEAR_DOWN: if (st.wantR) toggleRear(st); break;
        case C_HEAD: { int n = !(LANDING.i() || TAXI.i()); LANDING.i(n); TAXI.i(n); break; }
        case C_BEACON: flip(BEACON); break; case C_MARK: flip(NAV); break; case C_CABIN: cabinLights = !cabinLights; break; case C_WIPER: wiper = !wiper; break;
        case C_PARK: PARK.f(PARK.f() > 0.5 ? 0 : 1); break; case C_PARK_ON: PARK.f(1); break; case C_PARK_OFF: PARK.f(0); break; case C_ENG_ON: startEngine(st); break; case C_ENG_OFF: stopEngine(st); break; case C_ENGINE: if (st.engine) stopEngine(st); else startEngine(st); break;
        case C_CAB: otherCab(); break;
    }
}
// Throttle keys. If X-Plane does not move its throttle for them while the plugin moves the vehicle, the plugin does.
static int key = 0; static double keyTime = 0, keyFrom = 0, lastThrottle = 0; static bool keyOurs = false;
static void keyStep(double by) { if (!keyOurs) { keyOurs = true; THR.f(lastThrottle); } THR.f(lastThrottle = clampd(THR.f()+by, 0, 1)); }
static void keyBegin(int d) { key = d; keyTime = 0; keyFrom = THR.f(); keyOurs = false; }
static void keyEnd() { if (key && !keyOurs && THR.f() == keyFrom) keyStep(key*0.05); key = 0; }             // a tap
static void keyHeld(double dt) { if (!key) return; keyTime += dt; if (keyOurs || (keyTime > 0.15 && THR.f() == keyFrom)) keyStep(key*0.4*dt); }
static int onCommand(XPLMCommandRef, int phase, void* p) {
    int c = (int)(intptr_t)p; if (!on) return 1;
    if (c == C_BRK || c == C_BRK_MAX || c == C_REV_HOLD) { (c == C_BRK ? holdRegular : c == C_BRK_MAX ? holdMax : holdReverse) = phase != xplm_CommandEnd; return 0; }
    if (c == C_KEY_UP || c == C_KEY_DOWN) { if (phase == xplm_CommandBegin) keyBegin(c == C_KEY_UP ? 1 : -1); else if (phase == xplm_CommandEnd) keyEnd(); return 1; }      // X-Plane gets them too
    if (phase == xplm_CommandBegin) press(c);
    return 0;
}
// A flap lever or axis works like a lift lever: up is lowered, fully extended is raised. Where it stands after loading changes nothing. Moved up while driving, it lowers the body at the next stop.
static bool lowerLater = false;
static void flapLever(double part) {
    double to = part < 0.03 ? 0 : part > 0.97 ? 1 : part;
    if (fabs(part-flapAxis) >= 0.02) { bool first = flapAxis < -1; flapAxis = part; lowerLater = false; if (!first) lowerLater = !liftTo(st, spec, to) && to*spec.liftMax < st.liftTarget; }
    else if (lowerLater && liftTo(st, spec, to)) lowerLater = false;
}

// Hardware axes by what they are set up for, numbered as in X-Plane's list of joystick axis assignments.
enum { AX_ROLL = 2, AX_YAW = 3, AX_THROTTLE = 4, AX_TOE_L = 6, AX_TOE_R = 7, AX_FLAPS = 11, AX_REVERSE = 16, AX_THROTTLE1 = 20, AX_REVERSE1 = 32, AX_TILLER = 37, AX_THROTTLE5 = 53, AX_COUNT = 57 };
static Source axes[AX_COUNT]; static Pick pThrottle, pRoll, pYaw, pToeL, pToeR, pFlaps; static ReverseLever reverse[5]; static unsigned told = 0; static bool toldBelow = false;
static void readAxes() {
    int ok[AX_COUNT] = {}; float a[AX_COUNT] = {}; if (AXES.r && AXES_OK.r) { XPLMGetDatavi(AXES_OK.r, ok, 0, AX_COUNT); XPLMGetDatavf(AXES.r, a, 0, AX_COUNT); }
    for (int i = 0; i < AX_COUNT; i++) axes[i] = { ok[i] != 0, ok[i] ? a[i] : 0.0 };
}
static double either(Pick& p, Ref& sim, int axis, double dt) { const Source s[2] = { { true, sim.f() }, axes[axis] }; return p.read(s, 2, dt); }
static double throttle(double dt) {
    // The vehicle has one throttle. Any lever that is set up as a throttle works it: the general one, or the one for engine 1 to 8.
    static const int LEVERS[] = { AX_THROTTLE, AX_THROTTLE1, AX_THROTTLE1+1, AX_THROTTLE1+2, AX_THROTTLE1+3, AX_THROTTLE5, AX_THROTTLE5+1, AX_THROTTLE5+2, AX_THROTTLE5+3 }; const int N = sizeof LEVERS/sizeof LEVERS[0];
    Source s[N+1] = { { true, THR.f() } }; double back = 0; char b[160];
    for (int i = 0; i < N; i++) {
        s[i+1] = axes[LEVERS[i]]; if (s[i+1].value < -0.05 && !toldBelow) { toldBelow = true; snprintf(b, sizeof b, "throttle axis %d reads %.2f, below idle; it counts as idle", LEVERS[i], s[i+1].value); say(b); }
        s[i+1].value = fmax(s[i+1].value, 0);                              // what an axis reports in a reverse range is not documented, so it never backs up by itself
    }
    double t = pThrottle.read(s, N+1, dt);
    int u = pThrottle.use; if (!(told & (1u << (u+1)))) {                  // each source is named once after loading
        told |= 1u << (u+1); if (u > 0) snprintf(b, sizeof b, "throttle follows joystick axis %d, now at %.2f; X-Plane's own value is %.2f", LEVERS[u-1], t, THR.f());
        else snprintf(b, sizeof b, u < 0 ? "throttle waits until a lever moves" : "throttle follows X-Plane's own value"); say(b);
    }
    static const int REVERSE[] = { AX_REVERSE, AX_REVERSE1, AX_REVERSE1+1, AX_REVERSE1+2, AX_REVERSE1+3 }; for (int i = 0; i < 5; i++) back = fmax(back, reverse[i].read(axes[REVERSE[i]]));
    return back > 0 ? -back : holdReverse ? -0.25*fmax(t, 0) : fmax(t, -1);   // a quarter of the range below idle is full speed backward
}
static void afterReplay() { Pick* p[] = { &pThrottle, &pRoll, &pYaw, &pToeL, &pToeR, &pFlaps }; Ref* r[] = { &THR, &YOKE, &PEDALS, &BRK_L, &BRK_R, &FLAP }; for (int i = 0; i < 6; i++) p[i]->resume(r[i]->f()); }
static void readControls(double dt) {
    in = Input(); readAxes(); keyHeld(dt); in.throttle = throttle(dt); if (in.throttle >= 0 && !key) lastThrottle = in.throttle; in.brake = fmax(holdMax ? 1 : holdRegular ? 0.5 : 0, fmax(either(pToeL, BRK_L, AX_TOE_L, dt), either(pToeR, BRK_R, AX_TOE_R, dt))); in.park = PARK.f() > 0.5; in.headlights = LANDING.i() || TAXI.i(); in.wiper = wiper;
    const double by[3] = { either(pYaw, PEDALS, AX_YAW, dt), either(pRoll, YOKE, AX_ROLL, dt), axes[AX_TILLER].value }; for (double x : by) if (fabs(x) > fabs(in.steer)) in.steer = x;    // whichever is moved furthest
    in.steer = shape(in.steer); if (in.brake < 0.04) in.brake = 0; in.rearView = !isPM && !EXTERNAL.i() && HEAD_Z.f() > 0; double flap = either(pFlaps, FLAP, AX_FLAPS, dt); if (pFlaps.use >= 0) flapLever(flap); else flapAxis = flapAxis < -1 ? 0 : flapAxis;
}

// ---- movement ------------------------------------------------------------------------------------------------------------
static XPLMProbeRef probe = 0;
static bool ground(double x, double y, double z, double& h) { XPLMProbeInfo_t i; i.structSize = sizeof i; if (XPLMProbeTerrainXYZ(probe, (float)x, (float)y, (float)z, &i) != xplm_ProbeHitTerrain) return false; h = i.locationY; return true; }

static void move(double dt) {
    double x = XPLMGetDatad(X.r), z = XPLMGetDatad(Z.r), y = XPLMGetDatad(Y.r), psi = PSI.f()*PI/180, sh = sin(psi), ch = cos(psi);
    double dx = (st.velX*ch+st.velZ*sh)*dt, dz = (st.velX*sh-st.velZ*ch)*dt; x += dx; z += dz; psi += st.yawRate*dt; sh = sin(psi); ch = cos(psi);
    // height of the ground under each wheel, looked up from above the roof line so that nothing overhead counts
    double h[4], f[4] = { body.front, body.front, -body.rear, -body.rear }, s[4] = { -body.side, body.side, -body.side, body.side };
    for (int i = 0; i < 4; i++) if (!ground(x+s[i]*ch+f[i]*sh, y+1, z+s[i]*sh-f[i]*ch, h[i])) return;
    double F = (h[0]+h[1])/2, R = (h[2]+h[3])/2, span = body.front+body.rear, wantP = atan((F-R)/span), wantR = atan(((h[0]+h[2])-(h[1]+h[3]))/2/(2*body.side)), wantH = R+(F-R)*body.rear/span;
    double k = settle > 0 ? 1 : 1-exp(-dt/0.12); if (settle > 0) { if (--settle == 0 && !EXTERNAL.i()) HEAD_THE.f(-18); height = wantH; pitch = wantP; roll = wantR; }
    if (fabs(wantH-height) > 3) height = wantH;
    pitch += (wantP-pitch)*k; roll += (wantR-roll)*k; height += (wantH-height)*k;
    double up = height+(body.cg+st.lift)*cos(pitch)*cos(roll); vy = dt > 0 ? (up-y)/dt : 0; if (fabs(vy) > 5) vy = 0;
    x += -(body.cg+st.lift)*0; XPLMSetDatad(X.r, x); XPLMSetDatad(Y.r, up); XPLMSetDatad(Z.r, z);
    double deg = 180/PI, a = psi-2*PI*floor(psi/(2*PI)); PSI.f(a*deg); THE.f(pitch*deg); PHI.f(roll*deg);
    double p2 = a/2, t2 = pitch/2, r2 = roll/2; float q[4] = { (float)(cos(p2)*cos(t2)*cos(r2)+sin(p2)*sin(t2)*sin(r2)), (float)(cos(p2)*cos(t2)*sin(r2)-sin(p2)*sin(t2)*cos(r2)), (float)(cos(p2)*sin(t2)*cos(r2)+sin(p2)*cos(t2)*sin(r2)), (float)(-cos(p2)*sin(t2)*sin(r2)+sin(p2)*cos(t2)*cos(r2)) };
    XPLMSetDatavf(Q.r, q, 0, 4); VX.f(dt > 0 ? dx/dt : 0); VY.f(vy); VZ.f(dt > 0 ? dz/dt : 0); RP.f(0); RQ.f(0); RR.f(st.yawRate*deg);
}

static void testCamera();
static float loop(float since, float, int, void*) {
    if (!on || !X.r) return -1;
    bool replay = REPLAY.i() != 0, paused = PAUSED.i() != 0; double dt = paused || replay ? 0 : clampd(since, 0, 0.25)*fmax(1, SPEED.i());
    int one = 1, zero = 0; XPLMSetDatavi(PATH.r, replay ? &zero : &one, 0, 1); if (BATTERY.r) XPLMSetDatavi(BATTERY.r, &one, 0, 1);
    // an aircraft file needs an engine; keep that one stopped, or X-Plane plays its jet sound over the diesel
    float still = 0; if (JET_N1.r) XPLMSetDatavf(JET_N1.r, &still, 0, 1); if (JET_N2.r) XPLMSetDatavf(JET_N2.r, &still, 0, 1); if (JET_ON.r) XPLMSetDatavi(JET_ON.r, &zero, 0, 1);
    static bool was = false; if (was && !replay) afterReplay(); was = replay;
    if (!replay) { if (dt > 0) { readControls(dt); for (double left = dt; left > 1e-6; left -= 0.05) step(st, spec, in, fmin(left, 0.05)); } publish(); if (dt > 0 || settle > 0) move(dt); }
    hear(since, paused || replay); testCamera(); return -1;
}
static XPLMFlightLoopID loopId = 0;

#ifdef IADML_TEST
// Test build only: a camera placed relative to the vehicle, for taking pictures by script. x right, y up from the ground, z ahead; aim point the same way.
static float cam[8]; static XPLMDataRef camRef[8]; static bool camOn = false;
static void setVal(void* p, float v) { *(float*)p = v; }
static int camera(XPLMCameraPosition_t* c, int losing, void*) {
    if (!c || losing) { camOn = false; return 0; }
    double a = PSI.f()*PI/180, sh = sin(a), ch = cos(a), x = XPLMGetDatad(X.r), y = XPLMGetDatad(Y.r)-body.cg-st.lift, z = XPLMGetDatad(Z.r);
    double px = x+cam[1]*ch+cam[3]*sh, pz = z+cam[1]*sh-cam[3]*ch, py = y+cam[2], ax = x+cam[4]*ch+cam[6]*sh, az = z+cam[4]*sh-cam[6]*ch, ay = y+cam[5];
    c->x = (float)px; c->y = (float)py; c->z = (float)pz; c->heading = (float)(atan2(ax-px, -(az-pz))*180/PI); c->pitch = (float)(atan2(ay-py, hypot(ax-px, az-pz))*180/PI); c->roll = 0; c->zoom = cam[7] > 0 ? cam[7] : 1; return 1;
}
static void testCamera() { if (cam[0] > 0.5 && !camOn) { camOn = true; XPLMControlCamera(1, camera, 0); } else if (cam[0] < 0.5 && camOn) { camOn = false; XPLMDontControlCamera(); } }
#else
static void testCamera() {}
#endif

static void begin() {                                                  // a vehicle was loaded or placed somewhere
    char file[512] = "", path[1024] = ""; XPLMGetNthAircraftModel(0, file, path); isPM = strstr(file, "PlaneMate") != 0;
    spec = isPM ? planeMate() : mobileLounge();
#include "xplane_shape.inc"
    bool engine = RUNNING.i() != 0; st = State(); if (!engine) { st.engine = false; st.rpm = 0; } wiper = false; cabinLights = true; holdRegular = holdMax = holdReverse = false; key = 0; lastThrottle = 0; lowerLater = false; flapAxis = -9; settle = 3; on = true;
    pThrottle = pRoll = pYaw = pToeL = pToeR = pFlaps = Pick(); for (ReverseLever& r : reverse) r = ReverseLever(); told = 0; toldBelow = false;
    if (sounds.empty()) makeSounds();
}

extern "C" __declspec(dllexport) int XPluginStart(char* name, char* sig, char* desc) {
    strcpy(name, "IAD Mobile Lounges"); strcpy(sig, "iad.mobilelounges"); strcpy(desc, "Drives the Dulles Plane-Mate and Mobile Lounge."); XPLMEnableFeature("XPLM_USE_NATIVE_PATHS", 1);
    char me[1024] = ""; XPLMGetPluginInfo(XPLMGetMyID(), 0, me, 0, 0); home = me; for (char& c : home) if (c == '\\') c = '/'; for (int i = 0; i < 4; i++) home.resize(home.find_last_of('/')); home += '/';     // <vehicle>/plugins/iadml/64/win.xpl
    for (int i = 0; i < V_COUNT; i++) own[i] = XPLMRegisterDataAccessor((std::string("iadml/")+NAMES[i]).c_str(), xplmType_Float, 0, 0, 0, getVal, 0, 0, 0, 0, 0, 0, 0, 0, 0, &val[i], 0);
#ifdef IADML_TEST
    static const char* const CN[8] = { "iadml/test/on", "iadml/test/x", "iadml/test/y", "iadml/test/z", "iadml/test/ax", "iadml/test/ay", "iadml/test/az", "iadml/test/zoom" };
    for (int i = 0; i < 8; i++) camRef[i] = XPLMRegisterDataAccessor(CN[i], xplmType_Float, 1, 0, 0, getVal, setVal, 0, 0, 0, 0, 0, 0, 0, 0, &cam[i], &cam[i]);
#endif
    val[A_SF] = val[A_SR] = val[A_SW] = 50;
    for (int i = 0; i < C_OWN; i++) { ownCmd[i] = XPLMCreateCommand((std::string("iadml/")+OWN[i][0]).c_str(), OWN[i][1]); XPLMRegisterCommandHandler(ownCmd[i], onCommand, 1, (void*)(intptr_t)i); }
    return 1;
}
extern "C" __declspec(dllexport) int XPluginEnable(void) {
    for (Ref* r : REFS) r->find();
    probe = XPLMCreateProbe(xplm_ProbeY); for (Hook& h : hooks) { h.r = XPLMFindCommand(h.name); if (h.r) XPLMRegisterCommandHandler(h.r, onCommand, 1, (void*)(intptr_t)h.cmd); else say((std::string("command not found: ")+h.name).c_str()); }
    XPLMMenuID m = XPLMFindAircraftMenu(); if (m) for (int i = 0; i < C_OWN; i++) { if (i == C_FULL) XPLMAppendMenuSeparator(m); XPLMAppendMenuItemWithCommand(m, OWN[i][1], ownCmd[i]); }
    XPLMCreateFlightLoop_t l = { sizeof l, xplm_FlightLoop_Phase_BeforeFlightModel, loop, 0 }; loopId = XPLMCreateFlightLoop(&l); XPLMScheduleFlightLoop(loopId, -1, 1); say("plugin ready"); return 1;
}
extern "C" __declspec(dllexport) void XPluginDisable(void) {
    on = false; silence(); int zero = 0; if (PATH.r) XPLMSetDatavi(PATH.r, &zero, 0, 1); if (loopId) XPLMDestroyFlightLoop(loopId); loopId = 0; if (probe) XPLMDestroyProbe(probe); probe = 0;
    for (Hook& h : hooks) if (h.r) XPLMUnregisterCommandHandler(h.r, onCommand, 1, (void*)(intptr_t)h.cmd);
}
extern "C" __declspec(dllexport) void XPluginStop(void) { for (XPLMDataRef r : own) XPLMUnregisterDataAccessor(r); for (int i = 0; i < C_OWN; i++) XPLMUnregisterCommandHandler(ownCmd[i], onCommand, 1, (void*)(intptr_t)i); }
extern "C" __declspec(dllexport) void XPluginReceiveMessage(XPLMPluginID, int msg, void* p) { if ((msg == XPLM_MSG_PLANE_LOADED && (intptr_t)p == 0) || msg == XPLM_MSG_AIRPORT_LOADED) { silence(); begin(); } }
