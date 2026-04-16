import lldb
from lldb import SBValue


def format_summary(valobj: SBValue, internal_dict, options):
    provider = SyntheticChildrenProvider(valobj.GetNonSyntheticValue(), internal_dict)
    return f"Size: {provider.size()}"


def format_set_summary(valobj: SBValue, internal_dict, options):
    provider = QSetSyntheticChildrenProvider(
        valobj.GetNonSyntheticValue(), internal_dict
    )
    return f"Size: {provider.size()}"


def _derived_node_type(hash_obj: SBValue):
    hash_type = hash_obj.type.GetUnqualifiedType()
    key_type = hash_type.GetTemplateArgumentType(0)
    value_type = hash_type.GetTemplateArgumentType(1)
    node_name = f"QHashNode<{key_type.name}, {value_type.name}>"
    return hash_obj.target.FindFirstType(node_name)


class SyntheticChildrenProvider:
    def __init__(self, valobj, internal_dict):
        self.valobj = valobj
        self.node_type = _derived_node_type(self.valobj)

    def size(self):
        d_ptr = self.valobj.GetChildMemberWithName("d")
        d = d_ptr.deref
        return d.GetChildMemberWithName("size").GetValueAsSigned()

    def update(self):
        d_ptr = self.valobj.GetChildMemberWithName("d")
        d = d_ptr.deref
        self._size = d.GetChildMemberWithName("size").GetValueAsSigned()
        num_buckets = d.GetChildMemberWithName("numBuckets").GetValueAsSigned()
        buckets = d.GetChildMemberWithName("buckets")

        self._nodes = []
        if self._size == 0:
            return

        ptr_size = self.valobj.target.GetAddressByteSize()
        buckets_addr = buckets.GetValueAsUnsigned()
        error = lldb.SBError()

        for i in range(num_buckets):
            bucket_slot = buckets_addr + i * ptr_size
            node_ptr = self.valobj.process.ReadPointerFromMemory(
                bucket_slot, error
            )
            while node_ptr != 0:
                # The first field of QHashData::Node is 'next'
                next_ptr = self.valobj.process.ReadPointerFromMemory(
                    node_ptr, error
                )
                if next_ptr != 0:
                    self._nodes.append(node_ptr)
                node_ptr = next_ptr
            if len(self._nodes) >= self._size:
                break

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
        return self.valobj.CreateValueFromAddress(
            f"[{index}]", node_addr, self.node_type
        )


class QSetSyntheticChildrenProvider:
    """Synthetic provider for QSet<T> which wraps QHash<T, QHashDummyValue>."""

    def __init__(self, valobj, internal_dict):
        self.valobj = valobj
        self._q_hash = valobj.GetChildMemberWithName("q_hash")
        self._hash_provider = SyntheticChildrenProvider(
            self._q_hash, internal_dict
        )

    def size(self):
        return self._hash_provider.size()

    def update(self):
        self._q_hash = self.valobj.GetChildMemberWithName("q_hash")
        self._hash_provider.valobj = self._q_hash
        self._hash_provider.node_type = _derived_node_type(self._q_hash)
        self._hash_provider.update()
        self._size = self._hash_provider._size

    def num_children(self):
        return self._size

    def has_children(self):
        return self._size > 0

    @staticmethod
    def get_child_index(name: str):
        index = name.lstrip("[").rstrip("]")
        return int(index)

    def get_child_at_index(self, index):
        child = self._hash_provider.get_child_at_index(index)
        if child is None:
            return None
        # Extract just the key from the QHashNode
        key = child.GetChildMemberWithName("key")
        return key.CreateValueFromData(
            f"[{index}]", key.GetData(), key.type
        )
