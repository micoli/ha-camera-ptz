DOMAIN = "pan_tilt_camera"

CAMERA_PORTS = [23456, 34567]
DEFAULT_SPEED = 10
TCP_TIMEOUT = 2.0

CONF_TOKEN = "token"

# Protocol selection
CONF_PROTOCOL = "protocol"
PROTOCOL_TCP = "tcp"
PROTOCOL_ONVIF = "onvif"

# ONVIF-specific
CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_ONVIF_PROFILE = "onvif_profile"
DEFAULT_ONVIF_PROFILE = "IPCProfilesToken0"

DIRECTIONS = [
    "left", "right", "up", "down",
    "up_left", "up_right", "down_left", "down_right",
    "zoom_in", "zoom_out", "stop",
]

# (pan, tilt, zoom) multipliers — speed is applied at call time
DIRECTION_VECTORS: dict[str, tuple[int, int, int]] = {
    "left":       (-1,  0,  0),
    "right":      ( 1,  0,  0),
    "up":         ( 0,  1,  0),
    "down":       ( 0, -1,  0),
    "up_left":    (-1,  1,  0),
    "up_right":   ( 1,  1,  0),
    "down_left":  (-1, -1,  0),
    "down_right": ( 1, -1,  0),
    "zoom_in":    ( 0,  0,  1),
    "zoom_out":   ( 0,  0, -1),
    "stop":       ( 0,  0,  0),
}
