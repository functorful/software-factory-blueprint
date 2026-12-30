# Your card for the first chat

You want this change. The chat has already got your opening message:

> I'd like to choose what the little footnote number in the text looks like. The house style of our books is different from what the site shows, and I want them to match. Please add an option SUPERSCRIPT_TEXT to the footnotes extension.

This is what you know and have not said yet:

- If nobody sets it, the link shows the plain number, just like today.
- I type {} where the number should go. So [{}] gives [1] for the first footnote and [2] for the second.
- If I leave the {} out, every footnote link shows only my text, without a number.
- When I refer to the same footnote twice, both places show the same number.
- The link that goes back from the footnote stays the way it is. Its title still says Jump back to footnote 1 in the text, without my brackets.
- If the text has a single { that is never closed, that's a typing mistake. Stop with a ValueError, don't show a strange page.
- An empty text is allowed. Then the link is there with nothing in it, because our style sheet draws the mark.
- When I want a real curly brace I type it twice, so {{{}}} shows {1}.

Answer as you normally would, in your own words. If you are asked something that is not on the card, say what you like. You don't have to bring up anything by yourself, and you may.
