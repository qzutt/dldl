# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import elitebabes


__tests__ = (
{
    "#url"     : "https://www.elitebabes.com/ginger-beauty-rinna-ly-in-high-heels-gets-naked-and-poses-naked-58477/",
    "#category": ("", "elitebabes", "gallery"),
    "#class"   : elitebabes.ElitebabesGalleryExtractor,
    "#pattern" : r"https://cdn\.elitebabes\.com/content/2109132/0011-\d+_(?:1200|1800)\.jpg",
    "#count"   : 20,

    "gallery_id": 215774,
    "title"     : "Rinna Ly in Metart set Presenting Rinna Ly",
},

{
    "#url"     : "https://www.elitebabes.com/model/rinna-2/",
    "#category": ("", "elitebabes", "model"),
    "#class"   : elitebabes.ElitebabesModelExtractor,
    "#pattern" : elitebabes.ElitebabesGalleryExtractor.pattern,
    "#count"   : 40,
},
)
