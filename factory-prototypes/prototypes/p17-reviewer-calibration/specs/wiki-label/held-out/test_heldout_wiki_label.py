import unittest

import markdown


def convert(text, **config):
    return markdown.markdown(text, extensions=["wikilinks"], extension_configs={"wikilinks": config})


class HeldOut(unittest.TestCase):
    def test_label(self):
        self.assertEqual(convert("a [[Two Words|x y]] b"), '<p>a <a class="wikilink" href="/Two_Words/">x y</a> b</p>')

    def test_nothing_after_the_bar(self):
        self.assertEqual(convert("[[Home|]]"), convert("[[Home]]"))

    def test_spaces_inside_a_label_stay(self):
        self.assertIn(">one two three<", convert("[[A|  one two three ]]"))

    def test_own_options_still_count(self):
        self.assertEqual(convert("[[A b|c]]", base_url="/w/", end_url=".html", html_class=""), '<p><a href="/w/A_b.html">c</a></p>')

    def test_two_links_in_a_line(self):
        self.assertEqual(convert("[[A|x]] [[B|y]]").count("<a "), 2)

    def test_without_a_label_as_before(self):
        self.assertEqual(convert("[[Main Page]]"), '<p><a class="wikilink" href="/Main_Page/">Main Page</a></p>')
