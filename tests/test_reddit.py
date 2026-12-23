"""python -m unittest tests.test_reddit"""
import os
import tempfile
import unittest

from rvf import reddit


class Parse(unittest.TestCase):
    def test_new_layout(self):
        p = reddit.parse_paste("r/tifu\n•\n5 hr. ago\ncool_user-1\n\nTIFU by testing\n\nFirst.\n\nSecond.\n\n"
                               "Upvote\n1.2K\nDownvote\n\n340\nGo to comments\nShare\nAdd a comment\nSomeone: lol")
        self.assertEqual(p, {"title": "TIFU by testing", "body": "First.\n\nSecond.", "author": "cool_user-1",
                             "subreddit": "tifu"})

    STORY = ("About a year ago I taught my golden retriever to find my keys.\n\n"
             "Eventually he got good enough that I could actually use him whenever I misplaced them.\n\n"
             "TL;DR: The dog runs a business.")
    WANT = {"title": "TIFU by teaching my dog that finding my keys is a very lucrative business", "body": STORY,
            "author": "TheWanderingStairway", "subreddit": "tifu"}

    def check(self, head, tail="", flair="S\n"):
        self.assertEqual(reddit.parse_paste(f"{head}\n{self.WANT['title']}\n{flair}\n{self.STORY}\n{tail}"), self.WANT)

    def test_real_copy(self):
        """Aufbau aus einem echten, in Firefox kopierten Beitrag."""
        self.check("Back\nGo to tifu\nr/tifu\n•\n7d ago\nu/TheWanderingStairway")

    def test_variants(self):
        new_tail = ("\nUpvote\n12K\n\nDownvote\n\n340\nGo to comments\n\nShare\nJoin the conversation\nSort by:\nBest\n"
                    "Comments Section\nu/someone\n•\n6d ago\nGreat dog!")
        de_tail = "\nPositiv bewerten\n1,2 Tsd.\nNegativ bewerten\n340\nTeilen\nKommentarbereich\nToller Hund!"
        for head in ("Back\nGo to tifu\nr/tifu\n•\n7d ago\nu/TheWanderingStairway",
                     "Zurück\nZu tifu wechseln\nr/tifu\n•\nvor 7 Tagen\nu/TheWanderingStairway",
                     "Zurück\nr/tifu\n•\nvor 7 T.\nTheWanderingStairway",
                     "Retour\nr/tifu • 7d ago\nu/TheWanderingStairway",
                     "r/tifu\n7d\nu/TheWanderingStairway • OP",
                     "Skip to main content\nr/tifu\nPosted by u/TheWanderingStairway 7 days ago"):
            for tail in ("", new_tail, de_tail):
                for flair in ("S\n", "", "Funny Story\n"):
                    with self.subTest(head=head, tail=tail[:12], flair=flair):
                        self.check(head, tail, flair)

    def test_short_post_keeps_comments_out(self):
        p = reddit.parse_paste("My title\n\nShort body.\n\nUpvote\n5\nDownvote\n1\nShare\nu/other\n•\n1h ago\nHi")
        self.assertEqual((p["title"], p["body"], p["author"]), ("My title", "Short body.", ""))

    def test_old_layout_votes(self):
        p = reddit.parse_paste("1234\nTIFU by testing (self.tifu)\nS\nsubmitted 7 days ago by abc_1\nFirst.\n\n"
                               "12 comments share save hide report\nall 12 comments\n[–]x 5 points")
        self.assertEqual(p["body"], "First.")
        self.assertEqual(p["author"], "abc_1")

    def test_old_layout(self):
        p = reddit.parse_paste("TIFU by testing (self.tifu)\nsubmitted 5 hours ago by /u/abc_1 * \nFirst.\n12 comments share save")
        self.assertEqual((p["title"], p["body"], p["author"]), ("TIFU by testing", "First.", "abc_1"))

    def test_plain_and_one_word_title(self):
        self.assertEqual(reddit.parse_paste("Retribution\n\nThe ship.")["title"], "Retribution")
        p = reddit.parse_paste("r/HFY\nRetribution\nThe ship.")
        self.assertEqual((p["title"], p["author"]), ("Retribution", ""))

    def test_body_is_kept(self):
        body = "One.\n\n5 days\n\nShare\n\n" + "word " * 6000 + "end."
        self.assertEqual(reddit.parse_paste("T\n\n" + body)["body"], body)

    def test_urls(self):
        self.assertEqual(reddit.parse_url("old.reddit.com/r/tifu/comments/abc1/x/?utm=1"),
                         {"url": "https://www.reddit.com/r/tifu/comments/abc1/", "subreddit": "tifu", "id": "abc1"})
        for bad in ("https://evilreddit.com/r/a/comments/b", "javascript:alert(1)", "https://www.reddit.com/r/tifu/top"):
            with self.assertRaises(ValueError):
                reddit.parse_url(bad)

    def test_store(self):
        with tempfile.TemporaryDirectory() as d:
            s = reddit.Store(os.path.join(d, "x", "r.json"))
            a = s.save({"title": "T", "body": "B", "url": "https://www.reddit.com/r/tifu/comments/abc1/", "author": "u/abc"})
            b = s.save({"title": "T2", "body": "B", "url": "https://www.reddit.com/r/tifu/comments/abc1/y"})
            self.assertEqual((a["id"], a["author"], a["subreddit"]), (b["id"], "abc", "tifu"))
            self.assertEqual(len(s.all()["posts"]), 1)
            s.delete(a["id"])
            self.assertEqual(s.all()["posts"], [])
            self.assertEqual(s.set_sub("r/HFY"), ["HFY"])
            self.assertEqual(s.set_sub("hfy", remove=True), [])


if __name__ == "__main__":
    unittest.main()
