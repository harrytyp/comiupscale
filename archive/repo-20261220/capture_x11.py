#!/usr/bin/env python3
"""X11 screenshot tool: captures a specific window or the root window."""
import sys, struct, zlib
from Xlib import display, Xutil

def save_png(filename, data, width, height):
    """Write RGBA pixels as PNG."""
    raw = b''
    for y in range(height):
        raw += b'\x00'  # filter None
        for x in range(width):
            offset = (y * width + x) * 4
            raw += data[offset:offset+4]  # BGRA from X11
    
    raw_rgb = b''
    for i in range(0, len(raw)):
        if i % 4 == 0:
            continue  # skip filter byte
        raw_rgb += bytes([raw[i-1+2]]) if (i-1) % 4 == 2 else b''  # hack: simpler below
    
    # Actually let's just do RGB directly
    raw = b''
    for y in range(height):
        raw += b'\x00'
        for x in range(width):
            offset = (y * width + x) * 4
            b = data[offset]
            g = data[offset + 1]
            r = data[offset + 2]
            a = data[offset + 3]
            raw += struct.pack('BBBB', r, g, b, 255)
    
    def chunk(tag, content):
        c = tag + content
        crc = zlib.crc32(c) & 0xffffffff
        return struct.pack('>I', len(content)) + c + struct.pack('>I', crc)
    
    with open(filename, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n')
        f.write(chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)))
        f.write(chunk(b'IDAT', zlib.compress(raw)))
        f.write(chunk(b'IEND', b''))

def find_window(d, root, name_part):
    """Find window whose name contains name_part."""
    # Try _NET_WM_NAME or WM_NAME
    for w in root.query_tree().children:
        try:
            title = w.get_full_text_property(d.get_atom('_NET_WM_NAME'))
            if title and name_part in title:
                return w
        except:
            pass
        try:
            title = w.get_wm_name()
            if title and name_part in title:
                return w
        except:
            pass
    return None

def capture_screen(display_name=':99', output='/tmp/screenshot_xlib.png'):
    d = display.Display(display_name)
    root = d.screen().root
    
    # First try to find scummvm window
    target = None
    for attempt in range(30):
        target = find_window(d, root, 'scummvm')
        if target:
            break
        # Try without case sensitivity
        for w in root.query_tree().children:
            try:
                title = str(w.get_full_text_property(d.get_atom('_NET_WM_NAME'))).lower()
                if 'scumm' in title:
                    target = w
                    break
            except:
                pass
        if target:
            break
        d.sync()
    
    if target:
        print(f"Found scummvm window: {target}")
        win = target
        geom = win.get_geometry()
        x, y, w, h = geom.x, geom.y, geom.width, geom.height
    else:
        print("No scummvm window found, using root window")
        win = root
        x, y, w, h = 0, 0, d.screen().width_in_pixels, d.screen().height_in_pixels
    
    print(f"Capturing {w}x{h} at ({x},{y})")
    
    # Get the image
    raw = win.get_image(x, y, w, h, 0x00000002)  # ZPixmap
    if not raw:
        print("get_image failed, using root")
        win = root
        raw = root.get_image(0, 0, d.screen().width_in_pixels, d.screen().height_in_pixels, 0x00000002)
        w, h = d.screen().width_in_pixels, d.screen().height_in_pixels
    
    data = raw.data
    save_png(output, data, w, h)
    print(f"Saved {output} ({w}x{h})")
    d.close()

if __name__ == '__main__':
    capture_screen()
