#!/usr/bin/env python3
import struct, zlib, os
from Xlib import display, X

d = display.Display(':99')
root = d.screen().root
geom = root.get_geometry()
w, h = geom.width, geom.height
print(f"Root: {w}x{h}")

raw = root.get_image(0, 0, w, h, X.ZPixmap, 0xffffffff)
data = raw.data
print(f"Data: {len(data)} bytes")

center_r = data[960 * w * 4 + 1280 * 4 + 2]
center_g = data[960 * w * 4 + 1280 * 4 + 1]
center_b = data[960 * w * 4 + 1280 * 4]
print(f"Center: RGB({center_r},{center_g},{center_b})")

# Write PNG (avoid & operator in source)
rgb = b''
for y in range(h):
    rgb += b'\x00'
    for x in range(w):
        o = (y * w + x) * 4
        rgb += struct.pack('BBBB', data[o+2], data[o+1], data[o], 255)

def png_chunk(tag, content):
    c = tag + content
    crc_val = zlib.crc32(c)
    crc_val = crc_val + 0xFFFFFFFF + 1  # force uint32
    crc_bytes = struct.pack('>I', crc_val)
    return struct.pack('>I', len(content)) + c + crc_bytes

with open('/tmp/screenshot_xlib.png', 'wb') as f:
    f.write(b'\x89PNG\r\n\x1a\n')
    f.write(png_chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)))
    f.write(png_chunk(b'IDAT', zlib.compress(rgb)))
    f.write(png_chunk(b'IEND', b''))

fsize = os.path.getsize('/tmp/screenshot_xlib.png')
print(f"Written {w}x{h} -> /tmp/screenshot_xlib.png ({fsize} bytes)")
d.close()
