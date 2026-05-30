import math
import numpy as np


# ---------------------------------------------------------------------------
# Utilitários de matriz
# ---------------------------------------------------------------------------

def mat4_identity() -> np.ndarray:
    return np.identity(4, dtype=np.float32)


def mat4_translate(x: float, y: float, z: float) -> np.ndarray:
    m = mat4_identity()
    m[0, 3] = x
    m[1, 3] = y
    m[2, 3] = z
    return m


def mat4_rotate_x(deg: float) -> np.ndarray:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    m = mat4_identity()
    m[1, 1] = c;  m[1, 2] = -s
    m[2, 1] = s;  m[2, 2] = c
    return m


def mat4_rotate_y(deg: float) -> np.ndarray:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    m = mat4_identity()
    m[0, 0] = c;  m[0, 2] = s
    m[2, 0] = -s; m[2, 2] = c
    return m


def mat4_scale(sx: float, sy: float, sz: float) -> np.ndarray:
    m = mat4_identity()
    m[0, 0] = sx
    m[1, 1] = sy
    m[2, 2] = sz
    return m


def perspective(fovy: float, aspect: float, near: float, far: float) -> np.ndarray:
    f = 1.0 / math.tan(math.radians(fovy) / 2)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def ortho(left: float, right: float, bottom: float, top: float,
          near: float = -1.0, far: float = 1.0) -> np.ndarray:
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = 2 / (right - left)
    m[1, 1] = 2 / (top - bottom)
    m[2, 2] = -2 / (far - near)
    m[0, 3] = -(right + left) / (right - left)
    m[1, 3] = -(top + bottom) / (top - bottom)
    m[2, 3] = -(far + near) / (far - near)
    m[3, 3] = 1.0
    return m


def look_at(eye: np.ndarray, center: np.ndarray, up: np.ndarray) -> np.ndarray:
    f = center - eye;  f /= np.linalg.norm(f)
    s = np.cross(f, up); s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = mat4_identity()
    m[0, :3] = s
    m[1, :3] = u
    m[2, :3] = -f
    m[0, 3] = -np.dot(s, eye)
    m[1, 3] = -np.dot(u, eye)
    m[2, 3] =  np.dot(f, eye)
    return m


# ---------------------------------------------------------------------------
# Câmera orbital
# ---------------------------------------------------------------------------

class OrbitalCamera:
    def __init__(self, dist: float = 9.0, yaw: float = 0.0, pitch: float = 22.0):
        self.dist = dist
        self.yaw = yaw
        self.pitch = pitch
        self._dragging = False
        self._last_x = 0.0
        self._last_y = 0.0

    def on_mouse_button(self, button, action, x: float, y: float):
        import glfw
        if button != glfw.MOUSE_BUTTON_LEFT:
            return
        self._dragging = (action == glfw.PRESS)
        self._last_x, self._last_y = x, y

    def on_cursor(self, x: float, y: float):
        if not self._dragging:
            return
        dx = x - self._last_x
        dy = y - self._last_y
        self._last_x, self._last_y = x, y
        self.yaw += dx * 0.3
        self.pitch = max(5.0, min(70.0, self.pitch + dy * 0.2))

    @property
    def position(self) -> np.ndarray:
        yaw = math.radians(self.yaw)
        pit = math.radians(self.pitch)
        d = self.dist
        return np.array([
            math.sin(yaw) * math.cos(pit) * d,
            math.sin(pit) * d + 1.0,
            math.cos(yaw) * math.cos(pit) * d,
        ], dtype=np.float32)

    def view_matrix(self) -> np.ndarray:
        eye = self.position
        return look_at(eye, np.array([0.0, 0.6, 0.0], np.float32),
                       np.array([0.0, 1.0, 0.0], np.float32))

    def proj_matrix(self, fovy: float, aspect: float) -> np.ndarray:
        return perspective(fovy, aspect, 0.1, 100.0)
