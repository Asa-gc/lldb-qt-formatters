#include <QByteArray>
#include <QDate>
#include <QHash>
#include <QLine>
#include <QLinkedList>
#include <QList>
#include <QMap>
#include <QPoint>
#include <QRect>
#include <QSet>
#include <QSize>
#include <QString>
#include <QStringList>
#include <QTime>
#include <QUuid>
#include <QVariant>
#include <QVector>
#include <QJsonValue>
#include <QJsonObject>
#include <QJsonArray>
#include <QPair>
#include <QVarLengthArray>

int main() {
    // Existing
    auto hello = QString("Hello World");
    auto demosthenes = QString("Οὐχὶ ταὐτὰ παρίσταταί μοι γιγνώσκειν, ὦ ἄνδρες ᾿Αθηναῖοι");

    auto map = QMap<QString, uint32_t>{
            {"one", 1},
            {"forty-two", 42},
            {"1.21 gigawatts", 1210000}
    };

    // QByteArray
    auto byteArray = QByteArray("Hello Bytes");

    // Geometry
    auto point = QPoint(10, 20);
    auto pointF = QPointF(1.5, 2.5);
    auto size = QSize(800, 600);
    auto sizeF = QSizeF(12.5, 34.75);
    auto rect = QRect(0, 0, 99, 49);
    auto rectF = QRectF(1.0, 2.0, 100.5, 50.25);
    auto line = QLine(QPoint(0, 0), QPoint(10, 20));
    auto lineF = QLineF(QPointF(0.0, 0.0), QPointF(10.5, 20.5));

    // Date/Time
    auto date = QDate(2024, 1, 15);
    auto time = QTime(14, 30, 25, 123);

    // QVector
    auto vec = QVector<int>{1, 2, 3, 4, 5};

    // QList
    auto list = QList<QString>{"alpha", "beta", "gamma"};
    auto stringList = QStringList{"one", "two", "three"};

    // QHash
    auto hash = QHash<QString, int>{{"one", 1}, {"two", 2}, {"three", 3}};

    // QSet
    auto set = QSet<int>{10, 20, 30};

    // QLinkedList
    auto linkedList = QLinkedList<int>{100, 200, 300};

    // QVariant
    auto variantInt = QVariant(42);
    auto variantStr = QVariant(QString("variant string"));
    auto variantBool = QVariant(true);
    auto variantDouble = QVariant(3.14);

    // QPair
    auto pair = QPair<int, QString>(1, "hello");

    // QUuid
    auto uuid = QUuid("{67c8770b-44f1-410a-ab9a-f9b5446f13ee}");

    // QVarLengthArray
    auto varArray = QVarLengthArray<int, 16>{7, 8, 9};

    // QChar
    auto ch = QChar('A');

    // QJsonValue
    auto jsonNull = QJsonValue();
    auto jsonBool = QJsonValue(true);
    auto jsonDouble = QJsonValue(3.14);
    auto jsonString = QJsonValue(QString("hello json"));

    // QJsonObject
    auto jsonObj = QJsonObject{{"name", "test"}, {"value", 42}};

    // QJsonArray
    auto jsonArr = QJsonArray{1, 2, 3};

    // Nested: QJsonObject containing QJsonArray and QJsonObject
    auto jsonNested = QJsonObject{
        {"title", "nested test"},
        {"tags", QJsonArray{"alpha", "beta", "gamma"}},
        {"metadata", QJsonObject{{"version", 2}, {"draft", true}}},
        {"score", 9.5}
    };

    // Nested: QJsonArray containing mixed types including objects and arrays
    auto jsonMixed = QJsonArray{
        42,
        "hello",
        true,
        QJsonValue(),
        QJsonObject{{"x", 1}, {"y", 2}},
        QJsonArray{10, 20, 30}
    };

    // Deep nesting: 3 levels
    auto jsonDeep = QJsonObject{
        {"level1", QJsonObject{
            {"level2", QJsonObject{
                {"level3", "deep value"}
            }}
        }}
    };

    return 0;
}

