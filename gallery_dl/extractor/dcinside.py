# -*- coding: utf-8 -*-

# Copyright 2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://www.dcinside.com/"""
import json
import re

from .common import GalleryExtractor, Extractor, Message
from .. import text


class DcinsideGalleryExtractor(GalleryExtractor):
    category = "dcinside"
    subcategory = "gallery"
    root = "https://gall.dcinside.com"
    directory_fmt = ("{category}", "{username}")
    filename_fmt = "{id} {title} {num:>02}.{extension}"
    archive_fmt = "{id}_{num}"
    pattern = (r"(?:https?://)?gall\.dcinside\.com"
               r"(/(?:mgallery/)?board/view/?\?([^#]+))")
    example = "https://gall.dcinside.com/board/view/?id=ID&no=12345"
    request_interval = (0.5, 1.5)

    json_str_pattern = re.compile(
        r'(?P<key>".*?")\s*:\s*"'
        r'(?P<value>.*?)"'
        r'(?=\s*,\s*"[\w@]+"\s*:|\s*[}\]])',
        re.DOTALL
    )

    @staticmethod
    def _escape_quotes(match):
        key = match.group("key")
        value = json.dumps(match.group("value"))[1:-1]
        return f'{key}:"{value}"'

    @classmethod
    def _extract_post(cls, page):
        for text_ in text.extract_iter(page,'/ld+json">', '</script>'):
            cleaned = cls.json_str_pattern.sub(cls._escape_quotes, text_)
            data = json.loads(cleaned)
            if data["@type"] == "DiscussionForumPosting":
                return data
        return {}

    def metadata(self, page):
        post = self._extract_post(page)

        if author := post.get("author"):
            display_name = author["name"]
            username = author["url"].split("/")[-1]
        else:
            display_name = None
            username = None

        if stats := post.get("interactionStatistic"):
            for stat in stats:
                type_ = stat["interactionType"].lower()
                if "comment" in type_:
                    comments = stat["userInteractionCount"]
                elif "view" in type_:
                    views = stat["userInteractionCount"]
        else:
            comments = None
            views = None

        params = text.parse_query(self.groups[1])

        return {
            "id"      : text.parse_int(params.get("no")),
            "board"   : params.get("id"),
            "title"   : post.get("headline"),
            "content" : post.get("articleBody"),
            "date"    : self.parse_datetime_iso(post.get("datePublished")),
            "display_name" : display_name,
            "username"     : username,
            "comments"     : comments,
            "views"        : views,
            "_http_headers": {"Accept-Encoding": "identity"},
        }

    def images(self, page):
        if write_div := text.extr(page, 'class="write_div', "</div>"):
            results = []
            for img in text.extract_iter(write_div, "<img", ">"):
                url = (text.unescape(text.extr(img, 'data-original="', '"')) or
                       text.unescape(text.extr(img, 'src="', '"')) or
                       text.unescape(text.extr(img, 'src=\'', '\'')))
                results.append((url, {
                    "hash"     : text.extr(img, ' alt="', '"'),
                    "extension": "jpg",
                }))
            return results

        post = self._extract_post(page)
        if img := post.get("image"):
            url = img["URL"]
            return ((url, {"extension": "jpg"}),)


class DcinsideUserExtractor(Extractor):
    category = "dcinside"
    subcategory = "user"
    root = "https://gallog.dcinside.com"
    pattern = (r"(?:https?://)?gallog\.dcinside\.com/([^/?#]+)"
               r"(?:(/posting(?:/index)?)/?\?([^#]+))?")
    example = "https://gallog.dcinside.com/USER"

    def items(self):
        username, path, query = self.groups
        url = f"{self.root}/{username}{path or '/posting'}"
        params = text.parse_query(query)
        params["p"] = text.parse_int(params.get("p"), 1)

        data = {"_extractor": DcinsideGalleryExtractor}
        while True:
            page = self.request(url, params=params).text

            for href in text.extract_iter(
                    page, '<a class="link " href="', '"'):
                yield Message.Queue, text.unescape(href), data

            if "</em><a href=" not in page:
                break
            params["p"] += 1
