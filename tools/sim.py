"""Small SimConnect client for testing. As a script it only reads: sim.py [seconds]"""
import ctypes as C, struct, sys, time
DLL = r'C:\MSFS 2024 SDK\SimConnect SDK\lib\SimConnect.dll'


class Sim:
    def __init__(s, name='IADML test'):
        s.d = C.WinDLL(DLL); s.h = C.c_void_p(); s.n = 0; s.events = {}; s.got = {}; s.exc = []; s.state = {}
        r = s.d.SimConnect_Open(C.byref(s.h), name.encode(), None, 0, None, 0)
        if r: raise OSError(f'cannot connect to the simulator: {r & 0xffffffff:08x}')

    def pump(s, sec=.05):
        end = time.time()+sec
        while time.time() < end:
            p, n = C.c_void_p(), C.c_uint32()
            if s.d.SimConnect_GetNextDispatch(s.h, C.byref(p), C.byref(n)): time.sleep(.004); continue
            b = C.string_at(p, n.value); _, _, i = struct.unpack_from('<3I', b)
            if i == 1: s.exc.append(struct.unpack_from('<3I', b, 12))
            elif i == 8: s.got[struct.unpack_from('<I', b, 12)[0]] = b[40:]
            elif i == 15: rq, a, f = struct.unpack_from('<IIf', b, 12); s.state[rq] = (a, f, b[24:284].split(b'\0')[0].decode(errors='replace'))

    def read(s, spec, wait=2.0):
        """spec: {key: (variable, unit)}; unit None reads a string"""
        s.n += 1; i = s.n
        for v, u in spec.values(): s.d.SimConnect_AddToDataDefinition(s.h, i, v.encode(), u.encode() if u else None, 4 if u else 9, C.c_float(0), 0xffffffff)
        s.d.SimConnect_RequestDataOnSimObject(s.h, i, i, 0, 1, 0, 0, 0, 0); end = time.time()+wait
        while i not in s.got and time.time() < end: s.pump(.02)
        s.d.SimConnect_ClearDataDefinition(s.h, i); b = s.got.pop(i, None)
        if b is None: return None
        o = 0; r = {}
        for k, (v, u) in spec.items():
            if u: r[k] = struct.unpack_from('<d', b, o)[0]; o += 8
            else: r[k] = b[o:o+256].split(b'\0')[0].decode(errors='replace'); o += 256
        return r

    def event(s, name, value=0):
        if name not in s.events: s.events[name] = 1000+len(s.events); s.d.SimConnect_MapClientEventToSimEvent(s.h, s.events[name], name.encode())
        s.d.SimConnect_TransmitClientEvent(s.h, 0, s.events[name], C.c_uint32(int(value) & 0xffffffff), 1, 0x10); s.pump(.02)

    def write(s, var, unit, value):
        s.n += 1; i = s.n; s.d.SimConnect_AddToDataDefinition(s.h, i, var.encode(), unit.encode(), 4, C.c_float(0), 0xffffffff); v = C.c_double(value)
        s.d.SimConnect_SetDataOnSimObject(s.h, i, 0, 0, 0, 8, C.byref(v)); s.pump(.02); s.d.SimConnect_ClearDataDefinition(s.h, i)

    def load(s, flt): return s.d.SimConnect_FlightLoad(s.h, flt.encode())

    def system(s):
        for i, n in ((901, 'Sim'), (902, 'FlightLoaded'), (903, 'AircraftLoaded'), (904, 'FlightPlan')): s.d.SimConnect_RequestSystemState(s.h, i, n.encode())
        s.pump(1); return s.state


if __name__ == '__main__':
    s = Sim(); print(s.system()); V = dict(title=('TITLE', None), lat=('PLANE LATITUDE', 'degrees'), lon=('PLANE LONGITUDE', 'degrees'), agl=('PLANE ALT ABOVE GROUND', 'feet'), gs=('GROUND VELOCITY', 'knots'), ground=('SIM ON GROUND', 'bool'), park=('BRAKE PARKING POSITION', 'bool'),
        eng=('GENERAL ENG COMBUSTION:1', 'bool'), camera=('CAMERA STATE', 'number'), simtime=('SIMULATION TIME', 'seconds'), pause=('IS USER SIM', 'bool'))
    for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 2): print(s.read(V)); s.pump(1)
    print('exceptions', s.exc); s.d.SimConnect_Close(s.h)
