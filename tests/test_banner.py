import importlib.util
import os
import struct
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_script():
    spec = importlib.util.spec_from_file_location("render_banner", os.path.join(ROOT, "tools", "render_banner.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BannerFiles(unittest.TestCase):
    def test_committed_banners_are_what_the_script_renders(self):
        script = load_script()
        for name, data in script.outputs().items():
            with open(os.path.join(ROOT, "docs", "assets", name), "rb") as fh:
                self.assertEqual(fh.read(), data, "%s differs from tools/render_banner.py; run it and commit" % name)

    def test_sizes(self):
        script = load_script()
        files = script.outputs()
        for name, scale in (("banner.png", 1), ("banner@2x.png", 2)):
            width, height = struct.unpack(">II", files[name][16:24])
            self.assertEqual((width, height), (1280 * scale, 320 * scale))

    def test_text_is_large_enough_to_read_at_a_third_of_the_width(self):
        script = load_script()
        # The profile page shows banners about 330 px wide (0.26x): the title must stay above 48 px and the
        # subtitle above 24 px in the 1280 px file.
        self.assertGreaterEqual(script.TITLE_SIZE * 0.5, 48)
        self.assertGreaterEqual(script.SUBTITLE_SIZE, 24)


if __name__ == "__main__":
    unittest.main()
