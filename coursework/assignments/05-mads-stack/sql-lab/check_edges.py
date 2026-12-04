"""Compare two queries on a small WordNet fixture whose answers can be checked by hand."""
import argparse
from pathlib import Path
import sqlite3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queries", nargs="+", type=Path)
    args = parser.parse_args()
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE words (wordid INTEGER, word TEXT);
        CREATE TABLE senses (wordid INTEGER, synsetid INTEGER);
        CREATE TABLE synsets (synsetid INTEGER, domainid INTEGER, posid TEXT);
        INSERT INTO words VALUES (1,'bank'),(2,'scale'),(3,'alone'),(4,'same domain');
        INSERT INTO synsets VALUES (10,1,'n'),(20,2,'v'),(30,1,'v');
        INSERT INTO senses VALUES
            (1,10),(1,10),(1,20),(1,20),
            (2,10),(2,20),(2,20),(3,10),(4,10),(4,30);
    """)
    expected = [
        (1, "bank", 2, 4, 2, 2, 10, 2),
        (2, "scale", 2, 3, 2, 2, 20, 2),
    ]
    columns = ["word_id", "word", "total_synsets", "total_senses", "distinct_domains",
               "distinct_posids", "top_synsetid", "top_synset_sense_count"]
    for path in args.queries:
        cursor = db.execute(path.read_text())
        names = [column[0] for column in cursor.description]
        rows = cursor.fetchall()
        if names != columns or rows != expected:
            raise ValueError(f"{path.name}: {names!r}, {rows!r}")
        print(path.name, rows)
    db.close()


if __name__ == "__main__":
    main()
