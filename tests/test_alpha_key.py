#!/usr/bin/env python3
"""Selbsttest fuer setup_wizard/alpha_bleed.key_alpha (stdlib unittest, kein pytest noetig).

Aufruf:  python3 tests/test_alpha_key.py
Braucht Pillow und numpy.

Hintergrund: die Raummaske wird aus den Randpixeln gewaehlt und trifft nicht immer den
Schluesselfarb-Eintrag des Bildes. Dann bleibt dessen Flaeche deckend und wird als gruener
Kasten hochskaliert (Issue #44). key_alpha setzt genau diese Eintraege auf transparent.
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from setup_wizard import alpha_bleed  # noqa: E402

KEY = (107, 199, 27)      # Maskenfarbe aus mask_detect.MASK_COLOURS
ART = (180, 120, 60)


def cel(fill_key_px=3):
    """8x4-Palettenbild: Eintrag 5 ist die Schluesselfarbe, Eintrag 1 ist Motiv."""
    pal = [0, 0, 0] * 256
    pal[3:6] = list(KEY)      # Index 1
    pal[15:18] = list(ART)    # Index 5
    arr = np.ones((4, 8), dtype=np.uint8)          # alles Index 1 = Schluesselfarbe
    arr[:, :4] = 5                                  # linke Haelfte Motiv
    im = Image.fromarray(arr, "P")
    im.putpalette(pal)
    return im


class KeyAlphaTest(unittest.TestCase):
    def test_key_entry_is_transparent(self):
        alpha = alpha_bleed.key_alpha(cel())
        self.assertEqual(alpha.shape, (4, 8))
        self.assertTrue((alpha[:, :4] == 255).all(), "Motiv muss deckend bleiben")
        self.assertTrue((alpha[:, 4:] == 0).all(), "Schluessel muss transparent werden")

    def test_non_palette_image_stays_opaque(self):
        rgb = Image.new("RGB", (8, 4), ART)
        self.assertTrue((alpha_bleed.key_alpha(rgb) == 255).all())

    def test_colour_only_in_palette_does_not_count(self):
        im = cel()
        arr = np.array(im)
        arr[:] = 5                       # Schluessel nicht mehr benutzt
        im2 = Image.fromarray(arr, "P")
        im2.putpalette(im.getpalette() or [])
        self.assertTrue((alpha_bleed.key_alpha(im2) == 255).all())


if __name__ == "__main__":
    unittest.main()
