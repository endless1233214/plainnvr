"""Ordinary shipped SVG/MIME UI compatibility with small valid local data."""
from pathlib import Path
import hashlib,json,subprocess,ctypes as C
svg=b'<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24"><rect width="32" height="24" fill="#2468ac"/></svg>'
rsvg=C.CDLL('librsvg-2.so.2');pixbuf=C.CDLL('libgdk_pixbuf-2.0.so.0');gobject=C.CDLL('libgobject-2.0.so.0')
rsvg.rsvg_handle_new_from_data.argtypes=[C.c_void_p,C.c_size_t,C.POINTER(C.c_void_p)];rsvg.rsvg_handle_new_from_data.restype=C.c_void_p
rsvg.rsvg_handle_get_pixbuf.argtypes=[C.c_void_p];rsvg.rsvg_handle_get_pixbuf.restype=C.c_void_p
for name in ['gdk_pixbuf_get_width','gdk_pixbuf_get_height']:
 f=getattr(pixbuf,name);f.argtypes=[C.c_void_p];f.restype=C.c_int
pixbuf.gdk_pixbuf_get_pixels.argtypes=[C.c_void_p];pixbuf.gdk_pixbuf_get_pixels.restype=C.POINTER(C.c_ubyte)
gobject.g_object_unref.argtypes=[C.c_void_p];gobject.g_object_unref.restype=None
data=C.create_string_buffer(svg);error=C.c_void_p()
handle=rsvg.rsvg_handle_new_from_data(data,len(svg),C.byref(error));assert handle and not error.value
pix=rsvg.rsvg_handle_get_pixbuf(handle);assert pix
assert (pixbuf.gdk_pixbuf_get_width(pix),pixbuf.gdk_pixbuf_get_height(pix))==(32,24)
assert bytes(pixbuf.gdk_pixbuf_get_pixels(pix)[:3])==bytes((0x24,0x68,0xac))
gobject.g_object_unref(pix);gobject.g_object_unref(handle)
mime=Path('ordinary-mime');(mime/'packages').mkdir(parents=True)
(mime/'packages/plainnvr.xml').write_text('<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info"><mime-type type="application/x-plainnvr-qualification"><comment>Disposable qualification fixture</comment><glob pattern="*.pnvrfixture"/></mime-type></mime-info>')
subprocess.run(['update-mime-database',str(mime)],check=True)
assert 'application/x-plainnvr-qualification' in (mime/'types').read_text()
assert '/usr/lib/x86_64-linux-gnu/libxml2.so.2.9.14' in Path('/proc/self/maps').read_text()
library=Path('/usr/lib/x86_64-linux-gnu/libxml2.so.2.9.14')
assert hashlib.sha256(library.read_bytes()).hexdigest()=='3ffa1ff75cb823b8a965d7b10a16917787953e994fbd3c81b0d686094ec1a603'
result={'valid_direct_librsvg_render':True,'pixel_dimensions_and_color':True,'ordinary_mime_database':True,'actual_libxml_loaded':True,'libxml_sha256':hashlib.sha256(library.read_bytes()).hexdigest(),'scope':'Actual shipped librsvg API and update-mime-database; frozen GdkPixbuf SVG loader absent. Small valid local data; custom old-header allocations remain unqualified.'}
Path('native-ui-result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
