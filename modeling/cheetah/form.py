"""Shared model-space landmarks. X increases from the nose to the tail."""

import math

import numpy as np

# Each station records x, lower contour, upper contour and breadth from the midline.
TRUNK = [
    (-2.62, 2.284, 2.291, 0.008),
    (-2.48, 2.102, 2.488, 0.184),
    (-2.34, 2.076, 2.545, 0.223),
    (-2.17, 2.109, 2.575, 0.239),
    (-2.01, 2.089, 2.585, 0.263),
    (-1.85, 2.000, 2.569, 0.278),
    (-1.63, 1.862, 2.565, 0.299),
    (-1.43, 1.674, 2.648, 0.321),
    (-1.23, 1.485, 2.753, 0.344),
    (-0.96, 1.375, 2.722, 0.392),
    (-0.68, 1.415, 2.62, 0.418),
    (-0.38, 1.509, 2.578, 0.413),
    (-0.08, 1.628, 2.551, 0.378),
    (0.26, 1.769, 2.552, 0.306),
    (0.56, 1.808, 2.601, 0.265),
    (0.82, 1.775, 2.679, 0.304),
    (1.08, 1.69, 2.729, 0.348),
    (1.31, 1.647, 2.607, 0.354),
    (1.53, 1.72, 2.495, 0.303),
    (1.67, 1.88, 2.36, 0.225),
    (1.77, 2.026, 2.251, 0.116),
    (1.80, 2.112, 2.135, 0.012),
]
# Hip/shoulder, elbow/stifle, carpus/hock, knuckle, toe. Fore toes reach forward.
LEGS = {
    "fore_near": [
        (-1.535, -0.257, 2.060),
        (-1.837, -0.326, 1.467),
        (-2.695, -0.371, 1.065),
        (-2.955, -0.391, 0.907),
        (-3.113, -0.39, 0.904),
    ],
    "fore_far": [
        (-1.465, 0.25, 2.04),
        (-1.78, 0.30, 1.56),
        (-2.64, 0.328, 1.285),
        (-2.911, 0.333, 1.151),
        (-3.060, 0.334, 1.131),
    ],
    "hind_near": [
        (1.18, -0.245, 2.15),
        (1.08, -0.305, 1.49),
        (2.09, -0.345, 1.63),
        (2.61, -0.355, 1.49),
        (2.79, -0.355, 1.40),
    ],
    "hind_far": [
        (1.19, 0.245, 2.15),
        (1.42, 0.30, 1.52),
        (2.23, 0.33, 1.56),
        (2.65, 0.345, 1.55),
        (2.80, 0.345, 1.51),
    ],
}
TAIL = [
    (1.48, 0, 2.325, 0.151),
    (1.74, 0.013, 2.272, 0.137),
    (2.08, 0.060, 2.222, 0.119),
    (2.46, 0.148, 2.162, 0.106),
    (2.82, 0.241, 2.098, 0.096),
    (3.16, 0.267, 2.028, 0.090),
    (3.50, 0.219, 1.961, 0.084),
    (3.82, 0.115, 1.912, 0.082),
    (4.09, -0.020, 1.893, 0.080),
    (4.34, -0.154, 1.902, 0.077),
    (4.54, -0.257, 1.920, 0.065),
    (4.665, -0.308, 1.937, 0.038),
    (4.708, -0.322, 1.941, 0.005),
]


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def on_tail(x, y, z):
    stations = np.asarray(TAIL)
    cy, cz, r = [np.interp(x, stations[:, 0], stations[:, i]) for i in (1, 2, 3)]
    return (x > 1.70) & (np.hypot(y - cy, z - cz) < r * 1.35 + 0.018)


def neck_drop(x):
    return 0.18 * smoothstep(-1.32, -2.13, x)


def head_turn(p):
    x, y, z = p
    f = float(smoothstep(-1.58, -2.12, x))
    a = 0.39 * f
    dx = x + 1.58
    return (
        -1.58 + dx * math.cos(a) - y * math.sin(a),
        dx * math.sin(a) + y * math.cos(a),
        z - neck_drop(x),
    )


def running_pose(points):
    """Carry the skull as a rigid unit and ease the change through the cervical spine."""
    p = np.asarray(points, dtype="f")
    x, y, z = np.moveaxis(p, -1, 0)
    pivot = np.array([-2.20, -0.24, 2.26], dtype="f")
    dx, dy, dz = np.moveaxis(p - pivot, -1, 0)
    pitch, yaw = math.radians(28), math.radians(-13)
    forward = dx * math.cos(yaw) - dy * math.sin(yaw)
    skull = (
        np.stack(
            (
                forward * math.cos(pitch) - dz * math.sin(pitch),
                dx * math.sin(yaw) + dy * math.cos(yaw),
                forward * math.sin(pitch) + dz * math.cos(pitch),
            ),
            axis=-1,
        )
        + pivot
        + [0.025, 0.085, -0.148]
    )
    neck = smoothstep(-1.03, -2.02, x) * smoothstep(1.55, 1.81, z)
    moved = p + neck[..., None] * (skull - p)
    # Sweep the counterbalancing tail away from the near hind paw. Rotate
    # successive segments so the taper, ring spacing and arc length are retained.
    stations = np.array(TAIL)
    centers = stations[:, :3]
    delta = np.diff(centers, axis=0)
    keys = [1.48, 2.05, 2.9, 3.8, 4.70]
    yaw = np.deg2rad(np.interp(centers[:-1, 0], keys, [22, 50, 66, 66, 62]))
    dip = np.deg2rad(np.interp(centers[:-1, 0], keys, [18, 24, 22, 16, 14]))
    lengths = np.linalg.norm(delta, axis=1)[:, None] * np.column_stack(
        (
            np.cos(dip) * np.cos(yaw),
            np.cos(dip) * np.sin(yaw),
            -np.sin(dip),
        )
    )
    offset = np.vstack(([0, 0, 0], np.cumsum(lengths - delta, axis=0)))
    # Only the tail is carried. Its base blends into the sacrum.
    old_y, old_z, radius = [np.interp(x, centers[:, 0], col) for col in stations.T[1:]]
    distance = np.hypot(y - old_y, z - old_z)
    weight = smoothstep(1.51, 1.87, x) * smoothstep(
        radius + 0.16, radius + 0.040, distance
    )
    shift = np.stack([np.interp(x, centers[:, 0], col) for col in offset.T], axis=-1)
    rest_yaw = np.arctan2(delta[:, 1], delta[:, 0])
    rest_dip = np.arctan2(-delta[:, 2], np.hypot(delta[:, 0], delta[:, 1]))
    twist = np.interp(x, centers[:-1, 0], yaw - rest_yaw)
    tilt = np.interp(x, centers[:-1, 0], dip - rest_dip)
    ry, rz = y - old_y, z - old_z
    shift += np.stack(
        (
            rz * np.sin(tilt) * np.cos(twist) - ry * np.sin(twist),
            rz * np.sin(tilt) * np.sin(twist) + ry * (np.cos(twist) - 1),
            rz * (np.cos(tilt) - 1),
        ),
        axis=-1,
    )
    moved += weight[..., None] * shift
    # Register the suspended silhouette to the photograph at the withers and
    # croup. Bring the paws and breast up into the stride; keep the skull rigid.
    rise = 0.125 * (2.77 - moved[..., 2])
    ventral = smoothstep(2.12, 1.43, z)
    rise += ventral * (
        0.104 * np.exp(-(((x + 0.52) / 1.12) ** 2))
        + 0.067 * np.exp(-(((x - 1.33) / 0.67) ** 2))
    )
    back = np.exp(-(((x + 0.16) / 0.71) ** 2)) * smoothstep(2.13, 2.61, z)
    moved[..., 2] += rise * (1 - neck) + 0.107 * neck - 0.038 * back
    hind_paw = smoothstep(1.44, 2.72, x) * smoothstep(1.94, 1.63, z)
    moved[..., 0] -= 0.12 * hind_paw * (1 - weight)
    return moved.astype("f")


def head_local(x, y):
    # Invert the progressive neck turn to sample bilateral pigment in facial space.
    lx = x
    for _ in range(5):
        f = smoothstep(-1.58, -2.12, lx)
        a = 0.39 * f
        lx = -1.58 + (x + 1.58) * np.cos(a) + y * np.sin(a)
    return lx, (-(x + 1.58) * np.sin(a) + y * np.cos(a))


def profile(x):
    return [
        np.interp(x, [s[0] for s in TRUNK], [s[c] for s in TRUNK]) for c in (1, 2, 3)
    ]
