import unittest

import markdown


def convert(text):
    return markdown.markdown(text, extensions=["admonition"])


class HeldOut(unittest.TestCase):
    def test_default_title(self):
        self.assertIn("<summary>Tip</summary>", convert("??? tip\n    Text."))

    def test_open_without_a_title(self):
        self.assertEqual(convert('???+ tip ""\n    Text.'), '<details class="tip" open="open">\n<p>Text.</p>\n</details>')

    def test_after_a_paragraph(self):
        self.assertEqual(convert('Before.\n??? tip "T"\n    Text.'),
                         '<p>Before.</p>\n<details class="tip">\n<summary>T</summary>\n<p>Text.</p>\n</details>')

    def test_a_list_inside(self):
        self.assertIn("<li>a</li>", convert('??? tip "T"\n    * a\n    * b'))

    def test_one_inside_another(self):
        html = convert('!!! note "Out"\n    Text.\n\n    ??? tip "In"\n        Deep.')
        self.assertIn('<details class="tip">\n<summary>In</summary>\n<p>Deep.</p>\n</details>\n</div>', html)

    def test_the_other_kind_as_before(self):
        self.assertEqual(convert('!!! note "T"\n    Text.'),
                         '<div class="admonition note">\n<p class="admonition-title">T</p>\n<p>Text.</p>\n</div>')
