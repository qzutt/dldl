# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import e621


__tests__ = (
{
    "#url"     : "https://blep.art/posts?tags=anthro",
    "#category": ("E621", "blep", "tag"),
    "#class"   : e621.E621TagExtractor,
},

{
    "#url"     : "https://blep.art/post/index/1/anthro",
    "#category": ("E621", "blep", "tag"),
    "#class"   : e621.E621TagExtractor,
},

{
    "#url"     : "https://blep.art/post?tags=anthro",
    "#category": ("E621", "blep", "tag"),
    "#class"   : e621.E621TagExtractor,
},

{
    "#url"     : "https://blep.art/pools/3",
    "#category": ("E621", "blep", "pool"),
    "#class"   : e621.E621PoolExtractor,
    "#pattern" : r"https://cdn\.blep\.art/data/../../[0-9a-f]{32}\.\w+",
    "#count"   : 12,
},

{
    "#url"     : "https://blep.art/pool/show/3",
    "#category": ("E621", "blep", "pool"),
    "#class"   : e621.E621PoolExtractor,
},

{
    "#url"     : "https://blep.art/posts/23",
    "#category": ("E621", "blep", "post"),
    "#class"   : e621.E621PostExtractor,
    "#results" : "https://cdn.blep.art/data/67/88/6788f6525854d60d1f16468470508013.png",

    "id"       : 23,
    "filename" : "6788f6525854d60d1f16468470508013",
    "extension": "png",
},

{
    "#url"     : "https://blep.art/post/show/23",
    "#category": ("E621", "blep", "post"),
    "#class"   : e621.E621PostExtractor,
},

{
    "#url"     : "https://blep.art/popular",
    "#category": ("E621", "blep", "popular"),
    "#class"   : e621.E621PopularExtractor,
},

{
    "#url"     : "https://blep.art/explore/posts/popular",
    "#category": ("E621", "blep", "popular"),
    "#class"   : e621.E621PopularExtractor,
},

{
    "#url"     : "https://blep.art/favorites",
    "#category": ("E621", "blep", "favorite"),
    "#class"   : e621.E621FavoriteExtractor,
},

)
