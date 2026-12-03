"""Outer contours and the small features of a cheetah in extended suspension."""

import math

from form import LEGS, TAIL, TRUNK, head_turn
from geometry import TAU, V, add, frame, line, ovoid, rings_faces, sample, sweep
from portrait import head_shell


def build_fur():
    head_shell()
    verts = []
    stations = sample(TRUNK, 5)
    n = 72
    for x, low, high, width in stations:
        for j in range(n):
            a = TAU * j / n
            y = width * math.cos(a) * (1 - 0.075 * math.sin(a))
            z = (low + high) / 2 + (high - low) * math.sin(a) / 2
            # Scapular spine, rib basket and tensor fasciae latae break up the
            # highlights along the flank without outlining individual muscles.
            flank = abs(math.cos(a)) ** 2
            plane = 0.064 * math.exp(
                -(((x + 1.10 + 0.44 * (2.43 - z)) / 0.115) ** 2)
                - ((z - 2.35) / 0.33) ** 2
            )
            plane += 0.042 * math.exp(
                -(((x - 1.13 - 0.23 * (z - 2.18)) / 0.27) ** 2)
                - ((z - 2.25) / 0.32) ** 2
            )
            plane -= 0.027 * math.exp(
                -(((x - 0.35) / 0.33) ** 2) - ((z - 1.94) / 0.23) ** 2
            )
            plane -= 0.035 * math.exp(
                -(((x + 0.90 + 0.45 * (2.43 - z)) / 0.13) ** 2)
                - ((z - 2.36) / 0.24) ** 2
            )
            plane += 0.032 * math.exp(
                -(((x + 0.48) / 0.38) ** 2) - ((z - 1.97) / 0.31) ** 2
            )
            plane += 0.036 * math.exp(
                -(((x - 0.90 + 0.57 * (2.38 - z)) / 0.18) ** 2)
                - ((z - 2.35) / 0.29) ** 2
            )
            # The splenius fans out behind the ear, above the strap of
            # brachiocephalicus running down to the point of the shoulder.
            cervical = math.exp(-(((x + 1.73) / 0.43) ** 2))
            plane += cervical * (
                0.026 * math.exp(-(((z - 2.44 - 0.20 * (x + 1.85)) / 0.120) ** 2))
                + 0.031 * math.exp(-(((z - 2.19 + 0.39 * (x + 1.85)) / 0.102) ** 2))
                - 0.016 * math.exp(-(((z - 2.30 + 0.21 * (x + 1.85)) / 0.076) ** 2))
            )
            y += (1 if y >= 0 else -1) * plane * flank
            verts.append(head_turn((x, y, z)))
    add("coat", "Pelage", verts, rings_faces(len(stations), n))
    sweep("coat", "Pelage", [(*p[:3], p[3], p[3] * 0.96) for p in TAIL], 7, 32)
    for name, leg in LEGS.items():
        fore = name.startswith("fore")
        s = -1 if name.endswith("near") else 1
        a, b, c, d, e = map(V, leg)
        if fore:
            scap = V((-1.06, 0.207 * s, 2.615))
            seq = [
                (scap, 0.07, 0.09),
                (scap.lerp(a, 0.41), 0.153, 0.228),
                (a, 0.184, 0.225),
                (a.lerp(b, 0.46) + V((0.043, 0, 0)), 0.151, 0.195),
                (b + V((0.040, 0, 0.006)), 0.111, 0.151),
                (b.lerp(c, 0.19) + V((0, 0, 0.008)), 0.112, 0.142),
                (b.lerp(c, 0.40) + V((0, 0, 0.013)), 0.101, 0.119),
                (b.lerp(c, 0.73), 0.067, 0.078),
                (b.lerp(c, 0.90), 0.063, 0.068),
                (c, 0.077, 0.083),
                (c.lerp(d, 0.38), 0.064, 0.061),
                (c.lerp(d, 0.72), 0.067, 0.058),
                (d, 0.079, 0.076),
            ]
            # Bony point at the back of the elbow, continuous with triceps.
            sweep(
                "coat",
                "Pelage",
                [
                    (*a.lerp(b, 0.45) + V((0.084, s * 0.015, 0)), 0.088, 0.110),
                    (*b + V((0.087, s * 0.014, -0.004)), 0.085, 0.092),
                    (*b.lerp(c, 0.17), 0.082, 0.085),
                ],
                5,
                28,
            )
        else:
            hip = V((1.25, 0.20 * s, 2.47))
            seq = [
                (hip, 0.10, 0.135),
                (hip.lerp(a, 0.50), 0.19, 0.307),
                (a, 0.197, 0.325),
                (a.lerp(b, 0.55) + V((0.035, 0, 0)), 0.181, 0.271),
                (b + V((0.025, 0, 0.033)), 0.120, 0.154),
                (b.lerp(c, 0.29) + V((0, 0, 0.048)), 0.137, 0.171),
                (b.lerp(c, 0.68) + V((0, 0, 0.035)), 0.065, 0.092),
                (c, 0.054, 0.075),
                (c.lerp(d, 0.49), 0.045, 0.048),
                (d, 0.062, 0.067),
            ]
        if not fore:
            heel = c - (d - c).normalized() * 0.100 + V((0.015, 0, 0.085))
            sweep(
                "coat",
                "Pelage",
                [
                    (*b.lerp(c, 0.37), 0.085, 0.083),
                    (*b.lerp(c, 0.60) + V((0, 0, 0.11)), 0.057, 0.068),
                    (*heel, 0.032, 0.037),
                    (*c, 0.047, 0.050),
                ],
                5,
                22,
            )
        seq.extend(
            [
                (d.lerp(e, 0.42), 0.091, 0.078),
                (d.lerp(e, 0.77), 0.084, 0.061),
                (e, 0.025, 0.02),
            ]
        )
        sweep("coat", "Pelage", [(*p, w, h) for p, w, h in seq], 6, 36)
        direction = (e - d).normalized()
        _, side, sole = frame(direction)
        for i in range(4):
            offset = (i - 1.5) * 0.047
            toe = e + side * offset + direction * (0.029 - 0.036 * abs(i - 1.5))
            ovoid("coat", "Pelage", toe, (0.079, 0.033, 0.049), direction)
            # A separate pad below each toe, plus the lobed central pad.
            ovoid(
                "pads",
                "Graphite leather",
                toe + sole * 0.041,
                (0.050, 0.025, 0.018),
                direction,
                res=20,
            )
            tip = toe + direction * 0.066
            line(
                "claws",
                "Claw horn",
                [
                    tip,
                    tip + direction * 0.026 + sole * 0.006,
                    tip + direction * 0.034 + sole * 0.017,
                ],
                [0.014, 0.010, 0.001],
                4,
                10,
            )
        ovoid(
            "pads",
            "Graphite leather",
            d.lerp(e, 0.60) + sole * 0.057,
            (0.063, 0.063, 0.020),
            direction,
        )
        for offset in (-0.04, 0, 0.04):
            ovoid(
                "pads",
                "Graphite leather",
                d.lerp(e, 0.45) + side * offset + sole * 0.055,
                (0.045, 0.026, 0.019),
                direction,
            )
        if fore:
            p = c.lerp(d, 0.56) + V((0, -s * 0.051, 0))
            line(
                "claws",
                "Claw horn",
                [
                    p,
                    p + direction * 0.029 + V((0, -s * 0.022, 0)),
                    p + direction * 0.060 + sole * 0.010,
                ],
                [0.018, 0.012, 0.001],
            )
