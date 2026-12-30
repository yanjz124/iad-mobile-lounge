// Runs the real plugin code of src/xplane.cpp against a small mock of X-Plane: flat ground, joystick hardware, keys and values that scripts write.
// The mock follows what users report: while a plugin moves the aircraft (override_planepath), X-Plane goes on reading the hardware
// but no longer passes it on to its own throttle, yoke, pedal, brake and flap values. "passes" switches to the opposite, in case a version does.
// It cannot show that X-Plane really behaves this way. That needs the simulator and a joystick.
#define XPLM extern "C"
#include "../src/xplane.cpp"
#include <map>

struct Value { double v[128] = {}; };
static std::map<std::string, Value> values; static std::map<std::string, std::pair<XPLMCommandCallback_f, void*>> commands; static std::string logText, model = "IAD_PlaneMate.acf";
static XPLMFlightLoop_f frame = 0; static bool passes = false; static int failed = 0;
static Value* V(XPLMDataRef r) { return (Value*)r; }
static double& val_(const char* n, int i = 0) { return values[n].v[i]; }

extern "C" {
XPLMDataRef XPLMFindDataRef(const char* n) { return &values[n]; }
int XPLMGetDatai(XPLMDataRef r) { return (int)V(r)->v[0]; } void XPLMSetDatai(XPLMDataRef r, int x) { V(r)->v[0] = x; }
float XPLMGetDataf(XPLMDataRef r) { return (float)V(r)->v[0]; } void XPLMSetDataf(XPLMDataRef r, float x) { V(r)->v[0] = x; }
double XPLMGetDatad(XPLMDataRef r) { return V(r)->v[0]; } void XPLMSetDatad(XPLMDataRef r, double x) { V(r)->v[0] = x; }
int XPLMGetDatavi(XPLMDataRef r, int* o, int a, int n) { for (int i = 0; i < n; i++) o[i] = (int)V(r)->v[a+i]; return n; } void XPLMSetDatavi(XPLMDataRef r, int* o, int a, int n) { for (int i = 0; i < n; i++) V(r)->v[a+i] = o[i]; }
int XPLMGetDatavf(XPLMDataRef r, float* o, int a, int n) { for (int i = 0; i < n; i++) o[i] = (float)V(r)->v[a+i]; return n; } void XPLMSetDatavf(XPLMDataRef r, float* o, int a, int n) { for (int i = 0; i < n; i++) V(r)->v[(a+i) % 128] = o[i]; }
int XPLMGetDatab(XPLMDataRef, void*, int, int) { return 0; }
XPLMDataRef XPLMRegisterDataAccessor(const char* n, int, int, XPLMGetDatai_f, XPLMSetDatai_f, XPLMGetDataf_f, XPLMSetDataf_f, void*, void*, void*, void*, void*, void*, void*, void*, void*, void*) { return &values[n]; } void XPLMUnregisterDataAccessor(XPLMDataRef) {}
XPLMCommandRef XPLMFindCommand(const char* n) { return (void*)commands.try_emplace(n).first->first.c_str(); } XPLMCommandRef XPLMCreateCommand(const char* n, const char*) { return XPLMFindCommand(n); } void XPLMCommandOnce(XPLMCommandRef) {}
void XPLMRegisterCommandHandler(XPLMCommandRef c, XPLMCommandCallback_f f, int, void* p) { commands[(const char*)c] = { f, p }; } void XPLMUnregisterCommandHandler(XPLMCommandRef c, XPLMCommandCallback_f, int, void*) { commands[(const char*)c] = {}; }
XPLMProbeRef XPLMCreateProbe(int) { return &failed; } void XPLMDestroyProbe(XPLMProbeRef) {} int XPLMProbeTerrainXYZ(XPLMProbeRef, float x, float, float z, XPLMProbeInfo_t* i) { i->locationX = x; i->locationY = 0; i->locationZ = z; return xplm_ProbeHitTerrain; }
XPLMFlightLoopID XPLMCreateFlightLoop(XPLMCreateFlightLoop_t* l) { frame = l->callbackFunc; return &frame; } void XPLMDestroyFlightLoop(XPLMFlightLoopID) { frame = 0; } void XPLMScheduleFlightLoop(XPLMFlightLoopID, float, int) {}
XPLMMenuID XPLMFindAircraftMenu(void) { return 0; } int XPLMAppendMenuItemWithCommand(XPLMMenuID, const char*, XPLMCommandRef) { return 0; } void XPLMAppendMenuSeparator(XPLMMenuID) {} void XPLMClearAllMenuItems(XPLMMenuID) {}
void XPLMGetNthAircraftModel(int, char* f, char* p) { strcpy(f, model.c_str()); strcpy(p, ""); } XPLMPluginID XPLMGetMyID(void) { return 1; } void XPLMGetPluginInfo(XPLMPluginID, char*, char* p, char*, char*) { strcpy(p, "none/a/plugins/iadml/64/win.xpl"); } void XPLMEnableFeature(const char*, int) {} void XPLMDebugString(const char* s) { logText += s; }
void* XPLMPlayPCMOnBus(void*, uint32_t, int, int, int, int, int, void (*)(void*, int), void*) { return 0; } int XPLMStopAudio(void*) { return 0; } int XPLMSetAudioPosition(void*, FMOD_VECTOR*, FMOD_VECTOR*) { return 0; } int XPLMSetAudioFadeDistance(void*, float, float) { return 0; } int XPLMSetAudioVolume(void*, float) { return 0; }
}

static const char *THROTTLE = "sim/cockpit2/engine/actuators/throttle_beta_rev_ratio_all", *ROLL = "sim/joystick/yoke_roll_ratio", *YAW = "sim/joystick/yoke_heading_ratio", *BRAKE_L = "sim/cockpit2/controls/left_brake_ratio", *BRAKE_R = "sim/cockpit2/controls/right_brake_ratio", *FLAPS = "sim/cockpit2/controls/flap_handle_request_ratio", *PARKING = "sim/flightmodel/controls/parkbrake";
enum { H_ROLL = 2, H_YAW = 3, H_THROTTLE = 4, H_TOE_L = 6, H_TOE_R = 7, H_FLAPS = 11, H_REVERSE = 16, H_THROTTLE1 = 20, H_THROTTLE2 = 21, H_TILLER = 37 };
static void check(const char* name, bool ok, double info = -999) { printf("%s%s", ok ? "ok    " : "FAIL  ", name); if (info != -999) printf("  [%.2f]", info); printf("\n"); if (!ok) failed++; }
static void axis(int n, double v) { val_("sim/joystick/joy_mapped_axis_avail", n) = 1; val_("sim/joystick/joy_mapped_axis_value", n) = v; }
static void unplug(int n) { val_("sim/joystick/joy_mapped_axis_avail", n) = 0; val_("sim/joystick/joy_mapped_axis_value", n) = 0; }
static void run(double sec, double dt = 0.02) {
    for (double t = 0; t < sec-1e-9; t += dt) {
        if (passes || val_("sim/operation/override/override_planepath") == 0) {                 // X-Plane hands the hardware on to its own values
            const std::pair<int, const char*> to[] = { { H_THROTTLE, THROTTLE }, { H_THROTTLE1, THROTTLE }, { H_ROLL, ROLL }, { H_YAW, YAW }, { H_TOE_L, BRAKE_L }, { H_TOE_R, BRAKE_R }, { H_FLAPS, FLAPS } };
            for (auto& a : to) if (val_("sim/joystick/joy_mapped_axis_avail", a.first)) val_(a.second) = val_("sim/joystick/joy_mapped_axis_value", a.first);
        }
        frame((float)dt, (float)dt, 0, 0);
    }
}
static void command(const char* n, bool hold = false) { auto c = commands[n]; if (!c.first) return; c.first(0, xplm_CommandBegin, c.second); if (!hold) c.first(0, xplm_CommandEnd, c.second); }
static void release(const char* n) { auto c = commands[n]; if (c.first) c.first(0, xplm_CommandEnd, c.second); }
static void start(const char* vehicle = "IAD_PlaneMate.acf") {                                  // a new flight, without hardware until axis() is called
    if (frame) XPluginDisable(); for (auto& v : values) v.second = Value(); passes = false; model = vehicle; logText.clear(); val_("sim/operation/prefs/startup_running") = 1; val_("sim/time/sim_speed") = 1; XPluginEnable();
}
static void load() { XPluginReceiveMessage(0, XPLM_MSG_PLANE_LOADED, 0); run(.2); }
static double mph() { return st.v/MPH; }
static double at(double lever) { return 20*(lever-.03)/.97; }                                  // governed speed of the Plane-Mate; the first 3 percent of the lever are idle
static double heading() { double h = val_("sim/flightmodel/position/psi"); return h > 180 ? h-360 : h; }

int main() {
    char a[256], b[256], c[256]; XPluginStart(a, b, c);
    // values written by scripts or other plugins, no hardware: how every version was tested before
    start(); load(); val_(THROTTLE) = 1; run(60); check("without hardware: the simulator's throttle value drives", fabs(mph()-20) < .2, mph());
    start(); load(); val_(THROTTLE) = .3; val_(YAW) = 1; run(10); check("without hardware: the simulator's rudder value steers", heading() > 20, heading());

    // hardware
    start(); axis(H_THROTTLE, 0); axis(H_YAW, 0); axis(H_ROLL, 0); load(); run(2); check("hardware at rest: stands still, wheels straight", mph() == 0 && st.steer == 0);
    axis(H_THROTTLE, 1); run(60); check("hardware throttle drives", fabs(mph()-20) < .2, mph());
    axis(H_THROTTLE, .3); run(20); double v = mph(); check("and sets the speed", fabs(v-at(.3)) < .1, v);
    axis(H_YAW, 1); run(8); check("hardware rudder steers right", heading() > 20, heading()); double h = heading(); axis(H_YAW, -1); run(8); check("and left", heading() < h-20, heading()); axis(H_YAW, 0); run(3); h = heading(); run(2); check("and straight again", fabs(heading()-h) < .01);
    axis(H_ROLL, 1); run(5); check("hardware yoke or stick steers", heading() > h+10); axis(H_ROLL, 0); run(3);
    axis(H_THROTTLE, 0); run(8); check("throttle to idle stops it", mph() == 0, mph());
    axis(H_THROTTLE, 1); run(20); axis(H_TOE_L, 0); axis(H_TOE_R, 0); run(1); double before = mph(); axis(H_TOE_L, 1); axis(H_TOE_R, 1); run(6); check("hardware toe brakes stop it", before > 10 && mph() == 0, before);
    start(); axis(H_THROTTLE1, 0); axis(H_THROTTLE2, 0); load(); axis(H_THROTTLE1, .5); axis(H_THROTTLE2, .5); run(30); check("levers set up as throttle 1 and 2 drive", fabs(mph()-at(.5)) < .1, mph());
    start(); axis(H_THROTTLE, 0); axis(H_THROTTLE1, 0); load(); axis(H_THROTTLE1, .5); run(30); check("a second, unused throttle does not hold it back", fabs(mph()-at(.5)) < .1, mph());
    start(); axis(H_YAW, .015); axis(H_ROLL, -.03); axis(H_TOE_L, .02); axis(H_THROTTLE, .5); load(); for (int i = 0; i < 100; i++) { axis(H_YAW, i % 2 ? .015 : -.01); axis(H_THROTTLE, i % 2 ? .5 : .505); run(.2); } check("small axis noise does not steer or brake", heading() == 0 && mph() > 8, mph());
    start(); axis(H_TILLER, 0); axis(H_THROTTLE, .3); load(); axis(H_TILLER, 1); run(8); check("the tiller steers", heading() > 20, heading());
    start("IAD_MobileLounge.acf"); axis(H_THROTTLE, 0); axis(H_YAW, 0); load(); axis(H_THROTTLE, 1); run(80); check("Mobile Lounge: hardware throttle drives", fabs(mph()-26) < .3, mph()); axis(H_THROTTLE, .2); run(15); h = heading(); axis(H_YAW, 1); run(8); check("Mobile Lounge: hardware rudder steers", heading() > h+15, heading()-h);
    // a value that X-Plane froze when the plugin took over must not count against the hardware
    start(); axis(H_THROTTLE, .4); axis(H_YAW, .6); axis(H_TOE_L, .5); val_(PARKING) = 1; run(.1); load(); val_(THROTTLE) = .4; val_(YAW) = .6; val_(BRAKE_L) = .5; axis(H_THROTTLE, 0); axis(H_YAW, 0); axis(H_TOE_L, 0); val_(PARKING) = 0; run(10); check("values left over from loading do not drive, steer or brake", mph() == 0 && st.steer == 0 && in.brake == 0, mph());
    axis(H_THROTTLE, 1); run(60); check("and it still reaches full speed", fabs(mph()-20) < .2, mph());

    // both ways at once
    start(); axis(H_THROTTLE, .2); load(); run(15); val_(THROTTLE) = .5; run(20); check("a script can still take the throttle", fabs(mph()-at(.5)) < .1, mph()); axis(H_THROTTLE, .3); run(20); check("and the lever takes it back when it moves", fabs(mph()-at(.3)) < .1, mph());
    unplug(H_THROTTLE); run(10); check("pulling out the hardware stops the vehicle", mph() == 0, mph());
    start(); passes = true; axis(H_THROTTLE, 0); axis(H_YAW, 0); load(); axis(H_THROTTLE, .5); run(30); check("same result if X-Plane does pass the hardware on", fabs(mph()-at(.5)) < .1, mph()); for (int i = 0; i < 50; i++) { axis(H_YAW, i/50.); run(.05); } run(5); check("and it steers", heading() > 20, heading());

    // reverse, parking brake, lift lever
    start(); axis(H_THROTTLE, 0); axis(H_REVERSE, 0); load(); axis(H_REVERSE, 1); run(20); check("a reverse axis backs it up", fabs(mph()+8) < .2, mph()); axis(H_REVERSE, 0); run(10); check("and stops it at rest", mph() == 0); axis(H_THROTTLE, .5); run(20); check("the throttle then drives forward", mph() > 8, mph());
    start(); axis(H_THROTTLE, 0); axis(H_REVERSE, 1); load(); run(10); check("a reverse axis that rests at its end is ignored", mph() == 0, mph());
    start(); axis(H_THROTTLE, -1); load(); run(10); check("a throttle axis below zero never backs up by itself", mph() == 0, mph()); check("and is noted in the log", logText.find("below idle") != std::string::npos);
    start(); axis(H_THROTTLE, 0); load(); command("sim/engines/thrust_reverse_toggle"); axis(H_THROTTLE, .5); run(15); check("reverser button, then lever forward: backs up", mph() < -3, mph());
    start(); axis(H_THROTTLE, .5); val_(PARKING) = 1; load(); run(5); check("parking brake holds against the lever", mph() == 0); command("sim/flight_controls/brakes_toggle_max"); run(10); check("the parking brake key releases it", mph() > 3, mph()); command("sim/flight_controls/park_brake_set"); run(6); command("sim/flight_controls/park_brake_set"); run(1); check("parking brake switch on", mph() == 0 && val_(PARKING) == 1); command("sim/flight_controls/park_brake_release"); run(6); check("parking brake switch off", mph() > 3 && val_(PARKING) == 0);
    command("sim/flight_controls/brakes_regular", true); run(6); check("brake button, held", mph() == 0); release("sim/flight_controls/brakes_regular"); run(6); check("and released", mph() > 3);
    start(); axis(H_FLAPS, 0); load(); run(1); check("flap lever up at the start does nothing", st.lift == 0); axis(H_FLAPS, .5); run(40); check("a flap axis sets the height of the body", fabs(st.lift/spec.liftMax-.5) < .01, st.lift/spec.liftMax); axis(H_FLAPS, 0); run(60); check("and lowers it", st.lift == 0);
    start(); axis(H_FLAPS, 1); load(); run(3); check("a flap lever left down before loading does not raise the body", st.lift == 0); axis(H_FLAPS, .5); run(40); check("until it is moved", st.lift > 1, st.lift);

    // levers that rest somewhere, come and go
    start(); axis(H_THROTTLE, .5); load(); run(20); check("one lever, already open at loading, drives", fabs(mph()-at(.5)) < .1, mph());
    start(); axis(H_THROTTLE, 0); axis(H_THROTTLE1, 1); load(); run(10); check("a spare slider at full does not drive off", mph() == 0, mph()); axis(H_THROTTLE, .3); run(20); check("and the lever that moves counts", fabs(mph()-at(.3)) < .1, mph()); unplug(H_THROTTLE); run(10); check("without it the vehicle stops, the slider still does not count", mph() == 0, mph());
    start(); axis(H_THROTTLE, 0); load(); run(1); axis(H_REVERSE, 1); run(10); check("a reverse axis plugged in at its end does not back up", mph() == 0, mph()); unplug(H_REVERSE); run(.02); axis(H_REVERSE, 1); run(10); check("nor after a dropout", mph() == 0, mph());
    start(); axis(H_FLAPS, 0); load(); run(1); axis(H_FLAPS, 1); run(60); unplug(H_FLAPS); run(60); check("pulling out the flap lever leaves the body raised", fabs(st.lift-spec.liftMax) < 1e-6, st.lift);
    axis(H_FLAPS, 1); axis(H_THROTTLE, 0); run(1); axis(H_THROTTLE, 1); run(5); check("(creeping while raised)", mph() > 1); axis(H_FLAPS, 0); run(5); check("flap lever up does not lower while driving", fabs(st.lift-spec.liftMax) < 1e-6); axis(H_THROTTLE, 0); run(60); check("but at the next stop", st.lift == 0, st.lift);

    // a replay writes the simulator's values
    start(); axis(H_THROTTLE, .5); axis(H_YAW, .5); load(); run(20); val_("sim/time/is_in_replay") = 1; run(2); val_(THROTTLE) = .9; val_(YAW) = -1; val_("sim/time/is_in_replay") = 0; run(.1); axis(H_THROTTLE, 0); axis(H_YAW, 0); run(10); check("levers moved right after a replay count", mph() == 0 && fabs(in.steer) < 1e-9, mph());
    start(); axis(H_THROTTLE, .5); load(); run(20); val_(THROTTLE) = .2; run(.1); axis(H_THROTTLE, 0); run(10); check("a lever pulled back right after a script wrote the throttle counts", mph() == 0, mph());

    // keys and held buttons
    start(); load(); command("sim/engines/throttle_up", true); run(2); release("sim/engines/throttle_up"); run(20); v = mph(); check("throttle key works if X-Plane does nothing with it", v > 10, v); command("sim/engines/throttle_down", true); run(4); release("sim/engines/throttle_down"); run(14); check("and the other one", mph() == 0); command("sim/engines/throttle_up"); command("sim/engines/throttle_up"); run(10); check("tapping too", mph() > .5 && mph() < 3, mph());
    start(); load(); command("sim/engines/throttle_up", true); for (int i = 1; i <= 20; i++) { val_(THROTTLE) = i*.01; run(.02); } release("sim/engines/throttle_up"); run(20); check("and is left alone if X-Plane does", fabs(val_(THROTTLE)-.2) < 1e-6 && fabs(mph()-at(.2)) < .1, val_(THROTTLE));
    start(); axis(H_THROTTLE, .5); load(); run(15); command("sim/engines/thrust_reverse_hold", true); run(30); check("a held reverser switch backs up", mph() < -3, mph()); release("sim/engines/thrust_reverse_hold"); run(30); check("and forward again when let go", fabs(mph()-at(.5)) < .1, mph());
    command("sim/flight_controls/brakes_regular", true); command("sim/flight_controls/brakes_max", true); run(4); release("sim/flight_controls/brakes_regular"); run(4); check("letting go of one brake button leaves the other", mph() == 0);  release("sim/flight_controls/brakes_max");
    start(); axis(H_THROTTLE1, 0); axis(H_THROTTLE2, 0); load(); size_t lines = 0; for (int i = 0; i < 500; i++) { axis(H_THROTTLE1, i/500.); axis(H_THROTTLE2, i/500.); run(.02); } for (char ch : logText) lines += ch == '\n'; check("the log stays short", lines < 40, (double)lines); check("and names the axis", logText.find("joystick axis 20") != std::string::npos);
    printf(failed ? "%d FAILED\n" : "all passed\n", failed); return failed ? 1 : 0;
}
