from pathlib import Path
import ctypes as C,json,hashlib
lib=C.CDLL('libobt.so.2')
lib.obt_xml_instance_new.argtypes=[];lib.obt_xml_instance_new.restype=C.c_void_p
lib.obt_xml_load_mem.argtypes=[C.c_void_p,C.c_void_p,C.c_uint,C.c_char_p];lib.obt_xml_load_mem.restype=C.c_int
lib.obt_xml_save_file.argtypes=[C.c_void_p,C.c_char_p,C.c_int];lib.obt_xml_save_file.restype=C.c_int
lib.obt_xml_close.argtypes=[C.c_void_p];lib.obt_xml_close.restype=None
lib.obt_xml_instance_unref.argtypes=[C.c_void_p];lib.obt_xml_instance_unref.restype=None
data=b'<openbox_config><focus><followMouse>no</followMouse></focus></openbox_config>'
buffer=C.create_string_buffer(data);instance=lib.obt_xml_instance_new();assert instance
assert lib.obt_xml_load_mem(instance,buffer,len(data),b'openbox_config')
assert lib.obt_xml_save_file(instance,b'ordinary-openbox.xml',1)
assert 'followMouse' in Path('ordinary-openbox.xml').read_text()
lib.obt_xml_close(instance);lib.obt_xml_instance_unref(instance)
library=Path('/usr/lib/x86_64-linux-gnu/libxml2.so.2.9.14')
assert hashlib.sha256(library.read_bytes()).hexdigest()=='3ffa1ff75cb823b8a965d7b10a16917787953e994fbd3c81b0d686094ec1a603'
assert str(library) in Path('/proc/self/maps').read_text()
print(json.dumps({'ordinary_openbox_config_parse_save':True,'actual_corrected_libxml_loaded':True,'scope':'Temporary valid configuration only; no active window-manager configuration modified.'}))
