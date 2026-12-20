/* Small, valid-data compatibility checks. No vulnerability reproduction input. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <libxml/parser.h>
#include <libxml/parserInternals.h>
#include <libxml/entities.h>
#include <libxml/tree.h>
#include <libxml/valid.h>
#include <libxml/xmlregexp.h>
#include <libxml/xpointer.h>

int main(void) {
    const char *text = "<!DOCTYPE root [<!ELEMENT root (#PCDATA)><!ENTITY label 'PlainNVR'>]><root>&label;</root>";
    xmlDocPtr doc = xmlReadMemory(text, (int)strlen(text), "ordinary.xml", NULL,
                                 XML_PARSE_NONET | XML_PARSE_NOENT | XML_PARSE_DTDVALID);
    assert(doc && xmlDocGetRootElement(doc));
    xmlChar *content = xmlNodeGetContent(xmlDocGetRootElement(doc));
    assert(content && xmlStrEqual(content, BAD_CAST "PlainNVR"));
    xmlFree(content);

    xmlEntitiesTablePtr table = xmlCopyEntitiesTable(doc->intSubset->entities);
    assert(table);
    xmlFreeEntitiesTable(table);
    xmlDocPtr copy = xmlCopyDoc(doc, 1);
    assert(copy);
    xmlChar *serialized = NULL;
    int length = 0;
    xmlDocDumpMemoryEnc(copy, &serialized, &length, "UTF-8");
    assert(serialized && length > 0 && length < 4096);
    xmlDocPtr restored = xmlReadMemory((const char *)serialized, length, "copy.xml", NULL, XML_PARSE_NONET);
    assert(restored);
    xmlFree(serialized);

    xmlParserCtxtPtr parser = xmlNewParserCtxt();
    assert(parser);
    xmlParserInputPtr input = xmlNewStringInputStream(parser, BAD_CAST "<ordinary/>");
    assert(input && input->base && input->cur);
    assert(input->parentConsumed == 0 && input->entity == NULL);
    xmlFreeInputStream(input);
    xmlFreeParserCtxt(parser);

    xmlEntityPtr entity = xmlNewEntity(NULL, BAD_CAST "ordinary", XML_INTERNAL_GENERAL_ENTITY,
                                     NULL, NULL, BAD_CAST "value");
    assert(entity && entity->flags == 0 && entity->expandedSize == 0);
    xmlFreeNode((xmlNodePtr)entity);

    xmlRegexpPtr regexp = xmlRegexpCompile(BAD_CAST "a(b|c)");
    assert(regexp && xmlRegexpExec(regexp, BAD_CAST "ab") == 1);
    xmlRegFreeRegexp(regexp);
    xmlXPathContextPtr xp = xmlXPtrNewContext(doc, NULL, NULL);
    assert(xp);
    xmlXPathObjectPtr value = xmlXPtrEval(BAD_CAST "xpointer(/root)", xp);
    assert(value && value->nodesetval && value->nodesetval->nodeNr == 1);
    xmlXPathFreeObject(value);
    xmlXPathFreeContext(xp);

    xmlBufferPtr buffer = xmlBufferCreate();
    assert(buffer && xmlBufferCat(buffer, BAD_CAST "world") == 0);
    assert(xmlBufferAddHead(buffer, BAD_CAST "hello ", 6) == 0);
    assert(xmlStrEqual(xmlBufferContent(buffer), BAD_CAST "hello world"));
    xmlBufferFree(buffer);
    xmlFreeDoc(restored); xmlFreeDoc(copy); xmlFreeDoc(doc);
    xmlCleanupParser();
    puts("PASS: ordinary entities, copied entity table, document serialization/restore, library-owned input/entity constructors, regexp, XPointer and buffer operations");
    return 0;
}
