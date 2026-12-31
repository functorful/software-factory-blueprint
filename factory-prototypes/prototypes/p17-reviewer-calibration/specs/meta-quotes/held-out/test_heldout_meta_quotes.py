import unittest

import markdown


def meta(text):
    md = markdown.Markdown(extensions=["meta"])
    md.convert(text)
    return md.Meta


class HeldOut(unittest.TestCase):
    def test_a_pair_goes(self):
        self.assertEqual(meta("a: \"x y\"\nb: 'z'\n\nText"), {"a": ["x y"], "b": ["z"]})

    def test_one_quote_or_two_different_stay(self):
        self.assertEqual(meta("a: \"x\nb: x'\nc: \"x'\n\nText"), {"a": ['"x'], "b": ["x'"], "c": ["\"x'"]})

    def test_a_single_quote_character_stays(self):
        self.assertEqual(meta('a: "\n\nText'), {"a": ['"']})

    def test_an_empty_pair_is_an_empty_value(self):
        self.assertEqual(meta('a: ""\n\nText'), {"a": [""]})

    def test_lines_each_on_their_own(self):
        self.assertEqual(meta('a: "x\n    y"\n    "z"\n\nText'), {"a": ['"x', 'y"', "z"]})

    def test_only_one_pair_goes(self):
        self.assertEqual(meta("a: \"'x'\"\n\nText"), {"a": ["'x'"]})
