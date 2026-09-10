#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import unittest
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gallery_dl.extractor import coomerfans  # noqa E402
from gallery_dl.extractor.message import Message  # noqa E402


class Response():
    def __init__(self, text):
        self.text = text


class TestCoomerfans(unittest.TestCase):

    def test_post(self):
        page = '''<main><a href="/u/onlyfans/42/creator%20name">creator</a>
<h1>A &amp; B</h1><div>Added 2024-02-11 23:59:16 +0000 UTC</div>
<p>Post &amp; content</p>
<img src="https://img10.coomerfans.com/storage/a.jpg?x=1&amp;y=2">
<video src="//img11.coomerfans.com/storage/b.mp4"></video>
<source src="https://img11.coomerfans.com/storage/b.mp4">
<h2>More Creators</h2>
<img src="https://img10.coomerfans.com/storage/recommendation.jpg"></main>'''
        extr = coomerfans.CoomerfansPostExtractor.from_url(
            "https://coomerfans.com/p/123/")
        extr.request = lambda url: Response(page)
        items = list(extr.items())

        self.assertEqual(items[0][0], Message.Directory)
        data = items[0][2]
        self.assertEqual(data["post_id"], 123)
        self.assertEqual(data["user_id"], 42)
        self.assertEqual(data["service"], "onlyfans")
        self.assertEqual(data["username"], "creator name")
        self.assertEqual(data["title"], "A & B")
        self.assertEqual(data["content"], "Post & content")
        self.assertEqual(data["date"], datetime(2024, 2, 11, 23, 59, 16))
        self.assertEqual(data["count"], 2)
        self.assertEqual([item[1] for item in items[1:]], [
            "https://img10.coomerfans.com/storage/a.jpg?x=1&y=2",
            "https://img11.coomerfans.com/storage/b.mp4",
        ])
        self.assertEqual([item[2]["num"] for item in items[1:]], [1, 2])

    def test_user_pagination(self):
        pages = {
            2: '<a href="/p/2/"></a><a href="/p/3/42/onlyfans"></a>',
            3: '<a href="/p/3/42/onlyfans"></a>',
        }
        extr = coomerfans.CoomerfansUserExtractor.from_url(
            "https://coomerfans.com/u/onlyfans/42/creator?page=2")
        extr.request = lambda url, params: Response(pages[params["page"]])
        items = list(extr.items())

        self.assertEqual([item[1] for item in items], [
            "https://coomerfans.com/p/2/",
            "https://coomerfans.com/p/3/42/onlyfans",
        ])
        self.assertEqual(items[0][2]["username"], "creator")
