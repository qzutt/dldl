# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://multi.pornchat.com/"""

from .common import GalleryExtractor
from .. import text


class PornchatGalleryExtractor(GalleryExtractor):
    """Extractor for pornchat galleries"""
    category = "pornchat"
    root = "https://multi.pornchat.com"
    filename_fmt = "{category}_{gallery_id}_{num:>03}.{extension}"
    directory_fmt = ("{category}", "{gallery_id} {title}")
    archive_fmt = "{gallery_id}_{num}"
    pattern = (r"(?:https?://)?multi\.pornchat\.com"
               r"/gallery/(\d+)/(\w+)/([^/?#]+)")
    example = "https://multi.pornchat.com/gallery/12345/0a1b/TITLE/"

    def __init__(self, match):
        # a trailing slash is required
        GalleryExtractor.__init__(self, match, (
            f"{self.root}/gallery/{match[1]}/{match[2]}/{match[3]}/"))

    def metadata(self, page):
        extr = text.extract_from(page)
        return {
            "gallery_id"  : text.parse_int(self.groups[0]),
            "gallery_hash": self.groups[1],
            "slug"        : self.groups[2],
            "title"       : text.unescape(extr("<title>", "<")),
            "tags"        : text.unescape(extr(
                "<meta name=description content=\"", "\"")).split(", "),
            "source"      : text.unescape(text.extr(
                extr("\"originalLink\">", "</div>"), "href=\"", "\"")),
        }

    def images(self, page):
        return [
            (url, None)
            for url in text.extract_iter(page, "data-src=\"", "\"")
        ]
