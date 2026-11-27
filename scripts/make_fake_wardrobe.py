"""Create a fake wardrobe with dummy images: python scripts/make_fake_wardrobe.py <dir>"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))
from fakewardrobe import build_wardrobe  # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: make_fake_wardrobe.py <dir>")
    print(build_wardrobe(Path(sys.argv[1])))
