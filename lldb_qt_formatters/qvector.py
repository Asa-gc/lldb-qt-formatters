from lldb import SBValue


def format_summary(valobj: SBValue, internal_dict, options):
    provider = SyntheticChildrenProvider(valobj.GetNonSyntheticValue(), internal_dict)
    return f"Size: {provider.size()}"


class SyntheticChildrenProvider:
    def __init__(self, valobj, internal_dict):
        self.valobj = valobj
        self.element_type = valobj.type.GetUnqualifiedType().GetTemplateArgumentType(0)

    def size(self):
        d_ptr = self.valobj.GetChildMemberWithName("d")
        d = d_ptr.deref
        return d.GetChildMemberWithName("size").GetValueAsSigned()

    def update(self):
        d_ptr = self.valobj.GetChildMemberWithName("d")
        d = d_ptr.deref
        self._size = d.GetChildMemberWithName("size").GetValueAsSigned()
        offset = d.GetChildMemberWithName("offset").GetValueAsUnsigned()
        self._base_addr = d_ptr.GetValueAsUnsigned() + offset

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
        addr = self._base_addr + index * element_size
        return self.valobj.CreateValueFromAddress(
            f"[{index}]", addr, self.element_type
        )
