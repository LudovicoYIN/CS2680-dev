"""Build a tiny RDF graph and check three department-size boundary cases."""
from argparse import ArgumentParser
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, XSD

U = Namespace("http://university.org/ontology/")


def university_graph():
    graph = Graph()
    for dept, country, size in [("A", "ES", 10), ("B", "US", 11), ("C", "FR", 6), ("D", "CH", 5)]:
        school, department, course = U["School" + dept], U["Dept" + dept], U["Course" + dept]
        graph.add((school, U.locatedInCountry, Literal(country)))
        graph.add((department, U.belongsTo, school))
        graph.add((course, U.isTaughtIn, department))
        for i in range(size):
            student = U[f"Student{dept}{i}"]
            graph.add((student, U.isEnrolledIn, course))
            graph.add((student, U.hasEnrollmentDate, Literal("2025-08-16", datatype=XSD.date)))

    # A still has only ten current students, despite three extra rows on a naive join.
    graph.add((U.CourseA2, U.isTaughtIn, U.DeptA))
    graph.add((U.StudentA0, U.isEnrolledIn, U.CourseA2))
    graph.add((U.Upcoming, U.isEnrolledIn, U.CourseA))
    graph.add((U.Upcoming, U.hasEnrollmentDate, Literal("2025-08-17", datatype=XSD.date)))
    graph.add((U.Graduate, U.isEnrolledIn, U.CourseA))
    graph.add((U.Graduate, U.hasEnrollmentDate, Literal("2024-01-01", datatype=XSD.date)))
    graph.add((U.Graduate, U.hasGraduationDate, Literal("2025-08-16", datatype=XSD.date)))

    for label, role, departments in [
        ("Ten", "Professor of Arts", "A"), ("Joint", "Professor of Arts", "AB"),
        ("Split", "Professor of Arts", "CD"), ("Outside", "Professor of Arts", "B"),
        ("Assistant", "Assistant Professor of Arts", "AB"),
    ]:
        professor = U[label]
        graph.add((professor, RDF.type, U.Person))
        graph.add((professor, U.hasName, Literal(label)))
        graph.add((professor, U.role, Literal(role)))
        for dept in departments:
            graph.add((professor, U.worksIn, U["Dept" + dept]))
    return graph


def evaluate(path):
    rows = university_graph().query(path.read_text())
    return {str(row.professorName): sorted(str(row.countries).split(", ")) for row in rows}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("query", type=Path)
    result = evaluate(parser.parse_args().query)
    print(result)
    raise SystemExit(result != {"Joint": ["ES", "US"]})
