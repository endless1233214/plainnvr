# Security guidance for existing TrueNAS installations

The distributed PlainNVR 0.1.10 image enables network access to the local relay management API. Operator-configured camera sources cause server-side requests, so a loopback management listener alone does not isolate relay administration from camera retrieval. The corrected 0.1.12 successor moves management to a private Unix socket and limits registered relay modules and routes.

Until the corrected image is released, use camera URLs only from devices and services you control. Limit camera-network access to trusted devices, restrict outbound traffic from the NVR where practical, keep relay management ports private, and protect NVR management with HTTPS or a trusted VPN. All NVR accounts should be held by trusted administrators. These precautions reduce exposure while the correction completes qualification.

After upgrading, Tapo controls require a device-specific certificate SHA-256 fingerprint. Obtain and compare it through an independently trusted setup channel. Repeat independent verification before accepting a replacement certificate. Leave Tapo controls disabled if device identity cannot be verified. Recording can continue independently. Restrict data-volume write access and restore the database only from trusted backups.
