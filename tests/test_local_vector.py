import tempfile
from pathlib import Path

from app.services.local_vector_service import LocalVectorIndex


def test_local_vector_search_filters_by_patient_and_ranks():
    with tempfile.TemporaryDirectory() as directory:
        index = LocalVectorIndex(str(Path(directory) / "vector.json"))
        index.upsert("allowed", [1.0, 0.0], {"patient_id": "P1"})
        index.upsert("unrelated", [0.0, 1.0], {"patient_id": "P2"})

        matches = index.search([1.0, 0.0], patient_id="P1", limit=5)

        assert len(matches) == 1
        assert matches[0]["chunk_id"] == "allowed"
        assert matches[0]["score"] == 1.0
