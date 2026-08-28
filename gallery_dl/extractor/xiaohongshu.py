# -*- coding: utf-8 -*-

# Copyright 2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.
"""Extractors for https://www.xiaohongshu.com/ (RED / 小红书 / RedNote)"""
from gallery_dl.extractor.common import Dispatch

from gallery_dl.extractor.rednote import RedNoteExtractor, \
    RedNoteNotesExtractor, RedNoteInfoExtractor, RedNoteAvatarExtractor, \
    RedNoteAPI, RedNoteNoteExtractor

BASE_PATTERN = r"(?:https?://)?(?:www\.)?xiaohongshu\.com"
USER_PATTERN = BASE_PATTERN + r"/user/profile/([^/?#]+)(?:\?.*xsec_token=([\w_\-=]+))?"


class XiaohongshuExtractor(RedNoteExtractor):
    category = "xiaohongshu"
    root = "https://xiaohongshu.com"
    cookies_domain = ".xiaohongshu.com"

    image_hosts = [
        "https://ci.xiaohongshu.com",
        "https://sns-img-al.xhscdn.com",
        "https://sns-img-bd.xhscdn.com",
        "https://sns-img-hw.xhscdn.com",
    ]

    video_hosts = [
        "https://sns-video-bd.xhscdn.com",
        "https://sns-video-hw.xhscdn.com",
    ]

    def _init(self):
        self.api = XiaohongshuAPI(self)


class XiaohongshuUserExtractor(Dispatch, XiaohongshuExtractor):
    pattern = USER_PATTERN + r"(\?.+)?$"
    example = f"{XiaohongshuExtractor.root}/user/profile/0123456789abcdef"

    def items(self):
        user_id = self.groups[0]
        base = f"{self.root}/user/profile/{user_id}/"
        return self._dispatch_extractors((
            (XiaohongshuInfoExtractor, base + "info"),
            (XiaohongshuAvatarExtractor, base + "avatar"),
            (XiaohongshuNotesExtractor, base + "notes"),
        ), ("notes",))


class XiaohongshuNotesExtractor(RedNoteNotesExtractor):
    pattern = USER_PATTERN + (r"/notes\??"
                              r"(?:.*xsec_token=([\w_\-=]+))?"
                              r"(?:.*xsec_source=([\w_\-=]+))?")
    example = f"{XiaohongshuExtractor.root}/user/profile/0123456789abcdef/notes"


class XiaohongshuNoteExtractor(RedNoteNoteExtractor):
    pattern = BASE_PATTERN + (
        r"/(?:user/profile/[^/]+|explore|discovery(?:/item)?|item)/(\w+)\??"
        r"(?:.*xsec_token=([\w_\-=]+))?"
        r"(?:.*xsec_source=([\w_\-=]+))?"
    )
    # example = f"{XiaohongshuExtractor.root}/user/profile/0123456789abcdef/item/12345abcde"
    # example = f"{XiaohongshuExtractor.root}/discovery/item/12345abcde"
    # example = f"{XiaohongshuExtractor.root}/explore/12345abcde"
    example = f"{XiaohongshuExtractor.root}/explore/0123456789abcdef?xsec_token=xxx"


class XiaohongshuInfoExtractor(RedNoteInfoExtractor):
    pattern = USER_PATTERN + r"/info"
    example = f"{XiaohongshuExtractor.root}/user/profile/0123456789abcdef/info"


class XiaohongshuAvatarExtractor(RedNoteAvatarExtractor):
    pattern = USER_PATTERN + r"/avatar"
    example = f"{XiaohongshuExtractor.root}/user/profile/0123456789abcdef/avatar"


class XiaohongshuAPI(RedNoteAPI):
    root = "https://edith.xiaohongshu.com"
