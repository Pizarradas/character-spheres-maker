# SPDX-License-Identifier: MIT
"""Cuaterniones y simetría."""
import numpy as np

FLIP = np.array([-1.0, 1.0, 1.0])


QFLIP = np.array([1.0, 1.0, -1.0, -1.0])


def qmul(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    w, v = a[..., :1], a[..., 1:]
    W, V = b[..., :1], b[..., 1:]
    return np.concatenate([w * W - (v * V).sum(-1, keepdims=True),
                           w * V + W * v + np.cross(v, V)], -1)


def qconj(q):
    return np.asarray(q, float) * (1, -1, -1, -1)


def qmat(q):
    q = np.asarray(q, float)
    w, x, y, z = np.moveaxis(q / np.linalg.norm(q, axis=-1, keepdims=True), -1, 0)
    return np.stack([
        np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
        np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
        np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def qaxis(axis, angle):
    axis = np.asarray(axis, float)
    axis = axis / np.linalg.norm(axis)
    return np.append(np.cos(angle / 2), axis * np.sin(angle / 2))


def qarc(a, b):
    """Giro mínimo que lleva la dirección a hasta b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    q = np.append(1 + a @ b, np.cross(a, b))
    n = np.linalg.norm(q)
    if n > 1e-6:
        return q / n
    # opuestas: media vuelta sobre un eje perpendicular
    k = np.eye(3)[np.argmin(np.abs(a))]
    return qaxis(k - a * (a @ k), np.pi)


def qframe(d):
    """Orientación con Z a lo largo de d y Y hacia el fondo de la figura."""
    n = np.linalg.norm(d)
    if n < 1e-9:
        return np.array([1.0, 0, 0, 0])
    z = d / n
    if abs(z[1]) > 0.7:
        ref = np.array([0.0, 0, 1])
    else:
        ref = np.array([0.0, 1, 0])
        if z[2] < 0:            # brazos y piernas: Z hacia arriba
            z = -z
    y = ref - z * (ref @ z)
    y /= np.linalg.norm(y)
    m = np.stack([np.cross(y, z), y, z], 1)
    t = np.trace(m)
    if t > 0:
        s = 2 * np.sqrt(1 + t)
        q = [s / 4, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s]
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = 2 * np.sqrt(max(1 + m[i, i] - m[j, j] - m[k, k], 1e-12))
        q = [0.0] * 4
        q[0] = (m[k, j] - m[j, k]) / s
        q[1 + i] = s / 4
        q[1 + j] = (m[j, i] + m[i, j]) / s
        q[1 + k] = (m[k, i] + m[i, k]) / s
    return np.array(q)
