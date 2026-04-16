# We need to import the formatters like this - no other method will work
from .qstring import *
from .qmap import *
from .qbytearray import *
from .geometry import *
from .datetime import *
from .qvector import *
from .qlist import *
from .qhash import *
from .qlinkedlist import *
from .qvariant import *
from .misc import *
from .qjson import *


def __lldb_init_module(debugger, internal_dict):
    init_commands = [
        # === Existing: QString, QMap ===
        'type summary add --python-function lldb_qt_formatters.qstring.format_summary "QString"',
        'type summary add --summary-string "\{${var.key}: ${var.value}\}" -x "QMapNode<.+>$"',  # noqa: W605
        'type synthetic add --python-class lldb_qt_formatters.qmap.SyntheticChildrenProvider -x "QMap<.+>$"',
        'type summary add --expand --python-function lldb_qt_formatters.qmap.format_summary -x "QMap<.+>$"',

        # === QByteArray ===
        'type summary add --python-function lldb_qt_formatters.qbytearray.format_summary "QByteArray"',

        # === Geometry types ===
        'type summary add --python-function lldb_qt_formatters.geometry.format_qpoint_summary "QPoint"',
        'type summary add --python-function lldb_qt_formatters.geometry.format_qpoint_summary "QPointF"',
        'type summary add --python-function lldb_qt_formatters.geometry.format_qsize_summary "QSize"',
        'type summary add --python-function lldb_qt_formatters.geometry.format_qsize_summary "QSizeF"',
        'type summary add --python-function lldb_qt_formatters.geometry.format_qrect_summary "QRect"',
        'type summary add --python-function lldb_qt_formatters.geometry.format_qrectf_summary "QRectF"',
        'type summary add --python-function lldb_qt_formatters.geometry.format_qline_summary "QLine"',
        'type summary add --python-function lldb_qt_formatters.geometry.format_qline_summary "QLineF"',

        # === Date/Time ===
        'type summary add --python-function lldb_qt_formatters.datetime.format_qdate_summary "QDate"',
        'type summary add --python-function lldb_qt_formatters.datetime.format_qtime_summary "QTime"',

        # === QVector / QStack ===
        'type synthetic add --python-class lldb_qt_formatters.qvector.SyntheticChildrenProvider -x "QVector<.+>$"',
        'type summary add --expand --python-function lldb_qt_formatters.qvector.format_summary -x "QVector<.+>$"',
        'type synthetic add --python-class lldb_qt_formatters.qvector.SyntheticChildrenProvider -x "QStack<.+>$"',
        'type summary add --expand --python-function lldb_qt_formatters.qvector.format_summary -x "QStack<.+>$"',

        # === QList / QQueue / QStringList ===
        'type synthetic add --python-class lldb_qt_formatters.qlist.SyntheticChildrenProvider -x "QList<.+>$"',
        'type summary add --expand --python-function lldb_qt_formatters.qlist.format_summary -x "QList<.+>$"',
        'type synthetic add --python-class lldb_qt_formatters.qlist.SyntheticChildrenProvider -x "QQueue<.+>$"',
        'type summary add --expand --python-function lldb_qt_formatters.qlist.format_summary -x "QQueue<.+>$"',
        'type synthetic add --python-class lldb_qt_formatters.qlist.SyntheticChildrenProvider "QStringList"',
        'type summary add --expand --python-function lldb_qt_formatters.qlist.format_summary "QStringList"',

        # === QHash / QMultiHash ===
        'type summary add --summary-string "\{${var.key}: ${var.value}\}" -x "QHashNode<.+>$"',  # noqa: W605
        'type synthetic add --python-class lldb_qt_formatters.qhash.SyntheticChildrenProvider -x "QHash<.+>$"',
        'type summary add --expand --python-function lldb_qt_formatters.qhash.format_summary -x "QHash<.+>$"',
        'type synthetic add --python-class lldb_qt_formatters.qhash.SyntheticChildrenProvider -x "QMultiHash<.+>$"',
        'type summary add --expand --python-function lldb_qt_formatters.qhash.format_summary -x "QMultiHash<.+>$"',

        # === QSet ===
        'type synthetic add --python-class lldb_qt_formatters.qhash.QSetSyntheticChildrenProvider -x "QSet<.+>$"',
        'type summary add --expand --python-function lldb_qt_formatters.qhash.format_set_summary -x "QSet<.+>$"',

        # === QLinkedList ===
        'type synthetic add --python-class lldb_qt_formatters.qlinkedlist.SyntheticChildrenProvider -x "QLinkedList<.+>$"',
        'type summary add --expand --python-function lldb_qt_formatters.qlinkedlist.format_summary -x "QLinkedList<.+>$"',

        # === QVariant ===
        'type summary add --python-function lldb_qt_formatters.qvariant.format_summary "QVariant"',

        # === Miscellaneous types ===
        'type summary add --python-function lldb_qt_formatters.misc.format_qchar_summary "QChar"',
        'type summary add --python-function lldb_qt_formatters.misc.format_qpair_summary -x "QPair<.+>$"',
        'type summary add --python-function lldb_qt_formatters.misc.format_quuid_summary "QUuid"',

        # === QVarLengthArray ===
        'type synthetic add --python-class lldb_qt_formatters.misc.QVarLengthArraySyntheticProvider -x "QVarLengthArray<.+>$"',
        'type summary add --expand --python-function lldb_qt_formatters.misc.format_qvarlengtharray_summary -x "QVarLengthArray<.+>$"',

        # === Smart pointers ===
        'type summary add --python-function lldb_qt_formatters.misc.format_qsharedpointer_summary -x "QSharedPointer<.+>$"',
        'type summary add --python-function lldb_qt_formatters.misc.format_qweakpointer_summary -x "QWeakPointer<.+>$"',
        'type summary add --python-function lldb_qt_formatters.misc.format_qscopedpointer_summary -x "QScopedPointer<.+>$"',
        'type summary add --python-function lldb_qt_formatters.misc.format_qpointer_summary -x "QPointer<.+>$"',

        # === QJson types ===
        'type synthetic add --python-class lldb_qt_formatters.qjson.QJsonValueSyntheticProvider "QJsonValue"',
        'type summary add --expand --python-function lldb_qt_formatters.qjson.format_jsonvalue_summary "QJsonValue"',
        'type synthetic add --python-class lldb_qt_formatters.qjson.QJsonObjectSyntheticProvider "QJsonObject"',
        'type summary add --expand --python-function lldb_qt_formatters.qjson.format_jsonobject_summary "QJsonObject"',
        'type synthetic add --python-class lldb_qt_formatters.qjson.QJsonArraySyntheticProvider "QJsonArray"',
        'type summary add --expand --python-function lldb_qt_formatters.qjson.format_jsonarray_summary "QJsonArray"',
    ]
    for command in init_commands:
        debugger.HandleCommand(command)
