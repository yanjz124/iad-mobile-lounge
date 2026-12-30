// Runs the compiled module against a small mock of the simulator: a flat world that applies whatever the module writes.
const fs = require('fs'), MPH = 0.44704, FT = 0.3048;
const bytes = fs.readFileSync(process.argv[2] || 'build/wasm/iad_mobile_lounge.wasm');
let failed = 0; const check = (name, ok, info = '') => { console.log((ok ? 'ok    ' : 'FAIL  ')+name+(info !== '' ? '  ['+info+']' : '')); if (!ok) failed++; };

function sim({ yawSign = 1, yawGain = 3.25 } = {}) {
    const S = { vars: [], names: {}, defs: {}, events: {}, sent: [], sets: { vel: 0, alt: 0 }, world: { throttle: 0, brakeL: 0, brakeR: 0, park: 0, pedals: 0, yoke: 0, landing: 0, taxi: 0, ground: 1, alt: 313+4, groundAlt: 313, heading: 1, slew: 0, time: 0, lat: .68, lon: -1.35 }, x: 0, y: 0, fall: 0, freezePos: 0, freezeAlt: 0, freezeAtt: 0, vel: [0, 0, 0] };
    let ex, fn; const str = p => { const m = new Uint8Array(ex.memory.buffer); let s = ''; while (m[p]) s += String.fromCharCode(m[p++]); return s; };
    const env = {
        register_named_variable: p => { const n = str(p); if (!(n in S.names)) { S.names[n] = S.vars.length; S.vars.push(0); } return S.names[n]; },
        set_named_variable_value: (i, v) => { S.vars[i] = v; }, get_named_variable_value: i => S.vars[i],
        SimConnect_Open: p => { new DataView(ex.memory.buffer).setUint32(p, 77, true); return 0; }, SimConnect_Close: () => 0,
        SimConnect_AddToDataDefinition: (h, d, n) => { (S.defs[d] ||= []).push(str(n)); return 0; },
        SimConnect_MapClientEventToSimEvent: (h, id, n) => { S.events[str(n)] = id; return 0; }, SimConnect_AddClientEventToNotificationGroup: () => 0, SimConnect_SetNotificationGroupPriority: () => 0,
        SimConnect_SubscribeToSystemEvent: (h, id, n) => { S.events[str(n)] = id; return 0; }, SimConnect_CallDispatch: (h, f) => { fn = ex.__indirect_function_table.get(f); return 0; },
        SimConnect_RequestDataOnSimObject: (h, r, d, o, period) => { (S.req ||= {})[r] = { d, period }; return 0; },
        SimConnect_TransmitClientEvent: (h, o, id, v) => { const n = Object.keys(S.events).find(k => S.events[k] === id); S.sent.push([n, v]); if (n === 'FREEZE_ALTITUDE_SET') S.freezeAlt = v; if (n === 'FREEZE_ATTITUDE_SET') S.freezeAtt = v; if (n === 'FREEZE_LATITUDE_LONGITUDE_SET') S.freezePos = v; return 0; },
        SimConnect_SetDataOnSimObject: (h, d, o, f, n, size, p) => { const v = new Float64Array(ex.memory.buffer.slice(p, p+size)), first = S.defs[d][0];
            if (first === 'VELOCITY BODY X') { S.vel = [...v].map((q, i) => i < 2 ? q*FT : q); S.sets.vel++; } else if (first === 'PLANE ALTITUDE') { S.world.alt = v[0]; S.sets.alt++; } else if (first === 'VELOCITY BODY Y') S.fall = 0; else if (first === 'PLANE BANK DEGREES') S.right && S.right(v); else if (first === 'PLANE LATITUDE') { S.world.lat = v[0]; S.world.lon = v[1]; } else S.world.heading = v[0]; return 0; },
    };
    const inst = new WebAssembly.Instance(new WebAssembly.Module(bytes), { env, wasi_snapshot_preview1: { commit_pages: () => 0 } }); ex = inst.exports; ex.__wasm_call_ctors(); ex.module_init();
    const buf = ex.malloc(1024), dv = () => new DataView(ex.memory.buffer), send = n => fn(buf, n, 0);
    S.event = (n, val = 0) => { const d = dv(); [24, 6, 4, 0, S.events[n], val].forEach((v, i) => d.setUint32(buf+4*i, v, true)); send(24); };
    const head = (req, n) => { const d = dv(); [40+n, 6, 8, req, 1, 0, 0, 1, 1, 14].forEach((v, i) => d.setUint32(buf+4*i, v, true)); };
    S.title = t => { head(1, 256); new Uint8Array(ex.memory.buffer).fill(0, buf+40, buf+296); [...t].forEach((c, i) => new Uint8Array(ex.memory.buffer)[buf+40+i] = c.charCodeAt(0)); send(296); };
    S.data = () => { head(0, 128); Object.values(S.world).forEach((v, i) => dv().setFloat64(buf+40+8*i, v, true)); send(168); };
    S.extra = (req, vals) => { head(req, 8*vals.length); vals.forEach((v, i) => dv().setFloat64(buf+40+8*i, v, true)); send(40+8*vals.length); };
    S.run = (sec, each, dt = 1/50) => { for (let t = 0; t < sec-1e-9; t += dt) { const w = S.world; w.time += dt; const [vx, vz, yr] = S.vel; if (!S.freezeAtt) w.heading += yr*yawSign*yawGain*dt; if (S.freezeAlt) S.fall += 9.8*dt; const h = w.heading; S.x += (vz*Math.sin(h)+vx*Math.cos(h))*dt; S.y += (vz*Math.cos(h)-vx*Math.sin(h))*dt; S.data(); each && each(S); } return S; };
    S.L = n => S.vars[S.names['IADML_'+n]]; S.press = n => { S.vars[S.names['IADML_BTN_'+n]] = 1; }; S.mph = () => S.vel[1]/MPH; S.lift = m => S.L('LIFT')/100*m; S.deinit = () => ex.module_deinit(); return S;
}
const PM = 'IAD Plane-Mate 663', ML = 'IAD Mobile Lounge 626'; let s;

s = sim(); check('struct matches the mock', s.defs[0].length === Object.keys(s.world).length, s.defs[0].length+' fields');
s.title('Cessna 172'); s.world.throttle = 1; s.run(5); s.event('SPOILERS_TOGGLE'); s.event('FLAPS_INCR'); s.run(1);
check('other aircraft are left alone', s.sets.vel === 0 && s.sets.alt === 0 && s.sent.length === 0);

s = sim(); s.title(PM); s.world.throttle = 1; let t20 = 0; s.run(60, q => { if (!t20 && q.mph() > 19.5) t20 = q.world.time; });
check('Plane-Mate governed at 20 mph', Math.abs(s.mph()-20) < .2, s.mph().toFixed(2)+' mph, '+t20.toFixed(1)+' s to 19.5'); check('drives straight', Math.abs(s.world.heading-1) < 1e-9);
s.world.throttle = 0; s.world.brakeL = 1; let d0 = Math.hypot(s.x, s.y); s.run(8); check('brakes stop it and never reverse it', s.mph() === 0, (Math.hypot(s.x, s.y)-d0).toFixed(1)+' m from 20 mph'); s.world.brakeL = 0; s.run(5); check('holds when stopped', s.vel.every(v => v === 0));

for (const [sign, gain] of [[1, 3.25], [-1, 3.25], [1, 1], [1, .5]]) {
    s = sim({ yawSign: sign, yawGain: gain }); s.title(PM); s.world.throttle = .2; s.world.pedals = 1; s.run(12); const h0 = s.world.heading; let xs = [], ys = [];
    s.run(40, q => { xs.push(q.x); ys.push(q.y); }); check(`right pedal turns right (simulator yaw sign ${sign}, scale ${gain})`, s.world.heading > h0+1, ((s.world.heading-h0)*57.3).toFixed(0)+' deg');
    if (sign > 0) { const r = (Math.max(...xs)-Math.min(...xs))/2, want = Math.hypot(6.8/Math.tan(35*Math.PI/180), 3.1); check('turn radius matches the wheelbase', Math.abs(r-want) < .3, r.toFixed(1)+' m, expected '+want.toFixed(1)); }
}
s = sim(); s.title(PM); s.world.throttle = 1; s.world.yoke = 1; let worst = 0; s.run(40, q => { worst = Math.max(worst, Math.abs(q.vel[1]*q.vel[2]*3.25)); }); check('side acceleration limited at speed', worst < 1.3, worst.toFixed(2)+' m/s2');
s.world.yoke = 0; s.event('SPOILERS_TOGGLE'); s.run(.1); check('no reversing while moving', s.L('DIR') === 1);

s = sim(); s.title(PM); s.event('SPOILERS_TOGGLE'); s.world.throttle = 1; s.run(30); check('Plane-Mate reverse governed at 8 mph', Math.abs(s.mph()+8) < .1, s.mph().toFixed(2));
s = sim(); s.title(ML); s.world.throttle = 1; s.run(80); check('Mobile Lounge governed at 26 mph', Math.abs(s.mph()-26) < .3, s.mph().toFixed(2));
s = sim(); s.title(ML); s.press('DIR'); s.world.throttle = .2; s.world.pedals = 1; s.run(10); let h1 = s.world.heading; s.run(5);
check('rear cab: rear axle steers, front stays straight', s.L('STEER_F') === 50 && s.L('STEER_R') > 90 && s.mph() < -4); check('rear cab: right pedal still turns to the driver\'s right', s.world.heading > h1+.2);
{ const w = s.world.heading, [vx, vz, yr] = s.vel, front = vx+yr*3.25*5.7, rear = vx-yr*3.25*5.7; check('rear cab: front axle does not slide', Math.abs(front) < .05 && rear < -.5, front.toFixed(4)); }

s = sim(); s.title(PM); s.run(1); const base = s.world.alt; for (let i = 0; i < 20; i++) s.press('RAISE'), s.run(.1); s.run(45);
check('lift stops at full travel', Math.abs(s.lift(3.4)-3.4) < 1e-6, s.lift(3.4).toFixed(2)+' m'); check('vehicle rises by the same amount as the chassis drops', Math.abs((s.world.alt-base)*FT-3.4) < 1e-6 && s.freezeAlt === 1);
s.world.groundAlt += .5; s.run(.2); check('follows the ground while raised', Math.abs((s.world.alt-base-.5)*FT-3.4) < 1e-6); s.world.groundAlt -= .5;
{ const a = [s.world.lat, s.world.lon]; let f = 0; s.run(5, q => f = Math.max(f, q.fall)); check('stays put while raised, and gravity does not build up', s.freezePos === 1 && s.world.lat === a[0] && s.world.lon === a[1] && f < .3); }
const p2 = [s.world.lat, s.world.lon]; s.world.throttle = 1; s.world.pedals = .5; const h2 = s.world.heading; s.run(15); check('creeps at 3 mph while raised, and steers', Math.abs(s.mph()-3) < .1 && s.world.heading > h2+.1, s.mph().toFixed(2)+' mph'); { const m = Math.hypot(s.world.lat-p2[0], (s.world.lon-p2[1])*Math.cos(p2[0]))*6371000; check('and really moves', m > 5 && m < 21, m.toFixed(1)+' m'); } check('hazard lights while raised', (() => { let a = 0; s.run(2, q => a = Math.max(a, q.L('TURN_L')+q.L('TURN_R'))); return a === 2; })());
s.world.throttle = 0; s.world.pedals = 0; s.run(5); s.event('FLAPS_UP'); s.run(45); check('lowers fully and hands altitude back', s.L('LIFT') === 0 && Math.abs(s.world.alt-base) < 1e-6 && s.freezeAlt === 0 && s.freezeAtt === 0 && s.freezePos === 0, [s.L('LIFT'), s.world.alt-base, s.freezeAlt, s.freezeAtt].join(' '));

s = sim(); s.title(PM); s.run(1); s.event('TOGGLE_AIRCRAFT_EXIT'); s.world.throttle = 1; s.run(6); check('front doors open and hold the vehicle', s.L('DOOR_FRONT') === 100 && s.L('DOOR_REAR') === 0 && s.mph() === 0);
s.event('TOGGLE_AIRCRAFT_EXIT'); s.run(8); check('doors close, then it drives', s.L('DOOR_FRONT') === 0 && s.mph() > 1); s.event('GEAR_TOGGLE'); s.run(1); check('doors stay shut while moving', s.L('DOOR_REAR') === 0);
s = sim(); s.title(PM); s.run(1); s.press('CANOPY'); s.run(7); check('canopy extends', s.L('CANOPY') === 100); s = sim(); s.title(ML); s.run(1); s.press('CANOPY'); s.run(7); check('Mobile Lounge has no canopy', s.L('CANOPY') === 0);
s = sim(); s.title(PM); s.world.park = 1; s.world.throttle = 1; s.run(5); check('parking brake holds', s.mph() === 0 && s.L('BRAKE') === 1); s.world.landing = 1; s.press('WIPER'); let wm = 0; s.run(2, q => wm = Math.max(wm, q.L('WIPER'))); check('headlights and wiper', s.L('HEAD') === 1 && wm > 98);

s = sim(); s.title(PM); s.run(1); s.event('FLAPS_DOWN'); s.run(10); check('(raised and frozen first)', s.freezeAlt === 1 && s.L('LIFT') > 20); s.title('Boeing 747-8i'); check('changing aircraft while raised releases the freeze', s.freezeAlt === 0 && s.freezeAtt === 0); const n = s.sets.alt+s.sets.vel; s.run(3); check('and stops all writes', s.sets.alt+s.sets.vel === n);
s = sim(); s.title(PM); s.run(1); s.event('FLAPS_DOWN'); s.run(5); s.event('SimStop'); check('leaving the flight releases the freeze', s.freezeAlt === 0); s.event('SimStart'); s.run(1); check('starts lowered again', s.L('LIFT') === 0);
s = sim(); s.title(PM); s.world.throttle = 1; s.run(20); const v0 = s.sets.vel; for (let i = 0; i < 20; i++) s.data(); check('nothing is written while paused', s.sets.vel === v0); s.world.slew = 1; s.run(1); check('nothing is written in slew mode', s.sets.vel === v0);
s = sim(); s.title(PM); s.run(1); s.event('FLAPS_DOWN'); s.run(5); const fz = s.freezeAlt; s.deinit(); check('unloading the module releases the freeze', fz === 1 && s.freezeAlt === 0 && s.freezeAtt === 0);
s = sim(); s.title(PM); s.world.throttle = 1; s.run(30, null, 1/18); check('same result at 18 frames per second', Math.abs(s.mph()-20) < .3, s.mph().toFixed(2));
s = sim(); s.title(PM); s.world.park = 1; s.run(3); check('engine idles', Math.abs(s.L('S_RPM')-750) < 1 && s.L('ENGINE') === 1, s.L('S_RPM').toFixed(0)+' rpm');
{ s.world.park = 0; s.world.throttle = 1; let peak = 0, drops = 0, was = 0, air = 0; s.run(40, q => { const r = q.L('S_RPM'); peak = Math.max(peak, r); air = Math.max(air, q.L('S_AIR')); if (r < was-1 && !q.d) { q.d = 1; drops++; } if (r > was) q.d = 0; was = r; }); check('engine climbs smoothly without shifts', peak > 1180 && peak < 1260 && drops === 0, peak.toFixed(0)+' rpm peak, '+drops+' shifts'); check('air release with the parking brake', air === 1); }
{ s = sim(); s.title(PM); s.run(1); let seen = {}, look = q => { for (const k of ['DOOR','THUD','LIFT','LIFTSTOP','CANOPY','CLICK','CHIME','TICK','BEEP']) seen[k] = Math.max(seen[k] || 0, q.L('S_'+k)); }; s.press('FRONT'); s.run(5, look); s.press('CANOPY'); s.run(8, look); s.event('FLAPS_INCR'); s.run(6, look); s.event('FLAPS_DECR'); s.run(6, look); s.press('DIR'); s.run(1, look); check('every sound signal appears', Object.values(seen).every(v => v === 1) && Object.keys(seen).length === 9, JSON.stringify(seen)); check('and ends', ['DOOR','THUD','LIFT','LIFTSTOP','CANOPY','CLICK','CHIME','TICK'].every(k => s.L('S_'+k) === 0 || k === 'CLICK')); }
s = sim(); s.title(PM); s.run(1); s.event('ENGINE_AUTO_SHUTDOWN'); s.world.throttle = 1; s.event('FLAPS_DOWN'); s.run(6); check('engine off: no driving, no lift', s.mph() === 0 && s.L('LIFT') === 0 && s.L('S_RPM') === 0 && s.L('ENGINE') === 0); s.event('ENGINE_AUTO_START'); s.run(1); check('cranking first', s.L('ENGINE') === 0 && s.L('S_RPM') === 0); s.run(8); check('then drives', s.mph() > 3 && s.L('ENGINE') === 1);
s.title('Cessna 172'); check('another aircraft gets no sound', s.L('S_RPM') === 0 && s.L('S_LOAD') === 0 && s.L('ENGINE') === 0);

// a normal flight sim setup: noisy axes, reverse range, levers instead of keys
s = sim(); s.title(PM); s.world.throttle = .5; s.world.pedals = .035; s.world.yoke = -.03; s.world.brakeL = .02; s.run(20); check('small axis noise does not steer or brake', s.world.heading === 1 && s.mph() > 8, s.mph().toFixed(1)+' mph');
s = sim(); s.title(PM); s.world.throttle = .3; s.run(12, q => q.world.throttle = .3); const f0 = s.mph(); s.world.throttle = -.25; let min = 9; s.run(25, q => min = Math.min(min, q.mph())); check('lever below idle: stops, then backs up', f0 > 3 && Math.abs(s.mph()+8) < .1 && s.L('DIR') === -1, s.mph().toFixed(2)+' mph');
s.world.throttle = 0; s.run(10); check('idle stops it', s.mph() === 0); s.world.throttle = .5; s.run(20); check('lever forward drives forward again', s.mph() > 8 && s.L('DIR') === 1);
s = sim(); s.title(PM); s.run(1); s.press('DIR'); s.world.throttle = .5; s.run(15); check('reverse by button stays with the lever forward', s.mph() < -3);
s = sim(); s.title(ML); s.extra(3, [2, 1, 0]); s.world.throttle = -.1; s.world.yoke = 1; s.run(15); check('backing up while looking forward steers like a car', s.world.heading < .8 && s.mph() < -3, s.world.heading.toFixed(2)); s.extra(3, [2, 1, 4]); const hv = s.world.heading; s.run(12); check('from the rear cab it steers for that driver', s.world.heading > hv+.1);
s = sim(); s.title(PM); s.extra(2, [1]); s.world.throttle = .3; s.run(10); check('the tiller steers', s.world.heading > 1.2);
s = sim(); s.title(PM); s.run(1); s.event('AXIS_FLAPS_SET', -16383); s.run(2); check('flap lever up at the start does nothing', s.L('LIFT') === 0); s.event('AXIS_FLAPS_SET', 0); s.run(40); check('flap axis works as a lift lever', Math.abs(s.L('LIFT')-50) < .1, s.L('LIFT').toFixed(1)+' %'); s.event('AXIS_FLAPS_SET', 200); s.run(5); check('and ignores noise', Math.abs(s.L('LIFT')-50) < .1); s.event('FLAPS_3'); s.run(30); check('flap detents work', Math.abs(s.L('LIFT')-75) < .1); s.event('AXIS_FLAPS_SET', -16383); s.run(60); check('flap lever up lowers it', s.L('LIFT') === 0);
s = sim(); s.title(PM); s.run(1); s.event('GEAR_DOWN'); s.run(4); check('gear lever down keeps the rear doors shut', s.L('DOOR_REAR') === 0); s.event('GEAR_UP'); s.event('GEAR_UP'); s.run(4); check('gear lever up opens them', s.L('DOOR_REAR') === 100); s.event('GEAR_SET', 1); s.run(4); check('and down closes them', s.L('DOOR_REAR') === 0);
{ s = sim(); s.title(PM); s.world.park = 1; const hint = () => { let m = 0; s.run(2, q => m = Math.max(m, q.L('HINT'))); return m; }; const a = hint(); s.world.throttle = .5; const b = hint(); s.world.park = 0; s.world.throttle = 0; s.run(1); s.press('FRONT'); s.run(1); s.world.throttle = .5; const c = hint(); s.press('FRONT'); s.run(6); check('the lamp that blocks driving flashes', a === 0 && b === 1 && c === 2 && hint() === 0, [a, b, c].join(' ')); }
{ s = sim(); s.title(PM); s.world.throttle = .5; s.run(10); s.fall = 9; s.extra(4, [0, 0, .2, .02, .02]); const quiet = s.fall === 9; s.extra(4, [0, 0, 4, 0, -.7]); const once = s.fall === 9; s.run(.05); s.extra(4, [-.05, 0, 4, 0, -.7]); check('a kick from an obstacle is taken out, normal bumps are not', quiet && once && s.fall === 0);
  let up = 0; s.right = () => up++; for (let i = 0; i < 60; i++) { s.run(.02); s.extra(4, [0, 0, 0, 0, 0]); } for (let i = 0; i < 40; i++) { s.run(.02); s.extra(4, [1.5, 0, 0, 0, 0]); } check('on its side: put back on its wheels', up === 1 && s.mph() < 1); }
// joystick hardware: MSFS moves these values itself when a lever or pedal is moved, whatever the binding, so the module has to read exactly them
{ s = sim(); const at = n => s.defs[0].indexOf(n), names = Object.keys(s.world); const want = { throttle: 'GENERAL ENG THROTTLE LEVER POSITION:1', brakeL: 'BRAKE LEFT POSITION', brakeR: 'BRAKE RIGHT POSITION', park: 'BRAKE PARKING POSITION', pedals: 'RUDDER PEDAL POSITION', yoke: 'YOKE X POSITION' };
  check('throttle, pedals, yoke and brakes come from the hardware driven values', Object.entries(want).every(([k, n]) => at(n) === names.indexOf(k)) && s.defs[7][0] === 'STEER INPUT CONTROL', s.defs[7][0]);
  check('and are read every frame', s.req[0].d === 0 && s.req[0].period === 3); }
for (const [title, top] of [[PM, 20], [ML, 26]]) {
    s = sim(); s.title(title); let l = 0; s.run(3, q => { l = Math.min(.5, l+.004); q.world.throttle = l; }); s.run(40); const half = top*(.5-.03)/.97; check(title+': a lever pushed slowly to half drives at half speed', Math.abs(s.mph()-half) < .1, s.mph().toFixed(2)+' mph');
    s.world.throttle = .2; s.run(15); const a = s.world.heading; s.world.pedals = -1; s.run(6); const b = s.world.heading; s.world.pedals = 1; s.run(12); check(title+': pedals steer left and right', b < a-.2 && s.world.heading > b+.2, [(b-a)*57.3, (s.world.heading-b)*57.3].map(x => x.toFixed(0)).join(' and ')+' deg');
    s.world.pedals = 0; s.world.brakeL = s.world.brakeR = .5; s.run(6); check(title+': half pressed toe brakes stop it', s.mph() === 0);
}
console.log(failed ? `${failed} FAILED` : 'all passed'); process.exit(failed ? 1 : 0);
