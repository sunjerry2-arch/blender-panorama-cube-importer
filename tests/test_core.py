import importlib.util
import tempfile
import unittest
from pathlib import Path


CORE_PATH = Path(__file__).parents[1] / "panorama_cube_importer" / "core.py"
SPEC = importlib.util.spec_from_file_location("panorama_core", CORE_PATH)
CORE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CORE)


class DiscoverFacesTests(unittest.TestCase):
    def make_set(self, folder, prefix="pano", extension=".jpg"):
        for key in CORE.FACE_KEYS:
            (folder / f"{prefix}_{key}{extension}").touch()

    def test_discovers_complete_set_from_any_face(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            self.make_set(folder)
            result = CORE.discover_faces(folder / "pano_r.jpg")
            self.assertEqual(set(result), set(CORE.FACE_KEYS))
            self.assertEqual(result["u"].name, "pano_u.jpg")

    def test_matching_is_case_insensitive(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            self.make_set(folder, prefix="PANO", extension=".JPG")
            result = CORE.discover_faces(folder / "PANO_F.JPG")
            self.assertEqual(result["d"].name, "PANO_d.JPG")

    def test_reports_missing_face(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            self.make_set(folder)
            (folder / "pano_u.jpg").unlink()
            with self.assertRaisesRegex(CORE.PanoramaFileError, "_u"):
                CORE.discover_faces(folder / "pano_f.jpg")

    def test_rejects_ambiguous_duplicate_face(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            self.make_set(folder)
            (folder / "pano_f.png").touch()
            with self.assertRaisesRegex(CORE.PanoramaFileError, "_f"):
                CORE.discover_faces(folder / "pano_f.jpg")


if __name__ == "__main__":
    unittest.main()
