// The few X-Plane SDK calls this plugin uses, declared by hand from the public documentation (SDK 4.0 calls, X-Plane 12 or later).
#pragma once
#include <stdint.h>
#ifndef XPLM                                                            // the test outside the simulator defines its own
#define XPLM extern "C" __declspec(dllimport)
#endif
typedef void* XPLMDataRef; typedef void* XPLMCommandRef; typedef void* XPLMProbeRef; typedef void* XPLMMenuID; typedef void* XPLMFlightLoopID; typedef int XPLMPluginID;
struct XPLMProbeInfo_t { int structSize; float locationX, locationY, locationZ, normalX, normalY, normalZ, velocityX, velocityY, velocityZ; int is_wet; };
typedef float (*XPLMFlightLoop_f)(float, float, int, void*); typedef int (*XPLMCommandCallback_f)(XPLMCommandRef, int, void*); typedef void (*XPLMMenuHandler_f)(void*, void*);
typedef int (*XPLMGetDatai_f)(void*); typedef float (*XPLMGetDataf_f)(void*); typedef void (*XPLMSetDatai_f)(void*, int); typedef void (*XPLMSetDataf_f)(void*, float);
struct XPLMCreateFlightLoop_t { int structSize; int phase; XPLMFlightLoop_f callbackFunc; void* refcon; };
XPLM XPLMDataRef XPLMFindDataRef(const char*); XPLM int XPLMGetDatai(XPLMDataRef); XPLM void XPLMSetDatai(XPLMDataRef, int); XPLM float XPLMGetDataf(XPLMDataRef); XPLM void XPLMSetDataf(XPLMDataRef, float);
XPLM double XPLMGetDatad(XPLMDataRef); XPLM void XPLMSetDatad(XPLMDataRef, double); XPLM int XPLMGetDatavi(XPLMDataRef, int*, int, int); XPLM void XPLMSetDatavi(XPLMDataRef, int*, int, int);
XPLM int XPLMGetDatavf(XPLMDataRef, float*, int, int); XPLM void XPLMSetDatavf(XPLMDataRef, float*, int, int); XPLM int XPLMGetDatab(XPLMDataRef, void*, int, int);
XPLM XPLMDataRef XPLMRegisterDataAccessor(const char*, int, int, XPLMGetDatai_f, XPLMSetDatai_f, XPLMGetDataf_f, XPLMSetDataf_f, void*, void*, void*, void*, void*, void*, void*, void*, void*, void*);
XPLM void XPLMUnregisterDataAccessor(XPLMDataRef);
XPLM XPLMCommandRef XPLMCreateCommand(const char*, const char*); XPLM XPLMCommandRef XPLMFindCommand(const char*); XPLM void XPLMCommandOnce(XPLMCommandRef);
XPLM void XPLMRegisterCommandHandler(XPLMCommandRef, XPLMCommandCallback_f, int, void*); XPLM void XPLMUnregisterCommandHandler(XPLMCommandRef, XPLMCommandCallback_f, int, void*);
XPLM XPLMProbeRef XPLMCreateProbe(int); XPLM void XPLMDestroyProbe(XPLMProbeRef); XPLM int XPLMProbeTerrainXYZ(XPLMProbeRef, float, float, float, XPLMProbeInfo_t*);
XPLM XPLMFlightLoopID XPLMCreateFlightLoop(XPLMCreateFlightLoop_t*); XPLM void XPLMDestroyFlightLoop(XPLMFlightLoopID); XPLM void XPLMScheduleFlightLoop(XPLMFlightLoopID, float, int);
XPLM XPLMMenuID XPLMFindAircraftMenu(void); XPLM int XPLMAppendMenuItemWithCommand(XPLMMenuID, const char*, XPLMCommandRef); XPLM void XPLMAppendMenuSeparator(XPLMMenuID); XPLM void XPLMClearAllMenuItems(XPLMMenuID);
XPLM void XPLMGetNthAircraftModel(int, char*, char*); XPLM XPLMPluginID XPLMGetMyID(void); XPLM void XPLMGetPluginInfo(XPLMPluginID, char*, char*, char*, char*); XPLM void XPLMEnableFeature(const char*, int); XPLM void XPLMDebugString(const char*);
// sound; an FMOD channel and result are only passed through
struct FMOD_VECTOR { float x, y, z; };
XPLM void* XPLMPlayPCMOnBus(void*, uint32_t, int, int, int, int, int, void (*)(void*, int), void*); XPLM int XPLMStopAudio(void*); XPLM int XPLMSetAudioPosition(void*, FMOD_VECTOR*, FMOD_VECTOR*);
XPLM int XPLMSetAudioFadeDistance(void*, float, float); XPLM int XPLMSetAudioVolume(void*, float);
enum { xplm_CommandBegin = 0, xplm_CommandEnd = 2, xplm_ProbeY = 0, xplm_ProbeHitTerrain = 0, xplmType_Float = 2, xplm_FlightLoop_Phase_BeforeFlightModel = 0, FMOD_PCM16 = 2, BUS_EXTERIOR = 4, BUS_INTERIOR = 7,
    XPLM_MSG_PLANE_LOADED = 102, XPLM_MSG_AIRPORT_LOADED = 103, XPLM_MSG_LIVERY_LOADED = 108 };
#ifdef IADML_TEST
struct XPLMCameraPosition_t { float x, y, z, pitch, heading, roll, zoom; };
XPLM void XPLMControlCamera(int, int (*)(XPLMCameraPosition_t*, int, void*), void*); XPLM void XPLMDontControlCamera(void);
#endif
