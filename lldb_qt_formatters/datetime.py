from lldb import SBValue


def format_qdate_summary(valobj: SBValue, internal_dict, options):
    jd = valobj.GetChildMemberWithName("jd").GetValueAsSigned()
    if jd < 0:
        return "Invalid"

    # Julian Day Number to Gregorian calendar conversion
    a = jd + 32044
    b = (4 * a + 3) // 146097
    c = a - (146097 * b) // 4
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    day = e - (153 * m + 2) // 5 + 1
    month = m + 3 - 12 * (m // 10)
    year = 100 * b + d - 4800 + m // 10
    return f"{year:04d}-{month:02d}-{day:02d}"


def format_qtime_summary(valobj: SBValue, internal_dict, options):
    mds = valobj.GetChildMemberWithName("mds").GetValueAsSigned()
    if mds < 0:
        return "Invalid"

    hours = mds // 3600000
    minutes = (mds % 3600000) // 60000
    seconds = (mds // 1000) % 60
    ms = mds % 1000
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{ms:03d}"
