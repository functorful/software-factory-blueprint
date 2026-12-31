import re
import unittest

import markdown

TWO = "Apple\n:   A fruit.\n\nApple\n:   A company.\n\nApple\n:   A record label."


def convert(text, value=True):
    return markdown.markdown(text, extensions=["def_list"], extension_configs={"def_list": {"term_ids": value}})


def ids(text):
    return re.findall(r'<dt id="([^"]*)"', convert(text))


class HeldOut(unittest.TestCase):
    def test_words_and_capitals(self):
        self.assertEqual(ids("Big Red Bus\n:   x"), ["big-red-bus"])

    def test_three_of_the_same(self):
        self.assertEqual(ids(TWO), ["apple", "apple_1", "apple_2"])

    def test_accents_as_in_headings(self):
        self.assertEqual(ids("Caf\u00e9 cr\u00e8me\n:   x"), ["cafe-creme"])

    def test_code_in_a_term(self):
        self.assertEqual(ids("The `end` tag\n:   x"), ["the-end-tag"])

    def test_off_unless_set(self):
        self.assertIn("<dt>Apple</dt>", markdown.markdown("Apple\n:   x", extensions=["def_list"]))

    def test_counting_starts_again(self):
        md = markdown.Markdown(extensions=["def_list"], extension_configs={"def_list": {"term_ids": True}})
        first = md.convert("Apple\n:   x")
        self.assertEqual(md.reset().convert("Apple\n:   x"), first)
