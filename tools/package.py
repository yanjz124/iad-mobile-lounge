"""Assembles the simulator package in dist/ from build/model, build/tex and build/wasm. Needs numpy and Pillow."""
import io, json, os, shutil, struct, sys, uuid
import numpy as np
from PIL import Image
PKG = 'iad-mobile-lounge'; OUT = f'dist/{PKG}'; FT = .3048; VERSION = open('VERSION').read().strip(); DATE = 134110000000000000     # fixed file date, so builds repeat
VEH = dict(
    PM=dict(dir='IAD_PlaneMate', base='planemate', title='IAD Plane-Mate 663', type='Plane-Mate', side='PM_SIDE', wingspan=16, length=54, height=24, engine='Two diesel engines',
            text='Plane-Mate passenger transfer vehicle as used at Washington Dulles. Screw lift inside two towers and a canopy that seals against the aircraft.'),
    ML=dict(dir='IAD_MobileLounge', base='mobilelounge', title='IAD Mobile Lounge 626', type='Mobile Lounge', side='ML_SIDE', wingspan=16, length=54, height=18, engine='Two 172 hp engines',
            text='Original 1962 Mobile Lounge as used at Washington Dulles. A cab at each end and a scissor lift under the body.'))


def put(path, data):
    p = f'{OUT}/{path}'; os.makedirs(os.path.dirname(p), exist_ok=True)
    if isinstance(data, str): data = data.replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8')
    open(p, 'wb').write(data)


# liveries: texture folder, name, number shown to the simulator, description
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fleet
SKINS = dict(
    PM=[(f'PM_{n}', f'IAD Plane-Mate {n} {c}', n, x) for n, c, x in fleet.PM]+[
        ('PM_BLOSSOM', 'IAD Plane-Mate Cherry Blossom (fictional)', '663', 'Fictional special scheme.'), ('PM_FOLLOW', 'IAD Plane-Mate Airfield Operations (fictional)', '600', 'Fictional yellow scheme with a checkered nose.')],
    ML=[(f'ML_{n}', f'IAD Mobile Lounge {n} {c}', n, x) for n, c, _, x in fleet.ML]+[
        ('ML_1962', 'IAD Mobile Lounge 1962 as delivered', '1962', 'Clean, without a number, after black and white photos. The exact paint colors are an estimate.'), ('ML_BLUE', 'IAD Mobile Lounge Blue Stripe (fictional)', '601', 'Fictional scheme.')])


# ---- textures -------------------------------------------------------------------------------------------------------
def bc(img, fmt):
    b = io.BytesIO(); img.save(b, 'DDS', pixel_format=fmt); return b.getvalue()[128:]


def bc4s(a):
    """One signed channel, values -1..1, to BC4 blocks."""
    h, w = a.shape; v = np.clip(np.round(a*127), -127, 127).reshape(h//4, 4, w//4, 4).swapaxes(1, 2).reshape(-1, 16); hi = v.max(1); lo = v.min(1); same = hi == lo
    pal = np.stack([hi, lo]+[((7-i)*hi+i*lo)/7 for i in range(1, 7)], 1); ix = np.abs(v[:, :, None]-pal[:, None, :]).argmin(2).astype(np.uint64); ix[same] = 0
    bits = np.zeros(len(v), np.uint64)
    for i in range(16): bits |= ix[:, i] << np.uint64(3*i)
    return np.concatenate([hi.astype(np.int8).view(np.uint8)[:, None], lo.astype(np.int8).view(np.uint8)[:, None], bits.view(np.uint8).reshape(-1, 8)[:, :6]], 1)


def dds(src, kind, name):
    im = Image.open(src); alpha = im.mode == 'RGBA'; im = im if alpha else im.convert('RGB'); w, h = im.size; body = []; lin = kind != 'ALBD' and kind != 'EMIS'
    a = np.asarray(im, np.float32)/255; a = a if lin else np.concatenate([a[..., :3]**2.2, a[..., 3:]], 2); mips = 0
    while True:
        H, W = a.shape[:2]; p = a if kind != 'NORM' else a
        q = np.pad(p, ((0, (-H) % 4), (0, (-W) % 4), (0, 0)), mode='edge')
        if kind == 'NORM':
            n = q*2-1; n = n/np.maximum(1e-6, np.linalg.norm(n, axis=2, keepdims=True)); body.append(np.concatenate([bc4s(n[..., 0]), bc4s(n[..., 1])], 1).tobytes())
        else:
            o = q if lin else np.concatenate([q[..., :3]**(1/2.2), q[..., 3:]], 2); o = Image.fromarray(np.round(np.clip(o, 0, 1)*255).astype(np.uint8)); body.append(bc(o, 'DXT5' if alpha else 'DXT1'))
        mips += 1
        if H == 1 and W == 1: break
        if H > 1: a = (a[0::2]+a[1::2])/2
        if W > 1: a = (a[:, 0::2]+a[:, 1::2])/2
    four = b'BC5S' if kind == 'NORM' else b'DXT5' if alpha else b'DXT1'
    head = struct.pack('<4s7I44x', b'DDS ', 124, 0xA1007, h, w, len(body[0]), 0, mips)+struct.pack('<2I4s5I', 32, 4, four, 0, 0, 0, 0, 0)+struct.pack('<5I', 0x401008, 0, 0, 0, 0)
    assert len(head) == 128, len(head)
    flags = dict(ALBD=['FL_BITMAP_COMPRESSION', 'FL_BITMAP_MIPMAP'], EMIS=['FL_BITMAP_COMPRESSION', 'FL_BITMAP_MIPMAP'], COMP=['FL_BITMAP_COMPRESSION', 'FL_BITMAP_MIPMAP', 'FL_BITMAP_NO_GAMMA_CORRECTION'],
                 NORM=['FL_BITMAP_COMPRESSION', 'FL_BITMAP_MIPMAP', 'FL_BITMAP_QUALITY_HIGH', 'FL_BITMAP_TANGENT_DXT5N', 'FL_BITMAP_NO_GAMMA_CORRECTION'])[kind]
    side = dict(Version=2, SourceFileDate=DATE, Flags=flags)
    if alpha: side['HasTransp'] = True
    return head+b''.join(body), json.dumps(side)


# ---- model behaviors ------------------------------------------------------------------------------------------------
def anim(name, wrap=False):
    return f'''		<Component ID="{name}">
			<UseTemplate Name="ASOBO_GT_Anim_Code">
				<ANIM_NAME>{name}</ANIM_NAME>
				<ANIM_LENGTH>100</ANIM_LENGTH>
				<ANIM_CODE>(L:{name}, number)</ANIM_CODE>
				<ANIM_WRAP>{'TRUE' if wrap else 'FALSE'}</ANIM_WRAP>
			</UseTemplate>
		</Component>
'''


def glow(node, code):
    return f'''		<Component ID="{node}" Node="{node}">
			<UseTemplate Name="ASOBO_GT_Material_Emissive_Code">
				<NODE_ID>{node}</NODE_ID>
				<DONT_OVERRIDE_BASE_EMISSIVE>True</DONT_OVERRIDE_BASE_EMISSIVE>
				<EMISSIVE_CODE>{code}</EMISSIVE_CODE>
			</UseTemplate>
		</Component>
'''


BUTTONS = [('Drive direction', '1 (&gt;L:IADML_BTN_DIR, number)', '(L:IADML_DIR, number) 0 &lt;'), ('Raise body', '1 (&gt;L:IADML_BTN_RAISE, number)', '0'), ('Lower body', '1 (&gt;L:IADML_BTN_LOWER, number)', '0'),
           ('Cab end doors', '1 (&gt;L:IADML_BTN_FRONT, number)', '(L:IADML_DOOR_FRONT, number) 0 &gt; (L:IADML_HINT, number) 2 == - abs'), ('Rear doors', '1 (&gt;L:IADML_BTN_REAR, number)', '(L:IADML_DOOR_REAR, number) 0 &gt; (L:IADML_HINT, number) 3 == - abs'),
           ('Canopy (Plane-Mate only)', '1 (&gt;L:IADML_BTN_CANOPY, number)', '(L:IADML_CANOPY, number) 0 &gt;'), ('Headlights', '(&gt;K:LANDING_LIGHTS_TOGGLE)', '(A:LIGHT LANDING, Bool)'), ('Beacon', '(&gt;K:TOGGLE_BEACON_LIGHTS)', '(A:LIGHT BEACON, Bool)'),
           ('Marker lights', '(&gt;K:TOGGLE_NAV_LIGHTS)', '(A:LIGHT NAV, Bool)'), ('Cabin lights', '(&gt;K:TOGGLE_CABIN_LIGHTS)', '(A:LIGHT CABIN, Bool)'), ('Wiper', '1 (&gt;L:IADML_BTN_WIPER, number)', '(L:IADML_WIPER_ON, number)'),
           ('Parking brake', '(&gt;K:PARKING_BRAKES)', '(A:BRAKE PARKING POSITION, Bool) (L:IADML_HINT, number) 1 == - abs')]
LIGHTS = {'LT_HEAD': '(L:IADML_HEAD, number) 20 *', 'LT_TURN_L': '(L:IADML_TURN_L, number) 4 *', 'LT_TURN_R': '(L:IADML_TURN_R, number) 4 *', 'LT_BRAKE': '(L:IADML_BRAKE, number) 3 * (A:LIGHT NAV, Bool) 0.8 * max',
          'LT_MARKER': '(A:LIGHT NAV, Bool) 2 *', 'LT_MARKER_C': '(A:LIGHT NAV, Bool) 2 *', 'LT_FLOOD': '(A:LIGHT NAV, Bool) 2 *', 'LT_BEACON': '(A:LIGHT BEACON, Bool) (E:SIMULATION TIME, second) 1.2 % 0.35 &lt; and 5 *', 'LT_CABIN': '(A:LIGHT CABIN, Bool) 3 *'}


# The lounge is part of the exterior model, which "cabin" type lights do not reach. Its lamps are logo type lights that follow the cabin switch.
CABIN_SYNC = '''		<Component ID="IADML_CABIN_SYNC">
			<UseTemplate Name="ASOBO_GT_Update">
				<FREQUENCY>2</FREQUENCY>
				<UPDATE_CODE>(A:LIGHT CABIN, Bool) (A:LIGHT LOGO, Bool) != if{ 1 (&gt;K:TOGGLE_LOGO_LIGHTS) }</UPDATE_CODE>
			</UseTemplate>
		</Component>
'''


def model_xml(files, body):
    lods = ''.join(f'		<LOD minSize="{m}" ModelFile="{f}"/>\n' for m, f in files)
    return f'''<?xml version="1.0" encoding="utf-8"?>
<ModelInfo guid="{{{uuid.uuid5(uuid.NAMESPACE_URL, PKG+files[0][1])}}}" version="1.1">
	<LODS>
{lods}	</LODS>
	<Behaviors>
		<Include ModelBehaviorFile="Asobo\\Common.xml"/>
		<Include ModelBehaviorFile="Asobo\\Exterior.xml"/>
{body}	</Behaviors>
</ModelInfo>
'''


def write_model(v, info, d):
    b = v['base']; INSIDE = {'IADML_SPEED', 'IADML_LIFTDIAL', 'IADML_STEERWHEEL'}; ext = [a for a in info['anims'] if a not in INSIDE]
    put(f'{d}/model/{b}.xml', model_xml([(12, f'{b}_LOD00.gltf'), (0, f'{b}_LOD01.gltf')], ''.join(anim(a, a == 'IADML_WHEEL') for a in ext)+''.join(glow(n, c) for n, c in LIGHTS.items() if n in info['nodes'])+CABIN_SYNC))
    btn = ''
    for sfx in ('', '_R'):
        for i, (tip, code, on) in enumerate(BUTTONS):
            n = f'BTN_{i}{sfx}'
            if n not in info['nodes']: continue
            btn += f'''		<Component ID="{n}" Node="{n}">
			<UseTemplate Name="ASOBO_GT_Interaction_LeftSingle_Code">
				<NODE_ID>{n}</NODE_ID>
				<LEFT_SINGLE_CODE>{code}</LEFT_SINGLE_CODE>
				<TOOLTIPID>{tip}</TOOLTIPID>
			</UseTemplate>
			<UseTemplate Name="ASOBO_GT_Material_Emissive_Code">
				<NODE_ID>{n}</NODE_ID>
				<DONT_OVERRIDE_BASE_EMISSIVE>True</DONT_OVERRIDE_BASE_EMISSIVE>
				<EMISSIVE_CODE>{on} 8 * 0.4 +</EMISSIVE_CODE>
			</UseTemplate>
		</Component>
'''
    put(f'{d}/model/{b}_interior.xml', model_xml([(0, f'{b}_INT_LOD00.gltf')], ''.join(anim(a) for a in sorted(INSIDE))+btn))
    put(f'{d}/model/model.CFG', f'[model.options]\nwithExterior_showInterior=true\nwithExterior_showInterior_hideFirstLod=false\nwithInterior_forceFirstLod=true\nwithInterior_showExterior=true\n\n[models]\nexterior={b}.xml\ninterior={b}_interior.xml\n')
    for f in ('LOD00', 'LOD01', 'INT_LOD00'):
        for e in ('gltf', 'bin'): put(f'{d}/model/{b}_{f}.{e}', open(f'build/model/{b}_{f}.{e}', 'rb').read())


# ---- configuration --------------------------------------------------------------------------------------------------
HEAD = '[VERSION]\nmajor = 1\nminor = 0\n\n'


def fltsim(n, v, title, num, text, tex):
    return f'''
[FLTSIM.{n}]
Title = "{title}"
Model = ""
Panel = ""
Sound = ""
Texture = "{tex}"
KB_Checklists = ""
KB_Reference = ""
description = "{text}"
wip_indicator = 0
ui_manufacturer = "Washington Dulles"
ui_type = "{v['type']}"
ui_variation = "{title}"
ui_typerole = "Ground vehicle"
ui_createdby = "IAD Mobile Lounge"
ui_thumbnailfile = ""
ui_certified_ceiling = 0
ui_max_range = 0
ui_autonomy = 0
ui_fuel_burn_rate = 0
atc_id = "{num}"
atc_id_enable = 0
icao_airline = ""
atc_airline = ""
atc_flight_number = ""
atc_heavy = 0
isAirTraffic = 0
isUserSelectable = 1
isFlyable = 1
canBeUsedByAITraffic = 0
'''


def write_cfg(key, v, i, d):
    h = i['cg']/FT; tr = i['track']/FT; f = lambda x: f'{x:.4f}'; empty, gross = i['empty'], i['gross']; sl = empty/32.174/12; W, L, H = v['wingspan'], v['length'], v['height']-3; comp = .3
    put(f'{d}/aircraft.cfg', HEAD+f'''[GENERAL]
atc_type = "LOUNGE"
atc_model = "{v['type']}"
Category = "airplane"
performance = "{v['text']}"
editable = 1
wip_indicator = 1
icao_type_designator = "ZZZZ"
icao_manufacturer = "Chrysler / Budd"
icao_model = "{v['type']}"
icao_engine_type = "Jet"
icao_engine_count = 1
icao_WTC = "M"
icao_generic = 0
pilot = ""
copilot = ""
instructor = ""

[SERVICES]
FUELTRUCK = 0
BAGGAGE_LOADER = 0
CATERING_TRUCK = 0
BOARDING_RAMP = 0
GROUND_POWER_UNIT = 0
PUSHBACK = 0
SMALL_PUSHBACK = 0
MARSHALLER = 0
JETWAY = 0

[EFFECTS]

[LOADING]
tips0 = "Throttle drives, rudder, yoke or tiller steers. For reverse, pull the throttle below idle or press the Spoilers key."
tips1 = "Flaps down raises the body, flaps up lowers it, and the gear lever works the rear doors. Stop first."

'''+fltsim(0, v, v['title'], '663' if key == 'PM' else '626', v['text'], '')+''.join(fltsim(n, v, t, num, x, k) for n, (k, t, num, x) in enumerate(SKINS[key], 1)))
    # every contact point casters: direction and speed come from the drive module, the wheels only carry the weight
    pts = ''.join(f"point.{n} = 1, {f(y/FT)}, {f(sd*tr)}, {f(-h-comp)}, 3000, {1 if sd < 0 else 2}, {f(i['tire']/FT)}, 180, {comp}, 1.5, 0.9, 0, 0, {2 if sd < 0 else 3}, 0, 0, 2\n" for n, (y, sd) in enumerate(((i['axle_f'], -1), (i['axle_f'], 1), (i['axle_r'], -1), (i['axle_r'], 1))))
    put(f'{d}/flight_model.cfg', HEAD+f'''[WEIGHT_AND_BALANCE]
max_gross_weight = {gross}
empty_weight = {empty}
reference_datum_position = 0, 0, 0
empty_weight_CG_position = 0, 0, 0
CG_forward_limit = 0.1
CG_aft_limit = 0.9
empty_weight_pitch_MOI = {sl*(L*L+H*H):.0f}
empty_weight_roll_MOI = {sl*(W*W+H*H):.0f}
empty_weight_yaw_MOI = {sl*(L*L+W*W):.0f}
empty_weight_coupled_MOI = 0
activate_mach_limit_based_on_cg = 0
activate_cg_limit_based_on_mach = 0
max_number_of_stations = 3
station_load.0 = 170, {f(i['eye'][1]/FT)}, 0, 2, TT:MENU.PAYLOAD.PILOT, 1
station_load.1 = 0, 0, 0, 2, Passengers, 2

[CONTACT_POINTS]
static_pitch = 0
static_cg_height = {f(h)}
gear_system_type = 0
gear_locked_on_ground = 1
gear_locked_above_speed = -1
emergency_extension_type = 0
max_castering_angle = 3.141593
min_castering_angle = 0.01
max_speed_full_steering = 50
max_speed_decreasing_steering = 100
min_available_steering_angle_pct = 1
max_speed_full_steering_castering = 50
max_speed_decreasing_steering_castering = 100
allow_stopped_steering = 1
tailwheel_lock = 0
max_number_of_points = 4
{pts}
[FUEL]
fuel_type = 2
LeftMain = 0, 0, 0, 60, 0
number_of_tank_selectors = 1
electric_pump = 0
engine_driven_pump = 1
manual_transfer_pump = 0
manual_pump = 0
anemometer_pump = 0

[AIRPLANE_GEOMETRY]
wing_area = 10
wing_span = {W}
wing_root_chord = 5
wing_camber = 0
wing_thickness_ratio = 0.1
wing_dihedral = 0
wing_incidence = 0
wing_twist = 0
oswald_efficiency_factor = 0.7
wing_winglets_flag = 0
wing_sweep = 0
wing_pos_apex_lon = 2.5
wing_pos_apex_vert = 0
htail_area = 1
htail_span = 1
htail_pos_lon = -20
htail_pos_vert = 0
htail_incidence = 0
htail_sweep = 0
htail_thickness_ratio = 0.1
vtail_area = 1
vtail_span = 1
vtail_sweep = 0
vtail_pos_lon = -20
vtail_pos_vert = 0
vtail_thickness_ratio = 0.1
fuselage_length = {L}
fuselage_diameter = 14
fuselage_center_pos = 0, 0, 6
elevator_area = 1
aileron_area = 1
rudder_area = 1
elevator_up_limit = 10
elevator_down_limit = 10
aileron_up_limit = 10
aileron_down_limit = 10
rudder_limit = 35
rudder_trim_limit = 0
elevator_trim_limit = 0
spoiler_limit = 0
spoilerons_available = 0
auto_spoiler_available = 0
positive_g_limit_flaps_up = 10
positive_g_limit_flaps_down = 10
negative_g_limit_flaps_up = -10
negative_g_limit_flaps_down = -10
load_safety_factor = 2
fly_by_wire = 0
spoiler_extension_time = 1
aileron_to_spoileron_gain = 0
min_ailerons_for_spoilerons = 0
min_flaps_for_spoilerons = 0
elevator_elasticity_table = 0:1
aileron_elasticity_table = 0:1
rudder_elasticity_table = 0:1
elevator_trim_elasticity_table = 0:1

[AERODYNAMICS]
lift_coef_pitch_rate = 0
lift_coef_daoa = 0
lift_coef_delta_elevator = 0
lift_coef_horizontal_incidence = 0
lift_coef_flaps = 0
lift_coef_spoilers = 0
drag_coef_zero_lift = 0.05
drag_coef_flaps = 0
drag_coef_gear = 0
drag_coef_spoilers = 0
side_force_slip_angle = 0
side_force_roll_rate = 0
side_force_yaw_rate = 0
side_force_delta_rudder = 0
pitch_moment_horizontal_incidence = 0
pitch_moment_delta_elevator = 0
pitch_moment_delta_trim = 0
pitch_moment_pitch_damping = -50
pitch_moment_aoa_0 = 0
pitch_moment_daoa = 0
roll_moment_slip_angle = 0
roll_moment_roll_damping = -0.5
roll_moment_yaw_rate = 0
roll_moment_delta_aileron = 0
roll_moment_delta_rudder = 0
yaw_moment_slip_angle = 0
yaw_moment_yaw_damping = -0.5
yaw_moment_delta_aileron = 0
yaw_moment_delta_rudder = 0
elevator_lift_coef = 0
rudder_lift_coef = 0
fuselage_lateral_cx = 0.1
lift_coef_aoa_table = -3.15:0, -0.2:-0.01, 0:0, 0.2:0.01, 3.15:0
lift_coef_ground_effect_mach_table = 0.05:1
lift_coef_mach_table = 0:1
drag_coef_zero_lift_mach_tab = 0:0
elevator_scaling_table = 0:1
aileron_scaling_table = 0:1
rudder_scaling_table = 0:1
aileron_load_factor_effectiveness_table = 0:1
compute_aero_center = 0
aero_center_lift = 0
lift_coef_at_drag_zero = 0
lift_coef_at_drag_zero_flaps = 0
pitch_moment_flaps = 0
pitch_moment_gear = 0
pitch_moment_spoilers = 0
pitch_moment_delta_elevator_propwash = 0
pitch_moment_pitch_propwash = 0
roll_moment_spoilers = 0
roll_moment_delta_aileron_trim_scalar = 0
yaw_moment_roll = 0
yaw_moment_yaw_propwash = 0
yaw_moment_delta_rudder_propwash = 0
yaw_moment_delta_rudder_trim_scalar = 0
lift_coef_delta_elevator_mach_table = 0:0
lift_coef_daoa_mach_table = 0:0
lift_coef_pitch_rate_mach_table = 0:0
lift_coef_horizontal_incidence_mach_table = 0:0
side_force_slip_angle_mach_table = 0:0
side_force_delta_rudder_mach_table = 0:0
side_force_yaw_rate_mach_table = 0:0
side_force_roll_rate_mach_table = 0:0
pitch_moment_aoa_table = 0:0
pitch_moment_delta_elevator_aoa_table = 0:0
pitch_moment_horizontal_incidence_aoa_table = 0:0
pitch_moment_daoa_aoa_table = 0:0
pitch_moment_pitch_alpha_table = 0:0
pitch_moment_delta_elevator_mach_table = 0:0
pitch_moment_daoa_mach_table = 0:0
pitch_moment_pitch_rate_mach_table = 0:0
pitch_moment_horizontal_incidence_mach_table = 0:0
pitch_moment_aoa_0_mach_table = 0:0
roll_moment_aoa_table = 0:0
roll_moment_slip_angle_aoa_table = 0:0
roll_moment_roll_rate_aoa_table = 0:0
roll_moment_delta_aileron_aoa_table = 0:0

[REFERENCE SPEEDS]
flaps_up_stall_speed = 300
full_flaps_stall_speed = 300
cruise_speed = 20
max_indicated_speed = 200
max_flaps_extended = 200
max_gear_extended = 200
max_mach = 0.5
airspeed_indicator_max = 100
rotation_speed_min = 0
takeoff_speed = 100
climb_speed = 100
approach_speed = 100
best_glide = 100
cruise_alt = 500
spawn_cruise_altitude = 500
spawn_descent_altitude = 500

[FLIGHT_TUNING]
cruise_lift_scalar = 1
parasite_drag_scalar = 1
induced_drag_scalar = 1
elevator_effectiveness = 1
aileron_effectiveness = 1
rudder_effectiveness = 1
pitch_stability = 1
roll_stability = 1
yaw_stability = 1
hi_alpha_on_roll = 0
hi_alpha_on_yaw = 0
p_factor_on_yaw = 0
torque_on_roll = 0
gyro_precession_on_yaw = 0
gyro_precession_on_pitch = 0
modern_fm_only = 1
elevator_trim_effectiveness = 0
aileron_trim_effectiveness = 0
rudder_trim_effectiveness = 0
''')
    put(f'{d}/engines.cfg', HEAD+'''; The engine only supplies a throttle lever. It makes no thrust: the drive module moves the vehicle.
[GENERALENGINEDATA]
engine_type = 1
Engine.0 = 0, 0, 0
ThrustAnglesPitchHeading.0 = 0, 0
fuel_flow_scalar = 0.001
min_throttle_limit = -0.25
master_ignition_switch = 0
starter_type = 1
max_contrail_temperature = -200

[DISABLED_CONTROLS]
disableMixtureControls = 1
disablePropellerControls = 1
disableFuelValveControls = 0
disableParkingBrakeControls = 0

; Every turbine table has to be present: the simulator reads them as soon as the vehicle is selected.
[TURBINEENGINEDATA]
use_commanded_ne_table = 0
use_corrected_n2_from_ff_table = 0
use_n2_to_n1_table = 0
use_old_fuelflow_simvar = 0
use_gross_thrust_on_fuelflow = 0
fuel_flow_gain = 0.002
inlet_area = 0.1
rated_N2_rpm = 29920
static_thrust = 1
low_idle_n1 = 20
low_idle_n2 = 60
high_idle_n1 = 20
high_n1 = 100
high_n2 = 100
afterburner_available = 0
afterburner_throttle_threshold = 0
AfterBurnThrustSpecificFuelConsumption = 0
reverser_available = 1
reverser_mach_controlled = 0
reverser_allowed_in_flight = 0
ThrustSpecificFuelConsumption = 0.1
n1_and_mach_on_thrust_table = 0:0:0.5:0.9, 0:0:0:0, 20:0.05:0.05:0.05, 60:0.4:0.4:0.4, 100:1:1:1, 110:1:1:1
corrected_airflow_table = 0:0:0.5:0.9, 0:0:0:0, 20:5:5:5, 60:20:20:20, 100:40:40:40, 110:42:42:42
n2_and_mach_to_epr_table = 0:0:0.5:0.9, 0:0:0:0, 60:0.8:0.8:0.8, 100:1:1:1, 110:1:1:1
mach_0_corrected_commanded_ne_table = 0:1:1.5:2:3:5, 0:60:60:60:60:60, 0.5:80:80:80:80:80, 1:100:100:100:100:100
mach_hi_corrected_commanded_ne_table = 0:1:1.5:2:3:5, 0:60:60:60:60:60, 0.5:80:80:80:80:80, 1:100:100:100:100:100
corrected_n2_from_ff_table = 0:0, 0.03:60, 0.4:85, 1:100, 1.5:105
n2_to_n1_table = 0:0:0.9, 0:0:0, 60:20:20, 80:55:55, 100:100:100, 110:110:110
epr_max = 1.4
epr_tc = 14
epr_tuning_constant = 1
oil_temp_cooling_constant = 0.2
oil_temp_heating_constant = 700
oil_temp_tc = 0.05
oil_temp_tuning_constant = 1
oil_temp_factor_from_rpm = 0:0.8, 1000:0.8, 4000:1
oil_press_max = 11376
oil_press_tc = 0.8
oil_press_tuning_constant = 1
itt_peak_temperature = 2000
itt_tc = 1
itt_tuning_constant = 1
itt_maxcorrection = 50
egt_peak_temperature = 2000
egt_tc = 2
egt_tuning_constant = 1
fuel_press_max = 2376
fuel_press_tc = 2
fuel_press_tuning_constant = 1
variable_inlet = 0
primary_nozzle_available = 0
jet_density_on_ff_table = 0.0005:0.25, 0.0012:0.6, 0.0024:1
starter_n1_max_pct = 12
starter_n1_rate = 12
ignition_auto_type = ""
min_condition_lever_for_combustion = 0.01
min_n1_for_combustion = 5
min_n2_for_combustion = 18
min_n1_for_starter_cutoff = 200
min_n2_for_starter_cutoff = 50
min_n2_for_apu_bleed_air_cutoff = 200
n1_normal_tc = 0.5
n1_start_max_rate = 2
n1_start_combustion_max_rate = 4
idle_fuel_flow = 10
idle_high_fuel_flow = 10
min_n2_for_fuel_flow = 18
high_fuel_flow = 40
mach_influence_on_n1 = 10
fuel_flow_max = 50
fuel_flow_min_itt_factor = 0.7
fuel_flow_max_itt_factor = 1.9
n1_cooling_factor = 0.01
fuel_flow_controller_p = 1
fuel_flow_controller_i = 0
fuel_flow_controller_d = 0
fuel_flow_controller_iboundary = 1
fuel_flow_controller_dboundary = 1
max_torque_protection = 0
max_n1_protection = 0
max_n2_protection = 0
max_egt_protection = 0
n2_from_bleed_air_psi_table = 0:0, 20:30
bleed_air_on_n2_tc = 1
n1_to_oil_pressure_table = 0:0, 0.2:0.85, 1:1

[JET_ENGINE]
thrust_scalar = 1
''')
    heads = [n for n in i['nodes'] if n.startswith('LGT_HEAD')]; bea = [n for n in i['nodes'] if n.startswith('LGT_BEACON')]; cab = [n for n in i['nodes'] if n.startswith('LGT_CABIN')]
    half, z1 = i['half'], (4.91 if key == 'ML' else 3.91)-i['cg']   # cabin lamps have fixed positions along the ceiling
    defs = [(5, f'0,0,0#LocalRotation:0,0,0#EffectFile:IADML_Headlight#Node:{n}') for n in heads]+[(1, f'0,0,0#LocalRotation:0,0,0#EffectFile:IADML_Beacon#Node:{n}') for n in bea]+[(9, f'{half*f/FT:.3f},0,{z1/FT:.3f}#LocalRotation:0,0,0#EffectFile:IADML_Cabin') for f in (.75, .45, .15, -.15, -.45, -.75)]
    put(f'{d}/systems.cfg', HEAD+'[LIGHTS]\n'+''.join(f'lightdef.{n} = Type:{t}#Index:0#LocalPosition:{e}#PotentiometerIndex:1\n' for n, (t, e) in enumerate(defs))+'''
[BRAKES]
parking_brake = 1
toe_brakes_scale = 1
auto_brakes = 0
hydraulic_system_scalar = 0
differential_braking_scale = 0

[ELECTRICAL]
bus.1 = Name:Main_Bus
battery.1 = Connections:bus.1#Capacity:5000#Voltage:curve.1#Name:Main_Battery
curve.1 = 0:24, 0.5:25, 1:25.5
circuit.1 = Type:CIRCUIT_GENERAL_PANEL:1#Connections:bus.1#Power:1, 2, 18#Name:Panel
circuit.2 = Type:CIRCUIT_LIGHT_LANDING:1#Connections:bus.1#Power:4, 8, 18#Name:Headlights
circuit.3 = Type:CIRCUIT_LIGHT_BEACON:1#Connections:bus.1#Power:2, 4, 18#Name:Beacon
circuit.4 = Type:CIRCUIT_LIGHT_NAV:1#Connections:bus.1#Power:2, 4, 18#Name:Markers
circuit.5 = Type:CIRCUIT_LIGHT_CABIN:1#Connections:bus.1#Power:3, 5, 18#Name:Cabin
circuit.7 = Type:CIRCUIT_LIGHT_LOGO#Connections:bus.1#Power:3, 5, 18#Name:Cabin_Lamps
circuit.6 = Type:CIRCUIT_LIGHT_TAXI:1#Connections:bus.1#Power:4, 8, 18#Name:Headlights_Low

[HYDRAULIC_SYSTEM]
normal_pressure = 0

[STALL_WARNING]
type = 0
stick_shaker = 0

[RADIOS]
Audio.1 = 1
Com.1 = 1, 1
Transponder.1 = 1

[AUTOPILOT]
autopilot_available = 0
flight_director_available = 0
''')
    put(f'{d}/panel/panel.cfg', '// The console is modeled in 3D, so there are no gauges here.\n')
    put(f'{d}/ai.cfg', HEAD); put(f'{d}/cockpit.cfg', HEAD); put(f'{d}/gameplay.cfg', HEAD+'[KEYBOARD_RESPONSE]\nelevator = 100, 180\naileron = 200, 1000\nrudder = 200, 1000\n')
    write_cameras(key, i, d); write_states(d)


def write_cameras(key, i, d):
    eye = (i['eye'][1]/FT, 0, (i['eye'][2]-i['cg'])/FT); half = i['half']
    base = dict(Description='""', MomentumEffect=1, SnapPbhAdjust='"Swivel"', SnapPbhReturn=0, PanPbhAdjust='"Swivel"', PanPbhReturn=0, Track='"None"', ShowAxis='"NO"', AllowZoom=1, SmoothZoomTime=2, ZoomPanScalar=1, ShowWeather=1, XyzAdjust=1, ShowLensFlare=0,
                PitchPanRate=20, HeadingPanRate=60, NodesToHide='""', ClipMode='"Normal"', BoundingBoxRadius=.1, TargetCategory='"None"', CycleHidden=0, CycleHideRadius=0, ShowPanel=0, InstancedBased=0, NoSortTitle=0, Transition=0, PanAcceleratorTime=0, XYZRate=.25, XYZAcceleratorTime=0)
    cams = [('Driver', 'Virtual Cockpit', 'Cockpit', 'Pilot', 'DefaultPilot', .35, (0, 0, 0), (17, 0, 0), 'TT:GAME.PANEL_CAMERA_PILOT_VFR')]
    if key == 'ML': cams.append(('Rear cab driver', 'Virtual Cockpit', 'Cockpit', 'Pilot', 'CoPilot', .35, (0, 0, -2*i['eye'][1]), (17, 0, 180), 'TT:GAME.PANEL_CAMERA_PILOT_COPILOT'))
    cams += [('Controls', 'Virtual Cockpit', 'Cockpit', 'QuickView', 'QuickView1', .5, (0, 0, .12), (40, 0, 28), 'Controls'), ('Left mirror', 'Virtual Cockpit', 'Cockpit', 'QuickView', 'QuickView4', .5, (0, 0, 0), (8, 0, -65), 'TT:GAME.PANEL_CAMERA_QUICKVIEWS_L1'), ('Right mirror', 'Virtual Cockpit', 'Cockpit', 'QuickView', 'QuickView2', .5, (0, 0, 0), (8, 0, 65), 'TT:GAME.PANEL_CAMERA_QUICKVIEWS_R1'),
             ('Lounge', 'Virtual Cockpit', 'Cockpit', 'QuickView', 'QuickView3', .35, (.6, .15, -i['eye'][1]-half+2.6), (6, 0, 0), 'TT:GAME.PANEL_CAMERA_QUICKVIEWS_UP'),
             ('Lift and chassis', 'Center', 'FixedOnPlane', 'FixedOnPlaneExtern', 'None', .5, (7, .8, 7), (0, 0, -135), 'TT:GAME.PANEL_CAMERA_FIXEDONPLANE_01'), ('Rear doors', 'Center', 'FixedOnPlane', 'FixedOnPlaneExtern', 'None', .5, (-5, 2.5, -half-7), (4, 0, 35), 'TT:GAME.PANEL_CAMERA_FIXEDONPLANE_02'),
             ('DEFAULT_CHASE', 'Center', 'Aircraft', 'None', 'None', .5, (0, 6, -24), (6, 0, 0), '')]
    o = HEAD+f'[VIEWS]\neyepoint = {eye[0]:.4f}, 0, {eye[2]:.4f} ; (feet) longitudinal, lateral, vertical\nexternal_camera_distance = 80\n'
    for n, (title, org, cat, sub, item, zoom, xyz, pbh, ui) in enumerate(cams):
        c = dict(Title=f'"{title}"', Guid='"{'+str(uuid.uuid5(uuid.NAMESPACE_URL, PKG+key+title)).upper()+'}"', Origin=f'"{org}"', InitialZoom=zoom, Category=f'"{cat}"', SubCategory=f'"{sub}"', SubCategoryItem=f'"{item}"', InitialXyz=', '.join(f'{x:.3f}' for x in xyz), InitialPbh=', '.join(map(str, (-pbh[0],)+pbh[1:])), UITitle=f'"{ui}"')
        o += f'\n[CAMERADEFINITION.{n}]\n'+''.join(f'{a} = {b}\n' for a, b in (base | c).items())
    put(f'{d}/cameras.cfg', o)


def write_states(d):
    def flt(park, lights, ground=True):
        b = lambda x: 'True' if x else 'False'
        return f'''[SimVars.0]
PVelBodyAxis=0
BVelBodyAxis=0
HVelBodyAxis=0
XVelBodyAxis=0
YVelBodyAxis=0
ZVelBodyAxis=0
SimOnGround={b(ground)}

[Engine Parameters.1.0]
ThrottleLeverPct=0
PropellerLeverPct=0
MixtureLeverPct=0
Pct Engine RPM=0
GeneratorSwitch=False
FuelValveOpen=False

[Systems.0]
BatterySwitch=True
Autobrakes=0

[Electrical.0]
battery.1=True

[Gauges.0]
KollsmanSetting=29.92

[Switches.0]
BeaconLights={b(lights)}
LandingLights={b(lights)}
NavLights={b(lights)}
CabinLights=True
LogoLights=True
TaxiLights=False
StrobeLights=False

[Controls.0]
SpoilersHandle=0
FlapsHandle=0
GearsHandle=0.01
Gear1=100
Gear2=100
Gear3=100
YokeY=50
YokeX=50
Rudder=50
LeftBrake=0
RightBrake=0
ParkingBrake={100 if park else 0}
'''
    for n in ('apron', 'hangar'): put(f'{d}/{n}.FLT', flt(True, False))
    for n in ('taxi', 'runway', 'climb', 'cruise', 'approach', 'final'): put(f'{d}/{n}.FLT', flt(False, True))


def fx(kind, rng, size, power, color, spot=None, inside=False):
    r = ', '.join
    spot = spot or (0, 0); cone = f'SpotInner={spot[0]}\nSpotOuter={spot[1]}\n'
    zero = ''.join(f'{a} {b}=0.0, 0.0\n' for b in ('Emitter Velocity', 'Particle Velocity', 'Rotation', 'Offset') for a in 'XYZ')
    return f'''[Library Effect]
Lifetime=5
Version=2.0
Radius=-1
Priority=0

[Properties]
Spot=1
Tower=1
Map=1

[Emitter.0]
Lifetime=1.0, 1.0
Delay=0.0, 0.0
Bounce=0.0
Light=1
No Interpolate=1
Rate=1.0, 1.0
Drag=0.0, 0.0
{zero}
[Particle.0]
Lifetime=0.0, 0.0
Type=19
X Scale=0.75, 0.75
Y Scale=0.75, 0.75
Z Scale=0.0, 0.0
X Scale Rate=0.0, 0.0
Y Scale Rate=0.0, 0.0
Z Scale Rate=0.0, 0.0
Rotation=0.0, 0.0
Drag=0.0, 0.0
Color Rate=0.0, 0.0
Fade In=0.0, 0.0
Fade Out=0.0, 0.0
Static=1
Face=1, 1, 1

[ParticleAttributes.0]
Blend Mode=2
Bounce=0.0
Color Start={color}
Color End={color}
Jitter Distance=0.0
Jitter Time=0.0
uv1=0.0, 0.0
uv2=1.0, 1.0

[LightAttributes.0]
Type={kind}
Size={size}
Range={rng}
Intensity={power}
Softness=0.0
{cone}Volumetric={int(kind == 'spot')}
ScatDir=0.0
{'' if inside else 'ChannelInterior=0'+chr(10)}'''


# ---- package --------------------------------------------------------------------------------------------------------
def thumb(src, size):
    im = Image.open(src).convert('RGB'); w, h = im.size; r = size[0]/size[1]
    if w/h > r: nw = int(h*r); im = im.crop(((w-nw)//2, 0, (w+nw)//2, h))
    else: nh = int(w/r); top = int((h-nh)*.35); im = im.crop((0, top, w, top+nh))
    b = io.BytesIO(); im.resize(size, Image.LANCZOS).save(b, 'JPEG', quality=92); return b.getvalue()


# ---- sound ----------------------------------------------------------------------------------------------------------
def write_sound(key, d):
    """sound.xml with plain wave files (WwiseData false). Every sound follows a variable of the drive module, so nothing plays for other aircraft."""
    v = key.lower(); used = set(); rows = []; n = {'Outside': 0, 'Inside': 0}
    slots = {'Outside': [f'custom_{b}_{k:02d}' for b in ('sound', 'ground_sound') for k in range(1, 13)], 'Inside': [f'custom_{b}_{k:02d}' for b in ('instrument_sound', 'misc_sound') for k in range(1, 13)]}

    def curve(tag, var, pts): return f'      <{tag} LocalVar="{var}">\n'+''.join(f'        <Point SimValue="{a}" Output="{b:g}"/>\n' for a, b in pts)+f'      </{tag}>\n'

    def add(file, var, loop, node, out=None, ins=None, vol=None, pitch=None, low=.5, fade=.15, far=12, infile=None):
        # out and ins are volumes in percent; vol is (variable, points) scaled by them
        for view, level in (('Outside', out), ('Inside', ins)):
            if level is None: continue
            f = (infile or file) if view == 'Inside' else file; used.add(f); slot = slots[view][n[view]]; n[view] += 1; vv, pts = vol or ('IADML_ACTIVE', [(0, 1), (1, 1)])
            a = f'FadeOutType="1" FadeOutTime="{fade}"' if loop else 'BreakOnStop="true"'          # a one-shot plays to its end although its trigger is only a pulse
            rows.append(f'    <Sound WwiseData="false" WwiseEvent="{slot}" FileName="iadml_{f}" ViewPoint="{view}" Continuous="{str(loop).lower()}" {a} NodeName="{node}"'+(f' FullScaleDistance="{far}"' if view == 'Outside' else '')+f' LocalVar="{var}">\n      <Range LowerBound="{low}"/>\n'
                        + (curve('PitchCurve', *pitch) if pitch else '')+curve('VolumeCurve', vv, [(x, y*level) for x, y in pts])+'    </Sound>\n')

    rpm = lambda base: ('IADML_S_RPM', [(300, round(300/base, 3)), (1500, round(1500/base, 3))])
    add(f'{v}_engine_idle', 'IADML_ENGINE', True, 'CHASSIS', 80, 55, ('IADML_S_RPM', [(0, 0), (500, 1), (900, .9), (1100, .5), (1300, .3)]), rpm(750), fade=.4, far=15, infile=f'{v}_engine_idle_in')
    add(f'{v}_engine_run', 'IADML_ENGINE', True, 'CHASSIS', 100, 65, ('IADML_S_LOAD', [(0, 0), (12, 0), (45, .6), (100, 1)]), rpm(1120), fade=.4, far=15, infile=f'{v}_engine_run_in')
    add('generator', 'IADML_ENGINE', True, 'CHASSIS', 35, 38, ('IADML_S_LIFT', [(0, .7), (1, 1)]), ('IADML_S_LIFT', [(0, 1), (1, .96)]), fade=.8, infile='generator_in')      # sags under load, as heard while docking
    add('engine_start', 'IADML_S_START', False, 'CHASSIS', 80, 50, far=15); add('engine_stop', 'IADML_S_STOP', False, 'CHASSIS', 70, 45, far=15)
    add('road', 'IADML_SPEED', True, 'CHASSIS', 60, 45, ('IADML_SPEED', [(0, 0), (10, .2), (45, .7), (100, 1)]), ('IADML_SPEED', [(0, .6), (100, 1.35)]), low=1, fade=.3)
    add('air_brake', 'IADML_S_AIR', False, 'CHASSIS', 70, 40); add(f'{v}_lift', 'IADML_S_LIFT', True, 'BODY', 75, 45, fade=.25); add('lift_stop', 'IADML_S_LIFTSTOP', False, 'CHASSIS', 65, 45)
    add('door_move', 'IADML_S_DOOR', True, 'BODY', 50, 40); add('door_thud', 'IADML_S_THUD', False, 'BODY', 60, 50)
    if key == 'PM': add('canopy_move', 'IADML_S_CANOPY', True, 'CANOPY_TIP', 65, 40)
    if key == 'PM': add('backup', 'IADML_S_BEEP', True, 'BODY', 70, 20, fade=.02, far=18)
    add('lift_chime', 'IADML_S_CHIME', True, 'BODY', 45, 45, fade=.3); add('blinker', 'IADML_S_TICK', True, 'CKPT', None, 35, fade=.02)
    add('click', 'IADML_S_CLICK', False, 'CKPT', None, 60); add('wiper', 'IADML_WIPER_ON', True, 'CKPT', None, 35, fade=.2)
    put(f'{d}/sound/sound.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<SoundInfo Version="1.0">\n  <SimVarSounds>\n'+''.join(rows)+'  </SimVarSounds>\n</SoundInfo>\n')
    for f in sorted(used): put(f'{d}/sound/iadml_{f}.wav', open(f'build/snd/iadml_{f}.wav', 'rb').read())


def main():
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    cache = {}
    for key, v in VEH.items():
        d = f"SimObjects/Airplanes/{v['dir']}"; i = json.load(open(f"build/model/{v['base']}_nodes.json")); write_model(v, i, d); write_cfg(key, v, i, d); write_sound(key, d)
        used = set()
        for f in ('LOD00', 'LOD01', 'INT_LOD00'): used |= {x['uri'].split('\\')[-1] for x in json.load(open(f"build/model/{v['base']}_{f}.gltf"))['images']}
        for t in sorted(used):
            src = t.replace('.PNG.DDS', ''); kind = src.rsplit('_', 1)[1]
            if t not in cache: cache[t] = dds(f'build/tex/{src}.png', kind, src)
            put(f'{d}/texture/{t}', cache[t][0]); put(f'{d}/texture/{t}.json', cache[t][1])
        for k, *_ in SKINS[key]:
            put(f'{d}/texture.{k}/texture.CFG', '[fltsim]\nfallback.1=..\\texture\n')
            for p in sorted(os.listdir(f'build/tex/liveries/{k}')):
                if p.startswith('ML_SIDE' if key == 'PM' else 'PM_SIDE'): continue
                data, side = dds(f'build/tex/liveries/{k}/{p}', p[:-4].rsplit('_', 1)[1], p[:-4]); t = p[:-4].upper()+'.PNG.DDS'; put(f'{d}/texture.{k}/{t}', data); put(f'{d}/texture.{k}/{t}.json', side)
            sk = f'art/heroes/{k}.jpg'; put(f'{d}/texture.{k}/thumbnail.JPG', thumb(sk, (412, 170))); put(f'{d}/texture.{k}/thumbnail_small.JPG', thumb(sk, (177, 111)))
        shot = f'art/heroes/{key}.jpg'; put(f'{d}/texture/thumbnail.JPG', thumb(shot, (412, 170))); put(f'{d}/texture/thumbnail_small.JPG', thumb(shot, (177, 111)))
    put('effects/IADML_Headlight.fx', fx('spot', 120, .1, 300, '255, 244, 224, 255', (12, 38))); put('effects/IADML_Beacon.fx', fx('omni', 12, .1, 1, '255, 140, 20, 255')); put('effects/IADML_Cabin.fx', fx('omni', 4.2, .3, 3, '255, 240, 215, 255', inside=True))
    put('modules/iad_mobile_lounge.wasm', open('build/wasm/iad_mobile_lounge.wasm', 'rb').read()); put(f'ContentInfo/{PKG}/Thumbnail.jpg', thumb('art/heroes/PM.jpg', (412, 170)))
    if os.path.exists('docs/GUIDE.md'): put('Documentation/GUIDE.md', open('docs/GUIDE.md', encoding='utf8').read())
    files = sorted(os.path.relpath(os.path.join(r, f), OUT).replace('\\', '/') for r, _, fs in os.walk(OUT) for f in fs); size = 0; content = []
    for f in files: n = os.path.getsize(f'{OUT}/{f}'); size += n; content.append(dict(path=f, size=n, date=DATE))
    put('layout.json', json.dumps(dict(content=content), indent=2))
    put('manifest.json', json.dumps(dict(dependencies=[], content_type='AIRCRAFT', title='IAD Mobile Lounges', manufacturer='', creator='IAD Mobile Lounge', package_version=VERSION, minimum_game_version='1.37.19', release_notes=dict(neutral=dict(LastUpdate='', OlderHistory='')), total_package_size=f'{size:020d}'), indent=2))
    print(len(files), 'files', round(size/1e6, 1), 'MB')


main()
