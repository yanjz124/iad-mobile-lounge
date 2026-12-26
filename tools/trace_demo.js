// Scripted drive for the sound demo: writes every sound variable per frame. Generated from the mock simulator in test_module.js.
// Runs the compiled module against a small mock of the simulator: a flat world that applies whatever the module writes.
const fs = require('fs'), MPH = 0.44704, FT = 0.3048;
const bytes = fs.readFileSync(process.argv[2] || 'build/wasm/iad_mobile_lounge.wasm');
let failed = 0; const check = (name, ok, info = '') => { console.log((ok ? 'ok    ' : 'FAIL  ')+name+(info !== '' ? '  ['+info+']' : '')); if (!ok) failed++; };

function sim({ yawSign = 1 } = {}) {
    const S = { vars: [], names: {}, defs: {}, events: {}, sent: [], sets: { vel: 0, alt: 0 }, world: { throttle: 0, brakeL: 0, brakeR: 0, park: 0, pedals: 0, yoke: 0, landing: 0, taxi: 0, ground: 1, alt: 313+4, groundAlt: 313, heading: 1, slew: 0, time: 0 }, x: 0, y: 0, freezeAlt: 0, freezeAtt: 0, vel: [0, 0, 0] };
    let ex, fn; const str = p => { const m = new Uint8Array(ex.memory.buffer); var s = ''; while (m[p]) s += String.fromCharCode(m[p++]); return s; };
    const env = {
        register_named_variable: p => { const n = str(p); if (!(n in S.names)) { S.names[n] = S.vars.length; S.vars.push(0); } return S.names[n]; },
        set_named_variable_value: (i, v) => { S.vars[i] = v; }, get_named_variable_value: i => S.vars[i],
        SimConnect_Open: p => { new DataView(ex.memory.buffer).setUint32(p, 77, true); return 0; }, SimConnect_Close: () => 0,
        SimConnect_AddToDataDefinition: (h, d, n) => { (S.defs[d] ||= []).push(str(n)); return 0; },
        SimConnect_MapClientEventToSimEvent: (h, id, n) => { S.events[str(n)] = id; return 0; }, SimConnect_AddClientEventToNotificationGroup: () => 0, SimConnect_SetNotificationGroupPriority: () => 0,
        SimConnect_SubscribeToSystemEvent: (h, id, n) => { S.events[str(n)] = id; return 0; }, SimConnect_CallDispatch: (h, f) => { fn = ex.__indirect_function_table.get(f); return 0; },
        SimConnect_RequestDataOnSimObject: (h, r, d, o, period) => { (S.req ||= {})[r] = { d, period }; return 0; },
        SimConnect_TransmitClientEvent: (h, o, id, v) => { const n = Object.keys(S.events).find(k => S.events[k] === id); S.sent.push([n, v]); if (n === 'FREEZE_ALTITUDE_SET') S.freezeAlt = v; if (n === 'FREEZE_ATTITUDE_SET') S.freezeAtt = v; return 0; },
        SimConnect_SetDataOnSimObject: (h, d, o, f, n, size, p) => { const v = new Float64Array(ex.memory.buffer.slice(p, p+size)), first = S.defs[d][0];
            if (first === 'VELOCITY BODY X') { S.vel = [...v].map((q, i) => i < 2 ? q*FT : q); S.sets.vel++; } else if (first === 'PLANE ALTITUDE') { S.world.alt = v[0]; S.sets.alt++; } else S.world.heading = v[0]; return 0; },
    };
    const inst = new WebAssembly.Instance(new WebAssembly.Module(bytes), { env, wasi_snapshot_preview1: { commit_pages: () => 0 } }); ex = inst.exports; ex.__wasm_call_ctors(); ex.module_init();
    const buf = ex.malloc(1024), dv = () => new DataView(ex.memory.buffer), send = n => fn(buf, n, 0);
    S.event = n => { const d = dv(); [24, 6, 4, 0, S.events[n], 0].forEach((v, i) => d.setUint32(buf+4*i, v, true)); send(24); };
    const head = (req, n) => { const d = dv(); [40+n, 6, 8, req, 1, 0, 0, 1, 1, 14].forEach((v, i) => d.setUint32(buf+4*i, v, true)); };
    S.title = t => { head(1, 256); new Uint8Array(ex.memory.buffer).fill(0, buf+40, buf+296); [...t].forEach((c, i) => new Uint8Array(ex.memory.buffer)[buf+40+i] = c.charCodeAt(0)); send(296); };
    S.data = () => { head(0, 112); Object.values(S.world).forEach((v, i) => dv().setFloat64(buf+40+8*i, v, true)); send(152); };
    S.run = (sec, each, dt = 1/50) => { for (let t = 0; t < sec-1e-9; t += dt) { const w = S.world; w.time += dt; const [vx, vz, yr] = S.vel; if (!S.freezeAtt) w.heading += yr*yawSign*dt; const h = w.heading; S.x += (vz*Math.sin(h)+vx*Math.cos(h))*dt; S.y += (vz*Math.cos(h)-vx*Math.sin(h))*dt; S.data(); each && each(S); } return S; };
    S.L = n => S.vars[S.names['IADML_'+n]]; S.press = n => { S.vars[S.names['IADML_BTN_'+n]] = 1; }; S.mph = () => S.vel[1]/MPH; S.lift = m => S.L('LIFT')/100*m; S.deinit = () => ex.module_deinit(); return S;
}
const PM = 'IAD Plane-Mate 663', ML = 'IAD Mobile Lounge 626'; var s;


const fs2 = require('fs'), keys = ['ACTIVE','ENGINE','SPEED','WIPER_ON','S_RPM','S_LOAD','S_START','S_STOP','S_DOOR','S_THUD','S_CANOPY','S_LIFT','S_LIFTSTOP','S_AIR','S_CLICK','S_TICK','S_BEEP','S_CHIME'];
for (const [name, title] of [['pm', PM], ['ml', ML]]) {
    const q = sim(), rows = [], log = z => rows.push(keys.map(k => z.L(k) || 0)), run = n => q.run(n, log), pm = name === 'pm'; q.title(title); q.world.park = 1; q.run(1); q.event('ENGINE_AUTO_SHUTDOWN'); q.run(3);
    run(.7); q.event('ENGINE_AUTO_START'); run(5); q.world.park = 0; run(1.2); q.world.throttle = 1; run(17); q.world.throttle = 0; q.world.brakeL = .5; run(5); q.world.brakeL = 0; q.world.park = 1; run(1.5);
    q.event('FLAPS_DECR'); run(pm ? 5 : 8); q.press('FRONT'); run(4); if (pm) { q.press('CANOPY'); run(7); q.press('CANOPY'); run(6.5); } q.press('FRONT'); run(4); q.event('FLAPS_DOWN'); run(pm ? 5 : 8);
    if (pm) { q.world.park = 0; q.press('DIR'); run(1); q.world.throttle = .5; run(5); q.world.throttle = 0; q.world.brakeL = .5; run(2); } q.world.park = 1; run(1.5); q.event('ENGINE_AUTO_SHUTDOWN'); run(2.5);
    fs2.writeFileSync('build/demo/'+name+'.json', JSON.stringify({ keys, rows, seconds: rows.length })); console.log(name, rows.length);
}
