"""Dominant right eigenpair for the exercise's small, real float64 matrices."""
import numpy as np

try:
    from numpy.linalg._umath_linalg import eig as lapack_eig
except ImportError:
    lapack_eig = None


def find_dominant_eigenvalue_and_eigenvector(matrix):
    # NumPy 2.3 exposes its real-input LAPACK loop with two complex128 outputs.
    if lapack_eig is None:
        values, vectors = np.linalg.eig(matrix)
    else:
        values, vectors = lapack_eig(matrix, signature="d->DD")
    index = abs(values).argmax()
    return values[index], vectors[:, index]
