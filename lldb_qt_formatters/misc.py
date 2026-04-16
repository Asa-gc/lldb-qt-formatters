from lldb import SBError, SBValue


def format_qchar_summary(valobj: SBValue, internal_dict, options):
    ucs = valobj.GetChildMemberWithName("ucs").GetValueAsUnsigned()
    try:
        ch = chr(ucs)
        return f"'{ch}' (U+{ucs:04X})"
    except (ValueError, OverflowError):
        return f"U+{ucs:04X}"


def format_qpair_summary(valobj: SBValue, internal_dict, options):
    first = valobj.GetChildMemberWithName("first")
    second = valobj.GetChildMemberWithName("second")
    return f"({first.GetValue()}, {second.GetValue()})"


def format_quuid_summary(valobj: SBValue, internal_dict, options):
    data1 = valobj.GetChildMemberWithName("data1").GetValueAsUnsigned()
    data2 = valobj.GetChildMemberWithName("data2").GetValueAsUnsigned()
    data3 = valobj.GetChildMemberWithName("data3").GetValueAsUnsigned()

    data4_bytes = []
    data4 = valobj.GetChildMemberWithName("data4")
    for i in range(8):
        byte_val = data4.GetChildAtIndex(i).GetValueAsUnsigned()
        data4_bytes.append(byte_val)

    part4 = f"{data4_bytes[0]:02x}{data4_bytes[1]:02x}"
    part5 = "".join(f"{b:02x}" for b in data4_bytes[2:])

    return f"{{{data1:08x}-{data2:04x}-{data3:04x}-{part4}-{part5}}}"


def format_qsharedpointer_summary(valobj: SBValue, internal_dict, options):
    value = valobj.GetChildMemberWithName("value")
    if value.GetValueAsUnsigned() == 0:
        return "(null)"
    d = valobj.GetChildMemberWithName("d")
    if d.GetValueAsUnsigned() == 0:
        return "(null)"
    d_deref = d.deref
    strong = d_deref.GetChildMemberWithName("strongref")
    strong_val = strong.GetChildMemberWithName("_q_value").GetValueAsSigned()
    weak = d_deref.GetChildMemberWithName("weakref")
    weak_val = weak.GetChildMemberWithName("_q_value").GetValueAsSigned()
    addr = value.GetValueAsUnsigned()
    return f"0x{addr:x} (strong={strong_val}, weak={weak_val})"


def format_qweakpointer_summary(valobj: SBValue, internal_dict, options):
    d = valobj.GetChildMemberWithName("d")
    value = valobj.GetChildMemberWithName("value")
    if d.GetValueAsUnsigned() == 0 or value.GetValueAsUnsigned() == 0:
        return "(null)"
    d_deref = d.deref
    strong = d_deref.GetChildMemberWithName("strongref")
    strong_val = strong.GetChildMemberWithName("_q_value").GetValueAsSigned()
    if strong_val == 0:
        return "(expired)"
    weak = d_deref.GetChildMemberWithName("weakref")
    weak_val = weak.GetChildMemberWithName("_q_value").GetValueAsSigned()
    addr = value.GetValueAsUnsigned()
    return f"0x{addr:x} (strong={strong_val}, weak={weak_val})"


def format_qscopedpointer_summary(valobj: SBValue, internal_dict, options):
    d = valobj.GetChildMemberWithName("d")
    addr = d.GetValueAsUnsigned()
    if addr == 0:
        return "(null)"
    return f"0x{addr:x}"


def format_qpointer_summary(valobj: SBValue, internal_dict, options):
    wp = valobj.GetChildMemberWithName("wp")
    d = wp.GetChildMemberWithName("d")
    value = wp.GetChildMemberWithName("value")
    if d.GetValueAsUnsigned() == 0 or value.GetValueAsUnsigned() == 0:
        return "(null)"
    d_deref = d.deref
    strong = d_deref.GetChildMemberWithName("strongref")
    strong_val = strong.GetChildMemberWithName("_q_value").GetValueAsSigned()
    if strong_val == 0:
        return "(null)"
    addr = value.GetValueAsUnsigned()
    return f"0x{addr:x}"


def format_qvarlengtharray_summary(valobj: SBValue, internal_dict, options):
    s = valobj.GetChildMemberWithName("s").GetValueAsSigned()
    return f"Size: {s}"


class QVarLengthArraySyntheticProvider:
    def __init__(self, valobj, internal_dict):
        self.valobj = valobj
        self.element_type = valobj.type.GetUnqualifiedType().GetTemplateArgumentType(0)

    def update(self):
        self._size = self.valobj.GetChildMemberWithName("s").GetValueAsSigned()
        self._ptr = self.valobj.GetChildMemberWithName("ptr").GetValueAsUnsigned()

    def num_children(self):
        return self._size

    def has_children(self):
        return self._size > 0

    @staticmethod
    def get_child_index(name: str):
        index = name.lstrip("[").rstrip("]")
        return int(index)

    def get_child_at_index(self, index):
        if index < 0 or index >= self._size:
            return None
        element_size = self.element_type.GetByteSize()
        addr = self._ptr + index * element_size
        return self.valobj.CreateValueFromAddress(
            f"[{index}]", addr, self.element_type
        )
