import io
import unittest
from unittest import mock

from app import camera_xml, onvif_client


class CameraXMLTests(unittest.TestCase):
    def test_normal_onvif_namespaces_text_and_predefined_entities(self):
        response = """<?xml version="1.0"?>
          <s:Envelope xmlns:s="urn:soap" xmlns:tt="urn:profile">
            <s:Body><tt:Profile tt:token="main">A &amp; B</tt:Profile></s:Body>
          </s:Envelope>"""
        for encoding in ("utf-8", "utf-16"):
            with self.subTest(encoding=encoding):
                profile = onvif_client.first_descendant(onvif_client.parse_xml(response.encode(encoding)), "Profile")
                self.assertEqual(profile.tag, "{urn:profile}Profile")
                self.assertEqual(profile.attrib, {"{urn:profile}token": "main"})
                self.assertEqual(profile.text, "A & B")

    def test_discovery_and_fault_parsers_reject_document_type(self):
        for encoding in ("utf-8", "utf-16"):
            with self.subTest(encoding=encoding):
                data = "<!DOCTYPE Envelope><Envelope/>".encode(encoding)
                with self.assertRaisesRegex(onvif_client.OnvifError, "DTD"):
                    onvif_client.parse_device_information(data)
                with self.assertRaisesRegex(onvif_client.OnvifError, "DTD"):
                    onvif_client.fault_message(data)

    def test_soap_fault_and_ordinary_response(self):
        data = b"<Envelope><Fault><Value>Action</Value><Text>Try again</Text></Fault></Envelope>"
        self.assertEqual(onvif_client.fault_message(data), "Action: Try again")
        self.assertIsNone(onvif_client.fault_message(b"<Envelope/>"))

    def test_resource_limits(self):
        cases = (
            (b"<a>" + b" " * camera_xml.MAX_XML_BYTES + b"</a>", "size limit"),
            (b"<a>" * (camera_xml.MAX_XML_DEPTH + 1) + b"</a>" * (camera_xml.MAX_XML_DEPTH + 1), "element limit"),
            (b"<a>" + b"<b/>" * camera_xml.MAX_XML_ELEMENTS + b"</a>", "element limit"),
            (b"<a " + b" ".join(f'a{i}="x"'.encode() for i in range(camera_xml.MAX_XML_ATTRIBUTES + 1)) + b"/>", "attribute limit"),
        )
        for data, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(onvif_client.OnvifError, message):
                    onvif_client.parse_xml(data)

    def test_soap_rejects_oversized_response_instead_of_truncating(self):
        size = camera_xml.MAX_XML_BYTES
        body = b"<Envelope/>" + b" " * size
        with mock.patch.object(onvif_client, "_http_open", return_value=io.BytesIO(body)), \
             mock.patch.object(onvif_client, "validated_onvif_url", return_value="http://camera.test/onvif"):
            with self.assertRaisesRegex(onvif_client.OnvifError, "size limit"):
                onvif_client.soap_post("http://camera.test/onvif", "<Probe/>")