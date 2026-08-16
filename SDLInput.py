import ctypes
import ctypes.util
import sys
from math import sqrt

# Fallback for SDL2 library name
SDL_LIB_NAME = ctypes.util.find_library('SDL2')
if not SDL_LIB_NAME:
    if sys.platform.startswith('linux'):
        SDL_LIB_NAME = 'libSDL2-2.0.so.0'
    elif sys.platform == 'darwin':
        SDL_LIB_NAME = 'libSDL2.dylib'

try:
    sdl2 = ctypes.CDLL(SDL_LIB_NAME)
except Exception as e:
    # If we still can't find it, we might be in trouble, but let's try to be friendly
    print(f"Warning: Could not load SDL2 library: {e}")
    sdl2 = None

# SDL2 Constants
SDL_INIT_GAMECONTROLLER = 0x00002000
SDL_CONTROLLER_BUTTON_A = 0
SDL_CONTROLLER_BUTTON_B = 1
SDL_CONTROLLER_BUTTON_X = 2
SDL_CONTROLLER_BUTTON_Y = 3
SDL_CONTROLLER_BUTTON_BACK = 4
SDL_CONTROLLER_BUTTON_GUIDE = 5
SDL_CONTROLLER_BUTTON_START = 6
SDL_CONTROLLER_BUTTON_LEFTSTICK = 7
SDL_CONTROLLER_BUTTON_RIGHTSTICK = 8
SDL_CONTROLLER_BUTTON_LEFTSHOULDER = 9
SDL_CONTROLLER_BUTTON_RIGHTSHOULDER = 10
SDL_CONTROLLER_BUTTON_DPAD_UP = 11
SDL_CONTROLLER_BUTTON_DPAD_DOWN = 12
SDL_CONTROLLER_BUTTON_DPAD_LEFT = 13
SDL_CONTROLLER_BUTTON_DPAD_RIGHT = 14

SDL_CONTROLLER_AXIS_LEFTX = 0
SDL_CONTROLLER_AXIS_LEFTY = 1
SDL_CONTROLLER_AXIS_RIGHTX = 2
SDL_CONTROLLER_AXIS_RIGHTY = 3
SDL_CONTROLLER_AXIS_TRIGGERLEFT = 4
SDL_CONTROLLER_AXIS_TRIGGERRIGHT = 5

# XInput Constants (for compatibility)
XINPUT_GAMEPAD_LEFT_THUMB_DEADZONE = 7849
XINPUT_GAMEPAD_RIGHT_THUMB_DEADZONE = 8689
XINPUT_GAMEPAD_TRIGGER_THRESHOLD = 30

class XInputNotConnectedError(Exception):
    pass

class XInputBadArgumentError(ValueError):
    pass

# Mock structure to mimic XInput state
class XINPUT_GAMEPAD:
    def __init__(self):
        self.wButtons = 0
        self.bLeftTrigger = 0
        self.bRightTrigger = 0
        self.sThumbLX = 0
        self.sThumbLY = 0
        self.sThumbRX = 0
        self.sThumbRY = 0

class State:
    def __init__(self):
        self.dwPacketNumber = 0
        self.Gamepad = XINPUT_GAMEPAD()

# Global state for open controllers
_controllers = {}
_initialized = False

def _init_sdl():
    global _initialized
    if not _initialized and sdl2:
        sdl2.SDL_Init(SDL_INIT_GAMECONTROLLER)
        _initialized = True

def get_connected():
    _init_sdl()
    if not sdl2:
        return (False, False, False, False)
    
    sdl2.SDL_GameControllerUpdate()
    num_joysticks = sdl2.SDL_NumJoysticks()
    connected = [False] * 4
    
    # In SDL, joysticks are indices. We map first 4 controllers.
    count = 0
    for i in range(num_joysticks):
        if sdl2.SDL_IsGameController(i):
            if count < 4:
                connected[count] = True
                count += 1
            else:
                break
    return tuple(connected)

def get_state(user_index):
    _init_sdl()
    if not sdl2:
        raise XInputNotConnectedError("SDL2 not loaded")
    
    sdl2.SDL_GameControllerUpdate()
    
    # We need to find the i-th game controller
    num_joysticks = sdl2.SDL_NumJoysticks()
    found_index = -1
    count = 0
    for i in range(num_joysticks):
        if sdl2.SDL_IsGameController(i):
            if count == user_index:
                found_index = i
                break
            count += 1
            
    if found_index == -1:
        raise XInputNotConnectedError(f"Controller [{user_index}] appears to be disconnected.")

    # Open controller if not already open
    if user_index not in _controllers:
        controller = sdl2.SDL_GameControllerOpen(found_index)
        if not controller:
            raise XInputNotConnectedError(f"Could not open controller [{user_index}].")
        _controllers[user_index] = controller
    
    controller = _controllers[user_index]
    
    state = State()
    # Map SDL buttons to XInput bitmask
    # 0x0001 : DPAD_UP
    # 0x0002 : DPAD_DOWN
    # 0x0004 : DPAD_LEFT
    # 0x0008 : DPAD_RIGHT
    # 0x0010 : START
    # 0x0020 : BACK
    # 0x0040 : LEFT_THUMB
    # 0x0080 : RIGHT_THUMB
    # 0x0100 : LEFT_SHOULDER
    # 0x0200 : RIGHT_SHOULDER
    # 0x1000 : A
    # 0x2000 : B
    # 0x4000 : X
    # 0x8000 : Y
    
    buttons = 0
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_DPAD_UP): buttons |= 0x0001
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_DPAD_DOWN): buttons |= 0x0002
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_DPAD_LEFT): buttons |= 0x0004
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_DPAD_RIGHT): buttons |= 0x0008
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_START): buttons |= 0x0010
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_BACK): buttons |= 0x0020
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_LEFTSTICK): buttons |= 0x0040
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_RIGHTSTICK): buttons |= 0x0080
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_LEFTSHOULDER): buttons |= 0x0100
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_RIGHTSHOULDER): buttons |= 0x0200
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_A): buttons |= 0x1000
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_B): buttons |= 0x2000
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_X): buttons |= 0x4000
    if sdl2.SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_Y): buttons |= 0x8000
    
    state.Gamepad.wButtons = buttons
    
    # Axes map to signed shorts (-32768 to 32767)
    # Triggers map to 0 to 32767 in SDL (actually 0 to 32767, but XInput expects 0-255)
    # Actually SDL triggers are 0 to 32767.
    
    state.Gamepad.sThumbLX = sdl2.SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_LEFTX)
    state.Gamepad.sThumbLY = -sdl2.SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_LEFTY) # SDL Y is inverted compared to XInput
    state.Gamepad.sThumbRX = sdl2.SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_RIGHTX)
    state.Gamepad.sThumbRY = -sdl2.SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_RIGHTY) # SDL Y is inverted compared to XInput
    
    # Scale triggers from 0-32767 to 0-255
    lt = sdl2.SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_TRIGGERLEFT)
    rt = sdl2.SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_TRIGGERRIGHT)
    
    state.Gamepad.bLeftTrigger = int((lt / 32767.0) * 255) if lt > 0 else 0
    state.Gamepad.bRightTrigger = int((rt / 32767.0) * 255) if rt > 0 else 0
    
    return state

def get_button_values(state):
    wButtons = state.Gamepad.wButtons
    return {"dpadUp" : int(bool(wButtons & 0x0001)),
            "dpadDown" : int(bool(wButtons & 0x0002)),
            "dpadLeft" : int(bool(wButtons & 0x0004)),
            "dpadRight" : int(bool(wButtons & 0x0008)),
            "Start" : int(bool(wButtons & 0x0010)),
            "Back" : int(bool(wButtons & 0x0020)),
            "leftThumb" : int(bool(wButtons & 0x0040)),
            "rightThumb" : int(bool(wButtons & 0x0080)),
            "leftBumper" : int(bool(wButtons & 0x0100)),
            "rightBumper" : int(bool(wButtons & 0x0200)),
            "btnSouth" : int(bool(wButtons & 0x1000)),
            "btnEast" : int(bool(wButtons & 0x2000)),
            "btnWest" : int(bool(wButtons & 0x4000)),
            "btnNorth" : int(bool(wButtons & 0x8000)),
        }

def get_trigger_values(state):
    LT = state.Gamepad.bLeftTrigger
    RT = state.Gamepad.bRightTrigger

    normLT = 0
    normRT = 0

    if LT > XINPUT_GAMEPAD_TRIGGER_THRESHOLD:
        LT -= XINPUT_GAMEPAD_TRIGGER_THRESHOLD
        normLT = LT / (255. - XINPUT_GAMEPAD_TRIGGER_THRESHOLD)
    else:
        LT = 0

    if RT > XINPUT_GAMEPAD_TRIGGER_THRESHOLD:
        RT -= XINPUT_GAMEPAD_TRIGGER_THRESHOLD
        normRT = RT / (255. - XINPUT_GAMEPAD_TRIGGER_THRESHOLD)
    else:
        RT = 0

    return {'leftTrigger': normLT, 'rightTrigger': normRT}

def get_thumb_values(state):
    LX = state.Gamepad.sThumbLX
    LY = state.Gamepad.sThumbLY
    RX = state.Gamepad.sThumbRX
    RY = state.Gamepad.sThumbRY

    magL = sqrt(LX*LX + LY*LY)
    magR = sqrt(RX*RX + RY*RY)

    if magL != 0:
        normLX = LX / magL
        normLY = LY / magL
    else:
        normLX = 0
        normLY = 0
    
    if magR != 0:
        normRX = RX / magR
        normRY = RY / magR
    else:
        normRX = 0
        normRY = 0

    normMagL = 0
    normMagR = 0

    if (magL > XINPUT_GAMEPAD_LEFT_THUMB_DEADZONE):
        magL = min(32767, magL)
        magL -= XINPUT_GAMEPAD_LEFT_THUMB_DEADZONE
        normMagL = magL / (32767. - XINPUT_GAMEPAD_LEFT_THUMB_DEADZONE)
    else:
        magL = 0

    if (magR > XINPUT_GAMEPAD_RIGHT_THUMB_DEADZONE):
        magR = min(32767, magR)
        magR -= XINPUT_GAMEPAD_RIGHT_THUMB_DEADZONE
        normMagR = magR / (32767. - XINPUT_GAMEPAD_RIGHT_THUMB_DEADZONE)
    else:
        magR = 0
        
    return {'leftJoystickX': normLX * normMagL, 'leftJoystickY': normLY * normMagL, 'rightJoystickX': normRX * normMagR, 'rightJoystickY': normRY * normMagR}

def set_vibration(user_index, left_speed, right_speed):
    # SDL2 can do rumble but it's a bit more complex than just a simple call sometimes
    # For now we'll just mock it or implement if possible.
    # SDL_GameControllerRumble exists in newer SDL2 versions.
    if not sdl2 or user_index not in _controllers:
        return False
    
    if hasattr(sdl2, 'SDL_GameControllerRumble'):
        # Speed is 0-1, rumble takes 0-0xFFFF
        l_rumble = int(left_speed * 0xFFFF)
        r_rumble = int(right_speed * 0xFFFF)
        # Duration in ms, let's say 1000ms and it will be updated by the caller
        sdl2.SDL_GameControllerRumble(_controllers[user_index], l_rumble, r_rumble, 1000)
        return True
    return False

# Replicate other needed functions if any
def get_battery_information(user_index):
    return ("UNKNOWN", "FULL") # Simple mock
