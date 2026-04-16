from lldb import SBValue


def format_qpoint_summary(valobj: SBValue, internal_dict, options):
    x = valobj.GetChildMemberWithName("xp")
    y = valobj.GetChildMemberWithName("yp")
    return f"{{ x = {x.GetValue()}, y = {y.GetValue()} }}"


def format_qsize_summary(valobj: SBValue, internal_dict, options):
    w = valobj.GetChildMemberWithName("wd")
    h = valobj.GetChildMemberWithName("ht")
    return f"{{ width = {w.GetValue()}, height = {h.GetValue()} }}"


def format_qrect_summary(valobj: SBValue, internal_dict, options):
    x1 = valobj.GetChildMemberWithName("x1").GetValueAsSigned()
    y1 = valobj.GetChildMemberWithName("y1").GetValueAsSigned()
    x2 = valobj.GetChildMemberWithName("x2").GetValueAsSigned()
    y2 = valobj.GetChildMemberWithName("y2").GetValueAsSigned()
    width = x2 - x1 + 1
    height = y2 - y1 + 1
    return f"{{ x = {x1}, y = {y1}, width = {width}, height = {height} }}"


def format_qrectf_summary(valobj: SBValue, internal_dict, options):
    x = valobj.GetChildMemberWithName("xp")
    y = valobj.GetChildMemberWithName("yp")
    w = valobj.GetChildMemberWithName("w")
    h = valobj.GetChildMemberWithName("h")
    return f"{{ x = {x.GetValue()}, y = {y.GetValue()}, width = {w.GetValue()}, height = {h.GetValue()} }}"


def _format_point(pt: SBValue):
    x = pt.GetChildMemberWithName("xp")
    y = pt.GetChildMemberWithName("yp")
    return f"({x.GetValue()}, {y.GetValue()})"


def format_qline_summary(valobj: SBValue, internal_dict, options):
    pt1 = valobj.GetChildMemberWithName("pt1")
    pt2 = valobj.GetChildMemberWithName("pt2")
    return f"{{ start = {_format_point(pt1)}, end = {_format_point(pt2)} }}"
