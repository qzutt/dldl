#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Offline regression tests for Tumblr community post extraction."""

import os
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gallery_dl.extractor import tumblr  # noqa E402
from gallery_dl.extractor.common import Message  # noqa E402


def image_block(name, width=500, cropped=False):
    return {"type": "image", "media": [{
        "url": "https://64.media.tumblr.com/" + name + ".jpg",
        "width": width, "height": width, "cropped": cropped,
    }]}


class TestTumblrCommunity(unittest.TestCase):

    def setUp(self):
        self.extractor = tumblr.TumblrCommunityPostExtractor.from_url(
            "https://www.tumblr.com/communities/cats/post/12345")
        self.extractor.config = Mock(return_value=True)
        self.extractor.original = self.extractor.external = False

    def test_post_normalization(self):
        post = {
            "type": "blocks", "parent_post_id": "42",
            "trail": [{"blog": {"name": "original", "uuid": "t:original"}}],
        }
        obj = self.extractor
        obj.api = Mock()
        obj.api.community_post.return_value = post
        self.assertEqual(obj.posts(), (post,))
        obj.api.community_post.assert_called_once_with("cats", "12345")
        self.assertEqual(obj._blog_identifier(), "@@cats")
        self.assertEqual(post["type"], "text")
        self.assertEqual(post["reblogged_from_id"], "42")
        self.assertEqual(post["reblogged_from_name"], "original")
        self.assertEqual(post["reblogged_root_uuid"], "t:original")

    def test_images(self):
        block = image_block("small", 100)
        block["media"] += image_block("large", 1000)["media"]
        block["media"] += image_block("crop", 2000, True)["media"]
        post = {"trail": [{"content": [block]}],
                "content": [block, image_block("second")]}
        files = self.extractor._extract_files(post)
        self.assertEqual([f[1].rsplit("/", 1)[1] for f in files],
                         ["large.jpg", "second.jpg"])
        self.assertEqual(files[0][2]["source"], "photo")
        self.assertEqual(files[0][2]["photo"], block["media"][1])

    def test_content_sources(self):
        post = {"trail": [{"content": [image_block("original")]}],
                "content": [image_block("reblog")]}
        for mode, expected in (
                (True, ["original.jpg", "reblog.jpg"]),
                (False, ["original.jpg", "reblog.jpg"]),
                ("original", ["original.jpg"]),
                ("reblog", ["reblog.jpg"])):
            with self.subTest(mode=mode):
                self.extractor.config.return_value = mode
                files = self.extractor._extract_files(post)
                self.assertEqual([f[1].rsplit("/", 1)[1] for f in files],
                                 expected)

    def test_video_audio_and_external(self):
        video = "https://va.media.tumblr.com/video.mp4"
        audio = "https://a.tumblr.com/audio.mp3"
        external = "https://example.org/gallery"
        post = {"content": [
            {"type": "video", "media": {"url": video}},
            {"type": "audio", "media": {"url": audio}},
            {"type": "link", "url": external},
            {"type": "image", "media": []},
        ]}
        self.extractor._original_video = Mock(return_value=video)
        files = self.extractor._extract_files(post)
        self.assertEqual([f[1] for f in files], [video, audio])
        self.extractor.external = True
        files = self.extractor._extract_files(post)
        self.assertEqual([f[1] for f in files], [video, audio, external])
        self.assertEqual(files[-1], (Message.Queue, external, {
            "source": "external", "extension": None,
        }))

    def test_api_endpoint(self):
        api = tumblr.TumblrAPI.__new__(tumblr.TumblrAPI)
        for key in (None, "test-key"):
            with self.subTest(api_key=key):
                api.api_key = key
                api._call = Mock()
                self.assertIs(api.community_post("cats", "12345"),
                              api._call.return_value)
                params = {"reblog_info": "true"}
                if key:
                    params["api_key"] = key
                api._call.assert_called_once_with(
                    "/v2/blog/@@cats/posts/12345", params)


if __name__ == "__main__":
    unittest.main()
