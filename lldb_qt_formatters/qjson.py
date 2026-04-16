import struct

import lldb
from lldb import SBError, SBValue


# QCborValue::Type enum values (Qt 5.15)
_CBOR_INTEGER = 0x00       # 0
_CBOR_STRING = 0x60        # 96
_CBOR_ARRAY = 0x80         # 128
_CBOR_MAP = 0xa0           # 160
_CBOR_FALSE = 0x114        # 276 = 0x100 + 20
_CBOR_TRUE = 0x115         # 277 = 0x100 + 21
_CBOR_NULL = 0x116         # 278 = 0x100 + 22
_CBOR_UNDEFINED = 0x117    # 279 = 0x100 + 23
_CBOR_DOUBLE = 0x202       # 514

# QtCbor::Element::ValueFlag
_FLAG_IS_CONTAINER = 0x0001
_FLAG_HAS_BYTE_DATA = 0x0002
_FLAG_STRING_IS_UTF16 = 0x0004
_FLAG_STRING_IS_ASCII = 0x0008

_ELEMENT_SIZE = 16   # Q_STATIC_ASSERT(sizeof(Element) == 16)
_BYTEDATA_HDR = 4    # sizeof(QtCbor::ByteData) == sizeof(int)


# ------------------------------------------------------------------
# Raw-memory helpers – independent of QCborContainerPrivate debug info
# ------------------------------------------------------------------
#
# QCborContainerPrivate layout (inherits QSharedData):
#   offset 0 : QAtomicInt ref          [4]
#   offset 4 : int        usedData     [4]
#   offset 8 : QByteArray data         [ptr_size]  (only member is `d` ptr)
#   offset 8+ptr_size : QVector<Element> elements [ptr_size]
#
# QArrayData (used by both QByteArray and QVector):
#   offset 0 : ref   (int)        [4]
#   offset 4 : size  (int)        [4]
#   offset 8 : alloc (uint)       [4]
#   offset 12: capacityReserved   [4]
#   offset 16: offset (qptrdiff)  [ptr_size]
#

def _get_container_ptr(valobj, member_name):
    """Get QCborContainerPrivate* from an ESDP member of valobj."""
    esdp = valobj.GetChildMemberWithName(member_name)
    raw_ptr = esdp.GetChildMemberWithName("d")
    return raw_ptr.GetValueAsUnsigned()


def _read_ptr(process, addr, ptr_size):
    """Read a pointer from target memory."""
    error = SBError()
    if ptr_size == 8:
        raw = process.ReadMemory(addr, 8, error)
        if error.Fail():
            return 0
        return struct.unpack("<Q", bytearray(raw))[0]
    else:
        raw = process.ReadMemory(addr, 4, error)
        if error.Fail():
            return 0
        return struct.unpack("<I", bytearray(raw))[0]


def _read_i32(process, addr):
    error = SBError()
    raw = process.ReadMemory(addr, 4, error)
    if error.Fail():
        return 0
    return struct.unpack("<i", bytearray(raw))[0]


def _read_ptrdiff(process, addr, ptr_size):
    error = SBError()
    raw = process.ReadMemory(addr, ptr_size, error)
    if error.Fail():
        return 0
    if ptr_size == 8:
        return struct.unpack("<q", bytearray(raw))[0]
    return struct.unpack("<i", bytearray(raw))[0]


def _arraydata_info(process, arraydata_addr, ptr_size):
    """From a QArrayData*, return (size, data_start_addr)."""
    if arraydata_addr == 0:
        return (0, 0)
    size = _read_i32(process, arraydata_addr + 4)
    offset = _read_ptrdiff(process, arraydata_addr + 16, ptr_size)
    return (size, arraydata_addr + offset)


def _container_info(process, container_addr, ptr_size):
    """Read QCborContainerPrivate via raw offsets.

    Returns (data_base, elem_count, elem_base).
    """
    if container_addr == 0:
        return (0, 0, 0)

    # data.d is at container + 8
    data_d = _read_ptr(process, container_addr + 8, ptr_size)
    _, data_base = _arraydata_info(process, data_d, ptr_size)

    # elements.d is at container + 8 + ptr_size
    elem_d = _read_ptr(process, container_addr + 8 + ptr_size, ptr_size)
    elem_count, elem_base = _arraydata_info(process, elem_d, ptr_size)

    return (data_base, elem_count, elem_base)


def _read_element(process, elem_base, index):
    """Read QtCbor::Element[index]. Returns (value, type, flags)."""
    addr = elem_base + index * _ELEMENT_SIZE
    error = SBError()
    data = process.ReadMemory(addr, _ELEMENT_SIZE, error)
    if error.Fail():
        return (0, -1, 0)
    raw = bytearray(data)
    value = struct.unpack("<q", raw[0:8])[0]
    type_val = struct.unpack("<i", raw[8:12])[0]
    flags = struct.unpack("<I", raw[12:16])[0]
    return (value, type_val, flags)


def _read_string(process, data_base, elem_value, elem_flags):
    """Read a string from container->data at the given element offset."""
    if not (elem_flags & _FLAG_HAS_BYTE_DATA) or data_base == 0:
        return None

    error = SBError()
    bd_addr = data_base + elem_value

    str_len = _read_i32(process, bd_addr)
    if str_len <= 0:
        return ""

    raw = process.ReadMemory(bd_addr + _BYTEDATA_HDR, str_len, error)
    if error.Fail():
        return None

    if elem_flags & _FLAG_STRING_IS_UTF16:
        return bytearray(raw).decode("utf-16-le")
    elif elem_flags & _FLAG_STRING_IS_ASCII:
        return bytearray(raw).decode("latin-1")
    return bytearray(raw).decode("utf-8")


def _format_element(process, data_base, val, typ, flags):
    """One-line display for any Element."""
    if typ == _CBOR_NULL:
        return "null"
    if typ == _CBOR_TRUE:
        return "true"
    if typ == _CBOR_FALSE:
        return "false"
    if typ == _CBOR_INTEGER:
        return str(val)
    if typ == _CBOR_DOUBLE:
        dbl = struct.unpack("<d", struct.pack("<q", val))[0]
        if dbl == int(dbl) and abs(dbl) < 1e15:
            return str(int(dbl))
        return str(dbl)
    if typ == _CBOR_STRING:
        s = _read_string(process, data_base, val, flags)
        return f'"{s}"' if s is not None else '""'
    if typ == _CBOR_ARRAY:
        return "Array[...]"
    if typ == _CBOR_MAP:
        return "Object{...}"
    return "?"


# ------------------------------------------------------------------
# Build children as QJsonValue SBValues
# ------------------------------------------------------------------

def _make_jsonvalue_bytes(n_val, d_ptr, t_val, ptr_size):
    """Raw bytes for QJsonValue {qint64 n, ESDP d, int t, pad}."""
    data = struct.pack("<q", n_val)
    data += struct.pack("<Q" if ptr_size == 8 else "<I", d_ptr)
    data += struct.pack("<i", t_val)
    total = 8 + ptr_size + 4
    pad = (ptr_size - (total % ptr_size)) % ptr_size
    data += b'\x00' * pad
    return data


def _make_jsonvalue_child(valobj, name, n_val, d_ptr, t_val):
    """Create a typed QJsonValue SBValue so formatters + providers apply."""
    target = valobj.target
    jv_type = target.FindFirstType("QJsonValue")
    if not jv_type.IsValid():
        return None
    ptr_size = target.GetAddressByteSize()
    raw = _make_jsonvalue_bytes(n_val, d_ptr, t_val, ptr_size)
    sb = lldb.SBData()
    sb.SetData(SBError(), raw, target.GetByteOrder(), ptr_size)
    return valobj.CreateValueFromData(name, sb, jv_type)


def _text_child(valobj, name, text):
    """Fallback: create a char[] child with a display string."""
    target = valobj.target
    ptr_size = target.GetAddressByteSize()
    sb = lldb.SBData.CreateDataFromCString(
        target.GetByteOrder(), ptr_size, text
    )
    return valobj.CreateValueFromData(
        name, sb,
        target.GetBasicType(lldb.eBasicTypeChar).GetArrayType(len(text)),
    )


def _build_child(valobj, name, elem_idx, elem_base, data_base, container_ptr):
    """Build one QJsonValue child from element[elem_idx] with given name."""
    process = valobj.process
    val, typ, flags = _read_element(process, elem_base, elem_idx)

    # Replicate QCborContainerPrivate::valueAt() to set (n, d, t):
    if flags & _FLAG_IS_CONTAINER:
        d = struct.unpack("<Q", struct.pack("<q", val))[0]
        child = _make_jsonvalue_child(valobj, name, -1, d, typ)
    elif flags & _FLAG_HAS_BYTE_DATA:
        child = _make_jsonvalue_child(
            valobj, name, elem_idx, container_ptr, typ
        )
    else:
        child = _make_jsonvalue_child(valobj, name, val, 0, typ)

    if child and child.IsValid():
        return child
    # Fallback: text display
    display = _format_element(process, data_base, val, typ, flags)
    return _text_child(valobj, name, display)


# ------------------------------------------------------------------
# QJsonValue  summary + synthetic provider
# ------------------------------------------------------------------

def format_jsonvalue_summary(valobj: SBValue, internal_dict, options):
    try:
        valobj = valobj.GetNonSyntheticValue()
        process = valobj.process
        ptr_size = valobj.target.GetAddressByteSize()

        t = valobj.GetChildMemberWithName("t").GetValueAsSigned()
        n = valobj.GetChildMemberWithName("n")

        if t == _CBOR_NULL:
            return "null"
        if t == _CBOR_UNDEFINED:
            return "undefined"
        if t == _CBOR_TRUE:
            return "true"
        if t == _CBOR_FALSE:
            return "false"
        if t == _CBOR_INTEGER:
            return str(n.GetValueAsSigned())
        if t == _CBOR_DOUBLE:
            dbl = struct.unpack("<d", struct.pack("<q", n.GetValueAsSigned()))[0]
            if dbl == int(dbl) and abs(dbl) < 1e15:
                return str(int(dbl))
            return str(dbl)

        container_addr = _get_container_ptr(valobj, "d")
        if container_addr == 0:
            if t == _CBOR_STRING:
                return '""'
            if t == _CBOR_ARRAY:
                return "Array[]"
            if t == _CBOR_MAP:
                return "Object{}"
            return f"QJsonValue(type={t})"

        data_base, elem_count, elem_base = _container_info(
            process, container_addr, ptr_size
        )

        if t == _CBOR_STRING:
            n_val = n.GetValueAsSigned()
            idx = n_val if 0 <= n_val < elem_count else 0
            val, _, flags = _read_element(process, elem_base, idx)
            s = _read_string(process, data_base, val, flags)
            return f'"{s}"' if s is not None else '""'
        if t == _CBOR_ARRAY:
            return f"Array[{elem_count}]"
        if t == _CBOR_MAP:
            return "Object{" + str(elem_count // 2) + "}"

        return f"QJsonValue(type={t})"
    except Exception:
        return "QJsonValue(?)"


class QJsonValueSyntheticProvider:
    def __init__(self, valobj, internal_dict):
        self.valobj = valobj
        self._children = []
        self._name_to_idx = {}

    def update(self):
        self._children = []
        self._name_to_idx = {}
        try:
            t = self.valobj.GetChildMemberWithName("t").GetValueAsSigned()
            if t not in (_CBOR_ARRAY, _CBOR_MAP):
                return

            process = self.valobj.process
            ptr_size = self.valobj.target.GetAddressByteSize()
            container_addr = _get_container_ptr(self.valobj, "d")
            if container_addr == 0:
                return

            data_base, elem_count, elem_base = _container_info(
                process, container_addr, ptr_size
            )
            if elem_count == 0 or elem_base == 0:
                return

            if t == _CBOR_ARRAY:
                for i in range(elem_count):
                    child = _build_child(
                        self.valobj, f"[{i}]", i, elem_base,
                        data_base, container_addr
                    )
                    self._children.append(child)

            elif t == _CBOR_MAP:
                pairs = elem_count // 2
                for i in range(pairs):
                    ki = i * 2
                    vi = ki + 1
                    kval, ktyp, kflags = _read_element(
                        process, elem_base, ki
                    )
                    key_str = f"[{i}]"
                    if ktyp == _CBOR_STRING:
                        s = _read_string(
                            process, data_base, kval, kflags
                        )
                        if s:
                            key_str = s
                    self._name_to_idx[key_str] = i
                    child = _build_child(
                        self.valobj, key_str, vi, elem_base,
                        data_base, container_addr
                    )
                    self._children.append(child)
        except Exception:
            self._children = []

    def num_children(self):
        return len(self._children)

    def has_children(self):
        return len(self._children) > 0

    def get_child_index(self, name: str):
        if hasattr(self, '_name_to_idx') and name in self._name_to_idx:
            return self._name_to_idx[name]
        try:
            return int(name.lstrip("[").rstrip("]"))
        except ValueError:
            return -1

    def get_child_at_index(self, index):
        if 0 <= index < len(self._children):
            return self._children[index]
        return None


# ------------------------------------------------------------------
# QJsonArray
# ------------------------------------------------------------------

def format_jsonarray_summary(valobj: SBValue, internal_dict, options):
    try:
        valobj = valobj.GetNonSyntheticValue()
        process = valobj.process
        ptr_size = valobj.target.GetAddressByteSize()
        addr = _get_container_ptr(valobj, "a")
        _, count, _ = _container_info(process, addr, ptr_size)
        return f"Size: {count}"
    except Exception:
        return "QJsonArray(?)"


class QJsonArraySyntheticProvider:
    def __init__(self, valobj, internal_dict):
        self.valobj = valobj
        self._children = []
        self._name_to_idx = {}

    def update(self):
        self._children = []
        self._name_to_idx = {}
        try:
            process = self.valobj.process
            ptr_size = self.valobj.target.GetAddressByteSize()
            container_addr = _get_container_ptr(self.valobj, "a")
            if container_addr == 0:
                return
            data_base, elem_count, elem_base = _container_info(
                process, container_addr, ptr_size
            )
            for i in range(elem_count):
                child = _build_child(
                    self.valobj, f"[{i}]", i, elem_base,
                    data_base, container_addr
                )
                self._children.append(child)
        except Exception:
            self._children = []

    def num_children(self):
        return len(self._children)

    def has_children(self):
        return len(self._children) > 0

    def get_child_index(self, name: str):
        if hasattr(self, '_name_to_idx') and name in self._name_to_idx:
            return self._name_to_idx[name]
        try:
            return int(name.lstrip("[").rstrip("]"))
        except ValueError:
            return -1

    def get_child_at_index(self, index):
        if 0 <= index < len(self._children):
            return self._children[index]
        return None


# ------------------------------------------------------------------
# QJsonObject
# ------------------------------------------------------------------

def format_jsonobject_summary(valobj: SBValue, internal_dict, options):
    try:
        valobj = valobj.GetNonSyntheticValue()
        process = valobj.process
        ptr_size = valobj.target.GetAddressByteSize()
        addr = _get_container_ptr(valobj, "o")
        _, count, _ = _container_info(process, addr, ptr_size)
        return f"Size: {count // 2}"
    except Exception:
        return "QJsonObject(?)"


class QJsonObjectSyntheticProvider:
    def __init__(self, valobj, internal_dict):
        self.valobj = valobj
        self._children = []
        self._name_to_idx = {}

    def update(self):
        self._children = []
        self._name_to_idx = {}
        try:
            process = self.valobj.process
            ptr_size = self.valobj.target.GetAddressByteSize()
            container_addr = _get_container_ptr(self.valobj, "o")
            if container_addr == 0:
                return
            data_base, elem_count, elem_base = _container_info(
                process, container_addr, ptr_size
            )
            pairs = elem_count // 2
            for i in range(pairs):
                ki = i * 2
                vi = ki + 1
                kval, ktyp, kflags = _read_element(
                    process, elem_base, ki
                )
                key_str = f"[{i}]"
                if ktyp == _CBOR_STRING:
                    s = _read_string(process, data_base, kval, kflags)
                    if s:
                        key_str = s
                self._name_to_idx[key_str] = i
                child = _build_child(
                    self.valobj, key_str, vi, elem_base,
                    data_base, container_addr
                )
                self._children.append(child)
        except Exception:
            self._children = []

    def num_children(self):
        return len(self._children)

    def has_children(self):
        return len(self._children) > 0

    def get_child_index(self, name: str):
        if hasattr(self, '_name_to_idx') and name in self._name_to_idx:
            return self._name_to_idx[name]
        try:
            return int(name.lstrip("[").rstrip("]"))
        except ValueError:
            return -1

    def get_child_at_index(self, index):
        if 0 <= index < len(self._children):
            return self._children[index]
        return None
