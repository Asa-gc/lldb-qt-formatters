from lldb import SBError, SBValue


def format_summary(valobj: SBValue, internal_dict, options):
    if not valobj.process:
        return "Unknown"

    data_member = valobj.GetChildMemberWithName("d")
    array_member = data_member.deref

    offset_in_bytes = array_member.GetChildMemberWithName("offset").GetValueAsUnsigned()
    size = array_member.GetChildMemberWithName("size").GetValueAsUnsigned()
    address = data_member.GetValueAsUnsigned()

    if size == 0:
        return '""'

    error = SBError()
    content = valobj.process.ReadMemory(address + offset_in_bytes, size, error)
    if error.Fail():
        return "Unknown"

    try:
        text = bytearray(content).decode("utf-8")
    except UnicodeDecodeError:
        text = bytearray(content).decode("latin-1")

    return f'"{text}"'
