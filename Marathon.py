"""Windows CPU topology and thread affinity queries."""
import ctypes as c
import pathlib
import struct

k = c.WinDLL("kernel32", use_last_error=True)
k.OpenThread.restype = c.c_void_p
k.SetThreadAffinityMask.argtypes = (c.c_void_p, c.c_size_t)
k.SetThreadAffinityMask.restype = c.c_size_t
state = pathlib.Path(__file__).with_name("Marathon-session.json")


def check(x):
    if not x:
        raise c.WinError(c.get_last_error())
    return x


def masks(data):
    """Return all and fastest logical CPU masks for a single processor group."""
    offset = 0
    classes, cores = {}, {}
    while offset < len(data):
        if len(data) - offset < 8:
            raise ValueError("Incomplete CPU set header")
        size, kind = struct.unpack_from("<II", data, offset)
        if size < 8 or offset + size > len(data):
            raise ValueError("Invalid CPU set size")
        if kind == 0:
            if size < 32:
                raise ValueError("Truncated CPU set")
            group, logical, core, level = struct.unpack_from("<HBB2xB", data, offset + 12)
            if group != 0 or logical >= 64:
                raise ValueError("Multiple processor groups are unsupported")
            if logical in classes or cores.setdefault(core, level) != level:
                raise ValueError("Inconsistent CPU topology")
            classes[logical] = level
        offset += size
    if len(set(classes.values())) < 2:
        raise ValueError("Windows reports fewer than two CPU efficiency classes")
    best = max(classes.values())
    return sum(1 << i for i in classes), sum(1 << i for i in classes if classes[i] == best)


def verify():
    if c.sizeof(c.c_void_p) != 8 or k.GetActiveProcessorGroupCount() != 1:
        raise ValueError("Requires 64-bit Python and one processor group")
    n = c.c_uint()
    k.GetSystemCpuSetInformation(None, 0, c.byref(n), None, 0)
    if not n.value:
        raise ValueError("No CPU set information available")
    data = c.create_string_buffer(n.value)
    check(k.GetSystemCpuSetInformation(data, len(data), c.byref(n), None, 0))
    all_cpus, fast = masks(data.raw[:n.value])
    if all_cpus.bit_count() != k.GetActiveProcessorCount(0):
        raise ValueError("Incomplete active CPU set")
    return all_cpus, fast


def read(h):
    affinity = (c.c_size_t * 2)()
    times = (c.c_ulonglong * 4)()
    check(k.GetThreadGroupAffinity(h, affinity))
    if affinity[1] & 0xffff:
        raise ValueError("Unexpected processor group")
    check(k.GetThreadTimes(h, *[c.byref(times, i * 8) for i in range(4)]))
    return times[0], times[2] + times[3], affinity[0]
