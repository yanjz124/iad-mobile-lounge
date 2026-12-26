"""Key dimensions in meters. s = distance back from the front of the body. SRC = published, PHOTO = scaled from photos, EST = estimate."""
class PM:   # Plane-Mate (tower type)
    kind = 'PM'
    L = 15.2            # body only, cab adds 1.26 -> 16.46 overall (SRC 54 ft)
    HW = 2.36           # half width (SRC 15-16 ft wide)
    z0, z1 = 1.60, 4.45 # textured side band. Roof crown 4.57 (SRC 15 ft)
    roof = 4.57; tower_top = 7.32                 # SRC 24 ft
    axle_f, axle_r = 3.9, 10.7                    # PHOTO
    tower_f, tower_r = 3.4, 10.4                  # PHOTO
    tire_r, tire_w, track = .70, .48, 1.95        # PHOTO
    floor = 1.86; lift = 3.40                     # floor EST, lift EST (reaches wide-body main deck sills)
    windows = [(2.35+1.27*i, 2.35+1.27*i+.74, 2.98, 3.76) for i in range(9)]   # PHOTO
    tall = (.98, 1.50, 2.62, 3.98)                # PHOTO
    num, code = "663", "OR"
    empty_lb, gross_lb = 65000, 92500             # gross SRC, empty EST
    vmax_mph = 20; cg = 1.40                      # cg height EST
class ML:   # original Mobile Lounge (flat roof, scissor lift)
    kind = 'ML'
    L = 15.3; HW = 2.44                            # SRC 16 ft wide
    z0, z1 = 2.42, 5.18; roof = 5.33               # SRC 17.5 ft
    axle_f, axle_r = 1.95, 13.35                   # PHOTO
    tire_r, tire_w, track = .79, .46, 2.0          # PHOTO
    floor = 2.62; lift = 1.10                      # EST
    windows = [(1.06, 2.79, 3.42, 4.70), (4.80, 6.64, 3.42, 4.70), (6.73, 8.57, 3.42, 4.70), (8.66, 10.50, 3.42, 4.70), (12.51, 14.24, 3.42, 4.70)]  # PHOTO
    tall = None; num, code = "626", "G"
    empty_lb, gross_lb = 76500, 100000             # SRC
    cg = 1.60                                      # cg height EST
    vmax_mph = 26                                  # SRC as built
