# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import hypnotube


__tests__ = (
{
    "#url"     : "https://hypnotube.com/video/pink-pony-club-151056.html",
    "#class"   : hypnotube.HypnotubeVideoExtractor,
    "#pattern" : r"https://media\.hypnotube\.com/videos/.+\.mp4\?token=.+&expires=\d+",

    "categories" : list,
    "date"       : "type:datetime",
    "description": str,
    "duration"   : int,
    "extension"  : "mp4",
    "filename"   : str,
    "height"     : int,
    "id"         : 151056,
    "slug"       : "pink-pony-club",
    "tags"       : list,
    "thumbnail"  : r"re:https://cdn\.hypnotube\.com/thumbs/.+\.jpg",
    "title"      : str,
    "uploader"   : str,
    "uploader_id": int,
    "views"      : int,
},

{
    "#url"     : "https://www.hypnotube.com/video/pink-pony-club-151056.html",
    "#class"   : hypnotube.HypnotubeVideoExtractor,
},

{
    "#url"     : "https://hypnotube.com/playlist/216509/NAME/",
    "#class"   : hypnotube.HypnotubePlaylistExtractor,
    "#pattern" : hypnotube.HypnotubeVideoExtractor.pattern,
    "#count"   : range(1, 100),

    "playlist"   : str,
    "playlist_id": 216509,
},

{
    "#url"     : "https://hypnotube.com/playlist/216509",
    "#class"   : hypnotube.HypnotubePlaylistExtractor,
    "#count"   : range(1, 100),
},

{
    "#url"     : "https://hypnotube.com/uploads-by-user/353658/",
    "#class"   : hypnotube.HypnotubeUserExtractor,
    "#pattern" : hypnotube.HypnotubeVideoExtractor.pattern,
    "#range"   : "1-25",
    "#count"   : 25,

    "uploader"   : str,
    "uploader_id": 353658,
},

{
    "#url"     : "https://hypnotube.com/user/NAME-353658/",
    "#class"   : hypnotube.HypnotubeUserExtractor,
},

{
    "#url"     : "https://hypnotube.com/channels/23/music/pmv/",
    "#class"   : hypnotube.HypnotubeCategoryExtractor,
    "#pattern" : hypnotube.HypnotubeVideoExtractor.pattern,
    "#range"   : "1-30",
    "#count"   : 30,

    "channel"   : str,
    "channel_id": 23,
},

{
    "#url"     : "https://hypnotube.com/search/videos/music/",
    "#class"   : hypnotube.HypnotubeSearchExtractor,
    "#pattern" : hypnotube.HypnotubeVideoExtractor.pattern,
    "#range"   : "1-25",
    "#count"   : 25,

    "search_tags": "music",
},

{
    "#url"     : "https://hypnotube.com/search/videos/music/newest/",
    "#class"   : hypnotube.HypnotubeSearchExtractor,
},

{
    "#url"     : "https://hypnotube.com/videos/?durationFrom=300",
    "#class"   : hypnotube.HypnotubeVideosExtractor,
    "#pattern" : hypnotube.HypnotubeVideoExtractor.pattern,
    "#range"   : "1-30",
    "#count"   : 30,

    "search_params": {"durationFrom": "300"},
},

)
