import lldb
from lldb import SBValue


def format_summary(valobj: SBValue, internal_dict, options):
    provider = SyntheticChildrenProvider(valobj.GetNonSyntheticValue(), internal_dict)
    return f"Size: {provider.size()}"


class SyntheticChildrenProvider:
    def __init__(self, valobj, internal_dict):
        self.valobj = valobj
        self.element_type = self._get_element_type()
        ptr_size = valobj.target.GetAddressByteSize()
        # QList stores values directly in the void* slot when sizeof(T) <= sizeof(void*)
        # and the type is trivially relocatable. For safety, we use size comparison.
        self._is_large = self.element_type.GetByteSize() > ptr_size

    def _get_element_type(self):
        type_name = self.valobj.type.GetUnqualifiedType().name
        if type_name == "QStringList":
            return self.valobj.target.FindFirstType("QString")
        return self.valobj.type.GetUnqualifiedType().GetTemplateArgumentType(0)

    def size(self):
        d_ptr = self.valobj.GetChildMemberWithName("d")
        d = d_ptr.deref
        begin = d.GetChildMemberWithName("begin").GetValueAsSigned()
        end = d.GetChildMemberWithName("end").GetValueAsSigned()
        return end - begin

    def update(self):
        d_ptr = self.valobj.GetChildMemberWithName("d")
        d = d_ptr.deref
        self._begin = d.GetChildMemberWithName("begin").GetValueAsSigned()
        end = d.GetChildMemberWithName("end").GetValueAsSigned()
        self._size = end - self._begin
        self._array = d.GetChildMemberWithName("array")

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

        ptr_size = self.valobj.target.GetAddressByteSize()
        array_addr = self._array.GetValueAsUnsigned()
        slot_addr = array_addr + (self._begin + index) * ptr_size

        if self._is_large:
            # Slot contains a pointer to the value (Node->v pattern)
            error = lldb.SBError()
            ptr = self.valobj.process.ReadPointerFromMemory(slot_addr, error)
            if error.Fail():
                return None
            return self.valobj.CreateValueFromAddress(
                f"[{index}]", ptr, self.element_type
            )
        else:
            # Value stored directly in the slot
            return self.valobj.CreateValueFromAddress(
                f"[{index}]", slot_addr, self.element_type
            )
