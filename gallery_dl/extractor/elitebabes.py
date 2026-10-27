# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://www.elitebabes.com/"""

from .common import Extractor, GalleryExtractor, Message
from .. import text

BASE_PATTERN = r"(?:https?://)?(?:www\.)?elitebabes\.com"


class ElitebabesExtractor(Extractor):
    """Base class for elitebabes extractors"""
    category = "elitebabes"
    root = "https://www.elitebabes.com"

    def _pagination(self, page, extract):
        urls = extract(page)
        total_pages = text.parse_int(text.extr(
            page, "const totalPages = parseInt('", "');"))
        api_url = text.extr(page, "const apiUrl = '", "';")

        if api_url:
            start = 2 if urls else 1
            for pnum in range(start, max(total_pages, 1) + 1):
                urls.extend(extract(
                    self.request(f"{api_url}&mpage={pnum}").text, True))
        return urls

    @staticmethod
    def _unique(urls):
        seen = set()
        for url in urls:
            if url not in seen:
                seen.add(url)
                yield url


class ElitebabesGalleryExtractor(GalleryExtractor, ElitebabesExtractor):
    """Extractor for elitebabes.com galleries"""
    pattern = BASE_PATTERN + (
        r"(/(?!sort/|model/|models/|model-tag/|tag/|tags/|search/"
        r"|erotic-art-channels/|collections/|explore/|faves/|history/"
        r"|random/|pinboards/)[^/?#]+)/?(?:[?#].*)?$")
    example = "https://www.elitebabes.com/GALLERY/"

    def metadata(self, page):
        return {
            "gallery_id": text.parse_int(
                text.extr(page, 'id="myrating-', '"')),
            "title": text.unescape(text.extr(page, "<h1>", "</h1>")),
        }

    def images(self, page):
        return [
            (url, None)
            for url in self._unique(
                self._pagination(page, self._extract_urls))
        ]

    @staticmethod
    def _extract_urls(page, fragment=False):
        if not fragment:
            page = text.extr(
                page, '<ul class="list-gallery static css"', "</ul>")

        urls = []
        for part in text.extract_iter(page, "<a ", ">"):
            url = text.extr(part, 'href="', '"')
            if url.startswith("https://cdn.elitebabes.com/content/"):
                urls.append(url)
        return urls


class ElitebabesModelExtractor(ElitebabesExtractor):
    """Extractor for elitebabes.com models"""
    subcategory = "model"
    pattern = BASE_PATTERN + (
        r"(/model/[^/?#]+(?:/sort/[^/?#]+)?)/?(?:[?#].*)?$")
    example = "https://www.elitebabes.com/model/MODEL/"

    def items(self):
        page = self.request(self.root + self.groups[0] + "/").text
        data = {"_extractor": ElitebabesGalleryExtractor}
        for url in self._unique(
                self._pagination(page, self._extract_galleries)):
            yield Message.Queue, url, data

    @staticmethod
    def _extract_galleries(page, fragment=False):
        if not fragment:
            page = text.extr(
                page, '<ul class="list-gallery has-mobile-menu">',
                '<div id="pagination_infinite"')
        return text.re(
            r'<a href="(https://www\.elitebabes\.com/[^"/]+/)" title="'
        ).findall(page)
