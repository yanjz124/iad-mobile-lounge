// Simulator side of the mobile lounges. Runs as a standalone module and does nothing unless one of the two vehicles is loaded.
#include <MSFS/MSFS.h>
#include <MSFS/MSFS_WindowsTypes.h>
#include <MSFS/Legacy/gauges.h>
#include <SimConnect.h>
#include <string.h>
#include "drive.h"

using namespace lounge;

enum Def { DEF_IN, DEF_TITLE, DEF_VEL, DEF_ALT, DEF_HDG, DEF_FALL, DEF_POS, DEF_TILLER, DEF_VIEW, DEF_BODY, DEF_RIGHT };
enum Req { REQ_IN, REQ_TITLE, REQ_TILLER, REQ_VIEW, REQ_BODY };
enum Ev { EV_DIR, EV_UP, EV_DOWN, EV_FULL, EV_ZERO, EV_FRONT, EV_REAR, EV_ENG_ON, EV_ENG_OFF,
    EV_FLAPS_SET, EV_FLAPS_AXIS, EV_FLAPS1, EV_FLAPS2, EV_FLAPS3, EV_GEAR_UP, EV_GEAR_DOWN, EV_GEAR_SET,
    EV_REV1, EV_REV2, EV_REV_ON1, EV_REV_ON2, EV_REV_OFF1, EV_REV_OFF2, EV_KEYS, EV_FREEZE_ALT = EV_KEYS, EV_FREEZE_ATT, EV_FREEZE_POS, EV_SIMSTART, EV_SIMSTOP };
enum Group { GROUP_KEYS };
enum Btn { B_DIR, B_RAISE, B_LOWER, B_FRONT, B_REAR, B_CANOPY, B_WIPER, B_COUNT };
enum Var { V_LIFT, V_DOORF, V_DOORR, V_CANOPY, V_STEERF, V_STEERR, V_SWHEEL, V_WHEEL, V_WIPER, V_SPEED, V_DIAL, V_TURNL, V_TURNR, V_BRAKE, V_HEAD, V_DIR, V_WIPERON, V_ENGINE, V_HINT, V_SOUND, V_ACTIVE = V_SOUND+14, V_COUNT };

static const char* const BTN[B_COUNT] = { "IADML_BTN_DIR", "IADML_BTN_RAISE", "IADML_BTN_LOWER", "IADML_BTN_FRONT", "IADML_BTN_REAR", "IADML_BTN_CANOPY", "IADML_BTN_WIPER" };
static const char* const VAR[V_COUNT] = { "IADML_LIFT", "IADML_DOOR_FRONT", "IADML_DOOR_REAR", "IADML_CANOPY", "IADML_STEER_F", "IADML_STEER_R", "IADML_STEERWHEEL", "IADML_WHEEL", "IADML_WIPER",
    "IADML_SPEED", "IADML_LIFTDIAL", "IADML_TURN_L", "IADML_TURN_R", "IADML_BRAKE", "IADML_HEAD", "IADML_DIR", "IADML_WIPER_ON", "IADML_ENGINE", "IADML_HINT",
    "IADML_S_RPM", "IADML_S_LOAD", "IADML_S_START", "IADML_S_STOP", "IADML_S_DOOR", "IADML_S_THUD", "IADML_S_CANOPY", "IADML_S_LIFT", "IADML_S_LIFTSTOP", "IADML_S_AIR", "IADML_S_CLICK", "IADML_S_TICK", "IADML_S_BEEP", "IADML_S_CHIME", "IADML_ACTIVE" };

struct SimIn { double throttle, brakeL, brakeR, park, pedals, yoke, landing, taxi, ground, alt, groundAlt, heading, slew, time, lat, lon; };
struct SimVel { double x, z, yaw; };
struct SimBody { double bank, pitch, up, pitchRate, bankRate; };

static HANDLE sc = 0; static ID btn[B_COUNT], var[V_COUNT];
static Spec spec; static State st; static YawSign yaw;
static bool active = false, simOn = true, frozen = false, wiper = false, primed = false;
static double lastTime = 0, lastHeading = 0, baseHeight = 0, lastYaw = 0, tiller = 0, flapAxis = -9; static bool rearView = true, driving = false; static double height = 0, restHeight = 0, groundAlt = 0, tipped = 0, bodyTime = 0;
const double STEP = 0.25;    // m of lift for each press

static void freeze(bool on) {
    if (on == frozen) return;
    frozen = on;
    SimConnect_TransmitClientEvent(sc, SIMCONNECT_OBJECT_ID_USER, EV_FREEZE_ALT, on, SIMCONNECT_GROUP_PRIORITY_HIGHEST, SIMCONNECT_EVENT_FLAG_GROUPID_IS_PRIORITY);
    SimConnect_TransmitClientEvent(sc, SIMCONNECT_OBJECT_ID_USER, EV_FREEZE_ATT, on, SIMCONNECT_GROUP_PRIORITY_HIGHEST, SIMCONNECT_EVENT_FLAG_GROUPID_IS_PRIORITY);
    SimConnect_TransmitClientEvent(sc, SIMCONNECT_OBJECT_ID_USER, EV_FREEZE_POS, on, SIMCONNECT_GROUP_PRIORITY_HIGHEST, SIMCONNECT_EVENT_FLAG_GROUPID_IS_PRIORITY);
}
static void reset() { freeze(false); st = State(); wiper = false; primed = false; lastYaw = 0; flapAxis = -9; driving = false; restHeight = tipped = 0; }

static void publish(const Input& in) {
    Output o = outputs(st, spec, in);
    const double v[V_COUNT] = { o.lift, o.doorF, o.doorR, o.canopy, o.steerF, o.steerR, o.wheelSteer, o.wheel, o.wiper, o.speed, o.liftDial, o.turnL, o.turnR, o.brake, o.head, (double)st.dir, (double)wiper, (double)running(st), o.hint,
        o.rpm, o.load, o.start, o.stop, o.door, o.thud, o.canopyMove, o.liftMove, o.liftStop, o.air, o.click, o.tick, o.beep, o.chime, 1 };
    for (int i = 0; i < V_COUNT; i++) set_named_variable_value(var[i], v[i]);
}

static void press(int b) {
    st.pClick = 0.12;
    switch (b) {
        case B_DIR: toggleDir(st); break;
        case B_RAISE: moveLift(st, spec, STEP); break;
        case B_LOWER: moveLift(st, spec, -STEP); break;
        case B_FRONT: toggleFront(st); break;
        case B_REAR: toggleRear(st); break;
        case B_CANOPY: toggleCanopy(st, spec); break;
        case B_WIPER: wiper = !wiper; break;
    }
}

static void onTitle(const char* t) {
    bool pm = !strncmp(t, "IAD Plane-Mate", 14), ml = !strncmp(t, "IAD Mobile Lounge", 17), was = active;
    if (pm) spec = planeMate(); else if (ml) spec = mobileLounge();
    active = pm || ml;
    if (was || active) reset();
    if (was && !active) for (int i = V_ENGINE; i < V_COUNT; i++) set_named_variable_value(var[i], 0);      // also silences every sound signal
    for (int i = 0; i < B_COUNT && active; i++) set_named_variable_value(btn[i], 0);
}

static void onData(const SimIn& d) {
    if (!active || !simOn) return;
    if (!primed) { primed = true; lastTime = d.time; lastHeading = d.heading; return; }
    double dt = d.time-lastTime; lastTime = d.time;
    if (dt <= 0 || dt > 1) { lastHeading = d.heading; return; }                       // paused, or a jump in time
    double turned = d.heading-lastHeading; lastHeading = d.heading; turned -= 2*PI*floor(turned/(2*PI)+0.5);
    driving = d.slew < 0.5 && !frozen && dt > 0; height = d.alt-d.groundAlt; groundAlt = d.groundAlt; bodyTime = dt;
    if (d.slew > 0.5) { freeze(false); st.v = 0; return; }
    if (!frozen) yaw.feed(lastYaw, turned/dt);
    for (int i = 0; i < B_COUNT; i++) if (get_named_variable_value(btn[i]) > 0.5) { set_named_variable_value(btn[i], 0); press(i); }

    Input in; in.throttle = d.throttle; in.brake = fmax(d.brakeL, d.brakeR); in.park = d.park > 0.5; in.headlights = d.landing > 0.5 || d.taxi > 0.5; in.wiper = wiper;
    const double by[3] = { d.pedals, d.yoke, tiller }; for (double x : by) if (fabs(x) > fabs(in.steer)) in.steer = x;   // whichever is moved furthest
    in.steer = shape(in.steer); in.rearView = rearView; if (in.brake < 0.04) in.brake = 0;
    bool wasRaised = st.lift > 0;
    step(st, spec, in, dt); publish(in);

    bool up = st.lift > 0 || st.liftTarget > 0;
    if (up && !frozen) { baseHeight = d.alt-d.groundAlt; freeze(true); }
    if (frozen) {
        double alt = d.groundAlt+baseHeight+st.lift/FT; SimConnect_SetDataOnSimObject(sc, DEF_ALT, SIMCONNECT_OBJECT_ID_USER, 0, 0, sizeof alt, &alt);
        // The simulator keeps adding gravity to a raised vehicle: clear it, or it slides now and drops hard when it is let go.
        double fall[3] = { 0, 0, 0 }; SimConnect_SetDataOnSimObject(sc, DEF_FALL, SIMCONNECT_OBJECT_ID_USER, 0, 0, sizeof fall, fall);
        if (st.velX != 0 || st.velZ != 0) {
            const double R = 6371000, sh = sin(d.heading), ch = cos(d.heading);
            double pos[2] = { d.lat+(st.velZ*ch-st.velX*sh)*dt/R, d.lon+(st.velZ*sh+st.velX*ch)*dt/(R*cos(d.lat)) }; SimConnect_SetDataOnSimObject(sc, DEF_POS, SIMCONNECT_OBJECT_ID_USER, 0, 0, sizeof pos, pos);
        }
        if (st.yawRate != 0) { double h = d.heading+st.yawRate*dt; SimConnect_SetDataOnSimObject(sc, DEF_HDG, SIMCONNECT_OBJECT_ID_USER, 0, 0, sizeof h, &h); }
        if (!up) freeze(false);
    } else if (d.ground < 0.5 && !wasRaised) { lastYaw = 0; return; }                  // falling or still settling: leave it to the simulator
    SimVel v = { st.velX/FT, st.velZ/FT, frozen ? 0 : yaw.command(st.yawRate) }; lastYaw = frozen ? 0 : st.yawRate;
    SimConnect_SetDataOnSimObject(sc, DEF_VEL, SIMCONNECT_OBJECT_ID_USER, 0, 0, sizeof v, &v);
}

// A flap lever or axis works like a lift lever: up is lowered, fully extended is raised.
static void flapLever(double part) { if (fabs(part-flapAxis) < 0.02) return; bool first = flapAxis < -1; flapAxis = part; if (!first || part > 0.05) liftTo(st, spec, part < 0.03 ? 0 : part > 0.97 ? 1 : part); }
static void rearDoors(bool open) { if (st.wantR != open) press(B_REAR); }

// A wheel that hits a cart or a post is kicked up hard enough to roll the vehicle over. Real ones weigh 40 tons: take the kick out,
// and if it still ends up on its side, put it back on its wheels.
static void onBody(const SimBody& b) {
    if (!active || !simOn || !driving) return;
    driving = false;                                              // once for each step of onData
    double lean = fmax(fabs(b.bank), fabs(b.pitch));
    if (lean < 0.05 && fabs(b.up) < 0.1) restHeight = height;
    if (b.up > 1.6 || fabs(b.pitchRate) > 0.3 || fabs(b.bankRate) > 0.2) {
        double calm[3] = { fmin(b.up, 0), 0, 0 }; SimConnect_SetDataOnSimObject(sc, DEF_FALL, SIMCONNECT_OBJECT_ID_USER, 0, 0, sizeof calm, calm);
        if (st.pThud <= 0 && fabs(st.v) > 0.5) st.pThud = PULSE;
    }
    tipped = lean > 0.35 ? tipped+bodyTime : 0;
    if (tipped > 0.6 && restHeight > 0) {
        double up[3] = { 0, 0, groundAlt+restHeight }, calm[3] = { 0, 0, 0 }; tipped = 0; st.v = 0;
        SimConnect_SetDataOnSimObject(sc, DEF_RIGHT, SIMCONNECT_OBJECT_ID_USER, 0, 0, sizeof up, up); SimConnect_SetDataOnSimObject(sc, DEF_FALL, SIMCONNECT_OBJECT_ID_USER, 0, 0, sizeof calm, calm);
    }
}

static void CALLBACK dispatch(SIMCONNECT_RECV* r, DWORD, void*) {
    if (r->dwID == SIMCONNECT_RECV_ID_SIMOBJECT_DATA) {
        SIMCONNECT_RECV_SIMOBJECT_DATA* d = (SIMCONNECT_RECV_SIMOBJECT_DATA*)r;
        if (d->dwRequestID == REQ_IN) { SimIn s; memcpy(&s, &d->dwData, sizeof s); onData(s); }
        else if (d->dwRequestID == REQ_TITLE) { char t[256]; memcpy(t, &d->dwData, 256); t[255] = 0; onTitle(t); }
        else if (d->dwRequestID == REQ_TILLER) memcpy(&tiller, &d->dwData, sizeof tiller);
        else if (d->dwRequestID == REQ_BODY) { SimBody b; memcpy(&b, &d->dwData, sizeof b); onBody(b); }
        else if (d->dwRequestID == REQ_VIEW) { double c[3]; memcpy(c, &d->dwData, sizeof c); rearView = c[0] == 2 && c[1] == 1 && c[2] == 4; }
    } else if (r->dwID == SIMCONNECT_RECV_ID_EVENT) {
        SIMCONNECT_RECV_EVENT* e = (SIMCONNECT_RECV_EVENT*)r;
        if (e->uEventID == EV_SIMSTART) { simOn = true; if (active) reset(); return; }
        if (e->uEventID == EV_SIMSTOP) { simOn = false; if (active) reset(); return; }
        if (!active || !simOn) return;
        switch (e->uEventID) {
            case EV_DIR: press(B_DIR); break;
            case EV_UP: press(B_RAISE); break;
            case EV_DOWN: press(B_LOWER); break;
            case EV_FULL: liftTo(st, spec, 1); break;
            case EV_ZERO: liftTo(st, spec, 0); break;
            case EV_FLAPS_SET: flapLever((int)e->dwData/16383.0); break;
            case EV_FLAPS_AXIS: flapLever(((int)e->dwData/16383.0+1)/2); break;
            case EV_FLAPS1: case EV_FLAPS2: case EV_FLAPS3: liftTo(st, spec, (e->uEventID-EV_FLAPS1+1)*0.25); break;
            case EV_GEAR_UP: rearDoors(true); break;
            case EV_GEAR_DOWN: rearDoors(false); break;
            case EV_GEAR_SET: rearDoors(e->dwData == 0); break;
            case EV_REV1: case EV_REV2: press(B_DIR); break;
            case EV_REV_ON1: case EV_REV_ON2: if (st.dir > 0) press(B_DIR); break;
            case EV_REV_OFF1: case EV_REV_OFF2: if (st.dir < 0) press(B_DIR); break;
            case EV_FRONT: press(B_FRONT); break;
            case EV_REAR: press(B_REAR); break;
            case EV_ENG_ON: startEngine(st); break;
            case EV_ENG_OFF: stopEngine(st); break;
        }
    }
}

extern "C" MSFS_CALLBACK void module_init(void) {
    for (int i = 0; i < B_COUNT; i++) btn[i] = register_named_variable(BTN[i]);
    for (int i = 0; i < V_COUNT; i++) var[i] = register_named_variable(VAR[i]);
    set_named_variable_value(var[V_STEERF], 50); set_named_variable_value(var[V_STEERR], 50); set_named_variable_value(var[V_SWHEEL], 50);
    if (SimConnect_Open(&sc, "IAD Mobile Lounges", 0, 0, 0, 0) != S_OK) return;

    static const char* const FIELDS[][2] = { { "GENERAL ENG THROTTLE LEVER POSITION:1", "percent over 100" }, { "BRAKE LEFT POSITION", "position" }, { "BRAKE RIGHT POSITION", "position" }, { "BRAKE PARKING POSITION", "bool" },
        { "RUDDER PEDAL POSITION", "position" }, { "YOKE X POSITION", "position" }, { "LIGHT LANDING", "bool" }, { "LIGHT TAXI", "bool" }, { "SIM ON GROUND", "bool" }, { "PLANE ALTITUDE", "feet" }, { "GROUND ALTITUDE", "feet" },
        { "PLANE HEADING DEGREES TRUE", "radians" }, { "IS SLEW ACTIVE", "bool" }, { "SIMULATION TIME", "seconds" }, { "PLANE LATITUDE", "radians" }, { "PLANE LONGITUDE", "radians" } };
    static_assert(sizeof FIELDS/sizeof FIELDS[0] == sizeof(SimIn)/sizeof(double), "one entry for each field");
    for (auto& v : FIELDS) SimConnect_AddToDataDefinition(sc, DEF_IN, v[0], v[1]);
    SimConnect_AddToDataDefinition(sc, DEF_TITLE, "TITLE", 0, SIMCONNECT_DATATYPE_STRING256);
    SimConnect_AddToDataDefinition(sc, DEF_VEL, "VELOCITY BODY X", "feet per second"); SimConnect_AddToDataDefinition(sc, DEF_VEL, "VELOCITY BODY Z", "feet per second"); SimConnect_AddToDataDefinition(sc, DEF_VEL, "ROTATION VELOCITY BODY Y", "radians per second");
    SimConnect_AddToDataDefinition(sc, DEF_ALT, "PLANE ALTITUDE", "feet"); SimConnect_AddToDataDefinition(sc, DEF_HDG, "PLANE HEADING DEGREES TRUE", "radians");
    SimConnect_AddToDataDefinition(sc, DEF_FALL, "VELOCITY BODY Y", "feet per second"); SimConnect_AddToDataDefinition(sc, DEF_FALL, "ROTATION VELOCITY BODY X", "radians per second"); SimConnect_AddToDataDefinition(sc, DEF_FALL, "ROTATION VELOCITY BODY Z", "radians per second");
    SimConnect_AddToDataDefinition(sc, DEF_POS, "PLANE LATITUDE", "radians"); SimConnect_AddToDataDefinition(sc, DEF_POS, "PLANE LONGITUDE", "radians");

    static const char* const KEYS[] = { "SPOILERS_TOGGLE", "FLAPS_INCR", "FLAPS_DECR", "FLAPS_DOWN", "FLAPS_UP", "TOGGLE_AIRCRAFT_EXIT", "GEAR_TOGGLE", "ENGINE_AUTO_START", "ENGINE_AUTO_SHUTDOWN",
        "FLAPS_SET", "AXIS_FLAPS_SET", "FLAPS_1", "FLAPS_2", "FLAPS_3", "GEAR_UP", "GEAR_DOWN", "GEAR_SET",
        "THROTTLE_REVERSE_THRUST_TOGGLE", "TOGGLE_THROTTLE1_REVERSE_THRUST", "SET_THROTTLE_REVERSE_THRUST_ON", "SET_THROTTLE1_REVERSE_THRUST_ON", "SET_THROTTLE_REVERSE_THRUST_OFF", "SET_THROTTLE1_REVERSE_THRUST_OFF" };
    static_assert(sizeof KEYS/sizeof KEYS[0] == EV_KEYS, "one key for each event");
    for (int i = 0; i < EV_KEYS; i++) { SimConnect_MapClientEventToSimEvent(sc, i, KEYS[i]); SimConnect_AddClientEventToNotificationGroup(sc, GROUP_KEYS, i); }
    SimConnect_SetNotificationGroupPriority(sc, GROUP_KEYS, SIMCONNECT_GROUP_PRIORITY_HIGHEST);
    SimConnect_MapClientEventToSimEvent(sc, EV_FREEZE_ALT, "FREEZE_ALTITUDE_SET"); SimConnect_MapClientEventToSimEvent(sc, EV_FREEZE_ATT, "FREEZE_ATTITUDE_SET"); SimConnect_MapClientEventToSimEvent(sc, EV_FREEZE_POS, "FREEZE_LATITUDE_LONGITUDE_SET");
    SimConnect_SubscribeToSystemEvent(sc, EV_SIMSTART, "SimStart"); SimConnect_SubscribeToSystemEvent(sc, EV_SIMSTOP, "SimStop");
    SimConnect_CallDispatch(sc, dispatch, 0);
    SimConnect_RequestDataOnSimObject(sc, REQ_TITLE, DEF_TITLE, SIMCONNECT_OBJECT_ID_USER, SIMCONNECT_PERIOD_SECOND, SIMCONNECT_DATA_REQUEST_FLAG_CHANGED);
    SimConnect_RequestDataOnSimObject(sc, REQ_IN, DEF_IN, SIMCONNECT_OBJECT_ID_USER, SIMCONNECT_PERIOD_SIM_FRAME);
    static const char* const BODY[][2] = { { "PLANE BANK DEGREES", "radians" }, { "PLANE PITCH DEGREES", "radians" }, { "VELOCITY BODY Y", "feet per second" }, { "ROTATION VELOCITY BODY X", "radians per second" }, { "ROTATION VELOCITY BODY Z", "radians per second" } };
    for (auto& v : BODY) SimConnect_AddToDataDefinition(sc, DEF_BODY, v[0], v[1]);
    SimConnect_AddToDataDefinition(sc, DEF_RIGHT, "PLANE BANK DEGREES", "radians"); SimConnect_AddToDataDefinition(sc, DEF_RIGHT, "PLANE PITCH DEGREES", "radians"); SimConnect_AddToDataDefinition(sc, DEF_RIGHT, "PLANE ALTITUDE", "feet");
    SimConnect_RequestDataOnSimObject(sc, REQ_BODY, DEF_BODY, SIMCONNECT_OBJECT_ID_USER, SIMCONNECT_PERIOD_SIM_FRAME);
    // Kept apart from the main block: a simulator that lacks one of these then only loses that feature.
    SimConnect_AddToDataDefinition(sc, DEF_TILLER, "STEER INPUT CONTROL", "percent over 100"); SimConnect_RequestDataOnSimObject(sc, REQ_TILLER, DEF_TILLER, SIMCONNECT_OBJECT_ID_USER, SIMCONNECT_PERIOD_SIM_FRAME, SIMCONNECT_DATA_REQUEST_FLAG_CHANGED);
    SimConnect_AddToDataDefinition(sc, DEF_VIEW, "CAMERA STATE", "number"); SimConnect_AddToDataDefinition(sc, DEF_VIEW, "CAMERA VIEW TYPE AND INDEX:0", "number"); SimConnect_AddToDataDefinition(sc, DEF_VIEW, "CAMERA VIEW TYPE AND INDEX:1", "number");
    SimConnect_RequestDataOnSimObject(sc, REQ_VIEW, DEF_VIEW, SIMCONNECT_OBJECT_ID_USER, SIMCONNECT_PERIOD_SIM_FRAME, SIMCONNECT_DATA_REQUEST_FLAG_CHANGED);
}

extern "C" MSFS_CALLBACK void module_deinit(void) { if (sc) { reset(); SimConnect_Close(sc); sc = 0; } }
