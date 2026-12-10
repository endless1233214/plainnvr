"""Parse bounded ONVIF XML with Expat's declaration and element callbacks."""

from xml.etree import ElementTree
from xml.parsers import expat


MAX_XML_BYTES = 256 * 1024
MAX_XML_DEPTH = 64
MAX_XML_ELEMENTS = 8192
MAX_XML_ATTRIBUTES = 64


class XMLPolicyError(ValueError):
    pass


def parse_camera_xml(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    if len(data) > MAX_XML_BYTES:
        raise XMLPolicyError("ONVIF XML exceeds the response size limit.")

    parser = expat.ParserCreate(namespace_separator="}")
    tree = ElementTree.TreeBuilder()
    depth = 0
    elements = 0

    def qualified(name):
        return "{" + name if "}" in name else name

    def start(name, attributes):
        nonlocal depth, elements
        depth += 1
        elements += 1
        if depth > MAX_XML_DEPTH or elements > MAX_XML_ELEMENTS:
            raise XMLPolicyError("ONVIF XML exceeds the element limit.")
        if len(attributes) > MAX_XML_ATTRIBUTES:
            raise XMLPolicyError("ONVIF XML exceeds the attribute limit.")
        tree.start(qualified(name), {qualified(key): value for key, value in attributes.items()})

    def end(name):
        nonlocal depth
        tree.end(qualified(name))
        depth -= 1

    def reject_declaration(*_):
        raise XMLPolicyError("ONVIF XML must not declare a DTD or custom entities.")

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = tree.data
    # This callback fires at the opening of a DOCTYPE, before its internal subset is processed.
    parser.StartDoctypeDeclHandler = reject_declaration
    parser.EntityDeclHandler = reject_declaration
    parser.ExternalEntityRefHandler = reject_declaration
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    parser.Parse(data, True)
    return tree.close()