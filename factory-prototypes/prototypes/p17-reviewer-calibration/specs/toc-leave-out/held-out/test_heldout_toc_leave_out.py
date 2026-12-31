import unittest

import markdown


def convert(text, **config):
    md = markdown.Markdown(extensions=["toc", "attr_list"], extension_configs={"toc": config})
    return md.convert(text), md


def names(tokens):
    return [(t["name"], names(t["children"])) for t in tokens]


class HeldOut(unittest.TestCase):
    def test_left_out(self):
        self.assertEqual(names(convert("# A\n\n# B {: .no-toc }\n\n# C")[1].toc_tokens), [("A", []), ("C", [])])

    def test_below_stays(self):
        self.assertEqual(names(convert("# A\n\n## B {: .no-toc }\n\n### C\n\n## D")[1].toc_tokens), [("A", [("C", []), ("D", [])])])

    def test_permalink_is_still_there(self):
        self.assertIn('href="#b"', convert("# B {: .no-toc }", permalink=True)[0])

    def test_the_id_counts(self):
        self.assertIn('<h1 id="a_1">', convert("# A {: .no-toc }\n\n# A")[0])

    def test_another_class_changes_nothing(self):
        self.assertEqual(names(convert("# A {: .no-toc-x }")[1].toc_tokens), [("A", [])])

    def test_in_the_page(self):
        self.assertNotIn('href="#b"', convert("[TOC]\n\n# A\n\n# B {: .no-toc }")[0])
