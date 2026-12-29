import unittest

import markdown


def convert(text, *more):
    return markdown.markdown(text, extensions=["fenced_code", *more])


class HeldOut(unittest.TestCase):
    def test_id_and_classes_stay_on_the_block(self):
        self.assertEqual(convert('```{ #one .python .big title="T" }\nx\n```'),
                         '<div class="code-title">T</div>\n<pre id="one" class="big"><code class="language-python">x\n</code></pre>')

    def test_text_around_it(self):
        text = 'A\n\n~~~{ .a%s }\nx\n~~~\n\nB'
        self.assertEqual(convert(text % ' title="T"'), convert(text % "").replace("<pre>", '<div class="code-title">T</div>\n<pre>'))

    def test_a_tag_in_a_title_is_text(self):
        self.assertIn('<div class="code-title">&lt;b&gt;</div>', convert('```{ title="<b>" }\nx\n```'))

    def test_only_once_with_attr_list(self):
        self.assertEqual(convert('```{ .a title="Here" }\nx\n```', "attr_list").count("Here"), 1)

    def test_without_a_title_as_before(self):
        self.assertEqual(convert('```{ .python }\nx\n```'), '<pre><code class="language-python">x\n</code></pre>')

    def test_two_blocks(self):
        html = convert('```{ title="1" }\nx\n```\n\n```\ny\n```')
        self.assertEqual(html.count("code-title"), 1)
