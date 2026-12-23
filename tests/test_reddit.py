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
