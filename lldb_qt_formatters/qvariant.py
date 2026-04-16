from lldb import SBError, SBValue


# QMetaType::Type enum values (Qt5)
_METATYPE_NAMES = {
    0: "UnknownType",
    1: "Bool",
    2: "Int",
    3: "UInt",
    4: "LongLong",
    5: "ULongLong",
    6: "Double",
    7: "QChar",
    8: "QVariantMap",
    9: "QVariantList",
    10: "QString",
    11: "QStringList",
    12: "QByteArray",
    13: "QBitArray",
    14: "QDate",
    15: "QTime",
    16: "QDateTime",
    17: "QUrl",
    18: "QLocale",
    19: "QRect",
    20: "QRectF",
    21: "QSize",
    22: "QSizeF",
    23: "QLine",
    24: "QLineF",
    25: "QPoint",
    26: "QPointF",
    27: "QRegExp",
    28: "QRegularExpression",
    29: "QVariantHash",
    30: "QEasingCurve",
    31: "QUuid",
    32: "QModelIndex",
    33: "LastCoreType",
    64: "QFont",
    65: "QPixmap",
    66: "QBrush",
    67: "QColor",
    68: "QPalette",
    69: "QIcon",
    70: "QImage",
    71: "QPolygon",
    72: "QRegion",
    73: "QBitmap",
    74: "QCursor",
    75: "QKeySequence",
    76: "QPen",
    77: "QTextLength",
    78: "QTextFormat",
    79: "QMatrix",
    80: "QTransform",
    81: "QMatrix4x4",
    82: "QVector2D",
    83: "QVector3D",
    84: "QVector4D",
    85: "QQuaternion",
    86: "QPolygonF",
}


def _read_inline_value(d_member, type_id):
    """Read a value stored inline in QVariant::Private::Data union."""
    data = d_member.GetChildMemberWithName("data")

    if type_id == 1:  # Bool
        val = data.GetChildMemberWithName("b")
        return "true" if val.GetValueAsUnsigned() else "false"
    elif type_id == 2:  # Int
        val = data.GetChildMemberWithName("i")
        return str(val.GetValueAsSigned())
    elif type_id == 3:  # UInt
        val = data.GetChildMemberWithName("u")
        return str(val.GetValueAsUnsigned())
    elif type_id == 4:  # LongLong
        val = data.GetChildMemberWithName("ll")
        return str(val.GetValueAsSigned())
    elif type_id == 5:  # ULongLong
        val = data.GetChildMemberWithName("ull")
        return str(val.GetValueAsUnsigned())
    elif type_id == 6:  # Double
        val = data.GetChildMemberWithName("d")
        return val.GetValue()
    elif type_id == 7:  # QChar
        val = data.GetChildMemberWithName("c")
        ucs = val.GetValueAsUnsigned()
        try:
            return f"'{chr(ucs)}'"
        except (ValueError, OverflowError):
            return f"U+{ucs:04X}"

    return None


def _read_string_from_qvariant(valobj, d_member):
    """Read a QString stored in a QVariant."""
    data = d_member.GetChildMemberWithName("data")
    is_shared = d_member.GetChildMemberWithName("is_shared").GetValueAsUnsigned()

    if is_shared:
        shared = data.GetChildMemberWithName("shared")
        ptr = shared.GetChildMemberWithName("ptr")
        str_addr = ptr.GetValueAsUnsigned()
    else:
        str_addr = data.GetChildMemberWithName("ptr").load_addr

    if str_addr == 0:
        return '""'

    qstring_type = valobj.target.FindFirstType("QString")
    if not qstring_type.IsValid():
        return None

    qstr = valobj.CreateValueFromAddress("tmp", str_addr, qstring_type)
    d_ptr = qstr.GetChildMemberWithName("d")
    arr = d_ptr.deref
    offset = arr.GetChildMemberWithName("offset").GetValueAsUnsigned()
    size = arr.GetChildMemberWithName("size").GetValueAsUnsigned()

    if size == 0:
        return '""'

    error = SBError()
    content = valobj.process.ReadMemory(
        d_ptr.GetValueAsUnsigned() + offset, size * 2, error
    )
    if error.Fail():
        return None

    return f'"{bytearray(content).decode("utf-16")}"'


def format_summary(valobj: SBValue, internal_dict, options):
    d_member = valobj.GetChildMemberWithName("d")
    type_id = d_member.GetChildMemberWithName("type").GetValueAsUnsigned()

    if type_id == 0:  # UnknownType
        return "Invalid"

    type_name = _METATYPE_NAMES.get(type_id, f"Type({type_id})")

    # Inline primitive types
    inline_val = _read_inline_value(d_member, type_id)
    if inline_val is not None:
        return f"({type_name}) {inline_val}"

    # QString
    if type_id == 10:
        str_val = _read_string_from_qvariant(valobj, d_member)
        if str_val:
            return f"({type_name}) {str_val}"

    return f"({type_name})"
