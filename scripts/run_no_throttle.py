# Runs another script with Windows power throttling turned off for this process.
# Windows 11 slows down background processes when the screen is off or the window
# is covered, which made timings 4-5x slower in one run. Usage:
#   python scripts/run_no_throttle.py scripts/benchmark.py [args...]
import ctypes
import runpy
import sys
from ctypes import wintypes


class PowerThrottlingState(ctypes.Structure):
    _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG), ("StateMask", wintypes.ULONG)]


def no_throttle() -> bool:
    if sys.platform != "win32":
        return False
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    h = k32.GetCurrentProcess()
    # ProcessPowerThrottling = 4; control EXECUTION_SPEED (1) and IGNORE_TIMER_RESOLUTION (4), state 0 = off
    state = PowerThrottlingState(1, 1 | 4, 0)
    ok = k32.SetProcessInformation(h, 4, ctypes.byref(state), ctypes.sizeof(state))
    k32.SetPriorityClass(h, 0x8000)  # above normal
    return bool(ok)


if __name__ == "__main__":
    print(f"power throttling off: {no_throttle()}", flush=True)
    script = sys.argv[1]
    sys.argv = sys.argv[1:]
    runpy.run_path(script, run_name="__main__")
