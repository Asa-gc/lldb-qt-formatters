import lldb
from lldb import SBValue


def format_summary(valobj: SBValue, internal_dict, options):
    provider = SyntheticChildrenProvider(valobj.GetNonSyntheticValue(), internal_dict)
    return f"Size: {provider.size()}"


class SyntheticChildrenProvider:
    def __init__(self, valobj, internal_dict):
        self.valobj = valobj
        self.element_type = valobj.type.GetUnqualifiedType().GetTemplateArgumentType(0)
        self._node_type_name = f"QLinkedListNode<{self.element_type.name}>"
        self._node_type = valobj.target.FindFirstType(self._node_type_name)

    def size(self):
        d_ptr = self.valobj.GetChildMemberWithName("d")
        d = d_ptr.deref
        return d.GetChildMemberWithName("size").GetValueAsSigned()

    def update(self):
        d_ptr = self.valobj.GetChildMemberWithName("d")
        d = d_ptr.deref
        self._size = d.GetChildMemberWithName("size").GetValueAsSigned()

        self._nodes = []
        if self._size == 0:
            return

        # d->n is the first real node (the head's next)
        head_n = d.GetChildMemberWithName("n")
        node_ptr = head_n.GetValueAsUnsigned()

        error = lldb.SBError()
        ptr_size = self.valobj.target.GetAddressByteSize()

        for _ in range(self._size):
            if node_ptr == 0:
                break
            self._nodes.append(node_ptr)
            # Read the 'n' (next) field - first member of the node
            next_ptr = self.valobj.process.ReadPointerFromMemory(
                node_ptr, error
            )
            node_ptr = next_ptr

    def num_children(self):
        return self._size

    def has_children(self):
        return self._size > 0

    @staticmethod
    def get_child_index(name: str):
        index = name.lstrip("[").rstrip("]")
        return int(index)

    def get_child_at_index(self, index):
        if index < 0 or index >= len(self._nodes):
            return None
        node_addr = self._nodes[index]
        node = self.valobj.CreateValueFromAddress(
            f"node_{index}", node_addr, self._node_type
        )
        # Return the 't' (value) member of the node
        value = node.GetChildMemberWithName("t")
        return value.CreateValueFromData(
            f"[{index}]", value.GetData(), value.type
        )
