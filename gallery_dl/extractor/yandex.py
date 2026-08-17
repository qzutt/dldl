# -*- coding: utf-8 -*-

# Copyright 2026 Mike Fährmann
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractor for https://disk.yandex.com/"""

from .common import Extractor, Message
from .. import text, util


class YandexDiskExtractor(Extractor):
    """Extract the resource list from a public Yandex Disk folder."""

    category = "yandex"
    subcategory = "disk"
    root = "https://disk.yandex.com"
    directory_fmt = ("{category}", "{name}")
    archive_fmt = "{path}"
    pattern = (r"https?://disk\.yandex\.(?:com|ru|by|kz|net)"
               r"/d/([^/?#]+)")
    example = "https://disk.yandex.com/d/KtsKOV2t9Bg"

    api_url = root + "/public/api/fetch-list"
    dir_size_url = root + "/public/api/get-dir-size"
    video_streams_url = root + "/public/api/get-video-streams"
    store_pattern = text.re(
        r"(?s)<script\b[^>]*\bid=[\"']store-prefetch[\"'][^>]*>"
        r"\s*(\{.*?\})\s*</script>")

    def __init__(self, match):
        super().__init__(match)
        self._retries = None

    def items(self):
        store = self._get_store()
        root_resource, resources = self._get_initial_resources(store)

        environment = store["environment"]
        sk = environment["sk"]
        resource_path = root_resource["path"]

        resource_hash = resource_path.rstrip(":")
        list_hash = resource_hash + ":"
        files_count = self._get_dir_size(resource_hash, sk)
        offset = len(resources)
        while len(resources) < files_count:
            page = self._fetch_list(list_hash, sk, offset)
            if not page:
                break

            resources.extend(page)
            offset += len(page)

        directory = dict(root_resource)
        directory["resources"] = resources
        directory["count"] = len(resources)

        # Yandex HLS streams can stall permanently on individual fragments.
        # It's a weird bug on yandex side, that I encountered during testing.
        # Do not retry the whole item or its fragments in that case.
        self._retries = 0
        yield Message.Directory, "", directory

        yield from self._extract_videos(resources, sk)

    def _extract_videos(self, resources, sk):
        # Sorry, I don't have a single disk containing non-video files
        # Hence I can't implement extractor for them
        num = 0
        for resource in resources:
            if (resource["type"] != "file" or
                    resource["meta"]["mediatype"] != "video"):
                continue
            resource_path = resource["path"]

            try:
                stream = self._get_video_stream(resource_path, sk)
            except self.exc.HttpError as exc:
                # Some videos fail with 422, for whatever reason.
                # They fail in the official web client as well
                # So it's a bug on the yandex side
                if exc.response is None or exc.response.status_code != 422:
                    raise
                self.log.error(
                    "Yandex returned HTTP 422 for video '%s'; skipping",
                    resource.get("name", resource_path),
                )
                continue

            num += 1
            file = dict(resource)
            file["num"] = num
            text.nameext_from_name(file["name"], file)
            file["extension"] = "mp4"
            file["_ytdl_manifest"] = "hls"
            file["_ytdl_manifest_headers"] = {"Referer": self.url}
            file["_ytdl_params"] = {
                "retries": 1,
                "fragment_retries": 1,
                "skip_unavailable_fragments": False,
            }
            yield Message.Url, f"ytdl: {stream}", file

    def _get_store(self):
        page = self.request(self.url, notfound=self.subcategory).text
        match = self.store_pattern.search(page)
        return util.json_loads(match.group(1))

    def _get_dir_size(self, resource_hash, sk):
        result = self._request_api(
            self.dir_size_url,
            {"hash": resource_hash, "sk": sk},
        )
        return result["data"]["files_count"]

    def _get_initial_resources(self, store):
        raw_resources = store["resources"]

        root_id = store["rootResourceId"]
        root_resource = raw_resources[root_id]
        initial = [resource for resource in raw_resources.values()
                   if resource["id"] != root_id]

        return root_resource, initial

    def _fetch_list(self, resource_hash, sk, offset):
        payload = {
            "hash": resource_hash,
            "offset": offset,
            "withSizes": True,
            "sk": sk,
        }
        result = self._request_api(self.api_url, payload)

        resources = result["resources"]
        return [resource for resource in resources
                if isinstance(resource, dict)]

    def _get_video_stream(self, resource_path, sk):
        result = self._request_api(
            self.video_streams_url,
            {"hash": resource_path, "sk": sk},
            encoded=False,
        )
        videos = result["data"]["videos"]
        streams = [video for video in videos if (
            isinstance(video, dict) and
            video.get("dimension") != "adaptive" and
            video.get("url")
        )]
        if not streams:
            return None

        def resolution(video):
            size = video["size"]
            return (text.parse_int(size["height"]),
                    text.parse_int(size["width"]))

        return max(streams, key=resolution)["url"]

    def _request_api(self, url, payload, encoded=True):
        body = util.json_dumps(payload)
        if encoded:
            body = text.quote(body, safe="")
        body = body.encode()
        response = self.request(
            url,
            method="POST",
            data=body,
            headers={
                "Content-Type": "text/plain",
                "Origin": self.root,
                "Referer": self.url,
                "X-Requested-With": "XMLHttpRequest",
            },
        )
        result = util.json_loads(response.text)

        if result.get("error"):
            raise self.exc.AbortExtraction(
                f"Yandex Disk API request failed: {result['error']}")
        return result
