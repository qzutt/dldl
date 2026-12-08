# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import hypnotube


__tests__ = (
{
    "#url"     : "https://hypnotube.com/video/i-wanna-122259.html",
    "#class"   : hypnotube.HypnotubeVideoExtractor,
    "#pattern" : r"https://media\.hypnotube\.com/videos/.+\.mp4\?token=.+&expires=\d+",

    "categories" : list,
    "date"       : "type:datetime",
    "description": str,
    "duration"   : int,
    "extension"  : "mp4",
    "filename"   : str,
    "height"     : int,
    "id"         : 122259,
    "slug"       : str,
    "tags"       : list,
    "thumbnail"  : r"re:https://cdn\.hypnotube\.com/thumbs/.+\.jpg",
    "title"      : str,
    "uploader"   : str,
    "uploader_id": int,
    "views"      : int,
},

{
    "#url"     : "https://www.hypnotube.com/video/i-wanna-122259.html",
    "#class"   : hypnotube.HypnotubeVideoExtractor,
},

{
    "#url"     : "https://hypnotube.com/playlist/216509/confusion/",
    "#class"   : hypnotube.HypnotubePlaylistExtractor,
    "#pattern" : hypnotube.HypnotubeVideoExtractor.pattern,
    "#count"   : 13,

    "playlist"   : "Confusion",
    "playlist_id": 216509,
    "title"      : str,
},

{
    "#url"     : "https://hypnotube.com/playlist/216509",
    "#class"   : hypnotube.HypnotubePlaylistExtractor,
},

{
    "#url"     : "https://hypnotube.com/user/noellecaptions-353658/",
    "#class"   : hypnotube.HypnotubeUserExtractor,
    "#pattern" : hypnotube.HypnotubeVideoExtractor.pattern,
    "#count"   : range(40, 200),

    "title"      : str,
    "uploader"   : "NoelleCaptions",
    "uploader_id": 353658,
},

{
    "#url"     : "https://hypnotube.com/uploads-by-user/34363/",
    "#class"   : hypnotube.HypnotubeUserExtractor,
    "#count"   : 3,

    "uploader"   : "LaVerdadSintetica",
    "uploader_id": 34363,
},

)
