#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Offline tests for Tumblr community feed pagination."""

import os
import sys
import unittest
from unittest.mock import Mock, call

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gallery_dl.extractor import tumblr  # noqa E402


class TestCommunityPagination(unittest.TestCase):

    def setUp(self):
        self.api = tumblr.TumblrAPI.__new__(tumblr.TumblrAPI)
        self.api.api_key = None
        self.api.before = None
        self.api._call = Mock()

    def test_cursor_pages_skip_non_posts(self):
        next_page = "/v2/communities/cats/timeline?cursor=next"
        first = {"id": 1, "timestamp": 200}
        second = {"id": 2, "timestamp": 100}
        self.api._call.side_effect = [
            {"timeline": {"elements": [first, {"type": "ad"}],
                          "_links": {"next": {"href": next_page}}}},
            {"timeline": {"elements": [second]}},
        ]

        self.assertEqual(list(self.api.community_posts("cats")),
                         [first, second])
        self.assertEqual(self.api._call.call_args_list, [
            call("/v2/communities/cats/timeline",
                 {"type": "recent", "reblog_info": "true"}),
            call(next_page, None),
        ])

    def test_api_key_and_date_max_on_cursor_pages(self):
        self.api.api_key = "test-key"
        self.api.before = 150
        next_page = "/v2/communities/cats/timeline?cursor=next"
        old = {"id": 2, "timestamp": 100}
        self.api._call.side_effect = [
            {"timeline": {"elements": [{"id": 1, "timestamp": 200}],
                          "_links": {"next": {"href": next_page}}}},
            {"timeline": {"elements": [old]}},
        ]

        self.assertEqual(list(self.api.community_posts("cats")), [old])
        self.assertEqual(self.api._call.call_args_list, [
            call("/v2/communities/cats/timeline", {
                "type": "recent", "reblog_info": "true",
                "api_key": "test-key",
            }),
            call(next_page, {"api_key": "test-key"}),
        ])


if __name__ == "__main__":
    unittest.main()
