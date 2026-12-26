"""Key dimensions in meters. s = distance back from the front of the body. SRC = published, PHOTO = scaled from photos, EST = estimate."""
class PM:   # Plane-Mate (tower type)
    kind = 'PM'
    L = 14.9            # body only. With the cab and the edge of the roof at the rear 16.6 overall (SRC 54 ft)
    HW = 2.36           # half width (SRC 15-16 ft wide)
    z0, z1 = 1.60, 4.45 # textured side band. Roof crown 4.57 (SRC 15 ft)
    roof = 4.57; tower_top = 7.32                 # SRC 24 ft
    axle_f, axle_r = 3.70, 10.55                  # PHOTO, camera solved from the windows of 663 OR and 670 IN (within 1 pixel)
    tower_f, tower_r = 3.1, 10.15                 # PHOTO
    tire_r, tire_w, track = .70, .48, 1.95        # PHOTO
    floor = 1.86; lift = 3.40                     # floor EST, lift EST (reaches wide-body main deck sills)
    windows = [(2.02+a, 2.86+a, 2.97, 3.77) for a in (0, 1.248, 2.486, 3.915, 5.357, 6.81, 8.047, 9.284, 10.714)]   # PHOTO, two different spacings as on the real one
    tall = (.97, 1.43, 2.66, 4.00)                # PHOTO
    num, code = "663", "OR"
    empty_lb, gross_lb = 65000, 92500             # gross SRC, empty EST
    vmax_mph = 20; cg = 1.40                      # cg height EST
class ML:   # original Mobile Lounge (flat roof, scissor lift)
    kind = 'ML'
    L = 15.3; HW = 2.44                            # SRC 16 ft wide
    z0, z1 = 2.42, 5.18; roof = 5.33               # SRC 17.5 ft
    axle_f, axle_r = 1.95, 13.35                   # PHOTO
    tire_r, tire_w, track = .79, .46, 2.0          # PHOTO
    floor = 2.71; lift = 1.10                      # EST
    windows = [(a, a+1.56, 3.42, 4.70) for a in (2.62, 5.99, 7.70, 9.41, 12.77)]  # PHOTO, one layout that fits four photos of 626, 628, 639 and the 2008 side view within a pixel
    tall = None; num, code = "626", "G"
    empty_lb, gross_lb = 76500, 100000             # SRC
    cg = 1.60                                      # cg height EST
    vmax_mph = 26                                  # SRC as built
