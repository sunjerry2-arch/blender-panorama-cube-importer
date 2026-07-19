"""Blender-independent filename discovery for cubemap faces."""

from pathlib import Path


FACE_KEYS = ("f", "b", "l", "r", "u", "d")
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png"}


class PanoramaFileError(ValueError):
    """Raised when a complete, unambiguous cubemap set cannot be found."""


def discover_faces(selected_path):
    """Return ``{face_key: Path}`` for the set containing selected_path.

    A valid filename ends in ``_<direction>`` before its extension, for example
    ``pano_f.jpg``. Matching is case-insensitive and all six images must share
    the same prefix. Mixed supported extensions are accepted.
    """

    selected = Path(selected_path)
    if not selected.is_file():
        raise PanoramaFileError("选择的图片不存在")
    if selected.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise PanoramaFileError("仅支持 JPG、JPEG 和 PNG 图片")

    stem = selected.stem
    if len(stem) < 3 or stem[-2] != "_" or stem[-1].lower() not in FACE_KEYS:
        raise PanoramaFileError(
            "文件名必须以 _f、_b、_l、_r、_u 或 _d 结尾，例如 pano_f.jpg"
        )

    prefix = stem[:-2].casefold()
    matches = {key: [] for key in FACE_KEYS}
    for candidate in selected.parent.iterdir():
        if not candidate.is_file() or candidate.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        candidate_stem = candidate.stem
        if len(candidate_stem) < 3 or candidate_stem[-2] != "_":
            continue
        key = candidate_stem[-1].lower()
        if key in matches and candidate_stem[:-2].casefold() == prefix:
            matches[key].append(candidate)

    duplicates = [key for key, paths in matches.items() if len(paths) > 1]
    if duplicates:
        labels = ", ".join(f"_{key}" for key in duplicates)
        raise PanoramaFileError(f"同一方向发现多张图片：{labels}")

    missing = [key for key, paths in matches.items() if not paths]
    if missing:
        labels = ", ".join(f"_{key}" for key in missing)
        raise PanoramaFileError(f"缺少全景面：{labels}")

    return {key: matches[key][0] for key in FACE_KEYS}
