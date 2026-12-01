# Third-party components

The root MIT license covers KurtShape's original code and documentation. It does
not replace licenses for third-party software, artwork, or other third-party
material referenced or depicted in the development reviews.

KurtShape downloads the official **FreeCAD 1.1.4** portable Windows distribution
or macOS app bundle separately. The engine binaries remain in their upstream distributions.
FreeCAD and the components in that distribution (including OCCT, Python, Qt and
PySide) retain their own licenses and notices. Consult the license files supplied
with the installed runtime and [FreeCAD's license](https://github.com/FreeCAD/FreeCAD/blob/1.1.4/LICENSE).
The installer preserves those files. Native FreeCAD icons are loaded from the
runtime; the MIT grant does not relicense those icons.

The official runtime and its corresponding source are available from the
[FreeCAD 1.1.4 release](https://github.com/FreeCAD/FreeCAD/releases/tag/1.1.4).
7-Zip and Git are separately installed tools with their own licenses. If you
redistribute a combined package, retain and comply with the licenses and source
availability requirements of each included component.

`src/kurtshape/polygon_fill.py` (Section View cut faces) is a Python port of the
[earcut](https://github.com/mapbox/earcut) polygon triangulation algorithm,
used under its ISC license:

> ISC License
>
> Copyright (c) 2016, Mapbox
>
> Permission to use, copy, modify, and/or distribute this software for any purpose
> with or without fee is hereby granted, provided that the above copyright notice
> and this permission notice appear in all copies.
>
> THE SOFTWARE IS PROVIDED "AS IS" AND ISC DISCLAIMS ALL WARRANTIES WITH REGARD TO
> THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS.
> IN NO EVENT SHALL ISC BE LIABLE FOR ANY SPECIAL, DIRECT, INDIRECT, OR
> CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA
> OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION,
> ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.

KurtShape is an independent project, not an official FreeCAD or Onshape release.
Product names and comparison screenshots in historical reviews belong to their
respective owners. Your CAD files are not relicensed by this application's license.
