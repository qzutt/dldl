#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Offline regression tests for Tumblr community extraction."""

import copy
import os
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gallery_dl import config, extractor, exception  # noqa E402
from gallery_dl.extractor import tumblr  # noqa E402
from gallery_dl.extractor.common import Message  # noqa E402


COMMUNITY_URL = "https://www.tumblr.com/communities/cats"
POST_URL = COMMUNITY_URL + "/post/12345"


def image_block(name, width=500, cropped=False):
    return {"type": "image", "media": [{
        "url": "https://64.media.tumblr.com/" + name + ".jpg",
        "width": width, "height": width, "cropped": cropped,
    }]}


def make_post():
    return {
        "id": 12345, "timestamp": 1700000000, "type": "blocks",
        "blog_name": "@@cats", "blog": {"name": "@@cats"},
        "community": {"name": "cats"}, "content": [], "trail": [],
    }


class TestTumblrCommunity(unittest.TestCase):

    def setUp(self):
        config.clear()
        config.set(("extractor", "tumblr"), "original", False)

    def tearDown(self):
        config.clear()

    def make_extractor(self, url=POST_URL):
        obj = extractor.find(url)
        with patch.object(tumblr, "TumblrAPI"):
            obj.initialize()
        obj.api.community_post.return_value = make_post()
        return obj

    def messages(self, post, url=POST_URL):
        obj = self.make_extractor(url)
        if isinstance(obj, tumblr.TumblrCommunityPostExtractor):
            obj.api.community_post.return_value = copy.deepcopy(post)
        else:
            obj.api.community_posts.return_value = (copy.deepcopy(post),)
        return list(obj.items())

    def test_url_dispatch(self):
        for suffix in ("", "/", "?source=share", "/#posts"):
            self.assertIsInstance(
                extractor.find(COMMUNITY_URL + suffix),
                tumblr.TumblrCommunityExtractor)
        for suffix in ("", "/", "?source=share", "#notes"):
            self.assertIsInstance(
                extractor.find(POST_URL + suffix),
                tumblr.TumblrCommunityPostExtractor)
        self.assertIsInstance(extractor.find(
            "https://www.tumblr.com/cats/12345"), tumblr.TumblrPostExtractor)
        for path in ("browse/cats", "new", "new?source=share",
                     "browse?source=share", "cats/post/not-a-number",
                     "cats/post/12345invalid"):
            self.assertIsNone(extractor.find(
                "https://www.tumblr.com/communities/" + path))

    def test_community_identifier(self):
        obj = self.make_extractor()
        self.assertEqual(obj.blog, "@@cats")
        list(obj.posts())
        obj.api.community_post.assert_called_once_with("cats", "12345")
        obj = self.make_extractor(COMMUNITY_URL)
        obj.posts()
        obj.api.community_posts.assert_called_once_with("cats")

    def test_npf_reblog_image(self):
        post = make_post()
        post["parent_post_id"] = "42"
        post["trail"] = [{"content": [image_block("cat")],
                          "blog": {"name": "original", "uuid": "t:original"}}]
        messages = self.messages(post)
        self.assertEqual(len(messages), 2)
        msg, url, data = messages[1]
        self.assertEqual(msg, Message.Url)
        self.assertTrue(url.endswith("/cat.jpg"))
        self.assertEqual(data["id"], 12345)
        self.assertEqual(data["community"]["name"], "cats")
        self.assertEqual((data["num"], data["count"]), (1, 1))
        self.assertTrue(data["reblogged"])
        self.assertNotIn("trail", data)

    def test_npf_largest_uncropped_and_deduplication(self):
        post = make_post()
        block = image_block("small", 100)
        block["media"] += image_block("large", 1000)["media"]
        block["media"] += image_block("crop", 2000, True)["media"]
        post["trail"] = [{"content": [block]}]
        post["content"] = [block, image_block("second")]
        messages = self.messages(post)
        self.assertEqual(len(messages), 3)
        self.assertTrue(messages[1][1].endswith("/large.jpg"))
        self.assertTrue(messages[2][1].endswith("/second.jpg"))
        self.assertEqual(messages[2][2]["num"], 2)
        self.assertEqual(messages[1][2]["count"], 2)

    def test_npf_video_audio_and_external(self):
        post = make_post()
        post["content"] = [
            {"type": "video", "media": {
                "url": "https://va.media.tumblr.com/video.mp4"}},
            {"type": "audio", "media": {
                "url": "https://a.tumblr.com/audio.mp3"}},
            {"type": "video", "url": "https://example.org/video"},
            {"type": "link", "url": "https://example.org/gallery"},
            {"type": "image", "media": []},
        ]
        self.assertEqual(len(self.messages(post)), 3)
        config.set(("extractor", "tumblr"), "external", True)
        messages = self.messages(post)
        self.assertEqual(len(messages), 5)
        self.assertEqual(messages[-1][0], Message.Queue)
        self.assertEqual(messages[1][2]["extension"], "mp4")
        self.assertEqual(messages[2][2]["extension"], "mp3")

    def test_npf_reblogs_disabled(self):
        config.set(("extractor", "tumblr"), "reblogs", False)
        post = make_post()
        post["parent_post_id"] = "42"
        post["trail"] = [{"content": [image_block("cat")],
                          "blog": {"name": "original", "uuid": "t:original"}}]
        self.assertEqual(self.messages(post), [])

    def test_npf_media_with_inline_disabled(self):
        config.set(("extractor", "tumblr"), "inline", False)
        post = make_post()
        post["content"] = [image_block("cat")]
        self.assertEqual(len(self.messages(post)), 2)

    def test_npf_inline_source_selection(self):
        post = make_post()
        post["trail"] = [{"content": [image_block("original")]}]
        post["content"] = [image_block("reblog")]
        for mode in ("original", "reblog"):
            config.set(("extractor", "tumblr"), "inline", mode)
            messages = self.messages(post)
            self.assertEqual(len(messages), 2)
            self.assertTrue(messages[1][1].endswith("/" + mode + ".jpg"))

    def test_npf_file_source_metadata(self):
        post = make_post()
        post["source"] = "post-source"
        post["content"] = [image_block("cat")]
        data = self.messages(post)[1][2]
        self.assertEqual(data["source"], "photo")
        self.assertEqual(data["Source"], "post-source")

    def test_blog_uuid_identifier(self):
        obj = self.make_extractor("https://www.tumblr.com/t:example")
        self.assertEqual(obj.blog, "t:example")

    def test_legacy_timeline_media(self):
        post = make_post()
        post["type"] = "text"
        post["reblog"] = {
            "comment": '<img src="https://64.media.tumblr.com/cat.jpg">',
            "tree_html": "",
        }
        messages = self.messages(post, COMMUNITY_URL)
        self.assertEqual(len(messages), 2)
        self.assertTrue(messages[1][1].endswith("/cat.jpg"))

    def test_single_post_ignores_type_and_date_filters(self):
        config.set(("extractor", "tumblr"), "posts", "photo")
        config.set(("extractor", "tumblr"), "date-min", "2030-01-01")
        obj = self.make_extractor()
        post = make_post()
        post["content"] = [image_block("cat")]
        obj.api.community_post.return_value = post
        self.assertEqual(len(list(obj.items())), 2)


class TestTumblrCommunityAPI(unittest.TestCase):

    def setUp(self):
        self.api = tumblr.TumblrAPI.__new__(tumblr.TumblrAPI)
        self.api.api_key = None
        self.api.before = None
        self.api._call = Mock()

    def test_single_post_endpoint(self):
        self.api._call.return_value = make_post()
        result = self.api.community_post("cats", "12345")
        self.assertEqual(result["id"], 12345)
        self.api._call.assert_called_once_with(
            "/v2/blog/@@cats/posts/12345", {"reblog_info": "true"})

    def test_single_post_api_key(self):
        self.api.api_key = "test-key"
        self.api.community_post("cats", "12345")
        self.assertEqual(self.api._call.call_args.args[1]["api_key"],
                         "test-key")

    def test_cursor_pagination(self):
        endpoint = "/v2/communities/cats/timeline?cursor=next-page"
        post1, post2 = make_post(), make_post()
        post2["id"] = 12344
        self.api._call.side_effect = [
            {"timeline": {"elements": [post1, {"type": "ad"}],
                          "_links": {"next": {"href": endpoint}}}},
            {"timeline": {"elements": [post2]}},
        ]
        self.assertEqual(list(self.api.community_posts("cats")),
                         [post1, post2])
        self.api._call.assert_called_with(endpoint, None)

    def test_cursor_pagination_api_key(self):
        self.api.api_key = "test-key"
        self.api._call.side_effect = [
            {"timeline": {"elements": [], "_links": {"next": {
                "href": "/v2/communities/cats/timeline?cursor=next"}}}},
            {"timeline": {"elements": []}},
        ]
        self.assertEqual(list(self.api.community_posts("cats")), [])
        self.api._call.assert_called_with(
            "/v2/communities/cats/timeline?cursor=next",
            {"api_key": "test-key"})

    def test_date_max_filters_feed(self):
        self.api.before = 1700000000
        old, new = make_post(), make_post()
        new["timestamp"] += 10
        self.api._call.return_value = {
            "timeline": {"elements": [new, old]}}
        self.assertEqual(list(self.api.community_posts("cats")), [old])

    def test_authorization_errors_propagate(self):
        self.api._call.side_effect = exception.AuthorizationError()
        with self.assertRaises(exception.AuthorizationError):
            list(self.api.community_posts("cats"))
        with self.assertRaises(exception.AuthorizationError):
            self.api.community_post("cats", "12345")

    def test_unauthorized_preserves_api_error(self):
        self.api.request = Mock()
        data = {
            "meta": {"status": 401}, "response": [],
        }
        self.api.request.return_value.json.return_value = data
        self.api.log = Mock()
        self.api.exc = exception
        with self.assertRaises(exception.AbortExtraction) as result:
            tumblr.TumblrAPI._call(self.api, "/v2/blog/@@cats/posts/12345", {})
        self.assertEqual(result.exception.args, (data,))


if __name__ == "__main__":
    unittest.main()
