"""Puts the X-Plane 12 version together in dist/xplane: one aircraft folder for each vehicle."""
import os, sys, json, shutil, io
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
VERSION = open('VERSION').read().strip(); OUT = 'dist/xplane'; FT = 1/.3048
NAMES = dict(PM=('IAD Plane-Mate', 'Dulles Plane-Mate 663 OR', 'PMATE'), ML=('IAD Mobile Lounge', 'Dulles Mobile Lounge 626 G', 'MLNGE'))
SND = 'engine_start engine_stop generator generator_in road air_brake lift_stop door_move door_thud lift_chime blinker click wiper'.split()


def acf(which, d):
    P = {}; full, desc, code = NAMES[which]
    def s(k, v): P[k] = f'{v:.9f}' if isinstance(v, float) else str(v)
    def arr(k, n, v=()): s(f'{k}/count', n); [s(f'{k}/{i}', x) for i, x in enumerate(v)]
    a = lambda k, v: s('acf/_'+k, v)
    for k, v in dict(name=full, descrip=desc, ICAO=code, author='IAD Mobile Lounges', studio='IAD Mobile Lounges', callsign='Lounge', tailnum='663' if which == 'PM' else '626', notes='Drives on the ground only. See the guide.', version=VERSION, file_writer_version=123300).items(): a(k, v)
    a('is_glossy', 1); a('is_experimental', 1); a('is_general_aviation', 1); a('has_com_radios', 1); a('m_empty', float(d['empty'])); a('m_max', float(d['gross'])); a('m_fuel_max_tot', 600.); arr('acf/_tank_rat', 9, [1.]+[0.]*8)
    for k in ('Jxx', 'Jyy', 'Jzz'): a(k+'_unitmass', 60.)
    a('cgY', 0.); a('cgZ', 0.); a('cgZ_fwd', -.5); a('cgZ_aft', .5); a('h_eqlbm', float(d['cg']*FT)); a('min_rwy_len', 0.); a('size_x', float(d['HW']*FT)); a('size_z', float(d['L']/2*FT))
    x, y, z = d['eye']; arr('acf/_pe_xyz', 3, [x*FT, y*FT, z*FT]); arr('acf/_pe_xyz_copilot', 3, [x*FT, y*FT, (-z if which == 'ML' else z)*FT]); a('cockpit_type', 1)
    [a(k+'_kts', v) for k, v in dict(Vne=120., Vno=100., Vs=40., Vso=40., Va=60., Vfe1=100., Vfem=100., Vle=120., Vx=60., Vy=60., Vbg=60.).items()]; a('Mmo', .3); a('beacon_EQ', 1); a('nav_EQ', 1); a('flap_EQ', 1); a('flap_detents', 4); a('flap_ext_time', 1.); a('flap_ret_time', 1.); a('gear_EQ', 0); a('num_engn', 1); a('num_prop', 0); a('max_gen_amp_per_gen/0', 100.); a('max_gen_amp_per_gen/count', 16); a('battery_watt_hr_max', 2000.)
    # wheels: two in front, two behind. The plugin moves the vehicle; these only matter in the moment before it takes over
    n = 0; s('_gear/count', 10)
    for fz in (-d['axle_f'], -d['axle_r']):
        for sx in (-1, 1):
            g = f'_gear/{n}/_'; n += 1; r = d['tire']*FT; h = d['cg']*FT; leg = max(h-r, .5)+.8
            for k, v in dict(gear_type=2, gear_x=sx*d['track']*FT, gear_y=float(-(h-r)+leg), gear_z=float(fz*FT), leg_len=float(leg), lonE=0., latE=0., tire_radius=float(r), tire_swidth=float(d['tire_w']/2*FT), gear_brakes=1, gear_can_retract=0, gear_castors=0, gear_renders_geo=0, steerdeg_lospeed=0., steerdeg_hispeed=0., cyc_time=1., tire_psi=100., damp=20000.,
                             strut_comp=.3, strut_max_wgt_def=.35, strut_max_wgt_frc=float(d['gross']/2), strut_preload_def=.1, strut_preload_frc=float(d['gross']/8)).items(): s(g+k, v)
    # X-Plane insists on a wing: a pair of invisible winglets the size of a book, which carry nothing
    s('_wing/count', 48)
    for i, sx in enumerate((-1, 1)):
        g = f'_wing/{i}/_'
        for k, v in dict(part_specs_eq=1, part_specs_invis=1, part_specs_rmod=1, part_x=sx*1., part_y=0., part_z=0., semilen_SEG=1., Croot=1., Ctip=1., is_right_mult=float(sx), els=2, s_dim=20, r_dim=14, engn_for_body=-2, gear_for_body=-2, foil_rat_rot=.1, foil_rat_mid_inner=.2, foil_rat_mid_outer=.8, foil_rat_tip=.9,
                         afl_file_1='NACA 0009 (symmetrical).afl', afl_file_2='NACA 0009 (symmetrical).afl', afl_file_3='NACA 0009 (symmetrical).afl', top_s1=.003, top_s2=.024, top_t1=.004, top_t2=.022, bot_s1=.003, bot_s2=.024, bot_t1=.004, bot_t2=.022).items(): s(g+k, v)
        arr(g+'chord_for_RIB', 11, [1.]*11); arr(g+'c_rat_for_RIB', 11, [1.]*11); arr(g+'c_off_for_RIB', 11, [0.]*11); arr(g+'incidence', 10, [0.]*10)
    s('_engn/count', 16); s('_prop/count', 16)                           # a jet of one pound of thrust: the simulator wants an engine for its throttle lever, the plugin does the driving
    for k, v in dict(type='JET_2SPOOL', thrust_max_limit=1., RSC_redline_ENGN=1., RSC_max_pwr_ENGN=1., engn_health_var=1.).items(): s('_engn/0/_'+k, v)
    for k, v in dict(prop_type=9, num_blades=24., prop_dir=1., prop_gear_rat=1., des_rpm_prp=100., max_AOA_deg=90., des_AOA_pwr=1.).items(): s('_prop/0/_'+k, v)
    for k, v in dict(jet_Mach_climb=.28, jet_Mach_hicrz=.44, jet_Mach_locrz=.35, jet_Mach_takeoff=.3, jet_N1_climb=97., jet_N1_hicrz=93., jet_N1_locrz=78., jet_N1_takeoff=95., jet_SFC_climb=.78, jet_SFC_hicrz=.84, jet_SFC_locrz=.83, jet_SFC_takeoff=.57,
                     face_jet=1., exhaust_rat=.6, fan_rpm_for_n1_100=22500., ff_rat_idle_JET=.09, fuel_intro_time_jet=5., inlet_compression_efficiency=.85, inlet_max_KEAS=340., inlet_max_temp_C=80., num_batteries=1, num_buses=1, num_generators=1, spool_time_compressor_jet=1.5, throt_max_fwd_emr=1., throt_max_fwd_nrm=1., throt_max_rev=1., throt_time_jet=1.).items(): a(k, v)
    arr('acf/_idle_rat', 2, [.5, .5])
    order = sorted(d['files'], key=lambda f: ({'LIGHTS': 1, 'DECALS': 2, 'GLASS': 3}.get(f[2], 0), f[0])); s('_obja/count', len(order))
    for i, (f, inside, tex) in enumerate(order):
        fl = 6157 if 'cockpit' in f else 8194 if tex == 'GLASS' and not inside else 8195 if tex == 'GLASS' else 2 if tex == 'DECALS' and not inside else 9 if inside else 24
        o = f'_obja/{i}/_'; s(o+'v10_att_file_stl', '../'+f if 'cockpit' in f else f); s(o+'obj_flags', fl)
        for k in ('body', 'gear', 'wing'): s(o+'v10_att_'+k, -1)
        for k in ('phi_ref', 'psi_ref', 'the_ref', 'x_acf_prt_ref', 'y_acf_prt_ref', 'z_acf_prt_ref'): s(o+'v10_att_'+k, 0.)
        s(o+'v10_is_internal', 0); s(o+'v10_steers_with_gear', 0)
    return 'I\n1200 Version\nACF\n\nPROPERTIES_BEGIN\n'+''.join(f'P {k} {v}\n' for k, v in sorted(P.items()))+'PROPERTIES_END\nPANEL_2D_BEGIN\nPANEL_2D_END\nPANEL_3D_BEGIN\nPANEL_3D_END\n'


def icon(src, dst):
    im = Image.open(src).convert('RGB'); w, h = im.size; r = 1.6
    if w/h > r: n = int(h*r); im = im.crop(((w-n)//2, 0, (w+n)//2, h))
    else: n = int(w/r); im = im.crop((0, (h-n)//2, w, (h+n)//2))
    im.resize((1024, 640), Image.LANCZOS).save(dst+'_icon11.png', optimize=True); im.resize((358, 224), Image.LANCZOS).save(dst+'_icon11_thumb.png', optimize=True)


def main():
    import fleet
    skins = [(f'PM_{n}', f'Plane-Mate {n} {c}') for n, c, _ in fleet.PM]+[('PM_BLOSSOM', 'Special - Cherry Blossom (fictional)'), ('PM_FOLLOW', 'Special - Airfield Operations (fictional)')]\
        +[(f'ML_{n}', f'Mobile Lounge {n} {c}') for n, c, *_ in fleet.ML]+[('ML_1962', 'Special - 1962 as delivered'), ('ML_BLUE', 'Special - Blue Stripe (fictional)')]
    shutil.rmtree(OUT, ignore_errors=True)
    for which in ('PM', 'ML'):
        src = f'build/xp/{which}'; d = json.load(open(src+'/info.json')); name = NAMES[which][0]; O = f'{OUT}/{name}'; os.makedirs(O+'/objects'); os.makedirs(O+'/sounds'); os.makedirs(O+'/plugins/iadml/64')
        open(f"{O}/{d['acf']}.acf", 'w', newline='\n').write(acf(which, d)); shutil.copy('build/xp/plugin/win.xpl', O+'/plugins/iadml/64/')
        for f, _, tex in d['files']:
            shutil.copy(f'{src}/{f}' if 'cockpit' in f else f'{src}/objects/{f}', O if 'cockpit' in f else O+'/objects')
            for e in ('', '_LIT', '_NRM'):
                t = f'build/xp/tex/{tex}{e}.png'
                if os.path.exists(t): shutil.copy(t, O+'/objects')
        v = which.lower()
        for n in SND+[f'{v}_{x}' for x in ('engine_idle', 'engine_run', 'engine_idle_in', 'engine_run_in', 'lift')]+(['canopy_move', 'backup'] if which == 'PM' else []): shutil.copy(f'build/snd/iadml_{n}.wav', f'{O}/sounds/{n}.wav')
        icon(f'art/heroes/{which}.jpg', f"{O}/{d['acf']}"); used = {f[2] for f in d['files']}
        for key, title in skins:
            if not key.startswith(which+'_') or not os.path.isdir(f'build/xp/tex/liveries/{key}'): continue
            L = f'{O}/liveries/{title}'; os.makedirs(L+'/objects')
            for t in os.listdir(f'build/xp/tex/liveries/{key}'):
                if t[:-4] in used: shutil.copy(f'build/xp/tex/liveries/{key}/{t}', L+'/objects')
            icon(f'art/heroes/{key}.jpg', f"{L}/{d['acf']}")
        print(name, sum(len(f) for _, _, f in os.walk(O)), 'files', len(os.listdir(O+'/liveries')), 'liveries')


if __name__ == '__main__': main()
