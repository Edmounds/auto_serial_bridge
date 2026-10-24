import importlib.util
from pathlib import Path


SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
SPEC = importlib.util.spec_from_file_location(
    "checksum_build_matrix", SCRIPTS_DIR / "checksum_build_matrix.py"
)
matrix = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(matrix)


def test_runs_all_supported_algorithms():
    results = matrix.run_checksum_build_matrix()
    summaries = [
        (
            result["algorithm"],
            result["build_returncode"],
            result["ctest_returncode"],
        )
        for result in results
    ]

    assert [result["algorithm"] for result in results] == matrix.SUPPORTED_ALGOS, summaries
    assert all(result["build_returncode"] == 0 for result in results), summaries
    assert all(result["ctest_returncode"] == 0 for result in results), summaries
